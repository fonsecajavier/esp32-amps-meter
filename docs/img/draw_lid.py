# Cross-section of the enclosure: TFT module under the clear lid, perfboard in the bottom.
# Usage: python3 -I draw_lid.py out.svg
import sys
OUT = sys.argv[1]
W, H = 1700, 760
svg = []
def add(s): svg.append(s)
def text(x, y, s, size=13, anchor="start", weight="normal", fill="#222"):
    add(f'<text x="{x}" y="{y}" font-family="Helvetica, Arial" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>')
def rect(x, y, w, h, fill, stroke="#333", sw=1.2, rx=0, op=1):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"/>')
def line(x1, y1, x2, y2, stroke="#333", sw=1.5, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}/>')
def poly(pts, fill, stroke="#333"):
    add(f'<polygon points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
def lab(x, y, s, color="#1e5aa8", anchor="start"): text(x, y, s, 12, anchor, "normal", color)
def dim(x, y1, y2, s):   # vertical dimension arrow
    line(x, y1, x, y2, "#c0392b", 1.2); line(x - 5, y1, x + 5, y1, "#c0392b", 1.2); line(x - 5, y2, x + 5, y2, "#c0392b", 1.2)
    text(x + 8, (y1 + y2) / 2 + 4, s, 12, "start", "bold", "#c0392b")

LID, WALL, PCB, GLASS, NYLON, TAPE, HDR, PIN = "#cfe8f5", "#9aa3ad", "#2e7d32", "#111", "#f4f1e4", "#5cb85c", "#222", "#c9a227"

def standoff(x, ybase, h, down=True):
    # tape base at ybase, post of height h growing downward (lid) or upward (floor)
    s = 1 if down else -1
    rect(x - 16, ybase if down else ybase - 5, 32, 5, TAPE, "#3a8a3a")
    rect(x - 8, ybase + 5 if down else ybase - 5 - h, 16, h, NYLON)
    tip = ybase + 5 + h if down else ybase - 5 - h
    poly([(x - 6, tip), (x - 1, tip + s * 16), (x + 1, tip + s * 16), (x + 6, tip)], NYLON)

# ================================================================ left: lid detail
X, Y = 30, 70
text(X, 40, "A. TFT module under the clear lid (side view, not to scale)", 17, "start", "bold")
lid_y = Y + 130
rect(X, lid_y, 640, 12, LID, "#6aa5c7")                     # clear lid
lab(X + 650, lid_y + 10, "clear lid")
text(X + 30, lid_y - 20, "OUTSIDE", 12, "start", "bold", "#777")
text(X + 130, lid_y + 40, "INSIDE", 12, "start", "bold", "#777")
h = 110                                                      # standoff height on screen = encoder body height
pcb_y = lid_y + 12 + 5 + h
for sx in (X + 70, X + 570):
    standoff(sx, lid_y + 12, h, down=True)
rect(X + 40, pcb_y, 560, 10, PCB, "#1b4d1e")                # module PCB, components face UP toward the lid
lab(X + 610, pcb_y + 9, "TFT module PCB")
# display glass on top of the PCB (toward the lid)
rect(X + 110, pcb_y - 22, 300, 22, GLASS, "#000")
rect(X + 118, pcb_y - 19, 284, 16, "#1f3f8f", "none")
text(X + 260, pcb_y - 7, "display (faces the lid)", 11, "middle", "normal", "#fff")
# encoder: body on the PCB, shaft through a hole in the lid, nut outside, knob
ex = X + 470
rect(ex - 24, pcb_y - h - 5, 48, h + 5, "#555", "#333")      # encoder body, exactly as tall as the gap
text(ex, pcb_y - h / 2, "encoder", 11, "middle", "normal", "#fff")
text(ex, pcb_y - h / 2 + 13, "body", 11, "middle", "normal", "#fff")
rect(ex - 6, lid_y - 70, 12, 70 + 12 + 2, "#888", "#444")    # shaft through the lid hole
rect(ex - 16, lid_y - 8, 32, 8, "#bbb", "#555")              # nut outside the lid
lab(ex + 22, lid_y - 10, "encoder nut, outside", "#1e5aa8")
rect(ex - 22, lid_y - 92, 44, 26, "#222", "#000", 1, 4)      # knob
lab(ex + 28, lid_y - 72, "knob")
line(ex - 12, lid_y, ex - 12, lid_y + 12, "#6aa5c7", 0); # hole edges
rect(ex - 9, lid_y - 1, 18, 14, "#fff", "none")              # the hole in the lid
line(ex - 9, lid_y, ex - 9, lid_y + 12, "#6aa5c7", 1); line(ex + 9, lid_y, ex + 9, lid_y + 12, "#6aa5c7", 1)
rect(ex - 6, lid_y - 70, 12, 84, "#888", "#444")             # redraw shaft over the hole
lab(ex - 100, lid_y + 32, "~7 mm hole in the lid", "#1e5aa8", "end")
# KEY0 tact switch and a pen hole
kx = X + 560
rect(kx - 10, pcb_y - 14, 20, 14, "#333"); rect(kx - 4, pcb_y - 20, 8, 6, "#999")
lab(kx + 16, pcb_y - 4, "KEY0 (tact switch)")
rect(kx - 4, lid_y - 1, 8, 14, "#fff", "none"); line(kx - 4, lid_y, kx - 4, lid_y + 12, "#6aa5c7", 1); line(kx + 4, lid_y, kx + 4, lid_y + 12, "#6aa5c7", 1)
lab(kx + 10, lid_y - 30, "pen hole over KEY0 (optional)")
# dimension: gap = standoff height = encoder body height
dim(X + 20, lid_y + 12, pcb_y, "h")
text(X, pcb_y + 64, "h = standoff height = encoder body height (PCB to the start of the threaded collar).", 13, "start", "bold")
text(X, pcb_y + 82, "Measure it on the module; EC11 bodies are usually 7-12 mm, so HC-13 is the likely size. The screen sits h behind the clear lid.", 12)
text(X, pcb_y + 100, "Tape bases stick to the inside of the lid. Once the encoder nut is tight it carries the weight; the standoffs stop the module from turning.", 12)
lab(X + 70, pcb_y + 36, "snap-in standoff (HC-13)", "#1e5aa8", "middle")

# ================================================================ right: whole box
X2, Y2 = 860, 70
text(X2, 40, "B. Whole box (side view, not to scale)", 17, "start", "bold")
bx, by, bw, bh = X2 + 40, Y2 + 90, 560, 400
rect(bx, by, bw, 12, LID, "#6aa5c7")                         # lid
rect(bx, by + 12, 14, bh, WALL); rect(bx + bw - 14, by + 12, 14, bh, WALL); rect(bx, by + bh, bw, 14, WALL)
lab(bx + bw + 20, by + 10, "clear lid")
lab(bx + bw + 20, by + bh + 12, "box bottom")
# lid-mounted TFT module (compressed version of A)
for sx in (bx + 120, bx + 400): standoff(sx, by + 12, 60, down=True)
rect(bx + 100, by + 12 + 5 + 60, 340, 8, PCB, "#1b4d1e")
rect(bx + 150, by + 12 + 5 + 60 - 16, 180, 16, GLASS)
rect(bx + 350, by + 12 + 5 + 60 - 60, 36, 60, "#555")
rect(bx + 362, by - 60, 12, 72 + 5, "#888", "#444"); rect(bx + 352, by - 8, 32, 8, "#bbb", "#555"); rect(bx + 348, by - 80, 40, 22, "#222", "#000", 1, 4)
lab(bx + 40, by + 60, "TFT + encoder on the lid")
# bottom: perfboard on HC-6, DevKit on female headers
fy = by + bh
for sx in (bx + 100, bx + 480): standoff(sx, fy, 30, down=False)
pb_y = fy - 5 - 30 - 10
rect(bx + 60, pb_y, 480, 10, "#d9c58a")
lab(bx + 120, fy - 10, "perfboard on HC-6", "#1e5aa8")
for hx in (bx + 200, bx + 360):
    rect(hx - 8, pb_y - 26, 16, 26, HDR); rect(hx - 1, pb_y - 26 - 30, 2, 30, PIN, "#8a6d00", 0.6)
rect(bx + 170, pb_y - 26 - 30 - 8, 220, 8, "#1f2a44", "#0d1526")
rect(bx + 250, pb_y - 26 - 30 - 8 - 16, 60, 16, "#8c8c8c", "#555")
lab(bx + 400, pb_y - 50, "DevKit on female headers")
# perfboard parts: bias divider + buzzer module on its own standoff
rect(bx + 90, pb_y - 22, 60, 22, "#444"); lab(bx + 90, pb_y - 28, "bias circuit", "#1e5aa8")
standoff(bx + 560, fy, 30, down=False); rect(bx + 540, pb_y, 40, 10, "#1f5fa8"); add(f'<circle cx="{bx + 560}" cy="{pb_y - 12}" r="11" fill="#111"/>'); lab(bx + 500, pb_y - 30, "buzzer", "#1e5aa8", "end")
# jacks on the left wall, USB-C plate on the right wall
for i in range(4):
    jy = by + 150 + i * 42
    rect(bx - 22, jy, 22, 18, "#222", "#000", 1, 3); rect(bx + 14, jy + 2, 30, 14, "#222"); rect(bx + 16, jy - 2, 6, 22, "#bbb", "#555")
    line(bx + 44, jy + 9, bx + 100, pb_y - 2, "#2e9e4f" if i == 0 else "#f9c80e", 1.2)
lab(bx - 30, by + 140, "4x 3.5 mm panel jacks", "#1e5aa8", "end")
lab(bx - 30, by + 158, "(clamps plug in from outside)", "#1e5aa8", "end")
uy = by + 200
rect(bx + bw - 14 - 8, uy - 20, 8, 60, "#333"); rect(bx + bw - 14, uy, 26, 16, "#555")
rect(bx + bw - 22 - 90, uy + 3, 90, 9, "#222", "#000", 1, 4)
line(bx + bw - 112, uy + 8, bx + 300, pb_y - 26 - 30 - 8, "#222", 2)
lab(bx + bw + 20, uy + 12, "USB-C panel mount")
lab(bx + bw + 20, uy + 28, "pigtail to the DevKit's USB port")
text(bx + bw / 2, by + bh + 44, "all the heavy wiring is at the bottom; only the display and encoder are on the lid", 12, "middle", "normal", "#555")

out = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="#ffffff"/>' + "".join(svg) + "</svg>"
open(OUT, "w").write(out); print("wrote", OUT, W, H)
