# Step 0 — Header pin test

Checks every pin you just soldered on the ESP32-S3-DevKitC-1 N16R8 before building
anything else. Two ways, both in the `pin_test` sketch:

- **Touch mode** (default): one jumper wire from GND, no breadboard. Touch a pin, its
  name prints in the serial monitor.
- **LED modes**: one LED and a resistor on the breadboard, the LED blinks on the pin you
  probe. Useful if you want to see it with your eyes instead of reading text.

## Flash and open the monitor

Plug the board into the port labelled **USB** (not **UART**). It shows up as
`/dev/cu.usbmodem1201`, already set in `pin_test/sketch.yaml`.

```sh
arduino-cli compile --upload pin_test
arduino-cli monitor -p /dev/cu.usbmodem1201 -c baudrate=115200   # Ctrl+C to quit
```

Quit the monitor before uploading again, otherwise the port is busy. On a brand-new
board the first upload may fail with "No serial data received": hold BOOT, tap RST,
release BOOT, upload again, then tap RST. After that, uploads auto-reset on their own.

The log goes out both USB ports. With a second cable in the port labelled **UART** (shows up as
`/dev/cu.usbmodem5D280948621`), run
`tools/monitor.sh uart` in one terminal and flash over the USB port with
`tools/flash.sh pin_test` in another: that monitor never has to close, and it also shows
the ROM boot messages and crash dumps. With one cable, `tools/monitor.sh` reconnects on
its own after `tools/flash.sh` uploads.

## Touch mode (default)

1. Put one end of a jumper in any **GND** pin of the DevKit. Leave the other end free.
2. Touch the free end to a header pin. The monitor prints:

```
GPIO4  <-- touched (LOW)
GPIO4  released
```

- Nothing prints on a pin from the test list: cold joint. Reheat that pin with a bit of
  flux until the solder flows onto both the pad and the pin.
- One touch prints two names: those pins are bridged with solder. Look at the joints
  with a magnifier and wick off the bridge.
- GPIO0 also prints when you press BOOT. Same thing electrically.
- Don't leave the probe resting on GPIO0 (right header, between GPIO35 and GPIO45). GPIO0
  low during a reset puts the chip in download mode and the sketch never starts. The
  symptom is a boot line saying `boot:0x22 (DOWNLOAD(USB/UART0))` on the UART port, or a
  silent board. Move the wire, press RST.

Every test pin is an input with its internal pull-up on, so touching it to GND is
harmless. Don't touch the probe to 3V3 or 5V: that shorts the supply to GND.

## LED modes (optional)

Press `b` in the monitor for BLINK, `s` for SEQUENCE, `t` to go back to touch.

![Step 0](img/00-pin-test.png)

## Parts

| Part | From |
|---|---|
| ESP32-S3-DevKitC-1 N16R8, headers soldered | — |
| Breadboard | kit |
| 1x LED, any colour | kit |
| 1x 220 Ω resistor (red-red-brown). 330 Ω or 1 kΩ also fine | kit |
| 2x male-male jumper wires (black for GND, any colour for the probe) | kit |

## Build

1. Push the DevKit into the breadboard, or leave it loose. It only needs one wire to the
   breadboard: **GND** (either GND pin) to the blue **−** rail.
2. Resistor: one leg in column 10, the other in column 14, both in row **c**.
3. LED: **long leg (+)** in column 14 row **e**, **short leg (−)** in column 15 row **e**.
   Column 14 rows a–e are one node, so the resistor and the LED's long leg are connected.
4. Black jumper: column 15 row **a** to the blue **−** rail.
5. Probe jumper: one end in column 10 row **a**, the other end free. That free end is what
   you touch to the header pins.

If the LED is in backwards nothing breaks; it just never lights. Flip it.

**BLINK mode.** Every test pin toggles together, twice a second. Touch
the probe to one header pin at a time:

- LED blinks: that pin is soldered.
- LED never blinks on a white-labelled pin: cold joint. Reheat that pin with a bit of
  flux until the solder flows onto both the pad and the pin.
- Probing a pin and the LED stays **on**: see sequence mode below.

**Sequence mode.** Press `s`. Now pins go
HIGH one at a time, one second each, and the name is printed. The LED on a pin must light
*only* when its name is printed. If it also lights on the neighbour's turn, two pins are
bridged by solder: look at the joints with a magnifier and wick off the bridge.

## Bench layout: two breadboards

With everything attached the single breadboard gets crowded. The tidy arrangement, with
every pin number, is in `img/06-bench-layout.png`: the 830-point board carries only the
clamp front end (bias divider + four jacks), the 400-point board carries the digital
modules (SHT41, DS3231, SD reader, buzzer) with their VCC/GND on its own rails, the DevKit
sits loose between them as the hub (pins up, so all leads are female-to-male jumpers), and
the TFT module hangs on its own leads. One 3V3/GND pair per board from the DevKit; only
signal wires cross.

![Bench layout](img/06-bench-layout.png)

## TFT module wiring (optional)

The sketch mirrors the serial log on the 2" ST7789 module and uses its encoder and KEY0.
It runs fine with nothing attached. Labels below are as printed on the Estardyn module,
verified working 2026-11-08.

