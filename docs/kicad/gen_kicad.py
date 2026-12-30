# Generates a KiCad 8 board (esp32-amps-meter.kicad_pcb) from the perfboard placement and
# wiring data: same 2.54 mm grid, same positions, full netlist, buses as copper, and a small
# two-layer grid router for the wires. Usage: python3 -I gen_kicad.py
import sys, io, os, contextlib, uuid, heapq, math
here = os.path.dirname(os.path.abspath(__file__))
ns = {}
sys.argv = ["x", os.devnull]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(os.path.join(here, "..", "img", "draw_perfboard_wiring.py")).read(), ns)
W, BUSES, BRIDGES, DK = ns["W"], ns["BUSES"], ns["BRIDGES"], ns["DK"]
COLS, ROWS, P = 34, 28, 2.54
BW, BD = (COLS + 1) * P, (ROWS + 1) * P                     # board outline (mm)
X = lambda c: round(c * P, 2)
Y = lambda r: round(r * P, 2)
U = lambda: str(uuid.uuid4())

# ---------------------------------------------------------------- parts (ref, value, pads as hole list)
parts = []   # (ref, value, kind, [(col,row,padname), ...])
def header(ref, c, r, n, names=None):
    parts.append((ref, f"1x{n} female header", "hdr", [(c + i, r, names[i] if names else str(i + 1)) for i in range(n)]))
header("J_DK1", 4, 3, 22, ["3V3", "3V3b", "RST", "IO4", "IO5", "IO6", "IO7", "IO15", "IO16", "IO17", "IO18", "IO8", "IO3", "IO46", "IO9", "IO10", "IO11", "IO12", "IO13", "IO14", "5V", "GND"])
header("J_DK2", 4, 12, 22, ["GND", "TX", "RX", "IO1", "IO2", "IO42", "IO41", "IO40", "IO39", "IO38", "IO37", "IO36", "IO35", "IO0", "IO45", "IO48", "IO47", "IO21", "IO20", "IO19", "GNDb", "GNDc"])
header("J_SHT41", 23, 18, 4, ["3V3", "GND", "SDA", "SCL"]); header("J_RTC", 28, 18, 4, ["3V3", "GND", "SDA", "SCL"])
header("J_SD", 23, 22, 6, ["3V3", "GND", "CS", "SCK", "MOSI", "MISO"]); header("J_BUZ", 30, 22, 3, ["3V3", "GND", "IO"])
header("J_TFT", 22, 27, 12, ["VDD", "GND", "SCL", "SDA", "CS", "DC", "RES", "BLK", "TRA", "TRB", "PSH", "K0"])
for k, c in enumerate([14, 16, 18, 20]): parts.append((f"J{k+1}", "clamp %d (KF128 2p)" % (k + 1), "term", [(c, 27, "TIP"), (c + 1, 27, "SLV")]))
parts.append(("R1", "10k", "res", [(12, 15, "1"), (12, 20, "2")])); parts.append(("R2", "10k", "res", [(12, 22, "1"), (12, 26, "2")]))
parts.append(("C1", "100uF", "cap", [(16, 20, "+"), (17, 20, "-")]))
parts.append(("C6", "10000uF 10V", "capbig", [(4, 18, "+"), (7, 18, "-")])); parts.append(("C7", "10000uF 10V", "capbig", [(4, 25, "+"), (7, 25, "-")]))
parts.append(("R8", "10k", "res", [(10, 17, "1"), (10, 20, "2")])); parts.append(("R9", "10k", "res", [(10, 21, "1"), (10, 24, "2")]))
for k, c in enumerate([14, 16, 18, 20]):
    parts.append((f"R{k+4}", "1k", "res", [(c, 25, "1"), (c, 23, "2")]))
    parts.append((f"C{k+2}", "100nF", "cap", [(c, 22, "1"), (c + 1, 22, "2")]))

# ---------------------------------------------------------------- nets: union-find over hole positions
parent = {}
def find(h):
    parent.setdefault(h, h)
    while parent[h] != h: parent[h] = parent[parent[h]]; h = parent[h]
    return h
def union(a, b): parent[find(a)] = find(b)
busHoles = {}   # bus name -> list of holes it passes
for name, a, b, c in BUSES:
    holes = [(cc, a[1]) for cc in range(min(a[0], b[0]), max(a[0], b[0]) + 1)]
    busHoles[name] = holes
    for h in holes[1:]: union(holes[0], h)
for net, a, ha, b, hb, c in W: union(tuple(ha), tuple(hb))
for n, a, b in BRIDGES: union(tuple(a), tuple(b))
padNet = {}
for ref, val, kind, pads in parts:
    for c, r, nm in pads: padNet[(c, r)] = find((c, r))
