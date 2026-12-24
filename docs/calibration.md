# Clamp calibration record

The per-clamp factors live in the ESP32's NVS (`Settings::cal[]`, keys `cal0`..`cal3`) and
are shown on the Settings screen (`Cal` row) and by the `s` serial command. They are set
with `cal <clamp> <factor>` where factor = reference amps / our raw amps, both read with the
meters in series on the same load. This file is the copy that survives a board swap:
**update it every time a factor is set.**

Method: wall → Kill-A-Watt → split extension cord with the clamp on one conductor → load
(a fan at a fixed speed is fine). Read the Kill-A-Watt's Amps and six `clamps` lines, average
the raw values, `cal N <ref/raw>`, then confirm `clamps` shows the reference value.
Calibrate in the final signal path: the filter resistor changes the number by a few percent.

| Channel | GPIO | Clamp label | Factor | Path | Reference | Date |
|---|---|---|---|---|---|---|
| 1 | 4 | clamp 1 | 0.869 | breadboard, 10 kΩ + 10 nF filter | Kill-A-Watt 0.73 A @ 124 V (fan, max) | 2026-12-24 |
| 1 | 4 | clamp 1 | 0.847 | breadboard, no filter (superseded) | same | 2026-12-24 |
| 2 | 5 | clamp 2 | 1.000 | not yet calibrated | | |
| 3 | 6 | clamp 3 | 1.000 | not yet calibrated | | |
| 4 | 7 | clamp 4 | 1.000 | not yet calibrated | | |

Redo all four after the perfboard (1 kΩ + 100 nF) is built. The factor belongs to the
pair "this clamp on this channel": keep the clamps labelled and on their own jacks.

Also recorded here because it lives only in NVS: baseline voltage setting (used to turn
amps into watts). Mains measured 124-125 V on the fan circuit on 2026-12-24; the minisplit
circuits are nominally 220 V and still to be measured.
