# Bench layout: clamp front end on the 830-pt board, digital modules on the 400-pt board,
# DevKit (pins up) as the hub, TFT on its own leads. Usage: python3 -I draw_bench.py out.svg
import sys
OUT = sys.argv[1]
W, H = 1760, 1040
svg = []
def add(s): svg.append(s)
def text(x, y, s, size=13, anchor="start", weight="normal", fill="#222"):
    add(f'<text x="{x}" y="{y}" font-family="Helvetica, Arial" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>')
def rect(x, y, w, h, fill, stroke="#333", sw=1.2, rx=0, op=1):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"/>')
def line(x1, y1, x2, y2, stroke, sw=2.5, op=0.85):
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}" stroke-linecap="round"/>')
def dot(x, y, c): add(f'<circle cx="{x}" cy="{y}" r="4" fill="{c}" stroke="#222" stroke-width="1"/>')

RED, BLK, YEL, GRN, BLU, ORG, PUR, WHT, GRY, CYN, PNK = "#e53935", "#222", "#f2c200", "#2e9e4f", "#1e88e5", "#fb8c00", "#8e44ad", "#9aa", "#777", "#00acc1", "#d81b60"

# ---------------------------------------------------------------- boards
def board(x, y, w, h, title, sub):
    rect(x, y, w, h, "#f3f1e6", "#b9b5a3", 2, 10)
    text(x + 12, y + 22, title, 15, "start", "bold")
    text(x + 12, y + 40, sub, 11, fill="#555")
    # rails
    rect(x + 12, y + 52, w - 24, 6, "#f3b5b5", "#d33", 0.8); text(x + w - 10, y + 58, "+ 3V3", 10, "end", "bold", "#d33")
    rect(x + 12, y + 64, w - 24, 6, "#b9c9ef", "#2a5bd7", 0.8); text(x + w - 10, y + 76, "− GND", 10, "end", "bold", "#2a5bd7")

def module(x, y, w, h, name, pins, color="#2e7d32"):
    """pins: list of (label, dest, wirecolor). Pins drawn along the bottom edge."""
    rect(x, y, w, h, color, "#1b4d1e", 1.2, 4)
    text(x + w / 2, y + 18, name, 12, "middle", "bold", "#fff")
    n = len(pins); gap = w / (n + 1); out = []
    for i, (lab, dest, c) in enumerate(pins):
        px = x + gap * (i + 1); py = y + h
        rect(px - 3, py - 2, 6, 10, "#d4af37", "#555", 0.6)
        text(px, py - 6, lab, 9, "middle", "normal", "#fff")
        out.append((px, py + 8, dest, c))
    return out