| Module pin | DevKit pin | Role |
|---|---|---|
| VDD | 3V3 | Supply |
| GND | GND | |
| SCL | GPIO12 | SPI clock |
| SDA | GPIO11 | SPI data (MOSI) |
| CS | GPIO10 | Chip select |
| DC | GPIO15 | Data/command |
| RES | GPIO16 | Reset |
| BLK | GPIO17 | Backlight, driven HIGH |
| TRA | GPIO13 | Encoder track A |
| TRB | GPIO14 | Encoder track B |
| PSH | GPIO18 | Encoder push |
| K0 | GPIO21 | KEY0 button |

SHT41 temperature/humidity breakout (I2C, verified 2026-11-11):

| SHT41 pin | Goes to |
|---|---|
| VCC / VIN | 3V3 |
| GND | GND |
| SDA | GPIO8 |
| SCL | GPIO9 |

At boot the sketch scans the I2C bus and prints what answers (`I2C scan: 0x44` is the
SHT41; the DS3231 will add 0x68 and 0x57). A reading is logged every 5 s and shown on the
TFT's bottom line. "nothing answers" means SDA/SCL swapped or a loose wire.

DS3231 RTC module (ZS-042 / HW-084, I2C, verified 2026-11-11):

| DS3231 pin | Goes to |
|---|---|
| VCC | 3V3 (not 5V: its I2C pull-ups go to VCC) |
| GND | GND |
| SDA | GPIO8 (shared with the SHT41) |
| SCL | GPIO9 (shared with the SHT41) |
| 32K, SQW | leave unconnected |

The module's second 4-pin row is the same four signals, for daisy-chaining. The scan shows
`0x68` (clock) and `0x57` (its EEPROM). At boot the sketch prints the RTC time, or "lost
power" if it has never been set. With WiFi credentials in `pin_test/secrets.h` (copy
`secrets.h.example`, gitignored) the sketch connects, gets UTC from NTP and writes it into
the DS3231; key `n` forces a resync. The clock shows on the right of the TFT status line,
green once synced this session. Time zone is `TZ_STRING` at the top of the sketch
(Colombia, UTC-5). Fit a CR2032 so the time survives power cuts.

MicroSD reader (3.3 V, 6-pin mini module, own SPI bus; verified 2026-11-11 with a 32 GB
SDHC card formatted FAT32):

| Reader pin | Goes to |
|---|---|
| VCC | 3V3 (no regulator or level shifter on this module: 3.3 V only) |
| GND | GND |
| CS | GPIO47 |
| SCK / CLK | GPIO39 |
| MOSI / DI | GPIO40 |
| MISO / DO | GPIO42 |

At boot (and on key `d`) the sketch mounts the card, prints its type and size, appends one
timestamped line to `/pin_test.txt` and reads the file back. "mount failed" means wiring
(DI/DO swapped is the usual one), a card over 32 GB formatted exFAT, or a card not pushed
fully in. Separate bus from the TFT so card writes never stall the display.

Passive buzzer module MH-FMD (kit, blue board, "low-level trigger"):

| Module pin | Goes to |
|---|---|
| VCC | 3V3 (quieter) or 5V (louder) |
| GND | GND |
| I/O | GPIO41 |

No resistor: the module's transistor drives the buzzer and already has its own base
resistor. The board turns the buzzer on while I/O is LOW, so the sketch inverts its PWM
(`BUZZ_ACTIVE_LOW 1`) and idles the pin HIGH. `BUZZ_DUTY` is the volume (25 of 1023 is
quiet; 511 is full). Sounds: ascending scale at boot, one note per colour of the fill
test; tick on encoder turn; blip on encoder push; low boop on KEY0. For a bare 2-leg
passive buzzer instead: pin → 100 Ω → buzzer → GND and `BUZZ_ACTIVE_LOW 0`.

Encoder and buttons are read with the internal pull-up, so they must connect to GND when
active. The boot banner prints their idle levels; all four should read 1. If one reads 0
at rest, the module pulls the other way and the sketch needs that input inverted.

On boot the screen fills red, green, blue, black, white (200 ms each). If red shows as
cyan, the panel wants inverted colours. White through all five means the SPI wires aren't
reaching it, usually SCL/SDA swapped.

Controls: encoder turn = next/previous mode, encoder push = clear the log, KEY0 = dark/light
theme. Serial keys still work: `t`, `b`, `s`, and `c` to clear. These 10 GPIOs are left
out of the test list while the module is attached.

## Pins that are skipped, and why

| Pin | Why |
|---|---|
| GPIO19, GPIO20 | Native USB D−/D+. That's the serial console you're reading. |
| GPIO35, 36, 37 | Wired to the 8 MB OPI PSRAM on the N16R8. Driving them or shorting them crashes the board. Never connect anything here. |
| TX/RX (GPIO43/44) | UART0 to the CH343 chip: the log's second output. |
| GPIO8-18, 21, 39, 40, 41, 42, 47 | Used by the I2C bus, the TFT module, the buzzer and the SD reader (see above). Remove the module and put them back in `TEST_PINS[]` to test them. |
| 3V3, 5V, RST | Power and reset, not GPIO. Don't probe 3V3 or 5V with the LED probe: nothing dangerous happens (the resistor limits current) but it tells you nothing. |

Don't press reset while the probe is on GPIO0, 45 or 46: those pins are read at boot to
pick the boot mode. Any other time is fine.
