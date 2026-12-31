# Underside wiring for the perfboard placement in draw_perfboard.py: every connection as a
# hole-to-hole wire, drawn MIRRORED (board flipped over) and listed as a table.
# Usage: python3 -I draw_perfboard_wiring.py out.svg > ../perfboard-wiring.md
import sys
OUT = sys.argv[1]
P, C0, R0, COLS, ROWS = 22, 70, 110, 54, 28
TOP = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13", "14", "5V", "GND"]
BOT = ["GND", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21", "20", "19", "GND", "GND"]
DK = {}
for i, l in enumerate(TOP): DK.setdefault("T:" + l, (4 + i, 3)); DK.setdefault(l, (4 + i, 3))
for i, l in enumerate(BOT): DK.setdefault("B:" + l, (4 + i, 12)); DK.setdefault(l, (4 + i, 12))
V5, RED, BLK, YEL, GRN, BLU, ORG, PUR, WHT, GRY, CYN, PNK = "#c2185b", "#e53935", "#222", "#e0b000", "#2e9e4f", "#1e88e5", "#fb8c00", "#8e44ad", "#5c7a8a", "#777", "#00acc1", "#d81b60"

# Bare bus wires (uninsulated wire laid along a row, soldered at every hole it uses)
BUSES = [("3V3 bus", (2, 15), (53, 15), RED), ("GND bus", (2, 16), (53, 16), BLK),
         ("mid-rail bus", (12, 21), (21, 21), YEL), ("5 V bus", (2, 14), (24, 14), V5)]
# Insulated point-to-point wires: (net, from-name, from-hole, to-name, to-hole, colour)
W = []
def w(net, a, ha, b, hb, c): W.append((net, a, ha, b, hb, c))
# power
w("3V3", "DevKit 3V3", DK["T:3V3"], "3V3 bus", (4, 15), RED)
w("GND", "DevKit GND (top row)", DK["T:GND"], "GND bus", (25, 16), BLK)
w("5V", "DevKit 5V", DK["5V"], "5 V bus", (24, 14), V5)
# hold-up: C6 and C7 10 000 µF 10 V 16x25 mm each, in parallel (+ at (4,18)/(4,25), − at (7,18)/(7,25), 7.5 mm pitch) across 5 V and GND; R8 (10,17)-(10,20), R9 (10,21)-(10,24), node bridged, to GPIO2
w("5V", "C6 + leg", (4, 18), "5 V bus", (4, 14), V5)
w("GND", "C6 − leg", (7, 18), "GND bus", (7, 16), BLK)
w("5V", "C7 + leg", (4, 25), "C6 + leg", (4, 18), V5)
w("GND", "C7 − leg", (7, 25), "C6 − leg", (7, 18), BLK)
w("5V", "R8 top leg", (10, 17), "5 V bus", (10, 14), V5)
w("VBUS sense", "divider node (R8 bottom leg)", (10, 20), "DevKit GPIO2", DK["2"], "#c2185b")
w("GND", "R9 bottom leg", (10, 24), "GND bus", (11, 16), BLK)
# clamp front end
w("mid-rail", "R1 bottom leg", (12, 20), "mid-rail bus", (12, 21), YEL)
w("mid-rail", "R2 top leg", (12, 22), "mid-rail bus", (12, 21), YEL)
w("GND", "R2 bottom leg", (12, 26), "GND bus", (11, 16), BLK)
w("mid-rail", "C1 + leg", (16, 20), "mid-rail bus", (16, 21), YEL)
w("GND", "C1 − leg", (17, 20), "GND bus", (17, 16), BLK)
# per channel: tip terminal -> R (1k, legs at rows 25 and 23) -> node (row 23) -> GPIO;
# C (100 nF) legs at (tc,22) and (tc+1,22); (tc,22)-(tc,23) is a solder bridge; (tc+1,22) -> GND bus
for k, (tc, col, gp) in enumerate([(14, GRN, "4"), (16, BLU, "5"), (18, ORG, "6"), (20, PUR, "7")]):
    w("clamp %d tip" % (k + 1), "J%d tip" % (k + 1), (tc, 27), "R%d bottom leg (1k)" % (k + 4), (tc, 25), col)
    w("clamp %d tip" % (k + 1), "filter node (R%d top leg)" % (k + 4), (tc, 23), "DevKit GPIO" + gp, DK["T:" + gp], col)
    w("GND", "C%d − leg" % (k + 2), (tc + 1, 22), "GND bus", (tc + 1, 16), BLK)
    w("mid-rail", "J%d sleeve" % (k + 1), (tc + 1, 27), "mid-rail bus", (tc + 1, 21), YEL)
BRIDGES = [("filter node %d" % (k + 1), (tc, 22), (tc, 23)) for k, tc in enumerate([14, 16, 18, 20])] + [("divider node", (10, 20), (10, 21))]
# Module shelf (columns 36-54): the modules plug straight into these female headers and stand in them.
# I2C headers: J_SHT41 (50,22) cols 50-53, J_RTC (42,27) cols 42-45: 3V3 GND SDA SCL
for name, c0, r0 in (("J_SHT41", 50, 22), ("J_RTC", 42, 27)):
    w("3V3", name + " 3V3", (c0, r0), "3V3 bus", (c0, 15), RED)
    w("GND", name + " GND", (c0 + 1, r0), "GND bus", (c0 + 1, 16), BLK)
w("SDA", "J_SHT41 SDA", (52, 22), "DevKit GPIO8", DK["8"], WHT)
w("SCL", "J_SHT41 SCL", (53, 22), "DevKit GPIO9", DK["9"], WHT)
w("SDA", "J_RTC SDA", (44, 27), "J_SHT41 SDA", (52, 22), WHT)
w("SCL", "J_RTC SCL", (45, 27), "J_SHT41 SCL", (53, 22), WHT)
# J_SD (row 19, cols 43-48): 3V3 GND CS SCK MOSI MISO
w("3V3", "J_SD 3V3", (43, 19), "3V3 bus", (43, 15), RED)
w("GND", "J_SD GND", (44, 19), "GND bus", (44, 16), BLK)
w("SD CS", "J_SD CS", (45, 19), "DevKit GPIO47", DK["47"], GRY)
w("SD SCK", "J_SD SCK", (46, 19), "DevKit GPIO39", DK["39"], GRY)
w("SD MOSI", "J_SD MOSI", (47, 19), "DevKit GPIO40", DK["40"], GRY)
w("SD MISO", "J_SD MISO", (48, 19), "DevKit GPIO42", DK["42"], GRY)
# J_BUZ (row 3, cols 46-48): 3V3 GND I/O; the MH-FMD lies flat below it (rows 4-15)
w("3V3", "J_BUZ 3V3", (46, 3), "3V3 bus", (46, 15), RED)
w("GND", "J_BUZ GND", (47, 3), "GND bus", (47, 16), BLK)
w("buzzer", "J_BUZ I/O", (48, 3), "DevKit GPIO41", DK["41"], YEL)
# J_TFT (row 27, cols 22-33): VDD GND SCL SDA CS DC RES BLK TRA TRB PSH K0
tft = [("VDD", "3V3 bus", (32, 15), RED), ("GND", "GND bus", (32, 16), BLK), ("SCL", "DevKit GPIO12", DK["12"], CYN), ("SDA", "DevKit GPIO11", DK["11"], CYN),
       ("CS", "DevKit GPIO10", DK["10"], CYN), ("DC", "DevKit GPIO15", DK["15"], CYN), ("RES", "DevKit GPIO16", DK["16"], CYN), ("BLK", "DevKit GPIO17", DK["17"], CYN),
       ("TRA", "DevKit GPIO13", DK["13"], PNK), ("TRB", "DevKit GPIO14", DK["14"], PNK), ("PSH", "DevKit GPIO18", DK["18"], PNK), ("K0", "DevKit GPIO21", DK["21"], PNK)]
for i, (lab, to, hole, c) in enumerate(tft):
    w("TFT " + lab, "J_TFT " + lab, (22 + i, 27), to, hole, c)

# ---------------------------------------------------------------- bare or insulated?
# A wire may be bare (laid along one row or column, soldered at the ends) only if it is
# straight and nothing lies on its path: no header/terminal/part pin, no bus row, no
# bridge, no other bare wire. Everything else is insulated.
OCC = set()
for lab, (c, r) in DK.items():
    if ":" in lab: OCC.add((c, r))
for c0, r0, n in [(50, 22, 4), (42, 27, 4), (43, 19, 6), (46, 3, 3), (22, 27, 12), (14, 27, 2), (16, 27, 2), (18, 27, 2), (20, 27, 2)]:
    for i in range(n): OCC.add((c0 + i, r0))
for c1, r1, c2, r2 in [(12, 15, 12, 20), (12, 22, 12, 26), (16, 20, 17, 20), (4, 18, 7, 18), (4, 25, 7, 25), (10, 17, 10, 20), (10, 21, 10, 24), (14, 25, 14, 23), (16, 25, 16, 23), (18, 25, 18, 23), (20, 25, 20, 23), (14, 22, 15, 22), (16, 22, 17, 22), (18, 22, 19, 22), (20, 22, 21, 22)]:
    OCC.add((c1, r1)); OCC.add((c2, r2))
for n_, a, b, c in BUSES:
    for cc in range(min(a[0], b[0]), max(a[0], b[0]) + 1): OCC.add((cc, a[1]))
for n_, a, b in BRIDGES: OCC.add(tuple(a)); OCC.add(tuple(b))
BARE = set()
KIND = {}
for i, (net, a, ha, b, hb, c) in enumerate(W, 1):
    (c1, r1), (c2, r2) = ha, hb
    path = []
    if c1 == c2: path = [(c1, r) for r in range(min(r1, r2) + 1, max(r1, r2))]
    elif r1 == r2: path = [(cc, r1) for cc in range(min(c1, c2) + 1, max(c1, c2))]
    else: KIND[i] = "insulated"; continue
    if any(h in OCC or h in BARE for h in path): KIND[i] = "insulated"; continue
    KIND[i] = "bare, along " + ("column %d" % c1 if c1 == c2 else "row %d" % r1)
    for h in path: BARE.add(h)
    OCC.add(ha); OCC.add(hb)

# ---------------------------------------------------------------- markdown table (stdout)
print("# Perfboard wiring list (underside)\n")
print("Hole coordinates are (column, row) as printed on the TOP-view drawing `img/07-perfboard.png`.")
print("The underside drawing `img/08-perfboard-underside.png` is mirrored: column 1 is on the RIGHT.\n")
print("## Bare bus wires (uninsulated, soldered at each hole they pass)\n")
print("| Bus | From | To | Colour in drawing |\n|---|---|---|---|")
for n, a, b, c in BUSES: print(f"| {n} | {a} | {b} | {'red' if c==RED else 'black' if c==BLK else 'yellow' if c==YEL else 'pink'} |")
print("\n## Solder bridges (adjacent pads joined with a blob)\n")
print("| Where | Pads |\n|---|---|")
for n, a, b in BRIDGES: print(f"| {n} | {a} – {b} |")
print("\n## Insulated wires, one per line\n")
print("| # | Net | From | at (col,row) | To | at (col,row) | Wire |\n|---|---|---|---|---|---|---|")
for i, (net, a, ha, b, hb, c) in enumerate(W, 1): print(f"| {i} | {net} | {a} | {ha} | {b} | {hb} | {KIND[i]} |")
nb = sum(1 for k in KIND.values() if k.startswith("bare"))
print(f"\n{nb} wires can be bare solid core laid along a row or column (straight, nothing in the way); the other {len(W) - nb} are insulated.")
print(f"\n{len(W)} wires + {len(BUSES)} buses.")

# ---------------------------------------------------------------- mirrored underside drawing
svg = []
def add(s): svg.append(s)
def X(c): return C0 + (COLS - c) * P          # mirrored
def Y(r): return R0 + (r - 1) * P
def text(x, y, s, size=12, anchor="start", weight="normal", fill="#222"):
    add(f'<text x="{x}" y="{y}" font-family="Helvetica, Arial" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>')
Wd, Hd = C0 + COLS * P + 80, R0 + ROWS * P + 120
add(f'<rect x="{C0 - P}" y="{R0 - P}" width="{(COLS + 1) * P}" height="{(ROWS + 1) * P}" rx="6" fill="#c9b878" stroke="#8a7a55" stroke-width="2"/>')
for c in range(1, COLS + 1):
    for r in range(1, ROWS + 1):
        add(f'<circle cx="{X(c)}" cy="{Y(r)}" r="4" fill="#d4af37" stroke="#8a7a55" stroke-width="0.6"/>')
for c in (1, 5, 10, 15, 20, 25, 30, 34): text(X(c), R0 - P - 6, str(c), 9, "middle", fill="#444")
for r in (1, 5, 10, 15, 20, 25, 28): text(C0 - P - 8, Y(r) + 3, str(r), 9, "end", fill="#444")
# occupied holes (component pins) shaded
for lab, (c, r) in DK.items():
    if ":" in lab: add(f'<rect x="{X(c) - 5}" y="{Y(r) - 5}" width="10" height="10" fill="#333"/>')
for n, a, b, c in BUSES:
    add(f'<line x1="{X(a[0])}" y1="{Y(a[1])}" x2="{X(b[0])}" y2="{Y(b[1])}" stroke="{c}" stroke-width="5" opacity="0.9" stroke-linecap="round"/>')
    text(X(b[0]) - 10 if b[0] > 20 else X(a[0]) + 10, Y(a[1]) - 7, n, 9, "end" if b[0] > 20 else "start", "bold", c)
for n, a, b in BRIDGES:
    add(f'<line x1="{X(a[0])}" y1="{Y(a[1])}" x2="{X(b[0])}" y2="{Y(b[1])}" stroke="#aaa" stroke-width="7" stroke-linecap="round"/>')
for i, (net, a, ha, b, hb, c) in enumerate(W, 1):
    x1, y1, x2, y2 = X(ha[0]), Y(ha[1]), X(hb[0]), Y(hb[1])
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="2.4" opacity="0.75" stroke-linecap="round"/>')
    for x, y in ((x1, y1), (x2, y2)): add(f'<circle cx="{x}" cy="{y}" r="4.5" fill="{c}" stroke="#222" stroke-width="0.8"/>')
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    add(f'<rect x="{mx - 8}" y="{my - 7}" width="16" height="12" rx="3" fill="#fff" stroke="{c}" stroke-width="0.8" opacity="0.9"/>')
    text(mx, my + 3, str(i), 8, "middle", "bold", "#222")
text(C0 - P, R0 - P - 30, "Perfboard UNDERSIDE (board flipped over: mirrored, column 1 on the right). Numbers = wire # in perfboard-wiring.md", 13, "start", "bold")
text(C0 - P, Hd - 60, "Thick lines = bare bus wires along a row. Thin lines = insulated wires, soldered at the two dots only; the path in between is free.", 11)
text(C0 - P, Hd - 42, "Dark squares = DevKit socket pins (solder wires to the header tails). Connector pins are at the wire ends on rows 3, 19, 22, 27.", 11)
out = f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wd}" height="{Hd}" viewBox="0 0 {Wd} {Hd}"><rect width="100%" height="100%" fill="#ffffff"/>' + "".join(svg) + "</svg>"
open(OUT, "w").write(out); print(f"\n<!-- wrote {OUT} {Wd} {Hd} -->")
