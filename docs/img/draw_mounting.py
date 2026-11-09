# Side-view illustrations of the mounting options for the enclosure. Plain Python, SVG out.
# Usage: python3 -I draw_mounting.py out.svg
import sys
OUT = sys.argv[1]
PW, PH = 420, 330            # panel size
COLS, ROWS = 4, 2
W, H = COLS * PW + 40, ROWS * PH + 110
svg = []
def add(s): svg.append(s)
def text(x, y, s, size=13, anchor="start", weight="normal", fill="#222"):
    add(f'<text x="{x}" y="{y}" font-family="Helvetica, Arial" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>')
def rect(x, y, w, h, fill, stroke="#333", sw=1.2, rx=0):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def line(x1, y1, x2, y2, stroke="#333", sw=1.5, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}/>')
def poly(pts, fill, stroke="#333"):
    add(f'<polygon points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
def label(x, y, s, color="#1e5aa8"):
    text(x, y, s, 11, "start", "normal", color)

WALL, BOARD, NYLON, TAPE, PIN, HDR, SOLDER, SCREW = "#9aa3ad", "#d9c58a", "#f4f1e4", "#5cb85c", "#c9a227", "#222", "#b0b0b0", "#eee"

def panel(col, row, title, sub):
    x0, y0 = 20 + col * PW, 60 + row * PH
    rect(x0 + 6, y0 + 6, PW - 12, PH - 12, "#fff", "#cfcfcf", 1, 8)
    text(x0 + 18, y0 + 30, title, 15, "start", "bold")
    text(x0 + 18, y0 + 48, sub, 11, fill="#555")
    return x0 + 18, y0 + 60   # drawing origin

def perfboard(x, y, w, holes=True, lab="perfboard"):
    rect(x, y, w, 10, BOARD)
    if holes:
        for i in range(int(w / 10)):
            rect(x + 5 + i * 10, y + 3, 3, 4, "#fff", "#999", 0.8)
    label(x + w + 6, y + 9, lab)

def wall_h(x, y, w, lab="box wall"):
    rect(x, y, w, 14, WALL)
    label(x + w + 6, y + 11, lab)

def screw_head(x, y, w=16, flat=True):
    if flat: poly([(x - w/2, y), (x + w/2, y), (x + w/4, y + 6), (x - w/4, y + 6)], SCREW)
    else: rect(x - w/2, y - 7, w, 7, SCREW)
    line(x - 4, y + 2, x + 4, y + 2, "#555", 1.5)
def shaft(x, y1, y2): rect(x - 2, y1, 4, y2 - y1, "#ddd", "#555", 0.8)
def nut(x, y): rect(x - 9, y, 18, 7, NYLON, "#555"); line(x - 9, y + 3.5, x + 9, y + 3.5, "#aaa", 0.8)

# ---------------------------------------------------------------- 1 snap-in adhesive standoff
x, y = panel(0, 0, "1. Snap-in standoff (adhesive)", "board to box wall, no drilling in the box")
wall_h(x + 20, y + 190, 240)
for sx in (x + 80, x + 200):
    rect(sx - 16, y + 185, 32, 5, TAPE, "#3a8a3a"); label(sx + 20, y + 182, "3M tape") if sx == x + 200 else None
    rect(sx - 8, y + 125, 16, 60, NYLON)
    rect(sx - 10, y + 118, 20, 7, NYLON)            # shoulder the board rests on
    poly([(sx - 5, y + 118), (sx - 1, y + 92), (sx - 2, y + 118)], NYLON)   # split tip
    poly([(sx + 5, y + 118), (sx + 1, y + 92), (sx + 2, y + 118)], NYLON)
    rect(sx - 6, y + 104, 12, 14, "#fff", "none")   # clear the board gap
perfboard(x + 20, y + 108, 240)
for sx in (x + 80, x + 200):                        # tip above the board, snapped
    poly([(sx - 5, y + 108), (sx - 1, y + 90), (sx + 1, y + 90), (sx + 5, y + 108)], NYLON)
    poly([(sx - 7, y + 104), (sx - 1, y + 90), (sx - 3, y + 108)], NYLON)
    poly([(sx + 7, y + 104), (sx + 1, y + 90), (sx + 3, y + 108)], NYLON)
label(x + 20, y + 80, "split tip snaps through a 3 mm hole and holds the board")
label(x + 20, y + 235, "Use for: perfboard, TFT module, buzzer module")

# ---------------------------------------------------------------- 2 nylon screw standoff through the wall
x, y = panel(1, 0, "2. Nylon screw standoff", "board to box wall, screw through the wall")
wall_h(x + 20, y + 190, 240)
for sx in (x + 80, x + 200):
    shaft(sx, y + 120, y + 215)
    rect(sx - 9, y + 125, 18, 65, NYLON, "#555")   # hex standoff
    screw_head(sx, y + 204)                         # flat head outside the wall
    screw_head(sx, y + 100, 14, flat=False)         # screw on top of the board
perfboard(x + 20, y + 108, 240)
label(x + 20, y + 80, "flat-head screw from outside, standoff inside, screw on top")
label(x + 20, y + 235, "Use for: same boards, if the box has no flat spot for tape")

# ---------------------------------------------------------------- 3 female header, breakout plugs in
x, y = panel(2, 0, "3. Breakout on a female header", "removable: pull the breakout out any time")
perfboard(x + 20, y + 190, 240)
hx = x + 90
rect(hx, y + 162, 100, 28, HDR)                      # female header body
for i in range(6): rect(hx + 10 + i * 15, y + 166, 6, 10, "#555", "none")
for i in range(6): rect(hx + 12 + i * 15, y + 190, 2, 10, SOLDER, "#777", 0.6)   # solder tails under board
rect(hx + 2, y + 112, 96, 10, "#2e7d32", "#1b4d1e")  # breakout pcb
rect(hx + 30, y + 95, 40, 17, "#333")                 # chip
for i in range(6): rect(hx + 12 + i * 15, y + 122, 2, 42, PIN, "#8a6d00", 0.6)  # pins into header
label(hx + 110, y + 117, "breakout (SHT41, TRRS...)")
label(hx + 110, y + 180, "female header, soldered to the perfboard")
label(x + 20, y + 235, "Use for: sensors, the DevKit (two rows), anything you may swap")

# ---------------------------------------------------------------- 4 male pins soldered
x, y = panel(3, 0, "4. Breakout soldered on pins", "permanent, lowest, strongest")
perfboard(x + 20, y + 190, 240)
hx = x + 90
rect(hx + 2, y + 140, 96, 10, "#2e7d32", "#1b4d1e")
rect(hx + 30, y + 123, 40, 17, "#333")
for i in range(6):
    rect(hx + 12 + i * 15, y + 150, 2, 56, PIN, "#8a6d00", 0.6)
    add(f'<ellipse cx="{hx + 13 + i * 15}" cy="{y + 203}" rx="5" ry="3.5" fill="{SOLDER}" stroke="#777" stroke-width="0.8"/>')
    add(f'<ellipse cx="{hx + 13 + i * 15}" cy="{y + 152}" rx="4" ry="2.5" fill="{SOLDER}" stroke="#777" stroke-width="0.8"/>')
label(hx + 110, y + 147, "breakout")
label(x + 20, y + 215, "solder blobs under the board")
label(x + 20, y + 235, "Use for: parts you will never remove")

# ---------------------------------------------------------------- 5 DevKit on two female headers
x, y = panel(0, 1, "5. DevKit on two female headers", "the perfboard carries the DevKit; no jumper wires")
perfboard(x + 20, y + 190, 240)
for hx in (x + 50, x + 210):
    rect(hx - 10, y + 162, 20, 28, HDR)
    rect(hx - 1, y + 190, 2, 10, SOLDER, "#777", 0.6)
    rect(hx - 1, y + 122, 2, 42, PIN, "#8a6d00", 0.6)
rect(x + 30, y + 112, 200, 10, "#1f2a44", "#0d1526")  # devkit pcb
rect(x + 100, y + 92, 60, 20, "#8c8c8c", "#555")      # module can
rect(x + 232, y + 108, 14, 10, "#333")                 # usb
label(x + 250, y + 117, "USB-C")
text(x + 130, y + 106, "ESP32-S3", 9, "middle", "bold", "#fff")
label(x + 20, y + 80, "DevKit pins plug into headers; pull it out to swap or reflash")
label(x + 20, y + 235, "Use for: the DevKitC-1 (it has no mounting holes)")

# ---------------------------------------------------------------- 6 board on board with nylon standoffs
x, y = panel(1, 1, "6. Board stacked on a board", "nylon standoff between two boards")
perfboard(x + 20, y + 190, 240)
for sx in (x + 80, x + 200):
    shaft(sx, y + 100, y + 215)
    rect(sx - 9, y + 125, 18, 65, NYLON, "#555")
    screw_head(sx, y + 100, 14, flat=False)
    nut(sx, y + 200)
rect(x + 50, y + 115, 180, 10, "#2e7d32", "#1b4d1e")
label(x + 240, y + 123, "module with holes (TFT)")
label(x + 20, y + 80, "screw, standoff, screw/nut: from the nylon kit")
label(x + 20, y + 235, "Use for: a module mounted above the perfboard")

# ---------------------------------------------------------------- 7 USB-C plate
x, y = panel(2, 1, "7. USB-C panel mount", "plate inside the wall, 2x M3 screws from outside")
wx = x + 120
rect(wx, y + 70, 14, 150, WALL); label(wx - 60, y + 80, "box wall")
rect(wx + 14, y + 110, 8, 70, "#333")                 # plate
rect(wx - 6, y + 136, 28, 18, "#555")                 # port through the wall
rect(wx + 22, y + 140, 120, 10, "#222", "#000", 1, 5) # cable
label(wx + 60, y + 165, "pigtail → DevKit USB")
for sy in (y + 118, y + 172):
    rect(wx - 12, sy - 2, 36, 4, "#ddd", "#555", 0.8)
    screw_head(wx - 10, sy - 2, 12)
    nut(wx + 32, sy - 3)
label(wx - 110, y + 112, "M3 screw")
label(wx + 44, y + 118, "nylon nut")
text(wx - 70, y + 150, "OUTSIDE", 11, "middle", "bold", "#777"); text(wx + 80, y + 95, "INSIDE", 11, "middle", "bold", "#777")
label(x + 20, y + 235, "Slot ~9 x 3.5 mm for the port, plus two 3 mm holes")

# ---------------------------------------------------------------- 8 panel jack
x, y = panel(3, 1, "8. 3.5 mm panel jack", "its own nut; nothing else needed")
wx = x + 120
rect(wx, y + 70, 14, 150, WALL)
rect(wx - 30, y + 130, 30, 30, "#222", "#000", 1, 4)        # outer flange/face
add(f'<circle cx="{wx - 15}" cy="{y + 145}" r="5" fill="#d4af37" stroke="#333"/>')
rect(wx, y + 135, 60, 20, "#222")                            # threaded barrel through the wall
for i in range(6): line(wx + 18 + i * 6, y + 135, wx + 18 + i * 6, y + 155, "#666", 0.8)
rect(wx + 16, y + 127, 10, 36, "#bbb", "#555")               # nut inside
rect(wx + 60, y + 130, 36, 30, "#222", "#000", 1, 4)         # body
for i, lab in enumerate(["tip → GPIO", "ring: unused", "sleeve → mid-rail"]):
    ly = y + 134 + i * 11
    rect(wx + 96, ly, 14, 4, "#bbb", "#555", 0.8)
    line(wx + 110, ly + 2, wx + 150, ly + 2, "#2e9e4f" if i == 0 else "#999" if i == 1 else "#f9c80e", 2.5)
    label(wx + 154, ly + 6, lab)
label(wx - 110, y + 100, "clamp plugs in"); label(wx + 28, y + 120, "nut")
text(wx - 70, y + 190, "OUTSIDE", 11, "middle", "bold", "#777"); text(wx + 80, y + 190, "INSIDE", 11, "middle", "bold", "#777")
label(x + 20, y + 235, "6 mm hole, four of them, one per clamp")

text(20, 36, "Mounting options inside the enclosure (side views, not to scale)", 20, "start", "bold")
out = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="#ffffff"/>' + "".join(svg) + "</svg>"
open(OUT, "w").write(out); print("wrote", OUT, W, H)