# ---------------------------------------------------------------- DevKit, pins up, full header
DKX, DKY, DKW, DKH = 820, 150, 230, 520
rect(DKX, DKY, DKW, DKH, "#1f2a44", "#0d1526", 2, 8)
rect(DKX + 60, DKY + 30, DKW - 120, 70, "#8c8c8c", "#555")
text(DKX + DKW / 2, DKY + 70, "ESP32-S3", 12, "middle", "bold", "#fff")
text(DKX + DKW / 2, DKY + 18, "DevKitC-1 (pins up)", 12, "middle", "bold", "#fff")
rect(DKX + DKW / 2 - 16, DKY + DKH - 8, 32, 12, "#333"); text(DKX + DKW / 2, DKY + DKH + 26, "USB ports", 10, "middle", fill="#444")
left  = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13", "14", "5V", "GND"]
right = ["GND", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21", "20", "19", "GND", "GND"]
pin = {}
USED = {"3V3": RED, "GND": BLK, "4": GRN, "5": BLU, "6": ORG, "7": PUR, "8": WHT, "9": WHT, "10": CYN, "11": CYN, "12": CYN,
        "13": PNK, "14": PNK, "15": CYN, "16": CYN, "17": CYN, "18": PNK, "21": PNK, "39": GRY, "40": GRY, "42": GRY, "47": GRY, "41": YEL}
for i, lab in enumerate(left):
    py = DKY + 120 + i * 18
    rect(DKX - 7, py - 3, 10, 6, "#d4af37", "#555", 0.6)
    used = lab in USED
    text(DKX + 8, py + 4, lab, 10, "start", "bold" if used else "normal", "#fff" if used else "#889")
    pin.setdefault(("L", lab), (DKX - 7, py)); pin.setdefault(lab, (DKX - 7, py))
for i, lab in enumerate(right):
    py = DKY + 120 + i * 18
    rect(DKX + DKW - 3, py - 3, 10, 6, "#d4af37", "#555", 0.6)
    used = lab in USED
    text(DKX + DKW - 8, py + 4, lab, 10, "end", "bold" if used else "normal", "#fff" if used else "#889")
    pin.setdefault(("R", lab), (DKX + DKW + 7, py))
    if lab not in pin: pin[lab] = (DKX + DKW + 7, py)

# ---------------------------------------------------------------- 830 board: clamp front end
B1 = (40, 60, 640, 300)
board(*B1, "830-point board: clamp front end ONLY", "bias divider + four jacks, nothing digital nearby. Hole-level detail: 03-four-clamp-channels.png")
x, y, w, h = B1
# bias block
rect(x + 20, y + 100, 150, 120, "#fff", "#999", 1, 6)
text(x + 95, y + 120, "bias divider", 12, "middle", "bold")
text(x + 95, y + 138, "R1 10k from + rail", 10, "middle"); text(x + 95, y + 152, "R2 10k to − rail", 10, "middle"); text(x + 95, y + 166, "C1 100 µF to − rail", 10, "middle")
rect(x + 40, y + 180, 110, 22, "#fff3c4", "#b26a00", 1, 4); text(x + 95, y + 195, "1.65 V mid-rail", 11, "middle", "bold", "#b26a00")
line(x + 95, y + 100, x + 95, y + 58, RED, 2.5); line(x + 60, y + 100, x + 60, y + 70, BLK, 2.5)
# mid-rail bus (yellow) along the bottom
line(x + 150, y + 191, x + 610, y + 191, YEL, 4)
text(x + 380, y + 206, "bottom + rail used as the shared 1.65 V bus (yellow)", 10, "middle", fill="#b26a00")
jack_out = []
for k, (c, gp) in enumerate([(GRN, "4"), (BLU, "5"), (ORG, "6"), (PUR, "7")]):
    jx = x + 200 + k * 110
    rect(jx, y + 100, 90, 70, "#2e7d32", "#1b4d1e", 1.2, 4)
    text(jx + 45, y + 118, f"TRRS jack {k+1}", 11, "middle", "bold", "#fff")
    text(jx + 45, y + 134, "TIP → GPIO" + gp, 10, "middle", "normal", "#fff")
    text(jx + 45, y + 148, "SLV → mid-rail", 10, "middle", "normal", "#fff")
    line(jx + 70, y + 170, jx + 70, y + 191, YEL, 3)           # sleeve to bus
    jack_out.append((jx + 20, y + 100, gp, c))                  # tip leaves from the top
    line(jx + 20, y + 100, jx + 20, y + 84, c, 2.5)
# board power from the devkit
rect(x + w - 150, y + 230, 120, 44, "#fff", "#999", 1, 6)
text(x + w - 90, y + 248, "rails fed from", 10, "middle"); text(x + w - 90, y + 264, "DevKit 3V3 / GND", 10, "middle", "bold")

# ---------------------------------------------------------------- 400 board: digital modules
B2 = (40, 440, 640, 300)
board(*B2, "400-point board: digital modules", "each module plugs in pins-down; its VCC/GND go to the rails; signals go to the DevKit")
x, y, w, h = B2
mods = []
mods += module(x + 25, y + 100, 120, 70, "SHT41", [("VCC", "3V3", RED), ("GND", "GND", BLK), ("SDA", "8", WHT), ("SCL", "9", WHT)])
mods += module(x + 165, y + 100, 160, 70, "DS3231", [("32K", None, None), ("SQW", None, None), ("SCL", "9", WHT), ("SDA", "8", WHT), ("VCC", "3V3", RED), ("GND", "GND", BLK)], "#1f5fa8")
mods += module(x + 345, y + 100, 170, 70, "MicroSD reader", [("VCC", "3V3", RED), ("GND", "GND", BLK), ("CS", "47", GRY), ("SCK", "39", GRY), ("MOSI", "40", GRY), ("MISO", "42", GRY)], "#1f5fa8")
mods += module(x + 535, y + 100, 90, 70, "buzzer", [("VCC", "3V3", RED), ("GND", "GND", BLK), ("I/O", "41", YEL)], "#1f5fa8")
text(x + 20, y + 230, "I2C: SDA and SCL are shared: SHT41 and DS3231 both go to GPIO8 / GPIO9 (one jumper each", 10)
text(x + 20, y + 244, "from the DevKit into a free row, short jumpers from that row to each module).", 10)
text(x + 20, y + 266, "SD: its own SPI bus, 4 signal wires to the RIGHT header.   Buzzer: one wire to GPIO41 (right header).", 10)

# ---------------------------------------------------------------- TFT module
TX, TY, TW, TH = 1360, 150, 340, 300
rect(TX, TY, TW, TH, "#2e7d32", "#1b4d1e", 1.5, 6)
rect(TX + 30, TY + 40, TW - 60, 150, "#111", "#000"); rect(TX + 40, TY + 50, TW - 80, 130, "#1f3f8f", "none")
text(TX + TW / 2, TY + 24, "2\" TFT + encoder module (no breadboard, own leads)", 11, "middle", "bold", "#fff")
text(TX + TW / 2, TY + 120, "320x240", 12, "middle", "normal", "#fff")
tft_pins = [("VDD", "3V3", RED), ("GND", "GND", BLK), ("SCL", "12", CYN), ("SDA", "11", CYN), ("CS", "10", CYN), ("DC", "15", CYN),
            ("RES", "16", CYN), ("BLK", "17", CYN), ("TRA", "13", PNK), ("TRB", "14", PNK), ("PSH", "18", PNK), ("K0", "21", PNK)]
tft_out = []
for i, (lab, dest, c) in enumerate(tft_pins):
    py = TY + 210 + (i % 6) * 15; px = TX + 20 + (i // 6) * 160
    rect(px - 8, py - 3, 10, 6, "#d4af37", "#555", 0.6)
    text(px + 6, py + 4, f"{lab} → {dest}", 10, "start", "bold", "#fff")
    tft_out.append((px - 8, py, dest, c))

# ---------------------------------------------------------------- wires (straight, translucent)
def poly(pts, c):
    add(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="2.2" opacity="0.6" stroke-linejoin="round" stroke-linecap="round"/>')
    dot(*pts[0], c); dot(*pts[-1], c)
def route_over_to_left(px, py, dest, c, i):      # from the right side, over the DevKit, into a LEFT pin
    tx, ty = pin[("L", dest)]
    xr = DKX + DKW + 40 + i * 4; yt = DKY - 24 - i * 4; xl = DKX - 30 - i * 4
    poly([(px, py), (xr, py), (xr, yt), (xl, yt), (xl, ty), (tx, ty)], c)
def route_under_to_right(px, py, dest, c, i):    # from the left side, under the DevKit, into a RIGHT pin
    tx, ty = pin[("R", dest)]
    yb = DKY + DKH + 50 + i * 4; xr = DKX + DKW + 30 + i * 4
    poly([(px, py), (px, py + 12 + i * 2), (xr - 200 - i * 10, yb), (xr, yb), (xr, ty), (tx, ty)], c)

def wire_to(px, py, dest, c, side=None):
    if dest is None: return
    key = (side, dest) if side else dest
    tx, ty = pin[key] if key in pin else pin[dest]
    line(px, py, tx, ty, c, 2.2, 0.55); dot(px, py, c); dot(tx, ty, c)

# clamps: tips to left header 4-7
for px, py, dest, c in jack_out: wire_to(px, py - 16, dest, c, "L")
# 830 board power (one pair)
x, y, w, h = B1
wire_to(x + w - 40, y + 58, "3V3", RED, "L"); wire_to(x + w - 40, y + 70, "GND", BLK, "L")
# 400 board power (one pair) and module signals
x, y, w, h = B2
wire_to(x + w - 40, y + 58, "3V3", RED, "L"); wire_to(x + w - 40, y + 70, "GND", BLK, "L")
k = 0
for px, py, dest, c in mods:
    if dest in ("3V3", "GND"):
        ry = y + 58 if dest == "3V3" else y + 70
        line(px, py, px, ry, c, 2, 0.6); dot(px, py, c)          # to the board's own rail
    elif dest in ("8", "9"):
        wire_to(px, py, dest, c, "L")
    elif dest:
        route_under_to_right(px, py, dest, c, k); k += 1
# TFT: power + signals
k = 0
for px, py, dest, c in tft_out:
    if dest == "21": wire_to(px, py, dest, c, "R")
    else: route_over_to_left(px, py, dest, c, k); k += 1

# ---------------------------------------------------------------- legend / title
text(40, 30, "Bench layout: two breadboards + DevKit hub + TFT (wiring map, not to scale)", 20, "start", "bold")
ly = 790
for i, (c, lab) in enumerate([(RED, "3V3"), (BLK, "GND"), (YEL, "1.65 V mid-rail / buzzer"), (GRN, "clamp 1 → 4"), (BLU, "clamp 2 → 5"), (ORG, "clamp 3 → 6"), (PUR, "clamp 4 → 7"),
                               (WHT, "I2C 8/9"), (GRY, "SD SPI 39/40/42/47"), (CYN, "TFT SPI 10-12, 15-17"), (PNK, "encoder/K0 13/14/18/21")]):
    lx = 40 + (i % 6) * 280; yy = ly + (i // 6) * 24
    rect(lx, yy - 10, 26, 8, c, "#333", 0.8, 3); text(lx + 34, yy, lab, 12)
notes = ["Rules: every module's VCC/GND go to the rails of ITS board; one 3V3/GND pair per board comes from the DevKit.",
         "Only signal wires cross between boards and the DevKit. Keep the clamp board away from the DevKit's antenna end.",
         "Left header: clamps, I2C, TFT, encoder.  Right header: SD, buzzer, K0.  Unlabelled grey pins stay empty."]
for i, n in enumerate(notes): text(40, 860 + i * 20, n, 12)
text(40, 940, "Pins-up DevKit: all of these are female-to-male jumpers pushed onto its pins. With a pins-down board the DevKit would sit in the 830 board instead.", 12, fill="#555")

out = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="#ffffff"/>' + "".join(svg) + "</svg>"
open(OUT, "w").write(out); print("wrote", OUT, W, H)
