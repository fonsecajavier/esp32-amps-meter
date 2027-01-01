# ESP32 AC Power Monitor & Climate Control — Project Plan

## Goal

Measure the power consumption of 4 minisplit air conditioners (Samsung and Panasonic),
monitor temperature/humidity/presence in each room, and automatically adjust the
minisplits via IR. All data is consolidated on a Raspberry Pi for history, charts and
automations.

## Hardware

### Main node — ESP32-S3-DevKitC-1 N16R8, laundry room, next to the electrical panel

Single device: sensing + display. USB-powered from a wall supply (no battery needed at
the panel). Headers come unsoldered: first soldering job.

DevKitC-1 N16R8 pin notes:
- GPIO35, 36, 37 are taken by the OPI PSRAM. Do not use.
- GPIO0, 3, 45, 46 are strapping pins; GPIO19/20 are native USB. Avoid for I/O.
- ADC1 = GPIO1 to GPIO10 (usable with WiFi on). ADC2 is not.
- Two USB ports: "UART" (CH343) and "USB" (native). With USB CDC On Boot enabled the
  serial console is on the native port; either port can flash.

| Function | Part | Pins (suggested) | Notes |
|---|---|---|---|
| Current sensing | 4x SCT-013-030 clamps | GPIO4, 5, 6, 7 (ADC1) | 1 V RMS at 30 A. Each needs a mid-rail bias: 2x 10k divider + 10 µF cap (from the kit). ADC2 is unusable while WiFi is on. |
| Display | 2" TFT module (320x240, ST7789) | SDA→11, SCL→12, CS→10, DC→15, RES→16, BLK→17, VDD→3V3 | Verified with Adafruit ST7789 + frame buffer in `pin_test`. LVGL + LovyanGFX later. |
| Input | EC11 encoder + KEY0 (on the TFT module) | TRA→13, TRB→14, PSH→18, K0→21 | Active LOW, internal pull-ups. Verified in `pin_test`. |
| Box climate | SHT41 | SDA→8, SCL→9 (I2C, 3V3) | Inside the box: electronics temperature and internal humidity, logged and published, shown as "box" on the bar. Shares the I2C bus with the RTC. Room climate, if wanted later: a probe (see Enclosure). |
| Real-time clock | DS3231 module (ZS-042/HW-084, with AT24C32 EEPROM) | SDA→8, SCL→9 (I2C), VCC→3V3 | Correct timestamps and file dates after a power cut, before WiFi/NTP is back. Synced from NTP whenever WiFi is up. **VCC on 3V3, not 5V**: its I2C pull-ups go to VCC. Trickle-charge circuit is harmless at 3.3 V with a CR2032. |
| Local log | MicroSD reader (3.3 V SPI, 6 pins) | own SPI bus: SCK→39, MOSI→40, MISO→42, CS→47, VCC→3V3 | Source of truth for readings; see "Local logging" below. Separate bus so SD writes never stall the TFT (the TFT bus's MISO pin, 13, is the encoder). |
| Alerts | Passive buzzer module MH-FMD | I/O→41 (LEDC, inverted: low-level trigger) | Verified in `pin_test`. WiFi lost, broker lost, AC over threshold, UI clicks |
| Status LEDs | 4-6x WS2812B via SN74AHCT125N | data→1 (or 2) | One per AC, colour by load; WiFi/broker state. 5 V supply. |

Pin budget after this table: GPIO2 and whichever of 38/48 is not the on-board RGB LED remain free.

Firmware design:
- Core 0: ADC continuous (DMA) sampling of 4 channels, RMS over several mains cycles.
- Core 1: WiFi, MQTT, LVGL UI.
- UI views: live (all 4 split / single focus), chart (1h / 4h / 12h / 24h / 30d / 1y),
  room temp/humidity, status (WiFi, broker, battery).
- Short in-memory ring buffer for the live view only. Historical charts are fetched
  from the Pi (Home Assistant API / statistics), not stored on the S3.
- Publishes current / apparent power per AC to MQTT. Current-only gives apparent
  power; inverter minisplits have PF ~0.9–0.98 so the error is small and consistent.
  Optional later: add a ZMPT101B voltage sensor for real power.

Local logging (SD card), revised 2026-12-24 (supersedes the per-second-only design):
- Files: `seconds/YYYY-MM/YYYY-MM-DD.csv` (one line per second: epoch, A1..A4, tempC, RH;
  write-only, the UI never reads it) and the rollups in three tiers so each level loads
  from a small file tail: `rollup/fine-YYYY-MM.csv` (1h/4h/12h levels), `rollup/mid-YYYY-MM.csv`
  (24h level), `rollup/coarse.csv` (30d/360d, kept forever). One line per closed bucket:
  epoch, level, n, min/avg/max x4. Header per file, UTC epoch, amps. Implemented in
  `ac_panel/Store.h` (2026-12-24, verified with the simulator: closed buckets reload
  exactly, open buckets rebuild from the finer level, a reset without flush replays the
  per-second tail; boot load ~1.3 s).
- Writing: per-stream RAM buffers. Seconds flush at 4 KB (~70 s). Rollups flush every
  2 min, one write per tier. Seconds first, then rollups; flush
  and close each time; never rewrite a file. OTA and `reboot` flush everything first.
- Boot: mount (on failure keep running, retry each minute, never auto-format); find the
  newest files by name (never from the clock: the RTC may be absent); load each level's
  closed buckets from the rollup tails; rebuild every open bucket from the next
  finer level; replay the seconds log from the newest rollup line through
  `History::add()`. Exact to within the last minute after a power cut.
- Rotation: seconds older than 24 months deleted by month folder, at boot and month
  change, only when the clock is trusted (RTC not lost power, or NTP synced). Rollups
  kept forever (~70 MB/year).
- Health: time every flush, learn the card's baseline; `SD slow` (amber) in the top bar
  after repeated flushes > 10x baseline; `SD` (red) + one buzzer chirp on mount/write
  failure; both published over MQTT. `sdtest` serial command: small-write vs block-write
  timing to judge a card's controller.
- Settings menu: an info row `SD card` showing used / total (e.g. `1.2 / 29.7 GB`) and
  the state; free space is computed at boot and after each rollup flush (FAT32 free-
  cluster count can take seconds), never when the menu opens.
- Budget: ~0.5 GB/year, ~2,000 writes/day; decades on a 32 GB high-endurance card. Wear is
  governed by write count (small rollup writes) and power-loss safety, not bytes.
- Hold-up hardware is part of the perfboard design (2026-12-24; second capacitor added 2026-12-29): hold-up =
  two 10,000 µF 10 V 105 °C low-ESR capacitors in parallel, C6 and C7 (16 x 25 mm each, from the pack of ten
  ordered 2026-12-24; legs at (4,18)/(7,18) and (4,25)/(7,25)), across the 5 V bus and GND, fed from the DevKit's 5V pin, which sits
  after the DevKit's own USB diode and before its regulator, so no extra diode and no J_PWR
  (the pigtail stays in the DevKit's USB port); plus a 10k/10k divider from the 5 V bus to
  GPIO2. Inrush ~2 A at plug-in, fine for USB supplies.
- Hold-up firmware is in `ac_panel` (2026-12-29, drilled on the bench, untested on real hardware
  until the perfboard exists): the clamp task reads GPIO2 every round; at boot the handler arms
  only if GPIO2 reads 4.3-5.6 V (divider fitted), so the bench board stays unaffected. Two
  10 ms reads below 4.6 V run the sequence: backlight off + WiFi disconnect (5 ms), a 30 ms
  high tick (2.7 kHz), flush all buffers (15-30 ms), CPU down to 80 MHz, then a rising
  octave "ta-DA" (D6 to D7, off the boot melody) if the write succeeded or one long low buzz if not (220 ms), then halt; power back
  above 4.8 V for 500 ms restarts (2.5 s in a drill, so the boot melody is clearly separate).
  ~250 ms in all, of which the data-critical part is the first 65 ms. Energy: one capacitor holds
  ~34 mJ between 4.6 V and the regulator's dropout, enough for the critical part at ~0.5 W
  with no margin; the second one (C7) covers the confirmation beeps and a draw up to twice
  the estimate. The beeps double as the test: chirp + two beeps on unplugging = energy to spare.
  Serial `vbus` shows the reading and arming state, `pf` runs the drill with timings.

### Room nodes — ESP32-C3 (x4), one per minisplit room

| Function | Part | Notes |
|---|---|---|
| Climate | SHT41 (I2C) | |
| Presence | LD2410C (UART) | |
| AC control | IR LED + transistor driver | One-way, stateful protocol. Track assumed AC state; confirm via clamp current from the main node. |
| Protocol discovery | TSOP38238 IR receiver (first node only) | Decode the real remotes to identify the exact Panasonic variant. |

Firmware: ESPHome recommended (SHT4x, LD2410, `heatpumpir` climate platform covers
Samsung and Panasonic variants). Arduino/IRremoteESP8266 is the alternative if you
want to hand-code them. Nodes publish straight to the Pi broker — not via the S3.

### Hub — Raspberry Pi 3 Model B+ (192.168.5.112)

- Debian 13 Trixie, 64-bit (aarch64), 1 GB RAM, 59 GB SD.
- SSH user `fonsecajavier`, key auth, passwordless sudo.
- Already running: Mosquitto 2.0.21 on 1883 (`allow_anonymous true`,
  `/etc/mosquitto/conf.d/lan.conf`), DuckDNS updater (`~/duckdns/`, cron every 5 min,
  log on 1 MB tmpfs at `/var/log/duckdns`).
- To add: Docker + Home Assistant Container (arm64 image). Mosquitto stays native.
- Memory plan: boot to console (desktop stays installed; `startx` on demand). Expect
  ~70% RAM with HA running. HA recorder: purge after ~10 days, exclude noisy
  entities; long-term statistics feed the 30d / 1y charts.
- Upgrade path if the 3B+ struggles: Pi 4/5 or mini PC, move the Docker volume.

### Enclosure — transparent IP68 junction box, 175 x 125 x 75 mm

Everything that crosses the wall of the box, so no cable glands are needed:

| Penetration | Part | Hole | Notes |
|---|---|---|---|
| 4x clamp inputs | PJ-392A 3.5 mm panel-mount jacks (solder lugs, threaded barrel + nut) | ~6 mm round, step bit | Tip → GPIO4-7, sleeve → shared 1.65 V mid-rail, ring unconnected. Identify tip/sleeve lugs with the multimeter before soldering (varies by maker). Short wires + heat-shrink on each lug; hold the lug with pliers while soldering, the plastic softens. Buy/keep one spare. |
| USB-C power + console | USB-C male-to-female panel-mount extension, USB 3.1, two-screw plate (ordered) | ~9 x 3.5 mm slot + 2x M3 | Drill two 4 mm holes side by side, file the web out with a needle file (animated steps: `docs/usbc-hole.html`, https://claude.ai/artifact/AXzFZyece7cKwBLqdXh6fx ). Plate on the inside, port facing out; if the port ends up recessed, mount from the outside. Zip-tie the pigtail near the DevKit so tugs don't lever the board's port. Full USB passes through, so serial works with the lid closed. |
| SHT41 | Inside the box, on its header lead (decided 2026-12-24, reverses the earlier "outside" plan) | none | Reads the box's own climate: electronics temperature (the one heat risk in the project) and internal humidity (condensation warning). Labelled "box" on the top bar. A sealed box runs several °C above the room and reads RH low, so this is not the room's climate. For the room itself, add a probe later (DS18B20 for temperature; SHT40 probe for temperature + humidity) on its own header, GPIO2 free. |
| TFT + encoder + KEY0 | Estardyn module on the inside of the clear lid, screen facing out (`docs/img/05-lid-and-box.png`) | ~7 mm hole for the encoder shaft; 4x 3 mm (or 2.5 mm) holes at the module corners; optional pen hole over KEY0 | Nylon screw standoffs from the kit (flat-head screw outside, standoff inside), length = encoder body height (measure; the kit's 5-15 mm sizes plus a washer let you match it) so the shaft passes through the lid and its nut holds the module. Nylon rather than snap-in here: a thin hex column and a small screw head are far less visible through the clear lid than 10 mm tape squares. No display cutout. WS2812B status LEDs also show through the lid. |

Perfboard placement: `docs/img/07-perfboard.png` (the 15 x 9 cm board cut to 14 x 7.5 cm, 54 x 28 holes; the circuit in columns 1-34, a module shelf in columns 36-54 where the SHT41, DS3231, SD reader and buzzer stand in their female headers; DevKit socket on two
1x22 female headers, 3V3/GND buses, the hold-up capacitors C6 + C7 (2 x 10 000 µF across the 5 V
bus) and the R8/R9 divider to GPIO2 (the USB-C pigtail plugs straight into the DevKit's USB
port, carrying power, uploads and the serial console through the panel; the 5 V bus is fed
from the DevKit's 5V pin), clamp front end with four KF128 2.54 mm screw terminals for the jack leads (one end soldered to the lugs, twisted pair, tinned end screwed in), and female
headers for the SHT41, DS3231, SD reader, buzzer and the TFT ribbon). Each clamp channel has a 1 kΩ + 100 nF low-pass
(tip → 1k → GPIO, cap to GND; added 2026-12-24 after the breadboard test halved the idle
noise). Underside wiring, hole to hole, with a mirrored drawing: `docs/perfboard-wiring.md`.
Step-by-step soldering guide with a test per step: `docs/perfboard-build.html`.

Inside (see `docs/img/04-mounting-options.png`): snap-in adhesive standoffs (3 mm pin, on
order) hold the perfboard to the box bottom; the TFT module hangs from
the lid on nylon screw standoffs; the perfboard carries the
DevKit on two female header rows and, since 2026-12-31, the four small modules plugged into
female headers in its spare right end (see "Box layout" below); the nylon M2-M4 kit
supplies the M3 screws for the USB-C plate and any board-on-board stacking. A knot or zip
tie as strain relief on the pigtail. The jacks are the only metal through the wall and their bodies are plastic, so
nothing is tied to the box.

Box layout (decided 2026-12-31; interactive model `docs/box-3d.html`, generator
`docs/img/gen_box_3d.py`): the box is 175 x 125 x 75 mm with 20 x 20 mm screw columns in the
four inside corners and a 25 mm deep clear lid. The perfboard on hand is 15 x 9 cm, 54 x 33
holes: it is cut to 140 mm (the strip of long pads on the antenna side goes) and notched 6 x 6
mm at the corners to clear the columns, then centred on 6 mm standoffs. The 34 x 28 wiring
design occupies physical columns 1-34 unchanged, antenna end at the left edge; columns 36-54
are the module shelf: SD reader, DS3231, SHT41 and buzzer plug into 1xN female headers soldered
there (the modules stand up in their headers), which replaces the standoffs and leads. The
TFT + encoder module is centred in the lid on 8 mm nylon standoffs, screen out, knob and
KEY0 through the lid, ribbon from J_TFT with slack to lift the lid. USB-C panel port low on
the LEFT wall (power comes from that side), 40 mm from the antenna; its extension runs along
the bottom wall and comes up to the DevKit's USB port from the right, so it needs 30 cm. The
four PJ-392A jacks on the BOTTOM wall under J1-J4, 15 mm apart, short twisted pairs to the
screw terminals. Antenna rule applied: nothing metal within 2 cm of the DevKit's left end;
the capacitor cans are the closest at 12 mm. Done in the wiring data the same day: J_SHT41 (50,22), J_RTC (42,27), J_SD (43,19), J_BUZ (46,3); the 3V3 and GND buses now run to column 53; still 60 wires.

Rejected: cable glands for the clamp leads (the plugs would have to be cut off) and for
the USB-C cable (a gland that passes the plug can't seal around the 4 mm cable). A cut
USB-A-to-C cable into a PG7 gland feeding the 5V pin remains the zero-cost fallback.

## Component inventory (purchased)

From the "Etiquetas para componentes ESP32" chat export (20 pages, complete).

### Boards

| Component | Notes | Role |
|---|---|---|
| ESP32-S3-DevKitC-1 N16R8 | 16 MB flash, 8 MB OPI PSRAM, headers unsoldered | **Main node.** More GPIO broken out, PSRAM for LVGL, no battery needed at the panel. |
| LilyGO T-Energy-S3 | ESP32-S3, 16 MB flash, 18650 holder + charger | Spare / portable experiments. Used for the hello_battery sketch and toolchain setup. |
| ESP32-C3 SuperMini (x4) | 4 MB flash | Room nodes (SHT41 + LD2410C + IR). |

### Sensing and measurement

| Component | Interface | Role | Use it? |
|---|---|---|---|
| SCT-013-030 current clamps (x4) | 3.5 mm TRS plug, 1 V RMS at 30 A | One per minisplit circuit | Yes |
| PJ-392A 3.5 mm stereo panel-mount jacks | — | Clamp inputs through the enclosure wall, one per clamp (see Enclosure) | Yes |
| TRRS 3.5 mm breakout board | — | Breadboard-friendly jack for phase 1 prototyping (TRS plug fits TRRS socket) | Yes, phase 1 |
| Resistor kit, 820 pcs 1 %, 1/4 W, 10 Ω to 1 MΩ | — | Bias dividers for clamps (2x 10k or 100k per channel), IR LED series resistor, WS2812B data resistor | Yes |
| Beginner kit: 830-pt breadboard, electrolytic caps, resistors, LEDs | — | 10 µF caps for the bias circuits; extra breadboard | Yes |
| ADS1115 16-bit 4-ch ADC | I2C | Too slow for RMS current sampling (860 SPS total). Not for the clamps. Fine for slow signals if ever needed. | No (spare) |
| SHT41 temperature/humidity | I2C | Room nodes, and one on the S3 for the laundry room | Yes |
| LD2410C 24 GHz presence radar | UART | Room nodes | Yes |
| BH1750 / GY-30 light sensor | I2C | Auto-dim the TFT backlight; extra presence hint | Optional |

### UI and feedback

| Component | Interface | Role | Use it? |
|---|---|---|---|
| 2" TFT LCD module with EC11 rotary encoder + KEY0 push button (Estardyn) | SPI + 3 encoder pins + 1 button | The S3 display and input, in one module. 320x240, ST7789 driver (confirmed by reviews). | Yes |
| KY-040 rotary encoder, 20 PPR with push | 3 pins | Spare / second UI, redundant with the EC11 on the TFT module | Spare |
| Passive buzzer module (low-level trigger) | 1 PWM pin | Alerts and UI clicks. Passive, so it needs a PWM tone (LEDC), not just HIGH/LOW. | Yes |
| WS2812B 5 mm addressable LEDs, diffused, 5 V | 1 data pin | Per-AC status lights on the S3, WiFi/broker state | Yes (learning) |
| SN74AHCT125N quad buffer | DIP-14 | 3.3 V to 5 V level shift for the WS2812B data line | Yes, with the LEDs |
| SSD1306 OLED 0.96" 128x64 | I2C | Display for the C3 room nodes | Yes |
| SH1107 OLED 128x128 | I2C | Same role, larger; spare | Spare |

### IR

| Component | Role | Use it? |
|---|---|---|
| KY-022 / VS1838B IR receiver | Capture the Samsung/Panasonic remotes to identify protocols | Yes |
| IR LED 940 nm 5 mm emitter | Transmit AC commands from each room node. Needs an NPN transistor driver + series resistor. | Yes |

### Storage, timing, misc

| Component | Interface | Role | Use it? |
|---|---|---|---|
| DS3231SN RTC + AT24C32 EEPROM (ZS-042/HW-084) | I2C | Timestamps and file dates when WiFi/NTP is down. Run at 3V3. | Yes, main node |
| MicroSD reader, 3.3 V, 6-pin, headers unsoldered | SPI | Local CSV log of clamps + climate (see Local logging). Needs a high-endurance 32 GB card. | Yes, main node |
| Perfboard, double-sided, 2x8 to 7x9 cm | — | Final soldered assembly of the clamp front-end | Yes |
| Nylon standoffs M2 to M4 | — | Mounting boards in the enclosure | Yes |
| Dupont wires 15 cm (M-M, M-F, F-F) | — | Prototyping | Yes |
| Breadboard 400 pts | — | Prototyping | Yes |
| Step drill bits 3-12 / 4-12 / 4-20 mm | — | Enclosure holes for the jacks, TFT and encoder | Yes |
| Transparent IP68 junction box, 175 x 125 x 75 mm | — | Enclosure for the main node. Clear lid lets the TFT and status LEDs show through without a cutout. | Yes |

### Beginner kit contents worth noting

PN2222 x5 (IR LED drivers), 10 µF x5 and 100 µF x5 electrolytics, 10k x10 and 100k x10
resistors (bias dividers), 220 Ω x30 (LED series), active + passive buzzers, 4N35
optocoupler, 74HC595 shift register, 10k potentiometer, tact buttons x10, LEDs, diodes,
breadboard power supply module, jumper wires.

### Still missing

- USB-C panel-mount extension cable (ordered, see Enclosure). Cable glands are no longer needed.
- Needle file set for the USB-C slot.
- 4x KF128 2.54 mm 2-pin screw terminals (J1-J4), plus one spare for J_PWR.
- Wire stripper with graded holes covering 24-30 AWG (`docs/img/09-wire-strippers.png`).
- Wire plan (decided 2026-11-13): breadboards stay on Dupont M-M (a pre-cut U-jumper kit,
  840 pcs 22 AWG solid, is the optional tidy-up); sacrificed Dupont M-M ribbon (28 AWG
  stranded, tinned ends) for the perfboard signals; bare ~22 AWG for the buses (resistor
  leg for the mid-rail; a solid strand from Ethernet or mains cable, or a short length of
  bare 22 AWG to order, for the two power buses); Dupont M-F ribbons 20 cm for every
  module lead; jack leads = 24 AWG silicone stranded (10-colour kit), tip/sleeve twisted pair, one end
  soldered to the lugs with heat-shrink, tinned end into the J1-J4 screw terminals (KF128
  2.54 mm, 2-pin, side entry). Hot-glue the plugs once verified (dryer vibration).
- Snap-in adhesive PCB standoffs, 3 mm pin (board-to-wall mounting).
- Female pin headers 2.54 mm, 1x40, ~10 strips (DevKit sockets on the perfboard, breakouts). A couple of male 1x40 strips as spares.
- Second ESP32-S3-DevKitC-1 N16R8 for the enclosure (headers pins-down), unless the first one is reworked.
- MicroSD card, 32 GB, high-endurance type (dashcam). CR2032 cell for the DS3231 if the module came without one.
- USB power supplies and cables: on hand.

## Architecture

```
 4x SCT-013 ──┐
 SHT41        ├─► ESP32-S3 (sense + TFT UI) ──┐
 encoder/buzzer┘                               │ MQTT
                                               ▼
 C3 room node x4 (SHT41, LD2410C, IR) ──MQTT──► Raspberry Pi: Mosquitto ◄── Home Assistant
                                               ▲       (history, charts, automations, web UI)
 S3 chart views ◄──── HTTP/API (history) ──────┘
```

- Star topology: every node publishes directly to the broker.
- Control logic (setpoints from temp + presence + schedule) lives in Home Assistant.
  C3 nodes expose a command topic and execute IR frames.
- Each C3 keeps one local fallback rule so a Pi outage cannot leave an AC misbehaving.

## MQTT topic sketch

```
energy/ac/<1-4>/current_a
energy/ac/<1-4>/power_va
energy/panel/status            (online/offline via Last Will, retained)
room/<name>/temperature
room/<name>/humidity
room/<name>/presence
room/<name>/ac/set             (command from HA → node)
room/<name>/ac/state           (assumed state, retained)
```

## Safety

- Clamps are non-invasive, but the panel exposes live bus bars. Turn off the main
  breaker while placing them.
- Clamp a single conductor, never the whole cable. On 220 V two-hot circuits, either hot.
- Keep clamp leads short (< 2 m) to limit noise pickup.

## Phases

1. **One clamp → MQTT → graph.** S3 + bias circuit + RMS math, publish to Mosquitto,
   see it in HA. Covers ADC, soldering, and the full data path. All the unknowns live here.
   Then, each as its own small step on the main node: SHT41 on I2C (show on the TFT),
   DS3231 (set from NTP, read back at boot), SD logging (daily CSV, minute-batched
   appends, rotation).
2. **Four clamps, enclosure, mounted at the panel.** Panel jacks and USB-C panel mount per the Enclosure section.
3. **Display node UI.** TFT, encoder, buzzer, SHT41, LVGL views, history pulled from HA.
   Add OTA updates over WiFi (ArduinoOTA, password) so the box never needs opening for
   firmware; the panel USB-C stays as the fallback.
4. **First C3 room node.** SHT41 publishing, IR receiver to capture remotes.
5. **IR + presence + automations.** Add IR transmitter and LD2410C, write HA
   automations, verify commands via clamp current. Clone for the other 3 rooms.

## Pi setup steps (pending)

1. Switch to console boot: `sudo raspi-config nonint do_boot_behaviour B1`
2. Install Docker: `curl -fsSL https://get.docker.com | sh && sudo usermod -aG docker $USER`
3. Run HA Container (host network, `/home/fonsecajavier/homeassistant` as config dir).
4. Add the MQTT integration pointing at `localhost:1883`.
5. Tune recorder purge / excludes.

## Current status (2026-11-09)

- arduino-cli configured, esp32 core 3.3.12. `hello_battery` (T-Energy-S3) compiles,
  uploads and reports ~4.09 V on USB. Board options pinned in `hello_battery/sketch.yaml`.
- Main node switched to the ESP32-S3-DevKitC-1 N16R8. Same FQBN options apply
  (ESP32S3 Dev Module, CDC on boot, 16 MB flash, OPI PSRAM); the serial port name will
  differ. Headers soldered 2026-11-06, but **pins up, on the component side**: this board
  can't plug into a breadboard or the perfboard's female headers. It stays the bench board
  (female Dupont wires onto the pins). Options for the box: a second DevKitC-1 N16R8
  soldered pins-down (preferred), flip this one upside down into the headers, or cut the
  plastic strip and desolder pin by pin. Decide before the perfboard.
- OTA (2026-12-15): `ac_panel` starts ArduinoOTA (hostname `ac-panel`, password `OTA_PASS`
  in `secrets.h`) once WiFi is up; serial shows `OTA ready ... slot app0|app1`. Verified:
  a WiFi upload flipped the slot app0 -> app1 and the board rebooted into it. Upload with
  `tools/flash.sh ac_panel <board ip>`; from the Claude shell macOS blocks LAN sockets, so
  it goes through the Pi: `OTA_VIA=fonsecajavier@192.168.5.112 tools/flash.sh ac_panel <ip>`.
  Early uploads were flaky (2 of 7 died mid-way with `Broken pipe`, old firmware kept).
  Added `WiFi.setSleep(false)` and `ArduinoOTA.setTimeout(5000)`: 5 of 5 uploads then
  succeeded and ping dropped from 70-1360 ms to 8-71 ms.
  The TFT shows the upload progress ("Updating firmware", percent, green bar), confirmed
  by eye. Failure path tested by killing the uploader at 25%: serial `OTA error 4`,
  no reboot, old firmware kept running, and the next upload succeeded. The "Update failed"
  screen was confirmed by eye on a second run (killed at 26%).
- All parts for phases 1-5 are on hand; USB-C panel-mount extension and needle files on order.
- Event sounds (2026-12-16, `ac_panel/Input.h`): boot = 3 rising notes; OTA start = 3 quick
  beeps on one pitch; OTA done = short note + long higher note; OTA failed = 2 long falling
  low notes. They follow the Buzzer setting. Serial-verified: boot, a WiFi upload
  (`app0` -> `app1`) and a killed upload (`OTA error 4`, no reboot) all still work.
- `pin_test` done: every header pin verified, TFT + encoder + KEY0 + MH-FMD buzzer, SHT41,
  DS3231 (NTP-synced over WiFi) and the SD reader (32 GB FAT32, append + read back) wired
  and working (pin map in docs/pin-test.md). All main-node peripherals except the clamps
  and the WS2812 LEDs are now proven on the bench.
- Pi reflashed, Mosquitto running and reachable from the LAN, DuckDNS scripted
  (needs domain + token in `~/duckdns/duck.conf`).
- Phase 1 sketch (`ac_monitor`) and breadboard diagrams (docs/clamp-circuit.md) ready.
- Clamp channel 1 built on the breadboard (bias divider 1.65 V verified, jack, GPIO4),
  `ac_monitor` flashed: WiFi, MQTT and `energy/#` on the Pi all verified; idle reads
  0.00 A after noise handling. First real current: 90 W fan on one conductor of a split
  cord reads 0.97-1.08 A (plausible for PF ~0.8), clean on/off step. Calibration check
  against a resistive load (bulb / dryer on low) still pending.
- Open question: are all four minisplit circuits 220 V? `MAINS_VOLTAGE` is per sketch today;
  make it per channel if any is 110 V.
- Bench rebuild planned on two breadboards (clamp front end alone on the 830, digital
  modules on the 400): `docs/img/06-bench-layout.png`.
- `ac_panel` (2026-12-15): live-consumption UI work started while the soldering station is on
  order. Decision: history aggregation lives on the S3 in RAM (7 levels: 1m/1h/4h/12h/24h/
  30d/360d, min/max/avg buckets, clock-aligned), not fetched from the Pi; SD persistence
  later. A simulator implements the same `PowerSource` interface as the clamps, driven from
  serial (`<ac|all> <W|off|sb> [r [s]]`, `speed n`). Steps 1-4 done and reviewed on the
  TFT: top bar (clock, climate, WiFi), 2x2 grid, encoder highlight/expand, zoom levels
  with clock axis, OFF cues (<= 10 W), numbers-only view with proportional fonts.
- Settings view (KEY0 on the grid, 2026-12-16): buzzer on/off, watts/amps, baseline voltage
  (default 220 V), stored in NVS (`Preferences`, namespace `panel`), not on the SD card.
  Samples now carry amps; watts = amps x voltage at display time. Serial writes are
  non-blocking (`setTxTimeoutMs(0)`): a print with no monitor attached used to stall the
  loop for seconds.
- Standby (5-10 W, ~0.03 A) is below the 30 A clamp's noise floor (0.22 A): it reads 0 A and
  shows OFF, by decision (2026-12-24). Detecting it would need a 5 A clamp (which the compressor's 4-7 A would
  saturate, so it could not double as the running-current sensor) or an inline metering
  chip (PZEM-004T or similar); not planned.
- Clamp 1 calibrated against a Kill-A-Watt (fan at max, meters in series): raw 0.86 A vs
  0.73 A reference → factor 0.869 with the RC filter in (0.847 without) saved per clamp (`cal <ac> <f>`, Settings `Cal` row; record in `docs/calibration.md`). Repeat for
  clamps 2-4 and again after the perfboard. Mains here measured 124-125 V.
- Next: fill
  then clamps 2-4, then HA on the Pi.
