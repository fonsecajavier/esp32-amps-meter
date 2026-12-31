# Perfboard placement (14 x 7.5 cm cut from the 15 x 9 board, 2.54 mm grid, 54 x 28 holes), top view.
# Usage: python3 -I draw_perfboard.py out.svg
import sys
OUT = sys.argv[1]
P = 22                      # px per hole
C0, R0 = 70, 110            # px of hole (1,1)
COLS, ROWS = 54, 28
W, H = C0 + COLS * P + 420, R0 + ROWS * P + 150
svg = []
def add(s): svg.append(s)
def X(c): return C0 + (c - 1) * P   # c may be fractional for centring a part between holes
def Y(r): return R0 + (r - 1) * P
def text(x, y, s, size=12, anchor="start", weight="normal", fill="#222", rot=None):
    t = f' transform="rotate({rot} {x} {y})"' if rot else ""
    add(f'<text x="{x}" y="{y}" font-family="Helvetica, Arial" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}"{t}>{s}</text>')
def rect(x, y, w, h, fill, stroke="#333", sw=1.2, rx=0, dash=None, op=1):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"{d}/>')
def line(x1, y1, x2, y2, stroke, sw=3, op=0.8):
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}" stroke-linecap="round"/>')
V5 = "#c2185b"   # 5 V: dark pink, distinct from the red 3V3
RED, BLK, YEL, GRN, BLU, ORG, PUR, WHT, GRY, CYN, PNK = "#e53935", "#222", "#e0b000", "#2e9e4f", "#1e88e5", "#fb8c00", "#8e44ad", "#8a9aa8", "#777", "#00acc1", "#d81b60"

# board + holes
rect(C0 - P, R0 - P, (COLS + 1) * P, (ROWS + 1) * P, "#d9c58a", "#8a7a55", 2, 6)
for c in range(1, COLS + 1):
    for r in range(1, ROWS + 1):
        add(f'<circle cx="{X(c)}" cy="{Y(r)}" r="3" fill="#fff" stroke="#9a8a5a" stroke-width="0.6"/>')
for c in (1, 5, 10, 15, 20, 25, 30, 34, 40, 45, 50, 54): text(X(c), R0 - P - 6, str(c), 9, "middle", fill="#666")
for r in (1, 5, 10, 15, 20, 25, 28): text(C0 - P - 8, Y(r) + 3, str(r), 9, "end", fill="#666")

def header(c, r, n, labels, name, color="#222", vertical=False):
    """female header of n pins starting at hole (c, r), going right."""
    rect(X(c) - P / 2, Y(r) - P / 2, n * P, P, color, "#000", 1, 2)
    for i, lab in enumerate(labels):
        add(f'<rect x="{X(c + i) - 4}" y="{Y(r) - 4}" width="8" height="8" fill="#555"/>')
        if lab: text(X(c + i), Y(r) + P - 4, lab, 8, "middle", "normal", "#333", rot=None)
    text(X(c) - P / 2, Y(r) - P / 2 - 4, name, 10, "start", "bold", "#333")

def terminal(c, r, n, labels, name):
    rect(X(c) - P / 2, Y(r) - P / 2 - 6, n * P, P + 12, "#2e8b57", "#1b4d1e", 1, 3)
    for i, lab in enumerate(labels):
        add(f'<circle cx="{X(c + i)}" cy="{Y(r)}" r="5" fill="#ccc" stroke="#333"/>')
        text(X(c + i), Y(r) - P / 2 - 10, lab, 8, "middle", "normal", "#333")
    text(X(c) - P / 2, Y(r) + P + 6, name, 10, "start", "bold", "#333")

def resistor(c1, r1, c2, r2, label):
    x1, y1, x2, y2 = X(c1), Y(r1), X(c2), Y(r2)
    line(x1, y1, x2, y2, "#999", 2, 1)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    rect(mx - 6, my - 14, 12, 28, "#e8d5a8", "#8a7a55", 1, 4)
    text(mx + 10, my + 4, label, 10, "start", "bold")

