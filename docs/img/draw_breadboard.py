# Generates breadboard wiring diagrams as SVG (no external deps).
import sys, os
OUT = sys.argv[1]
P = 26                      # hole pitch in px
X0 = 90                     # x of column 1
COLS = 30
RAIL_TOP_P, RAIL_TOP_M = 62, 88
ROW_Y = {}
for i, r in enumerate("abcde"): ROW_Y[r] = 150 + i * P
for i, r in enumerate("fghij"): ROW_Y[r] = 150 + 5 * P + 44 + i * P
RAIL_BOT_P = ROW_Y["j"] + 62
RAIL_BOT_M = RAIL_BOT_P + 26
BB_W = X0 + COLS * P + 20
BB_H = RAIL_BOT_M + 40
DK_X = BB_W + 120           # devkit block x
W, H = DK_X + 330, BB_H + 250

def cx(c): return X0 + (c - 1) * P
def hole(c, r):
    if r == "+t": return (cx(c), RAIL_TOP_P)
    if r == "-t": return (cx(c), RAIL_TOP_M)
    if r == "+b": return (cx(c), RAIL_BOT_P)
    if r == "-b": return (cx(c), RAIL_BOT_M)
    return (cx(c), ROW_Y[r])

svg = []
RED, BLK, YEL, GRN, BLU, ORG, PUR = "#e53935", "#222", "#f9c80e", "#2e9e4f", "#1e88e5", "#fb8c00", "#8e44ad"
def add(s): svg.append(s)
def text(x, y, s, size=13, anchor="start", weight="normal", fill="#222", rot=None):
    t = f' transform="rotate({rot} {x} {y})"' if rot else ""
    add(f'<text x="{x}" y="{y}" font-family="Helvetica, Arial" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}"{t}>{s}</text>')

def breadboard():
    add(f'<rect x="20" y="20" width="{BB_W}" height="{BB_H}" rx="10" fill="#f3f1e6" stroke="#b9b5a3" stroke-width="2"/>')
    # rail lines
    for y, col, sign in [(RAIL_TOP_P, "#d33", "+"), (RAIL_TOP_M, "#2a5bd7", "−"), (RAIL_BOT_P, "#d33", "+"), (RAIL_BOT_M, "#2a5bd7", "−")]:
        add(f'<line x1="{cx(1)-18}" y1="{y}" x2="{cx(COLS)+18}" y2="{y}" stroke="{col}" stroke-width="1.5" opacity="0.6"/>')
        text(cx(1) - 34, y + 5, sign, 16, "middle", "bold", col)
        text(cx(COLS) + 34, y + 5, sign, 16, "middle", "bold", col)
    # holes
    for c in range(1, COLS + 1):
        for y in (RAIL_TOP_P, RAIL_TOP_M, RAIL_BOT_P, RAIL_BOT_M):
            if (c - 1) % 6 == 5: continue   # rail groups of 5
            add(f'<rect x="{cx(c)-4}" y="{y-4}" width="8" height="8" fill="#555"/>')
        for r in "abcdefghij":
            x, y = hole(c, r)
            add(f'<rect x="{x-4}" y="{y-4}" width="8" height="8" fill="#555"/>')
        if c == 1 or c % 5 == 0:
            text(cx(c), ROW_Y["a"] - 16, str(c), 11, "middle", fill="#666")
            text(cx(c), ROW_Y["j"] + 20, str(c), 11, "middle", fill="#666")
    for r in "abcdefghij":
        text(cx(1) - 22, ROW_Y[r] + 4, r, 11, "middle", fill="#666")
        text(cx(COLS) + 22, ROW_Y[r] + 4, r, 11, "middle", fill="#666")
    # center gap
    gy = (ROW_Y["e"] + ROW_Y["f"]) / 2
    add(f'<rect x="{cx(1)-18}" y="{gy-8}" width="{(COLS-1)*P+36}" height="16" fill="#e4e1d3"/>')

