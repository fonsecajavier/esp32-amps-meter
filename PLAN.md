# ESP32 AC Power Monitor & Climate Control — Project Plan

## Goal

Measure the power consumption of 4 minisplit air conditioners (Samsung and Panasonic),
monitor temperature/humidity/presence in each room, and automatically adjust the
minisplits via IR. All data is consolidated on a Raspberry Pi for history, charts and
automations.

## Hardware

### Main node — LilyGO T-Energy-S3 (ESP32-S3), laundry room, next to the electrical panel

Single device: sensing + display.

| Function | Part | Pins (suggested) | Notes |
|---|---|---|---|
| Current sensing | 4x SCT-013-030 clamps | GPIO4, 5, 6, 7 (ADC1) | 1 V RMS at 30 A. Each needs a mid-rail bias circuit (2 resistors + 1 capacitor). Avoid GPIO3 (battery divider). ADC2 is unusable while WiFi is on. |
| Display | 320x240 TFT, SPI | MOSI, SCK, CS, DC, RST, BL (6) | LVGL + TFT_eSPI or LovyanGFX |
| Input | Rotary encoder + push button | A, B, SW (3) | |
| Ambient climate | SHT41 | SDA, SCL (I2C) | Learning / laundry room climate |
| Alerts | Active buzzer | 1 GPIO | WiFi lost, broker lost, AC over threshold, UI clicks |
| Battery monitor | On-board divider | GPIO3 | Already working (hello_battery sketch) |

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

## Component inventory (purchased)

From the "Etiquetas para componentes ESP32" export (pages 9-11 missing, list may be incomplete).

| Component | Interface | Fits where | Use it? |
|---|---|---|---|
| Breadboard 400 pts | — | Phase 1 prototyping of the clamp bias circuit | Yes |
| PJ-392A 3.5 mm stereo jacks (panel mount) | — | Clamp inputs: SCT-013 ships with a 3.5 mm plug. Need 4. | Yes |
| KY-022 / VS1838B IR receiver | 1 digital pin | Capture the Samsung/Panasonic remotes to identify protocols (phase 4) | Yes |
| SSD1306 OLED 0.96" 128x64 | I2C | Display for the C3 room nodes, or S3 prototyping before the TFT | Yes |
| SH1107 OLED 128x128 | I2C | Same as above, larger; one of the two is spare | Maybe |
| WS2812B 5 mm addressable LEDs (diffused) | 1 data pin, 5 V | Status LEDs on the S3: one per AC, colour by load. Also WiFi/broker state. | Yes (learning) |
| SN74AHCT125N | DIP-14 | 3.3 V to 5 V level shifter for the WS2812B data line | Yes, with the LEDs |
| DS3231SN RTC + AT24C32 EEPROM | I2C | Timestamps when WiFi/NTP is down; EEPROM for calibration constants (NVS also works) | Optional |
| MicroSD reader | SPI, 3.3 V | Local buffering of readings while the broker is unreachable | Optional |
| BH1750 / GY-30 light sensor | I2C | Auto-dim the TFT backlight; extra presence hint in rooms | Optional |

Not in the list (still needed): SCT-013-030 clamps, bias resistors/capacitors, 320x240 TFT,
rotary encoder, active buzzer, SHT41, ESP32-C3 boards, LD2410C, IR LED + transistor.
Confirm against the missing pages before ordering.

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
2. **Four clamps, enclosure, mounted at the panel.**
3. **Display node UI.** TFT, encoder, buzzer, SHT41, LVGL views, history pulled from HA.
4. **First C3 room node.** SHT41 publishing, IR receiver to capture remotes.
5. **IR + presence + automations.** Add IR transmitter and LD2410C, write HA
   automations, verify commands via clamp current. Clone for the other 3 rooms.

## Pi setup steps (pending)

1. Switch to console boot: `sudo raspi-config nonint do_boot_behaviour B1`
2. Install Docker: `curl -fsSL https://get.docker.com | sh && sudo usermod -aG docker $USER`
3. Run HA Container (host network, `/home/fonsecajavier/homeassistant` as config dir).
4. Add the MQTT integration pointing at `localhost:1883`.
5. Tune recorder purge / excludes.

## Current status (2026-10-23)

- arduino-cli configured, esp32 core 3.3.12, `hello_battery` sketch compiles/uploads and
  reports ~4.09 V on USB. Board options pinned in `hello_battery/sketch.yaml`.
- Pi reflashed, Mosquitto running and reachable from the LAN, DuckDNS scripted
  (needs domain + token in `~/duckdns/duck.conf`).
- Next: WiFi + MQTT publishing in the sketch (needs `hello_battery/secrets.h`), then
  HA on the Pi.