# net names: DevKit pin names win, then bus names, then wire net labels
rootName = {}
dkName = {("T:" if k.startswith("T:") else "B:") + k[2:]: v for k, v in DK.items()}
pref = {"3V3": "3V3", "GND": "GND", "5V": "5V"}
for ref, val, kind, pads in parts:
    if ref.startswith("J_DK"):
        for c, r, nm in pads:
            root = find((c, r)); base = nm.rstrip("bc")
            name = pref.get(base, base.replace("IO", "GPIO"))
            if root not in rootName or name in ("3V3", "GND", "5V"): rootName[root] = name
for name, holes in busHoles.items():
    root = find(holes[0]); rootName.setdefault(root, {"3V3 bus": "3V3", "GND bus": "GND", "mid-rail bus": "MIDRAIL", "5 V bus": "5V"}[name])
for net, a, ha, b, hb, c in W: rootName.setdefault(find(tuple(ha)), net.replace(" ", "_"))
netIds = {}; netList = []
for root, name in sorted(rootName.items(), key=lambda kv: kv[1]):
    if name not in netIds: netIds[name] = len(netIds) + 1; netList.append(name)
def netOf(h):
    root = find(h)
    return netIds.get(rootName.get(root, ""), 0), rootName.get(root, "")

# ---------------------------------------------------------------- router: 1.27 mm grid, two layers
G = 2  # grid cells per hole pitch (1.27 mm cells)
GW, GH = (COLS + 1) * G, (ROWS + 1) * G
cell = lambda c, r: (c * G, r * G)
occ = {0: {}, 1: {}}            # layer -> {(gx,gy): netId}; pads block both layers
for (c, r), root in padNet.items():
    nid, _ = netOf((c, r))
    for L in (0, 1): occ[L][cell(c, r)] = nid
# mounting holes (no net) at the four corner holes
for c, r in [(1, 1), (COLS, 1), (1, ROWS), (COLS, ROWS)]:
    for L in (0, 1):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1): occ[L][(c * G + dx, r * G + dy)] = -1
noVia = set()
for (c, r) in padNet:
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1): noVia.add((c * G + dx, r * G + dy))
segments, vias = [], []
LAYER = {0: "B.Cu", 1: "F.Cu"}
def addSeg(a, b, L, nid): segments.append((a, b, L, nid))
# buses as straight copper on B.Cu, occupying their cells
for name, a, b, c in BUSES:
    nid = netIds[rootName[find(busHoles[name][0])]]
    for cc in range(min(a[0], b[0]) * G, max(a[0], b[0]) * G + 1): occ[0][(cc, a[1] * G)] = nid
    addSeg(cell(*a), cell(*b), 0, nid)
for n, a, b in BRIDGES:
    nid, _ = netOf(tuple(a)); addSeg(cell(*a), cell(*b), 0, nid)
    for cc in range(min(a[0], b[0]) * G, max(a[0], b[0]) * G + 1):
        for rr in range(min(a[1], b[1]) * G, max(a[1], b[1]) * G + 1): occ[0][(cc, rr)] = nid

def route(src, dst, nid):
    """A* on (gx, gy, layer). Cells of other nets block; own-net cells are free."""
    def free(L, p): v = occ[L].get(p); return v is None or v == nid
    start = (src[0], src[1], 0); goal = set([(dst[0], dst[1], 0), (dst[0], dst[1], 1)])
    h = lambda s: abs(s[0] - dst[0]) + abs(s[1] - dst[1])
    pq = [(h(start), 0, start, None)]; best = {start: 0}; prev = {}
    while pq:
        f, g, s, came = heapq.heappop(pq)
        if s in goal: break
        x, y, L = s
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if nx < 1 or ny < 1 or nx >= GW or ny >= GH: continue
            n2 = (nx, ny, L)
            if not free(L, (nx, ny)): continue
            turn = 1 if came and (dx, dy) != came else 0
            ng = g + 1 + turn
            if ng < best.get(n2, 1e9): best[n2] = ng; prev[n2] = (s, (dx, dy)); heapq.heappush(pq, (ng + h(n2), ng, n2, (dx, dy)))
        n2 = (x, y, 1 - L)   # via: both layers must be free here
        if (x, y) not in noVia and free(0, (x, y)) and free(1, (x, y)):
            ng = g + 8
            if ng < best.get(n2, 1e9): best[n2] = ng; prev[n2] = (s, None); heapq.heappush(pq, (ng + h(n2), ng, n2, None))
    end = next((s for s in goal if s in best), None)
    if end is None: return False
    path = [end]
    while path[-1] != start: path.append(prev[path[-1]][0])
    path.reverse()
    # emit segments and vias, mark occupancy
    for i in range(1, len(path)):
        (x1, y1, L1), (x2, y2, L2) = path[i - 1], path[i]
        if L1 != L2: vias.append(((x1, y1), nid)); occ[0][(x1, y1)] = nid; occ[1][(x1, y1)] = nid
        else: addSeg((x1, y1), (x2, y2), L1, nid); occ[L1][(x2, y2)] = nid; occ[L1][(x1, y1)] = nid
    return True