def wire(points, color, width=5):
    pts = " ".join(f"{x},{y}" for x, y in points)
    add(f'<polyline points="{pts}" fill="none" stroke="#333" stroke-width="{width+2}" stroke-linecap="round" stroke-linejoin="round" opacity="0.25"/>')
    add(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')
    for x, y in (points[0], points[-1]):
        add(f'<circle cx="{x}" cy="{y}" r="4.5" fill="{color}" stroke="#222" stroke-width="1"/>')

def resistor(p1, p2, label, bands=("#8B4513", "#111", "#f58a00", "#d4af37")):
    (x1, y1), (x2, y2) = p1, p2
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    import math
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    L = math.hypot(x2 - x1, y2 - y1)
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#999" stroke-width="2.5"/>')
    add(f'<g transform="translate({mx} {my}) rotate({ang})">')
    add(f'<rect x="-22" y="-7" width="44" height="14" rx="6" fill="#e8d5a8" stroke="#8a7a55" stroke-width="1"/>')
    for i, b in enumerate(bands):
        add(f'<rect x="{-15 + i*7}" y="-7" width="4" height="14" fill="{b}"/>')
    add('</g>')
    for x, y in (p1, p2):
        add(f'<circle cx="{x}" cy="{y}" r="3.5" fill="#999" stroke="#222" stroke-width="1"/>')
    lx, ly = (mx + 24, my + 4) if abs(x2 - x1) < 5 else (mx, my - 14)
    text(lx, ly, label, 12, "start" if abs(x2 - x1) < 5 else "middle", "bold")

def capacitor(pplus, pminus, label):
    (x1, y1), (x2, y2) = pplus, pminus          # pminus is the LEFT column, pplus the right
    mx, my = (x1 + x2) / 2, y1 - 24
    add(f'<line x1="{x1}" y1="{y1}" x2="{x1}" y2="{my}" stroke="#999" stroke-width="2.5"/>')
    add(f'<line x1="{x2}" y1="{y2}" x2="{x2}" y2="{my}" stroke="#999" stroke-width="2.5"/>')
    add(f'<ellipse cx="{mx}" cy="{my}" rx="16" ry="15" fill="#1f3a8a" stroke="#0b1f4d" stroke-width="1.5"/>')
    add(f'<rect x="{x2-6}" y="{my-15}" width="6" height="30" fill="#ddd" opacity="0.9"/>')  # stripe = minus side
    text(x1 - 2, my + 5, "+", 14, "middle", "bold", "#fff")
    for x, y in (pplus, pminus):
        add(f'<circle cx="{x}" cy="{y}" r="3.5" fill="#999" stroke="#222" stroke-width="1"/>')
    text(x2 - 24, my + 4, label, 12, "end", "bold")
    text(x2, y2 + 17, "−", 13, "middle", "bold", "#444")
    text(x1, y1 + 17, "+", 13, "middle", "bold", "#444")

def led(panode, pcathode, label="LED", color="#e53935"):
    (x1, y1), (x2, y2) = panode, pcathode          # legs side by side, dome drawn below (into the gap)
    mx, my = (x1 + x2) / 2, y1 + 28
    add(f'<line x1="{x1}" y1="{y1}" x2="{x1}" y2="{my}" stroke="#999" stroke-width="2.5"/>')
    add(f'<line x1="{x2}" y1="{y2}" x2="{x2}" y2="{my}" stroke="#999" stroke-width="2.5"/>')
    add(f'<circle cx="{mx}" cy="{my}" r="14" fill="{color}" stroke="#7a1010" stroke-width="1.5" opacity="0.9"/>')
    add(f'<rect x="{x2-2}" y="{my-14}" width="4" height="28" fill="#7a1010" opacity="0.8"/>')  # flat side = cathode
    for x, y in (panode, pcathode):
        add(f'<circle cx="{x}" cy="{y}" r="3.5" fill="#999" stroke="#222" stroke-width="1"/>')
    text(x1 - 7, y1 - 9, "long leg (+)", 10, "end", "bold", "#444")
    text(x2 + 7, y2 - 9, "short leg (−)", 10, "start", "bold", "#444")
    text(mx + 22, my + 4, label, 12, "start", "bold")

def ceramic(p1, p2, label):
    (x1, y1), (x2, y2) = p1, p2          # two adjacent holes, disc drawn above them
    mx, my = (x1 + x2) / 2, y1 - 22
    add(f'<line x1="{x1}" y1="{y1}" x2="{x1}" y2="{my}" stroke="#999" stroke-width="2.5"/>')
    add(f'<line x1="{x2}" y1="{y2}" x2="{x2}" y2="{my}" stroke="#999" stroke-width="2.5"/>')
    add(f'<ellipse cx="{mx}" cy="{my}" rx="13" ry="11" fill="#e8b04a" stroke="#8a6a1a" stroke-width="1.5"/>')
    text(mx, my + 4, "103", 8, "middle", "bold", "#333")
    for x, y in (p1, p2):
        add(f'<circle cx="{x}" cy="{y}" r="3.5" fill="#999" stroke="#222" stroke-width="1"/>')
    text(mx + 18, my + 4, label, 12, "start", "bold")

def jack(c0, name, color_tip):
    # TRRS breakout: 4 pins in row j, columns c0..c0+3: TIP, RING1, RING2, SLEEVE
    x1, x2 = cx(c0) - 14, cx(c0 + 3) + 14
    y1 = ROW_Y["j"] + 30
    add(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="40" rx="4" fill="#2e7d32" stroke="#1b4d1e" stroke-width="1.5"/>')
    add(f'<circle cx="{(x1+x2)/2}" cy="{y1+20}" r="9" fill="#111" stroke="#888" stroke-width="2"/>')
    for i, lab in enumerate(["TIP", "R1", "R2", "SLV"]):
        x = cx(c0 + i)
        add(f'<line x1="{x}" y1="{ROW_Y["j"]}" x2="{x}" y2="{y1}" stroke="#aaa" stroke-width="3"/>')
        text(x, y1 + 38 + 12, lab, 9, "middle", fill="#fff" if False else "#222")
    text((x1 + x2) / 2, y1 + 66, name, 11, "middle", "bold")

def devkit(pins_used, full=False, skip=()):
    x, y, w, h = DK_X, 60, 230, (470 if full else 420)
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#1f2a44" stroke="#0d1526" stroke-width="2"/>')
    add(f'<rect x="{x+60}" y="{y+40}" width="{w-120}" height="90" fill="#8c8c8c" stroke="#555"/>')
    text(x + w / 2, y + 90, "ESP32-S3", 13, "middle", "bold", "#fff")
    text(x + w / 2, y + 25, "ESP32-S3-DevKitC-1", 13, "middle", "bold", "#fff")
    add(f'<rect x="{x+w/2-16}" y="{y+h-10}" width="32" height="14" fill="#333"/>')
    text(x + w / 2, y + h + 28, "USB", 11, "middle", fill="#444")
    text(x + w / 2, y + h + 46, "labels as printed on the board" if full else "header abridged: match labels on the board silkscreen", 10, "middle", fill="#666")
    # left header pins (labels), we only draw the ones we use plus a few neighbours
    pos = {}
    if full:
        left = ["3V3", "3V3", "RST", "GPIO4", "GPIO5", "GPIO6", "GPIO7", "GPIO15", "GPIO16", "GPIO17", "GPIO18",
                "GPIO8", "GPIO3", "GPIO46", "GPIO9", "GPIO10", "GPIO11", "GPIO12", "GPIO13", "GPIO14", "5V", "GND"]
        right = ["GND", "TX (43)", "RX (44)", "GPIO1", "GPIO2", "GPIO42", "GPIO41", "GPIO40", "GPIO39", "GPIO38", "GPIO37",
                 "GPIO36", "GPIO35", "GPIO0", "GPIO45", "GPIO48", "GPIO47", "GPIO21", "GPIO20", "GPIO19", "GND", "GND"]
        y0, pitch = y + 50, 18
    else:
        left = ["3V3", "3V3", "RST", "GPIO4", "GPIO5", "GPIO6", "GPIO7", "GPIO15", "GPIO16", "GPIO17", "GND"]
        right = ["GND", "TX", "RX", "GPIO1", "GPIO2", "GPIO42", "GPIO41", "GPIO40", "GPIO39", "GPIO38", "GND"]
        y0, pitch = y + 160, 24
    def style(lab):
        if lab in skip: return "bold", "#ff8a65"
        if lab in pins_used: return "bold", "#fff"
        return "normal", "#aaa"
    for i, lab in enumerate(left):
        py = y0 + i * pitch
        wt, col = style(lab)
        add(f'<rect x="{x-6}" y="{py-4}" width="12" height="8" fill="#d4af37"/>')
        text(x + 12, py + 4, lab, 10, "start", wt, col)
        pos.setdefault(lab, (x - 6, py))
    for i, lab in enumerate(right):
        py = y0 + i * pitch
        wt, col = style(lab)
        add(f'<rect x="{x+w-6}" y="{py-4}" width="12" height="8" fill="#d4af37"/>')
        text(x + w - 12, py + 4, lab, 10, "end", wt, col)
        pos.setdefault(lab, (x + w + 6, py))
    return pos

def legend(items, y):
    x = 40
    for color, label in items:
        add(f'<rect x="{x}" y="{y-10}" width="26" height="8" rx="3" fill="{color}" stroke="{"#333" if color == "#fff" else "none"}"/>')
        text(x + 34, y, label, 12)
        x += 34 + len(label) * 7 + 30

def note(x, y, lines, w=330):
    w = min(w, W - x - 10)
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{18*len(lines)+14}" rx="6" fill="#fff8d6" stroke="#d9c76a"/>')
    for i, l in enumerate(lines):
        text(x + 10, y + 20 + i * 18, l, 12, weight="bold" if i == 0 else "normal")

def header(title, subtitle):
    text(40, BB_H + 70, title, 20, "start", "bold")
    text(40, BB_H + 94, subtitle, 13, fill="#444")

def bias(N):
    resistor(hole(N, "+t"), hole(N, "a"), "R1 10k")
    resistor(hole(N, "b"), hole(N + 4, "b"), "R2 10k")
    capacitor(hole(N, "d"), hole(N - 1, "d"), "C1 10µF")
    wire([hole(N + 4, "a"), hole(N + 4, "-t")], BLK)
    wire([hole(N - 1, "a"), hole(N - 1, "-t")], BLK)

def power(pins):
    wire([pins["3V3"], (pins["3V3"][0] - 40, pins["3V3"][1]), (BB_W + 40, 40), (cx(2), 40), hole(2, "+t")], RED)
    # GND goes straight to the top − rail: that rail is where every GND on the board lands.
    wire([pins["GND"], (pins["GND"][0] - 60, pins["GND"][1]), (BB_W + 60, RAIL_TOP_M), hole(30, "-t")], BLK)

# ---------------------------------------------------------------- figures
fig = sys.argv[2]
breadboard()

if fig == "0":
    SKIP = {"GPIO19", "GPIO20", "GPIO35", "GPIO36", "GPIO37", "RX (44)"}
    TEST = {f"GPIO{n}" for n in [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,21,38,39,40,41,42,45,46,47,48]} | {"TX (43)", "GND", "GPIO0"}
    pins = devkit(TEST, full=True, skip=SKIP)
    # GND to the top − rail
    wire([pins["GND"], (pins["GND"][0] - 60, pins["GND"][1]), (BB_W + 60, RAIL_TOP_M), hole(30, "-t")], BLK)
    # probe -> 220 Ω -> LED -> − rail
    resistor(hole(10, "c"), hole(14, "c"), "220 Ω", bands=("#d00", "#d00", "#8B4513", "#d4af37"))
    led(hole(14, "e"), hole(15, "e"))
    wire([hole(15, "a"), hole(15, "-t")], BLK)
    px, py = BB_W + 70, ROW_Y["a"] - 22
    wire([hole(10, "a"), (cx(10), py), (px, py)], ORG)
    # dashed "touch here" arrow to the header
    tx, ty = pins["GPIO4"][0] - 14, pins["GPIO4"][1]
    add(f'<line x1="{px}" y1="{py}" x2="{tx}" y2="{ty}" stroke="{ORG}" stroke-width="3" stroke-dasharray="7,5"/>')
    add(f'<polygon points="{tx+12},{ty} {tx-2},{ty-7} {tx-2},{ty+7}" fill="{ORG}"/>')
    text(cx(16), py - 9, "probe wire: touch its free end to one header pin at a time", 11, "start", "bold", "#b25a00")
    note(cx(2), ROW_Y["g"] + 4, ["How to test", "1. Flash pin_test, open the serial monitor (115200).", "2. Every test pin blinks. Touch the probe to a pin:", "   LED blinks = that pin is soldered.", "3. LED never blinks on a white pin = cold joint, reflow it.", "4. GPIO0: jumper it to GND, serial prints a message."], 400)
    note(W - 440, BB_H + 110, ["Pins to skip (orange on the board)", "GPIO19/20: USB data = your serial console.", "GPIO35/36/37: PSRAM bus. Never touch with 3V3 or GND.", "RX (44): driven by the USB-UART chip.", "3V3 and 5V: power, not GPIO. Don't probe them."], 420)
    header("Step 0 — Header pin test", "One LED, one resistor, one probe wire. Confirms every soldered pin works before the clamp circuit.")
    legend([(BLK, "GND"), (ORG, "probe"), ("#fff", "white label = test it"), ("#ff8a65", "orange label = skip")], BB_H + 140)

elif fig == "1":
    pins = devkit({"3V3", "GND"})
    bias(12); power(pins)
    mx, my = hole(12, "c"); gx, gy = hole(20, "-t")
    add(f'<circle cx="{mx}" cy="{my}" r="9" fill="none" stroke="{PUR}" stroke-width="3"/>')
    add(f'<circle cx="{gx}" cy="{gy}" r="9" fill="none" stroke="{PUR}" stroke-width="3"/>')
    add(f'<line x1="{mx}" y1="{my+9}" x2="{cx(6)}" y2="{ROW_Y["h"]}" stroke="{PUR}" stroke-width="2" stroke-dasharray="5,4"/>')
    add(f'<line x1="{gx}" y1="{gy+9}" x2="{cx(6)+40}" y2="{ROW_Y["h"]}" stroke="{PUR}" stroke-width="2" stroke-dasharray="5,4"/>')
    note(cx(2), ROW_Y["h"] + 4, ["Multimeter check (DC volts)", "red probe: column 12 (mid-rail)", "black probe: blue − rail", "expect about 1.65 V"], 250)
    note(W - 440, BB_H + 110, ["Column rule", "The 5 holes a–e of one column are one node.", "f–j are a separate node. Rails run the full length.", "Column 12 (a–e) is the 1.65 V mid-rail node.", "C1: + (long leg) in column 12, − (short leg) in column 11."], 420)
    header("Step 1 — Mid-rail bias divider", "R1 and R2 split 3.3 V in half; C1 steadies it. Build and verify this before adding the clamp.")
    legend([(RED, "3V3"), (BLK, "GND"), (PUR, "multimeter")], BB_H + 140)

elif fig == "2":
    pins = devkit({"3V3", "GND", "GPIO4"})
    bias(12); power(pins)
    jack(20, "TRRS breakout (clamp 1)", GRN)
    wire([hole(23, "f"), (cx(23), ROW_Y["f"] - 30), (cx(12) + 12, ROW_Y["f"] - 30), hole(12, "e")], YEL)
    wire([hole(20, "g"), (cx(20), ROW_Y["g"] - 14), (cx(20) + 200, ROW_Y["g"] - 14), (BB_W + 50, pins["GPIO4"][1]), pins["GPIO4"]], GRN)
    note(cx(2), ROW_Y["g"] + 4, ["Jack pins (check the silkscreen)", "TIP (T / L) → GPIO4", "SLV (S / G) → mid-rail (column 12)", "R1, R2 rings: leave unconnected", "SCT-013 plug goes into the socket"], 300)
    note(W - 440, BB_H + 110, ["Why the yellow wire", "The clamp's return (sleeve) sits at 1.65 V, not GND,", "so the AC signal swings above and below 1.65 V", "and never goes negative at GPIO4."], 420)
    header("Step 2 — One clamp channel", "Adds the 3.5 mm jack. Clamp around ONE conductor of the AC circuit, then flash ac_monitor.")
    legend([(RED, "3V3"), (BLK, "GND"), (YEL, "1.65 V mid-rail"), (GRN, "signal to ADC")], BB_H + 140)

elif fig == "4":
    pins = devkit({"3V3", "GND", "GPIO4"})
    bias(12); power(pins)
    jack(20, "TRRS breakout (clamp 1)", GRN)
    wire([hole(23, "f"), (cx(23), ROW_Y["f"] - 30), (cx(12) + 12, ROW_Y["f"] - 30), hole(12, "e")], YEL)
    # RC filter: TIP -> 10k -> column 26; 10 nF (103) from column 26 to GND; GPIO4 from column 26
    resistor(hole(20, "g"), hole(26, "g"), "R3 10k")
    ceramic(hole(26, "j"), hole(27, "j"), "C2 10nF")
    wire([hole(27, "h"), (cx(29), ROW_Y["h"]), (cx(29), RAIL_TOP_M + 20), hole(29, "-t")], BLK)
    wire([hole(26, "f"), (cx(26), ROW_Y["f"] - 14), (cx(26) + 120, ROW_Y["f"] - 14), (BB_W + 50, pins["GPIO4"][1]), pins["GPIO4"]], GRN)
    note(cx(2), ROW_Y["g"] + 4, ["RC filter on the signal", "TIP (20g) -> R3 10k -> 26g", "C2 10 nF: 26j to 27j; 27h -> GND rail", "GPIO4 now from 26f, not the tip", "corner ~1.6 kHz: passes 60 Hz, cuts hash"], 300)
    note(W - 440, BB_H + 110, ["Why", "SPI and WiFi hash reached the ADC through the", "jumpers (10 mV rms idle). The filter blocks it", "before the pin. Perfboard version: 1k + 100 nF."], 420)
    header("Step 2b — One clamp channel with an RC filter", "Same as step 2 plus R3 and C2 between the jack's TIP and GPIO4. Compare `clamps` rms before and after.")
    legend([(RED, "3V3"), (BLK, "GND"), (YEL, "1.65 V mid-rail"), (GRN, "signal to ADC")], BB_H + 140)

elif fig == "3":
    pins = devkit({"3V3", "GND", "GPIO4", "GPIO5", "GPIO6", "GPIO7"})
    bias(5); power(pins)
    wire([hole(5, "e"), (cx(5), ROW_Y["e"] + 14), (cx(2), ROW_Y["e"] + 14), (cx(2), RAIL_BOT_P - 14), hole(2, "+b")], YEL)
    text(cx(15), RAIL_BOT_M + 32, "bottom + rail = shared 1.65 V mid-rail bus (NOT 3V3)", 12, "middle", "bold", "#b26a00")
    colors = [GRN, BLU, ORG, PUR]
    ye = ROW_Y["e"]; yf = ROW_Y["f"]
    for k, c0 in enumerate([11, 15, 19, 23]):
        jack(c0, f"clamp {k+1}", colors[k])
        # sleeve -> bus: up into the gap, left to a free column, down to the bottom + rail
        yy = yf - 10 - k * 6
        wire([hole(c0 + 3, "f"), (cx(c0 + 3), yy), (cx(9 - k), yy), (cx(9 - k), RAIL_BOT_P - 10), hole(9 - k, "+b")], YEL, 4)
        # tip -> GPIO: up into the gap, right to the devkit
        gp = pins[f"GPIO{4+k}"]
        yt = ye + 14 + k * 6
        wire([hole(c0, "g"), (cx(c0), yt), (BB_W + 30 + k * 8, yt), (BB_W + 30 + k * 8, gp[1]), gp], colors[k], 4)
    note(W - 440, BB_H + 110, ["Shared bias", "One R1/R2/C1 divider feeds all four clamps.", "Each sleeve → mid-rail bus, each tip → its own GPIO.", "Enable pins 5, 6, 7 in CLAMP_PINS[] in the sketch."], 420)
    header("Step 3 — Four clamp channels", "Same circuit, three more jacks. The bottom + rail carries the shared 1.65 V mid-rail.")
    legend([(RED, "3V3"), (BLK, "GND"), (YEL, "1.65 V mid-rail")], BB_H + 140)
    legend([(GRN, "clamp 1 → GPIO4"), (BLU, "clamp 2 → GPIO5"), (ORG, "clamp 3 → GPIO6"), (PUR, "clamp 4 → GPIO7")], BB_H + 170)

out = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="#ffffff"/>' + "".join(svg) + "</svg>"
open(OUT, "w").write(out)
print("wrote", OUT, W, H)
