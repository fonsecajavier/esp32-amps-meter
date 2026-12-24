# SCT-013-030 input circuit (one channel)

The SCT-013-030 outputs an AC **voltage** (1 V RMS at 30 A) centered on 0 V, so it swings
negative. The ESP32 ADC only reads 0 to ~3.1 V. The fix is to bias the clamp's return
line to half of 3.3 V so the signal swings around 1.65 V instead of 0 V.

The -030 variant has its burden resistor built in. Do **not** add one.

## Breadboard diagrams

Build in this order. Each picture adds to the previous one.

**Step 1 — bias divider only.** Verify 1.65 V with a multimeter before going further.

![Step 1: mid-rail bias divider](img/01-bias-divider.png)

**Step 2 — one clamp channel.** Adds the TRRS breakout jack. Tip to GPIO4, sleeve to the
mid-rail. This is the phase 1 build that `ac_monitor` expects.

![Step 2: one clamp channel](img/02-one-clamp-channel.png)

**Step 3 — four channels.** Same divider feeds all four jacks through the bottom + rail,
which becomes the shared 1.65 V bus (it is NOT 3V3 in this layout).

![Step 3: four clamp channels](img/03-four-clamp-channels.png)

The DevKitC-1 is off the breadboard, connected with male-to-female Dupont wires, because
its header rows are too wide to leave usable holes on a 400-point board. The pin header
in the pictures is abridged; match the labels printed on the board.

To regenerate the PNGs: `python3 img/draw_breadboard.py out.svg <0|1|2|3|4>` (4 = step 2b) and render the
SVG (headless Chrome: `--headless=new --screenshot --window-size=1340,806`).

## Schematic

```
                    3V3
                     |
                    [R1] 10k
                     |
        +------------+------------+-------> "mid-rail" = 1.65 V
        |            |            |
       [C1]         [R2] 10k      |
      10 µF          |            |
        |            |            |
       GND          GND           |
                                  |
   3.5 mm jack (PJ-392A)          |
   +-----------+                  |
   |  TIP   o--|------------------|---------------------> GPIO4 (ADC1_CH3)
   |  SLEEVE o-|------------------+
   |  RING   o-|--- not connected
   +-----------+
```

- R1, R2: 10 kΩ, 1/4 W (kit). Equal values give exactly half of 3.3 V.
- C1: 10 µF electrolytic (kit). **Polarized**: the long leg (+) goes to the mid-rail
  node, the short leg / stripe side (−) goes to GND. It holds the mid-rail steady
  against ADC sampling noise.
- One mid-rail divider can feed all four channels. Only the GPIO changes per channel.
  Each clamp's SLEEVE goes to the shared mid-rail; each TIP goes to its own ADC pin.

## Signal levels

| Load | Clamp output (RMS) | Peak | At the GPIO |
|---|---|---|---|
| 0 A | 0 V | 0 V | 1.65 V steady |
| 10 A | 0.33 V | 0.47 V | 1.18 to 2.12 V |
| 30 A | 1.0 V | 1.41 V | 0.24 to 3.06 V |

30 A just fits inside the ADC range at 11 dB attenuation. A minisplit draws well under
that, typically 3 to 15 A.

## Breadboard build order

1. Power rails: 3V3 and GND from the DevKitC-1 to the breadboard rails.
2. R1 from 3V3 rail to an empty row (call it row M). R2 from row M to GND rail.
3. C1: + leg in row M, − leg in GND rail. 10 µF is the drawn value; anything from 10 to 100 µF
   works (bigger is steadier, only slower to settle at power-up). Built with 100 µF.
4. Jack SLEEVE to row M. Jack TIP to GPIO4. Leave RING unconnected.
5. Clamp plugged into the jack, clamped around **one** conductor of the AC circuit.
   Around both conductors the fields cancel and you read zero.

Two things seen on the first build (2026-11-11):

- With `pin_test` still running, tip, sleeve and the mid-rail all read **1.92 V** instead of
  1.65 V. Its touch mode puts an internal pull-up on GPIO4, which tugs the mid-rail up
  through the clamp's burden resistor. Flashing `ac_monitor` (analog input, no pull-up)
  brought all three back to 1.65 V. Any sketch that owns GPIO4 must leave it as a plain
  analog input.
- No-load reading on the breadboard was 0.11-0.21 A (ADC + breadboard + WiFi noise, about
  0.5 % of range). `ac_monitor` now averages three windows and subtracts a measured
  `NOISE_RMS_AMPS` (0.16 A) in quadrature; idle then reads 0.00 A. Re-measure the constant
  on the perfboard.

## Step 2b — RC filter on the signal (optional on the breadboard, planned on the perfboard)

With the TFT, SD and WiFi running next to the clamp wires, the idle reading rose to about
10 mV rms (≈ 0.3 A). A low-pass filter between the jack's TIP and the GPIO blocks that
kilohertz hash and passes 60 Hz untouched (corner ≈ 1.6 kHz):

![Step 2b](img/02b-one-clamp-rc-filter.png)

- Breadboard test: R3 = 10 kΩ from the TIP column (20g) to 26g; C2 = 10 nF ("103") from
  26j to 27j; 27h to the GND rail; the green wire to GPIO4 now leaves from 26f.
- Perfboard: 1 kΩ + 100 nF ("104") per channel, same corner, no ADC loading. 10 kΩ reads
  about 1-2 % low because of the ADC's input current; the calibration absorbs it.
- Measure: `src clamp`, then `clamps` a few times with nothing clamped; compare `ac rms`
  before and after. Re-measure `NOISE_RMS_AMPS` in `ClampSource.h` once the filter is in (0.22 A on 2026-12-24).

## Checking before flashing

With a multimeter, DC between row M and GND should read about 1.65 V. If it reads 0 or
3.3 V, R1/R2 are swapped with the capacitor or a rail is wrong.

## Safety

- Clamps are non-invasive, but placing them means opening the panel. Turn the main
  breaker off first.
- Never let the clamp's plug touch anything while it is clamped on a live conductor with
  nothing plugged in; the -030 has an internal burden so it is safe unplugged, but
  keep it tidy anyway.
- Keep clamp leads under 2 m. Longer runs pick up noise.
