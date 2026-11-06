# Step 0 — Header pin test (one LED)

Checks every pin you just soldered on the ESP32-S3-DevKitC-1 N16R8 before building
anything else. One LED, one 220 Ω resistor, two jumper wires.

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

## Flash

Plug the board into the port labelled **USB** (not **UART**), then:

```sh
arduino-cli board list                       # note the /dev/cu.usbmodem* port
# put that port in pin_test/sketch.yaml (default_port) or pass -p below
arduino-cli compile --upload pin_test -p /dev/cu.usbmodemXXXX
```

Open the serial monitor at 115200. Arduino IDE's monitor is fine. Close it before
uploading again, otherwise the port is busy.

## Test

**All-blink mode (default).** Every test pin toggles together, twice a second. Touch
the probe to one header pin at a time:

- LED blinks: that pin is soldered.
- LED never blinks on a white-labelled pin: cold joint. Reheat that pin with a bit of
  flux until the solder flows onto both the pad and the pin.
- Probing a pin and the LED stays **on**: see sequence mode below.

**GPIO0** is special (BOOT button, strapping). It's an input in this sketch. Touch a
jumper from GPIO0 to GND, or press BOOT: the serial monitor prints a message.

**Sequence mode.** Type any character in the serial monitor and send it. Now pins go
HIGH one at a time, one second each, and the name is printed. The LED on a pin must light
*only* when its name is printed. If it also lights on the neighbour's turn, two pins are
bridged by solder: look at the joints with a magnifier and wick off the bridge.

## Pins that are skipped, and why

| Pin | Why |
|---|---|
| GPIO19, GPIO20 | Native USB D−/D+. That's the serial console you're reading. |
| GPIO35, 36, 37 | Wired to the 8 MB OPI PSRAM on the N16R8. Driving them or shorting them crashes the board. Never connect anything here. |
| RX (GPIO44) | Driven by the CP2102 USB-UART chip. |
| 3V3, 5V, RST | Power and reset, not GPIO. Don't probe 3V3 or 5V with the LED probe: nothing dangerous happens (the resistor limits current) but it tells you nothing. |

Don't press reset while the probe is on GPIO0, 45 or 46: those pins are read at boot to
pick the boot mode. Any other time is fine.
