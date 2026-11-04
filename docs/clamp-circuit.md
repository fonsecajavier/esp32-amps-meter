# SCT-013-030 input circuit (one channel)

The SCT-013-030 outputs an AC **voltage** (1 V RMS at 30 A) centered on 0 V, so it swings
negative. The ESP32 ADC only reads 0 to ~3.1 V. The fix is to bias the clamp's return
line to half of 3.3 V so the signal swings around 1.65 V instead of 0 V.

The -030 variant has its burden resistor built in. Do **not** add one.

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
3. C1: + leg in row M, − leg in GND rail.
4. Jack SLEEVE to row M. Jack TIP to GPIO4. Leave RING unconnected.
5. Clamp plugged into the jack, clamped around **one** conductor of the AC circuit.
   Around both conductors the fields cancel and you read zero.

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