# ---------------------------------------------------------------- DevKit socket (pins DOWN board plugs in)
TOP = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13", "14", "5V", "GND"]
BOT = ["GND", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21", "20", "19", "GND", "GND"]
rect(X(1) - P, Y(2) - P / 2 - 8, 27 * P, 11 * P + 16, "#1f2a44", "#0d1526", 1.5, 6, op=0.25)
text(X(13), Y(7) + 4, "ESP32-S3-DevKitC-1 (a pins-DOWN board) plugs into these two rows", 11, "middle", "bold", "#1f2a44")
text(X(13), Y(8) + 4, "antenna end hangs over the board edge on the left; USB ports on the right", 10, "middle", "normal", "#1f2a44")
header(4, 3, 22, TOP, "J_DK top: 1x22 female header", "#222")
header(4, 12, 22, BOT, "J_DK bottom: 1x22 female header", "#222")
text(X(1), Y(3) + 4, "ant.", 9, "middle", "bold", "#1f2a44"); text(X(27), Y(3) + 4, "USB", 9, "middle", "bold", "#1f2a44")
# the USB-C pigtail from the panel plugs straight into the DevKit's USB port: power + data
rect(X(27) - 6, Y(6) - 8, 14, 22, "#333", "#000", 1, 3)
line(X(27) + 8, Y(7), X(33), Y(7), "#222", 6, 1); add(f'<circle cx="{X(33)}" cy="{Y(7)}" r="5" fill="#222"/>')
text(X(28), Y(9) + 2, "USB-C pigtail from the panel", 9, "start", "bold", "#1f2a44")
text(X(28), Y(10) + 2, "→ DevKit USB port: 5 V + data", 9, "start", "normal", "#1f2a44")
text(X(28), Y(11) + 2, "(flash + console through the lid)", 9, "start", "normal", "#1f2a44")

# ---------------------------------------------------------------- buses (wire on the underside)
line(X(2), Y(15), X(53), Y(15), RED, 4); text(X(34) + 4, Y(15) - 5, "3V3 bus (red), to col 53", 9, "start", "bold", RED)
line(X(2), Y(16), X(53), Y(16), BLK, 4); text(X(34) + 4, Y(16) + 12, "GND bus, to col 53", 9, "start", "bold", BLK)
line(X(4), Y(15), X(4), Y(3), RED, 3); line(X(25), Y(16), X(25), Y(3), BLK, 3)   # from DevKit 3V3 / GND pins

# ---------------------------------------------------------------- 5 V bus + hold-up (cap + divider)
# The DevKit's 5V pin sits after its USB diode and before its regulator: C6 across the 5 V bus
# and GND holds the regulator up for ~30 ms after the USB supply dies; R8/R9 give GPIO2 a
# half-scale copy of the 5 V so the firmware can flush and halt in time.
line(X(24), Y(14), X(24), Y(3), V5, 3); line(X(2), Y(14), X(24), Y(14), V5, 3)
text(X(6), Y(14) - 6, "5 V bus (pink): from the DevKit 5V pin (col 24); hold-up + WS2812 later", 9, "start", "normal", V5)
# C6 and C7: 10,000 µF 10 V 105 °C each, 16 x 25 mm, leads 7.5 mm apart, in parallel: + at (4,18)/(4,25), − at (7,18)/(7,25)
for ref, r in (("C6", 18), ("C7", 25)):
    add(f'<circle cx="{X(5.5)}" cy="{Y(r)}" r="{3.15 * P}" fill="#1f3a8a" stroke="#0b1f4d" stroke-width="1.5" opacity="0.9"/>')
    add(f'<rect x="{X(7.5) - 4}" y="{Y(r) - 3.15 * P}" width="8" height="{6.3 * P}" fill="#ddd" opacity="0.8"/>')
    text(X(5.5), Y(r) + 4, ref, 10, "middle", "bold", "#fff")
text(X(1) - P / 2, Y(28) + 40, "C6, C7: 10 000 µF 10 V 105°C, 16x25 mm each, in parallel; + at (4,18)/(4,25), − (stripe) at (7,18)/(7,25)", 10, "start", "bold", "#1f3a8a")
line(X(4), Y(18), X(4), Y(14), V5, 2, 0.6); line(X(7), Y(18), X(7), Y(16), BLK, 2, 0.6); line(X(4), Y(25), X(4), Y(18), V5, 2, 0.6); line(X(7), Y(25), X(7), Y(18), BLK, 2, 0.6)
# R8 / R9: 10k divider, node at (10,20)-(10,21) bridged, to GPIO2
resistor(10, 17, 10, 20, ""); text(X(10) + 8, Y(18) + 3, "R8 10k", 8, "start", "bold")
resistor(10, 21, 10, 24, ""); text(X(10) + 8, Y(23) + 3, "R9 10k", 8, "start", "bold")
add(f'<circle cx="{X(10)}" cy="{Y(20.5)}" r="4" fill="#c2185b" stroke="#222"/>'); text(X(10) + 8, Y(20.5) + 3, "→GPIO2", 8, "start", "bold", "#c2185b")
line(X(10), Y(17), X(10), Y(14), V5, 2, 0.6); line(X(10), Y(24), X(11), Y(24), BLK, 2, 0.6); line(X(11), Y(24), X(11), Y(16), BLK, 2, 0.6)

# ---------------------------------------------------------------- clamp front end
resistor(12, 15, 12, 20, "R1 10k")
resistor(12, 22, 12, 26, "")
text(X(12) - 8, Y(24) + 3, "R2 10k", 9, "end", "bold")
line(X(12), Y(26), X(13), Y(26), BLK, 2); line(X(13), Y(26), X(13), Y(16), BLK, 2)   # R2 bottom to the GND bus
rect(X(16) - 9, Y(19) - 9, 18, 18, "#1f3a8a", "#0b1f4d", 1); text(X(16), Y(19) + 4, "C1", 8, "middle", "bold", "#fff")
text(X(16) + 12, Y(19) + 4, "100 µF, + to mid-rail, − to GND", 8, "start")
line(X(12), Y(21), X(21), Y(21), YEL, 4); text(X(16), Y(21) - 6, "1.65 V mid-rail", 9, "middle", "bold", "#b26a00")
line(X(16), Y(19), X(16), Y(21), YEL, 2); line(X(17), Y(19), X(17), Y(16), BLK, 2)
for k, (c, col, gp) in enumerate([(14, GRN, "4"), (16, BLU, "5"), (18, ORG, "6"), (20, PUR, "7")]):
    terminal(c, 27, 2, ["tip", "slv"], "")
    line(X(c + 1), Y(27), X(c + 1), Y(21), YEL, 2)                 # sleeve to mid-rail
    # RC filter per channel: tip -> R (1k, rows 25-23) -> node (row 23) -> GPIO; C (100 nF) node -> GND
    line(X(c), Y(27), X(c), Y(25), col, 2)                         # tip terminal to the resistor
    resistor(c, 25, c, 23, "")
    text(X(c) + 8, Y(24) + 3, "1k", 8, "start", "bold")
    rect(X(c) - 5, Y(22) - 5, 10, 10, "#e8b04a", "#8a6a1a", 1, 2); text(X(c) + 8, Y(22) + 3, "104", 7, "start", "bold")
    line(X(c), Y(22), X(c + 1), Y(22), "#8a6a1a", 2)               # cap: (c,22) to (c+1,22)
    line(X(c + 1), Y(22), X(c + 1), Y(16), BLK, 1.5, 0.6)           # cap GND leg to the GND bus
    add(f'<circle cx="{X(c)}" cy="{Y(23)}" r="4" fill="{col}" stroke="#222"/>'); text(X(c) + 8, Y(23) + 3, "→" + gp, 8, "start", "bold", col)   # node: underside wire to the GPIO
text(X(14) - P / 2, Y(28) + 10, "J1..J4: 2-pin screw terminals (KF128, 2.54 mm); tip -> 1k -> GPIO, 100 nF node to GND; sleeve -> mid-rail", 10, "start", "bold", "#333")
text(X(18), Y(17) + 4, "clamp front end + RC filters", 10, "start", "bold", "#333")

# ---------------------------------------------------------------- connectors for the off-board modules
header(50, 22, 4, ["3V3", "GND", "SDA", "SCL"], "J_SHT41", "#2e7d32")
header(42, 27, 4, ["3V3", "GND", "SDA", "SCL"], "J_RTC", "#2e7d32")
header(43, 19, 6, ["3V3", "GND", "CS", "SCK", "MOSI", "MISO"], "J_SD", "#1f5fa8")
header(46, 3, 3, ["3V3", "GND", "I/O"], "J_BUZ", "#1f5fa8")
# the module shelf: the modules stand in these headers (outlines show where their boards go)
add(f'<rect x="{X(35.5)}" y="{Y(0.5)}" width="{19 * P}" height="{28 * P}" fill="none" stroke="#6b4a1a" stroke-width="1.5" stroke-dasharray="6 4"/>')
text(X(45), Y(1) - 4, "module shelf: modules plug in and stand up", 9, "middle", "bold", "#6b4a1a")
for lab, c, r, wmm in (("SD reader 22 mm", 45.5, 19, 22), ("DS3231 38 mm", 43.5, 27, 38), ("SHT41 13 mm", 51.5, 22, 13)):
    add(f'<rect x="{X(c) - wmm / 2.54 * P / 2}" y="{Y(r) - 14}" width="{wmm / 2.54 * P}" height="5" fill="#1f5fa8" opacity="0.5"/>')
add(f'<rect x="{X(43)}" y="{Y(4)}" width="{7 * P}" height="{11.8 * P}" rx="4" fill="#1f5fa8" opacity="0.25" stroke="#1f5fa8"/>'); text(X(46.5), Y(10), "MH-FMD buzzer, flat", 8, "middle", "bold", "#1f5fa8")
header(22, 27, 12, ["VDD", "GND", "SCL", "SDA", "CS", "DC", "RES", "BLK", "TRA", "TRB", "PSH", "K0"], "J_TFT 1x12 (ribbon to the lid)", "#2e7d32")

# ---------------------------------------------------------------- side notes
nx = C0 + COLS * P + 40
notes = [("Perfboard (15 x 9 cut to 14 x 7.5 cm)", 15, "bold"),
         ("", 6, ""),
         ("What's on it", 12, "bold"),
         ("• Nothing for USB: the panel pigtail plugs into the DevKit's", 11, ""),
         ("  own USB port (power, uploads, serial). No traces needed.", 11, ""),
         ("• Socket for the DevKit: two 1x22 female headers.", 11, ""),
         ("  Needs a pins-DOWN DevKit (second board or rework).", 11, ""),
         ("• 3V3 and GND buses: two wires on the underside.", 11, ""),
         ("• 5 V bus on row 14, fed by the DevKit's 5V pin (after its USB", 11, ""),
         ("  diode, before its regulator). C6 + C7 = 20 000 µF across it:", 11, ""),
         ("  hold-up after a power cut; R8/R9 give GPIO2 half of 5 V so", 11, ""),
         ("  the firmware chirps, flushes the SD buffers, beeps and halts.", 11, ""),
         ("• Clamp front end: R1, R2, C1, mid-rail, 4 tip/sleeve", 11, ""),
         ("  KF128 2.54 mm screw terminals; per channel a 1k + 100 nF", 11, ""),
         ("  low-pass (tip -> 1k -> GPIO, cap to GND): cuts SPI/WiFi hash.", 11, ""),
         ("• Female headers on the shelf (cols 36-54) for the SHT41,", 11, ""),
         ("  DS3231, SD reader and buzzer; J_TFT for the lid ribbon.", 11, ""),
         ("", 6, ""),
         ("Nets per connector", 12, "bold"),
         ("J_SHT41, J_RTC: SDA → GPIO8, SCL → GPIO9 (in parallel).", 11, ""),
         ("J_SD: CS 47, SCK 39, MOSI 40, MISO 42.   J_BUZ: I/O → 41.", 11, ""),
         ("J_TFT: SCL 12, SDA 11, CS 10, DC 15, RES 16, BLK 17,", 11, ""),
         ("  TRA 13, TRB 14, PSH 18, K0 21.", 11, ""),
         ("", 6, ""),
         ("What's NOT on it", 12, "bold"),
         ("• The TFT: in the lid, on the J_TFT ribbon. The other four", 11, ""),
         ("  modules stand in their headers on the shelf, columns 36-54.", 11, ""),
         ("• WS2812 level shifter (SN74AHCT125N) + LED header:", 11, ""),
         ("  phase 3, room left on the shelf (cols 36-41, rows 20-26).", 11, ""),
         ("", 6, ""),
         ("Signal wiring (underside, thin insulated wire)", 12, "bold"),
         ("Each connector pin to its GPIO as labelled. Clamp tips", 11, ""),
         ("4-7 are the only analog lines: keep them short and away", 11, ""),
         ("from the SPI wires.", 11, ""),
         ("", 6, ""),
         ("Wire: sacrificed Dupont M-M (28 AWG, tinned ends) for", 11, ""),
         ("the signals, bare 22 AWG for the buses, M-F ribbons", 11, ""),
         ("(20 cm) for every module. Hot-glue plugs once verified.", 11, ""),
         ("", 6, ""),
         ("Build order: headers and terminals first (mated to the", 11, ""),
         ("DevKit while soldering the socket), buses, clamp parts,", 11, ""),
         ("then one connector at a time, testing with pin_test.", 11, "")]
yy = R0 - P
for s_, sz, wt in notes:
    text(nx, yy, s_, sz, "start", wt or "normal"); yy += sz + 6
text(C0 - P, R0 - P - 30, "Perfboard placement, top view (components side). Grid = 2.54 mm holes. Not a routed PCB: wire the nets on the underside.", 13, "start", "bold")

out = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="#ffffff"/>' + "".join(svg) + "</svg>"
open(OUT, "w").write(out); print("wrote", OUT, W, H)