wires = [(net, tuple(ha), tuple(hb)) for net, a, ha, b, hb, c in W]
# order: short local wires (<= 6 holes) first, then the long ones longest-first; if anything
# is left unrouted, retry with the failed wires moved to the front (a few rounds)
def order(ws, front=()):
    ln = lambda w: abs(w[1][0] - w[2][0]) + abs(w[1][1] - w[2][1])
    key = lambda w: (0 if w in front else (1 if ln(w) <= 6 else 2), -ln(w))
    return sorted(ws, key=key)
import copy
baseOcc = copy.deepcopy(occ); baseSeg = list(segments); baseVia = list(vias)
front = (); best = None
for attempt in range(6):
    occ = copy.deepcopy(baseOcc); segments = list(baseSeg); vias = list(baseVia)
    failed = []
    for net, ha, hb in order(wires, front):
        nid, _ = netOf(ha)
        if nid == 0: nid, _ = netOf(hb)
        if not route(cell(*ha), cell(*hb), nid): failed.append((net, ha, hb))
    if best is None or len(failed) < len(best[0]): best = (failed, segments, vias)
    if not failed: break
    front = tuple(failed) + tuple(front)
unrouted, segments, vias = best
wires_done = True

# merge collinear segments
def merge(segs):
    out = []
    for a, b, L, nid in sorted(segs, key=lambda s: (s[2], s[3], s[0], s[1])):
        if out:
            pa, pb, pL, pn = out[-1]
            if pL == L and pn == nid and pb == a and ((pa[0] == a[0] == b[0]) or (pa[1] == a[1] == b[1])):
                out[-1] = (pa, b, L, nid); continue
        out.append((a, b, L, nid))
    return out
segments = merge(segments)

# ---------------------------------------------------------------- write the board
mm = lambda g: round(g * P / G, 3)
o = []
o.append('(kicad_pcb (version 20240108) (generator "pcbnew") (generator_version "8.0")')
o.append('  (general (thickness 1.6) (legacy_teardrops no))')
o.append('  (paper "A4")')
o.append('  (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (48 "B.Fab" user) (49 "F.Fab" user))')
o.append('  (setup (pad_to_mask_clearance 0) (allow_soldermask_bridges_in_footprints no))')
o.append('  (net 0 "")')
for i, n in enumerate(netList, 1): o.append(f'  (net {i} "{n}")')
def prop(name, val, x, y, layer, hide=False):
    return f'    (property "{name}" "{val}" (at {x} {y} 0) (layer "{layer}") {"(hide yes) " if hide else ""}(uuid "{U()}") (effects (font (size 1 1) (thickness 0.15))))'
for ref, val, kind, pads in parts:
    c0, r0 = pads[0][0], pads[0][1]
    o.append(f'  (footprint "amps:{kind}_{len(pads)}" (layer "F.Cu") (uuid "{U()}") (at {X(c0)} {Y(r0)} 0)')
    o.append(prop("Reference", ref, 0, -2.2, "F.SilkS")); o.append(prop("Value", val, 0, 2.2, "F.Fab"))
    o.append(prop("Footprint", f"amps:{kind}_{len(pads)}", 0, 0, "F.Fab", True)); o.append(prop("Datasheet", "", 0, 0, "F.Fab", True)); o.append(prop("Description", "", 0, 0, "F.Fab", True))
    o.append('    (attr through_hole)')
    xs = [round(X(c) - X(c0), 2) for c, r, n in pads]; ys = [round(Y(r) - Y(r0), 2) for c, r, n in pads]
    if kind == "capbig":
        o.append(f'    (fp_circle (center {round(sum(xs)/2,3)} 0) (end {round(sum(xs)/2 + 8,3)} 0) (stroke (width 0.12) (type default)) (fill none) (layer "F.SilkS") (uuid "{U()}"))')
    else:
        o.append(f'    (fp_rect (start {min(xs)-1.3} {min(ys)-1.3}) (end {max(xs)+1.3} {max(ys)+1.3}) (stroke (width 0.12) (type default)) (fill none) (layer "F.SilkS") (uuid "{U()}"))')
    for i, (c, r, nm) in enumerate(pads):
        nid, nname = netOf((c, r))
        shape = "rect" if (i == 0 and kind in ("hdr", "term")) or nm == "+" else "circle"
        netpart = f' (net {nid} "{nname}")' if nid else ""
        o.append(f'    (pad "{nm}" thru_hole {shape} (at {round(X(c)-X(c0), 2)} {round(Y(r)-Y(r0), 2)}) (size 1.6 1.6) (drill 0.9) (layers "*.Cu" "*.Mask") (remove_unused_layers no){netpart} (uuid "{U()}"))')
    o.append('  )')
# mounting holes
for c, r in [(1, 1), (COLS, 1), (1, ROWS), (COLS, ROWS)]:
    o.append(f'  (footprint "amps:mount_3mm" (layer "F.Cu") (uuid "{U()}") (at {X(c)} {Y(r)} 0)')
    o.append(prop("Reference", "H", 0, -2.5, "F.SilkS", True)); o.append(prop("Value", "M3", 0, 2.5, "F.Fab", True))
    o.append(prop("Footprint", "amps:mount_3mm", 0, 0, "F.Fab", True)); o.append(prop("Datasheet", "", 0, 0, "F.Fab", True)); o.append(prop("Description", "", 0, 0, "F.Fab", True))
    o.append(f'    (attr through_hole exclude_from_bom) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") (uuid "{U()}"))')
    o.append('  )')
o.append(f'  (gr_rect (start 0 0) (end {round(BW,3)} {round(BD,3)}) (stroke (width 0.1) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{U()}"))')
o.append(f'  (gr_text "esp32-amps-meter main node" (at {round(BW/2,3)} {round(BD-1.2,3)} 0) (layer "F.SilkS") (uuid "{U()}") (effects (font (size 1.2 1.2) (thickness 0.2))))')
for a, b, L, nid in segments:
    o.append(f'  (segment (start {mm(a[0])} {mm(a[1])}) (end {mm(b[0])} {mm(b[1])}) (width 0.4) (layer "{LAYER[L]}") (net {nid}) (uuid "{U()}"))')
for (x, y), nid in vias:
    o.append(f'  (via (at {mm(x)} {mm(y)}) (size 0.7) (drill 0.3) (layers "F.Cu" "B.Cu") (net {nid}) (uuid "{U()}"))')
o.append('  (embedded_fonts no)')
o.append(')')
out = os.path.join(here, "esp32-amps-meter.kicad_pcb")
open(out, "w").write("\n".join(o) + "\n")
pro = os.path.join(here, "esp32-amps-meter.kicad_pro")
if not os.path.exists(pro): open(pro, "w").write('{\n  "board": { "design_settings": { "rules": { "min_clearance": 0.2, "min_track_width": 0.3, "min_via_diameter": 0.6 } } },\n  "meta": { "filename": "esp32-amps-meter.kicad_pro", "version": 1 }\n}\n')
print(f"wrote {out}: {len(parts)} footprints, {len(netList)} nets, {len(segments)} track segments, {len(vias)} vias, {len(wires) - len(unrouted)}/{len(wires)} wires routed")
for u in unrouted: print("  UNROUTED:", u)
txt = open(out).read(); print("paren balance:", txt.count("(") - txt.count(")"))
# preview SVG: pads, both copper layers, vias
sv = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{BW*8}" height="{BD*8}" viewBox="0 0 {BW} {BD}"><rect width="100%" height="100%" fill="#1b5e20"/>']
for a, b, L, nid in segments:
    sv.append(f'<line x1="{mm(a[0])}" y1="{mm(a[1])}" x2="{mm(b[0])}" y2="{mm(b[1])}" stroke="{"#4fc3f7" if L == 0 else "#ef5350"}" stroke-width="0.4" stroke-linecap="round" opacity="0.9"/>')
for ref, val, kind, pads in parts:
    for c, r, nm in pads: sv.append(f'<circle cx="{X(c)}" cy="{Y(r)}" r="0.8" fill="#ffd54f" stroke="#333" stroke-width="0.1"/>')
    sv.append(f'<text x="{X(pads[0][0])}" y="{Y(pads[0][1]) - 1.4}" font-size="1.3" fill="#fff" font-family="Helvetica">{ref}</text>')
for (x, y), nid in vias: sv.append(f'<circle cx="{mm(x)}" cy="{mm(y)}" r="0.35" fill="#fff" stroke="#333" stroke-width="0.1"/>')
sv.append('<text x="2" y="2.5" font-size="1.6" fill="#fff" font-family="Helvetica">blue = B.Cu (underside, mirrored here to the top view), red = F.Cu, white = vias</text></svg>')
open(os.path.join(here, "preview.svg"), "w").write("".join(sv))
