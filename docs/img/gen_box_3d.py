# Builds docs/box-3d.html: a Three.js model of the main node inside its enclosure (175 x 125 x 75 mm
# junction box, clear lid) showing where everything goes: the 15 x 9 cm perfboard cut to 14 x 9 with
# the existing 34 x 28 layout at its left end and the modules plugged into its spare right end, the
# TFT in the lid, the USB-C and 3.5 mm jack penetrations, the cables, and the antenna keep-out.
# All dimensions in mm, box coordinates: x to the right and y downwards as seen by someone looking
# at the lid, z out of the back wall. Usage: python3 -I gen_box_3d.py ../box-3d.html
import sys, json, os
OUT_HTML = sys.argv[1]

P = 2.54
box = {"W": 175, "H": 125, "D": 75, "wall": 2, "lid": 25, "column": 20}      # outer size, wall, lid depth, corner column
# Perfboard: 15 x 9 cm, 54 x 33 holes, cut to 140 mm (the 10 mm strip of long pads on the antenna side
# goes), centred in the box, 6 x 6 mm corner notches for the screw columns, on 6 mm standoffs.
board = {"W": 140, "H": 75, "x": 17.5, "y": 25, "z": 8, "cols": 54, "rows": 28, "hole0": [2.0, 3.2], "notch": 0}
# The 34 x 28 wiring design sits at physical columns 1-34; the board is cut to 28 rows, so design = physical.
ROW0 = 0
def hole(c, r):   # physical hole -> box x, y
    return [board["x"] + board["hole0"][0] + (c - 1) * P, board["y"] + board["hole0"][1] + (r - 1) * P]
def dh(c, r): return hole(c, r + ROW0)   # design hole -> box x, y

layout = {
  "devkit": {"pins": [[4, 3], [25, 12]], "pcb": [69, 25.4]},            # design cols 4-25, rows 3-12
  "caps": [["C6", 4, 18, 7, 18], ["C7", 4, 25, 7, 25]],                   # design holes of the legs
  "terminals": [[14, 27], [16, 27], [18, 27], [20, 27]],                  # J1-J4 first pad (design)
  "tftHeader": [22, 27, 12],                                              # J_TFT (design)
  # modules plug into 1xN female headers soldered in the spare area (physical holes). "stand" = the
  # module PCB stands vertically in its header, plate along x; "flat" = lies on the board.
  "modules": [
    {"id": "sd",     "name": "SD reader",  "pins": 6, "size": [22, 24], "hdr": [43, 19], "stand": True,  "color": "#1f5fa8"},
    {"id": "rtc",    "name": "DS3231",     "pins": 4, "size": [38, 22], "hdr": [42, 27], "stand": True,  "color": "#1f5fa8"},
    {"id": "sht41",  "name": "SHT41",      "pins": 4, "size": [13, 11], "hdr": [50, 22], "stand": True,  "color": "#2e7d32"},
    {"id": "buzzer", "name": "Buzzer",     "pins": 3, "size": [18, 30], "hdr": [46, 3],  "stand": False, "color": "#1f5fa8"},
  ],
  "tft": {"size": [58, 64], "center": [87.5, 56], "standoff": 8, "knob": [9, 22], "key0": [-8.5, 22], "pins": [26, -24]},   # in the lid, screen out; pins down the right edge
  "usbc": {"wall": "left", "y": 90, "z": 30, "plate": [24, 12]},
  "jacks": [{"x": 55 + 15 * i, "z": 30} for i in range(4)],              # bottom wall, PJ-392A
}
data = json.dumps({"box": box, "board": board, "layout": layout, "P": P, "ROW0": ROW0,
                   "dk": {"x0": dh(4, 3)[0], "x1": dh(25, 12)[0], "y0": dh(4, 3)[1], "y1": dh(25, 12)[1]},
                   "caps": [[n, dh(c1, r1), dh(c2, r2)] for n, c1, r1, c2, r2 in layout["caps"]],
                   "terminals": [dh(c, r) for c, r in layout["terminals"]],
                   "tftHeader": [dh(layout["tftHeader"][0], layout["tftHeader"][1]), layout["tftHeader"][2]],
                   "modules": [dict(m, at=hole(*m["hdr"])) for m in layout["modules"]]})

html = r"""<title>Box layout 3D</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap">
<style>
:root { --bg:#f6f4ee; --fg:#1d1b16; --muted:#6b665b; --panel:#fffdf7; --line:#d9d3c3; --accent:#1e5aa8; --scene:#e9e5d8;
  --display:"Source Sans 3", "Helvetica Neue", Arial, sans-serif; --mono:"JetBrains Mono", Menlo, Consolas, monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#15140f; --fg:#ece8dc; --muted:#a39d8e; --panel:#1f1d16; --line:#3a372c; --accent:#7fb0ff; --scene:#23211a; color-scheme:dark } }
:root[data-theme="dark"] { --bg:#15140f; --fg:#ece8dc; --muted:#a39d8e; --panel:#1f1d16; --line:#3a372c; --accent:#7fb0ff; --scene:#23211a; color-scheme:dark }
html, body { height:100% } body { margin:0; background:var(--bg); color:var(--fg); font-family:var(--display); font-size:14px; line-height:1.4;
  padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); padding-block:12px 16px; box-sizing:border-box; display:flex; flex-direction:column; gap:10px }
h1 { font-size:20px; margin:0 } .sub { color:var(--muted); margin:0; max-width:90ch }
.wrap { display:grid; grid-template-columns:240px minmax(0,1fr); gap:14px; flex:1; min-height:0 } @media (max-width:860px) { .wrap { grid-template-columns:1fr; grid-template-rows:auto minmax(340px,1fr) } }
.rail { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:10px; overflow:auto; min-width:0 }
.rail h2 { font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin:10px 0 6px } .rail h2:first-child { margin-top:0 }
label.t { display:flex; align-items:center; gap:8px; padding:3px 0; cursor:pointer } label.t input { margin:0 } .sw { width:14px; height:14px; border-radius:3px; border:1px solid var(--line); flex:none }
.btns { display:flex; flex-wrap:wrap; gap:6px } button { font:inherit; font-size:13px; padding:5px 9px; border-radius:6px; border:1px solid var(--line); background:var(--panel); color:var(--fg); cursor:pointer }
button[aria-pressed="true"] { background:var(--accent); color:var(--bg); border-color:var(--accent) } button:focus-visible, input:focus-visible { outline:2px solid var(--accent); outline-offset:2px }
.stage { position:relative; min-height:380px; background:var(--scene); border:1px solid var(--line); border-radius:8px; overflow:hidden } canvas { display:block; width:100%; height:100%; touch-action:none }
.hint { position:absolute; left:10px; bottom:8px; font-family:var(--mono); font-size:11px; color:var(--muted); pointer-events:none }
.notes { font-size:13px; color:var(--muted); margin:8px 0 0; padding-left:18px } .notes li { margin:2px 0 }
</style>
<h1>Box layout 3D</h1>
<p class="sub">The main node in its 175 x 125 x 75 mm junction box, seen from the front (the clear lid). Power comes in on the left, the clamp cables from below. Drag to orbit, wheel or pinch to zoom, right-drag or shift-drag to pan. Tick things off to see what is under them.</p>
<div class="wrap">
  <div class="rail">
    <h2>View</h2><div class="btns"><button id="v-iso" aria-pressed="true">Iso</button><button id="v-front">Front</button><button id="v-left">Left</button><button id="v-bottom">Bottom</button><button id="v-inside">Inside</button></div>
    <h2>Enclosure</h2>
    <label class="t"><input type="checkbox" data-g="base" checked><span class="sw" style="background:#c8c8c4"></span>Box (base and corner columns)</label>
    <label class="t"><input type="checkbox" data-g="lid" checked><span class="sw" style="background:#cfe3ef"></span>Clear lid</label>
    <label class="t"><input type="checkbox" data-g="keepout" checked><span class="sw" style="background:#e57373"></span>Antenna keep-out</label>
    <h2>Board</h2>
    <label class="t"><input type="checkbox" data-g="board" checked><span class="sw" style="background:#d9c58a"></span>Perfboard (cut to 14 x 7.5 cm)</label>
    <label class="t"><input type="checkbox" data-g="devkit" checked><span class="sw" style="background:#1f2a44"></span>DevKit</label>
    <label class="t"><input type="checkbox" data-g="passives" checked><span class="sw" style="background:#1f3a8a"></span>Hold-up capacitors, terminals, headers</label>
    <h2>Modules</h2>
    <label class="t"><input type="checkbox" data-g="sd" checked><span class="sw" style="background:#1f5fa8"></span>SD reader</label>
    <label class="t"><input type="checkbox" data-g="rtc" checked><span class="sw" style="background:#1f5fa8"></span>DS3231</label>
    <label class="t"><input type="checkbox" data-g="sht41" checked><span class="sw" style="background:#2e7d32"></span>SHT41</label>
    <label class="t"><input type="checkbox" data-g="buzzer" checked><span class="sw" style="background:#1f5fa8"></span>Buzzer</label>
    <label class="t"><input type="checkbox" data-g="tft" checked><span class="sw" style="background:#2e7d32"></span>TFT + encoder (in the lid)</label>
    <h2>Penetrations and cables</h2>
    <label class="t"><input type="checkbox" data-g="usb" checked><span class="sw" style="background:#555"></span>USB-C panel port + cable</label>
    <label class="t"><input type="checkbox" data-g="jacks" checked><span class="sw" style="background:#333"></span>3.5 mm jacks + leads</label>
    <label class="t"><input type="checkbox" data-g="ribbon" checked><span class="sw" style="background:#d81b60"></span>TFT ribbon</label>
    <label class="t"><input type="checkbox" data-g="labels" checked><span class="sw" style="background:#fff"></span>Labels</label>
    <h2>Notes</h2>
    <ul class="notes">
      <li>Board cut to 140 x 75 mm (54 x 28 holes): the strip of long pads on the antenna side and the last five rows go. It then clears the screw columns with no notches.</li>
      <li>Wiring design unchanged at columns 1-34. Modules plug into female headers in columns 36-54 instead of hanging on leads.</li>
      <li>Nothing metal within 2 cm of the antenna end: USB port low on the left wall, TFT centred, capacitors below the DevKit.</li>
      <li>USB-C extension needs 30 cm: it runs along the bottom wall and comes up behind the DevKit's USB port.</li>
    </ul>
  </div>
  <div class="stage"><canvas id="c" aria-label="3D model of the enclosure layout"></canvas><div class="hint">drag: orbit · wheel: zoom · right-drag / shift-drag: pan</div></div>
</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script>
const D = __DATA__; const B = D.box, BD = D.board, P = D.P;
// box coords (x right, y down, z out of the back) -> three (X right, Y up = z, Z = y)
const X = x => x - B.W / 2, Z = y => y - B.H / 2;
const canvas = document.getElementById("c"), stage = canvas.parentElement;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true }); renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(38, 1, 1, 3000);
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7a55, 0.9));
const sun = new THREE.DirectionalLight(0xffffff, 0.7); sun.position.set(80, 180, 90); scene.add(sun);
const sun2 = new THREE.DirectionalLight(0xffffff, 0.3); sun2.position.set(-90, -80, -60); scene.add(sun2);
const groups = {}; const G = n => groups[n] || (groups[n] = (() => { const g = new THREE.Group(); scene.add(g); return g; })());
const mat = (hex, extra) => new THREE.MeshStandardMaterial(Object.assign({ color: hex, roughness: .7, metalness: .05 }, extra || {}));
// a box by its box-space extents: x0..x1, y0..y1, z0..z1
const slab = (x0, x1, y0, y1, z0, z1, m, g) => { const mesh = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, z1 - z0, y1 - y0), m); mesh.position.set(X((x0 + x1) / 2), (z0 + z1) / 2, Z((y0 + y1) / 2)); G(g).add(mesh); return mesh; };
const cyl = (x, y, z0, z1, r, m, g, axis) => { const mesh = new THREE.Mesh(new THREE.CylinderGeometry(r, r, z1 - z0, 28), m); mesh.position.set(X(x), (z0 + z1) / 2, Z(y)); if (axis === "y") { mesh.rotation.x = Math.PI / 2; } if (axis === "x") { mesh.rotation.z = Math.PI / 2; } G(g).add(mesh); return mesh; };
function tube(points, radius, m, g) { const curve = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(X(p[0]), p[2], Z(p[1])))); G(g).add(new THREE.Mesh(new THREE.TubeGeometry(curve, Math.max(12, points.length * 8), radius, 8, false), m)); }
const grey = mat(0xc8c8c4), dark = mat(0x2b2b2b), gold = mat(0xd4af37, { metalness: .6, roughness: .35 }), black = mat(0x1a1a1a), pcbBlue = mat(0x1f5fa8), pcbGreen = mat(0x2e7d32);
// ---- the box: back wall, four side walls, four corner columns (base), clear lid as a shell
const w = B.wall, baseTop = B.D - B.lid;
slab(0, B.W, 0, B.H, 0, w, grey, "base");
slab(0, B.W, 0, w, 0, baseTop, grey, "base"); slab(0, B.W, B.H - w, B.H, 0, baseTop, grey, "base");
slab(0, w, 0, B.H, 0, baseTop, grey, "base"); slab(B.W - w, B.W, 0, B.H, 0, baseTop, grey, "base");
for (const [cx, cy] of [[w, w], [B.W - w - B.column, w], [w, B.H - w - B.column], [B.W - w - B.column, B.H - w - B.column]]) {
  slab(cx, cx + B.column, cy, cy + B.column, w, baseTop, mat(0xbdbdb8), "base");
  cyl(cx + B.column / 2, cy + B.column / 2, baseTop, B.D + 1, 2, mat(0xe0e0dc), "base");   // the long plastic screw
}
const clear = new THREE.MeshStandardMaterial({ color: 0xbfe0f0, transparent: true, opacity: 0.22, roughness: .15, side: THREE.DoubleSide });
slab(0, B.W, 0, B.H, B.D - w, B.D, clear, "lid");
slab(0, B.W, 0, w, baseTop, B.D - w, clear, "lid"); slab(0, B.W, B.H - w, B.H, baseTop, B.D - w, clear, "lid");
slab(0, w, 0, B.H, baseTop, B.D - w, clear, "lid"); slab(B.W - w, B.W, 0, B.H, baseTop, B.D - w, clear, "lid");
// ---- the perfboard, with its hole grid painted on, corner notches as grey squares
function boardTexture() {
  const s = 8, cv = document.createElement("canvas"); cv.width = BD.W * s; cv.height = BD.H * s; const g = cv.getContext("2d");
  g.fillStyle = "#d9c58a"; g.fillRect(0, 0, cv.width, cv.height);
  for (let c = 1; c <= BD.cols; c++) for (let r = 1; r <= BD.rows; r++) { const x = (BD.hole0[0] + (c - 1) * P) * s, y = (BD.hole0[1] + (r - 1) * P) * s; g.fillStyle = "#3a3020"; g.beginPath(); g.arc(x, y, 0.5 * s, 0, 7); g.fill(); }
  g.fillStyle = "rgba(200,60,60,.25)"; g.fillRect(0, 0, (BD.hole0[0] + 33.5 * P) * s, cv.height);   // wiring design area (columns 1-34), tinted
  g.fillStyle = "#555"; g.font = `${2.2 * s}px monospace`; g.textAlign = "center";
  for (const c of [1, 10, 20, 30, 34, 40, 50, 54]) g.fillText(c, (BD.hole0[0] + (c - 1) * P) * s, 1.8 * s);
  g.font = `600 ${3 * s}px sans-serif`; g.fillStyle = "#6b4a1a"; g.fillText("wiring design: columns 1-34", (BD.hole0[0] + 17 * P) * s, (BD.H - 2) * s); g.fillText("modules: columns 36-54", (BD.hole0[0] + 45 * P) * s, (BD.H - 2) * s);
  return new THREE.CanvasTexture(cv);
}
{ const mats = [mat(0xb9b5a3), mat(0xb9b5a3), new THREE.MeshStandardMaterial({ map: boardTexture(), roughness: .8 }), mat(0xc9b878), mat(0xb9b5a3), mat(0xb9b5a3)];
  const b = new THREE.Mesh(new THREE.BoxGeometry(BD.W, 1.6, BD.H), mats); b.position.set(X(BD.x + BD.W / 2), BD.z + 0.8, Z(BD.y + BD.H / 2)); G("board").add(b);
  const n = BD.notch;
  if (n) for (const [nx, ny] of [[BD.x, BD.y], [BD.x + BD.W - n, BD.y], [BD.x, BD.y + BD.H - n], [BD.x + BD.W - n, BD.y + BD.H - n]]) slab(nx, nx + n, ny, ny + n, BD.z - 0.1, BD.z + 1.7, mat(0xbdbdb8), "board");   // notch: shows the column
  for (const [sx, sy] of [[BD.x + 10, BD.y + 10], [BD.x + BD.W - 10, BD.y + 10], [BD.x + 10, BD.y + BD.H - 10], [BD.x + BD.W - 10, BD.y + BD.H - 10]]) cyl(sx, sy, w, BD.z, 2.5, mat(0xeeeeee), "board");   // standoffs
}
const zb = BD.z + 1.6;   // board top
// ---- DevKit on its two female headers (design columns 4-25, rows 3 and 12), antenna end to the left
{ const k = D.dk; const hh = 8.5;
  for (const y of [k.y0, k.y1]) slab(k.x0 - P / 2, k.x1 + P / 2, y - P / 2, y + P / 2, zb, zb + hh, black, "devkit");
  const pcbX0 = k.x0 - 10, pcbX1 = pcbX0 + D.layout.devkit.pcb[0], cy = (k.y0 + k.y1) / 2, pw = D.layout.devkit.pcb[1];
  slab(pcbX0, pcbX1, cy - pw / 2, cy + pw / 2, zb + hh, zb + hh + 1.6, mat(0x1f2a44), "devkit");
  slab(pcbX0 + 6, pcbX0 + 24, cy - pw / 2, cy + pw / 2, zb + hh + 1.6, zb + hh + 4.8, mat(0x8c8c8c, { metalness: .4 }), "devkit");    // WROOM can
  slab(pcbX0, pcbX0 + 6, cy - 9, cy + 9, zb + hh + 1.6, zb + hh + 2.2, mat(0xd4af37), "devkit");                                       // PCB antenna
  for (const yy of [k.y0 + 4, k.y1 - 4]) slab(pcbX1 - 7, pcbX1 + 1.5, yy - 4.5, yy + 4.5, zb + hh + 1.6, zb + hh + 4.9, mat(0x999999, { metalness: .5 }), "devkit");   // the two USB-C ports
  label("ESP32-S3 DevKit (antenna end left)", (pcbX0 + pcbX1) / 2, cy - 6, zb + hh + 12, "devkit");
}
// ---- hold-up capacitors, clamp terminals, TFT header (the rest of the wiring design is in perfboard-3d.html)
for (const [name, a, b] of D.caps) { const cx = (a[0] + b[0]) / 2; cyl(cx, a[1], zb + 1.5, zb + 26.5, 8, mat(0x1f3a8a), "passives"); label(name + " 10000uF", cx, a[1], zb + 30, "passives"); }
for (const [tx, ty] of D.terminals) slab(tx - P / 2, tx + 1.5 * P, ty - 3.5, ty + 3.5, zb, zb + 10, mat(0x2e7d32), "passives");
label("J1-J4 clamp terminals", D.terminals[1][0] + 2, D.terminals[0][1], zb + 14, "passives");
{ const [[hx, hy], n] = D.tftHeader; slab(hx - P / 2, hx + (n - 0.5) * P, hy - P / 2, hy + P / 2, zb, zb + 8.5, black, "passives"); }
// ---- modules plugged into female headers in the spare area
for (const m of D.modules) {
  const [ax, ay] = m.at, n = m.pins, [mw, mh] = m.size, m3 = mat(parseInt(m.color.slice(1), 16));
  slab(ax - P / 2, ax + (n - 0.5) * P, ay - P / 2, ay + P / 2, zb, zb + 8.5, black, m.id);                                   // the female header on the board
  const cx = ax + (n - 1) * P / 2;
  if (m.stand) { slab(cx - mw / 2, cx + mw / 2, ay - 0.8, ay + 0.8, zb + 8.5, zb + 8.5 + mh, m3, m.id); label(m.name, cx, ay, zb + 12 + mh, m.id);
    if (m.id === "sd") slab(cx - 7, cx + 7, ay - 2.5, ay + 0.8, zb + 14, zb + 28, mat(0xaaaaaa, { metalness: .6 }), m.id);
    if (m.id === "rtc") cyl(cx + 6, ay - 3, zb + 12, zb + 30, 6, mat(0x444444), m.id, "y"); }   // CR2032 holder, flat against the module
  else { slab(cx - mw / 2, cx + mw / 2, ay + 2, ay + 2 + mh, zb + 8.5, zb + 10.1, m3, m.id); cyl(cx, ay + 2 + mh / 2 + 3, zb + 10.1, zb + 19, 6, black, m.id); label(m.name, cx, ay + 2 + mh / 2, zb + 24, m.id); }
}
// ---- TFT + encoder module in the lid: PCB on nylon standoffs, screen facing the clear lid, knob through it
{ const t = D.layout.tft, [tw, th] = t.size, [cx, cy] = t.center, zTop = B.D - w, zPcb = zTop - t.standoff;
  slab(cx - tw / 2, cx + tw / 2, cy - th / 2, cy + th / 2, zPcb - 1.6, zPcb, mat(0x1e5aa8), "tft");   // the module is a blue PCB
  slab(cx - 26, cx + 22, cy - 26, cy + 8.5, zPcb, zPcb + 2.5, mat(0x0a1a4a, { roughness: .2, metalness: .3 }), "tft");               // the 2" glass, upper part of the board
  slab(cx - 20, cx + 22, cy - 24, cy + 6, zPcb + 2.5, zPcb + 2.9, mat(0x123a7a, { roughness: .3 }), "tft");                           // active area
  for (const [sx, sy] of [[cx - tw / 2 + 3, cy - th / 2 + 3], [cx + tw / 2 - 3, cy - th / 2 + 3], [cx - tw / 2 + 3, cy + th / 2 - 3], [cx + tw / 2 - 3, cy + th / 2 - 3]]) cyl(sx, sy, zPcb, zTop, 2.2, mat(0xeeeeee), "tft");
  cyl(cx + t.knob[0], cy + t.knob[1], zPcb, B.D + 8, 3, dark, "tft"); cyl(cx + t.knob[0], cy + t.knob[1], B.D + 2, B.D + 10, 7, mat(0x444444), "tft");   // encoder shaft and knob, outside
  slab(cx + t.key0[0] - 6, cx + t.key0[0] + 6, cy + t.key0[1] - 6, cy + t.key0[1] + 6, zPcb, zPcb + 3.5, black, "tft");               // KEY0 (tactile switch), pen hole in the lid above it
  cyl(cx + t.key0[0], cy + t.key0[1], zPcb + 3.5, zTop - 1, 1.8, mat(0x777777), "tft");
  for (let i = 0; i < 12; i++) slab(cx + t.pins[0] - 0.3, cx + t.pins[0] + 0.3, cy + t.pins[1] + i * P - 0.3, cy + t.pins[1] + i * P + 0.3, zPcb - 1.6 - 9, zPcb - 1.6, mat(0xd4af37, { metalness: .6 }), "tft");   // 12 pin tails, right edge, pointing into the box
  label("TFT + encoder, inside the lid, screen out; KEY0 and knob below the screen", cx, cy + th / 2 + 6, zPcb - 6, "tft");
}
// ---- USB-C panel port on the left wall, extension cable to the DevKit's USB port
{ const u = D.layout.usbc, [pw, ph] = u.plate;
  slab(w, w + 1.5, u.y - pw / 2, u.y + pw / 2, u.z - ph / 2, u.z + ph / 2, mat(0x777777, { metalness: .5 }), "usb");   // plate, inside the wall
  slab(-4, w + 1, u.y - 4.5, u.y + 4.5, u.z - 1.8, u.z + 1.8, mat(0x999999, { metalness: .6 }), "usb");             // the port through the wall
  slab(w + 1.5, w + 12, u.y - 3.5, u.y + 3.5, u.z - 2.5, u.z + 2.5, black, "usb");                                    // the extension's male end
  const k = D.dk, portY = k.y1 - 4, portX = k.x0 - 10 + D.layout.devkit.pcb[0], pz = zb + 8.5 + 3.2;
  slab(portX, portX + 20, portY - 4, portY + 4, pz - 3, pz + 3, black, "usb");                                        // the plug in the DevKit's USB port
  tube([[w + 12, u.y, u.z], [14, 104, 16], [32, 113, 12], [112, 113, 12], [120, 92, 14], [122, 62, 17], [116, portY + 4, pz], [portX + 20, portY, pz]], 1.8, mat(0x333333), "usb");
  label("USB-C panel port (power + console), left wall", 8, u.y - 18, u.z + 14, "usb");
  label("USB power in from the left", -14, u.y, u.z + 30, "usb");
}
// ---- the four 3.5 mm jacks on the bottom wall, twisted-pair leads to the screw terminals
{ const jy = B.H - w; let i = 0;
  for (const j of D.layout.jacks) {
    cyl(j.x, B.H - 1, j.z, j.z, 1, dark, "jacks", "y");   // (placeholder, keeps group)
    const nut = new THREE.Mesh(new THREE.CylinderGeometry(4.5, 4.5, 2.5, 6), mat(0x666666, { metalness: .5 })); nut.rotation.x = Math.PI / 2; nut.position.set(X(j.x), j.z, Z(B.H + 1.2)); G("jacks").add(nut);
    const barrel = new THREE.Mesh(new THREE.CylinderGeometry(3, 3, 5, 20), mat(0x555555, { metalness: .5 })); barrel.rotation.x = Math.PI / 2; barrel.position.set(X(j.x), j.z, Z(B.H + 2.5)); G("jacks").add(barrel);
    slab(j.x - 5.5, j.x + 5.5, jy - 13, jy, j.z - 5.5, j.z + 5.5, black, "jacks");   // body inside
    const [tx, ty] = D.terminals[i]; const col = [0x388e3c, 0x1976d2, 0xf57c00, 0x7b1fa2][i];
    tube([[j.x, jy - 13, j.z - 3], [j.x - 2, jy - 20, j.z - 8], [tx + 1.3, ty + 6, zb + 9], [tx + 1.3, ty + 1, zb + 7]], 0.8, mat(col), "jacks");
    tube([[j.x, jy - 13, j.z + 3], [j.x + 2, jy - 19, j.z - 6], [tx + 1.3 + 1.4, ty + 6, zb + 9.6], [tx + 1.3 + 2.54, ty + 1, zb + 7]], 0.8, mat(0x9e9e9e), "jacks");
    i++;
  }
  label("4x 3.5 mm clamp jacks, bottom wall", 77, B.H + 2, 46, "jacks"); label("clamp cables from below", 77, B.H + 16, 30, "jacks");
}
// ---- TFT ribbon: J_TFT on the board up to the module's pins under the lid, with slack to open the lid
{ const [[hx, hy], n] = D.tftHeader; const t = D.layout.tft, zPcb = B.D - w - t.standoff; const cx = hx + (n - 1) * P / 2, mx = t.center[0] - t.size[0] / 2 + 2 + 5.5 * P, my = t.center[1] - t.size[1] / 2 + 1;
  const px = t.center[0] + t.pins[0], py0 = t.center[1] + t.pins[1];
  for (let i = 0; i < 12; i++) { const o = (i - 5.5) * 0.9; tube([[hx + i * P, hy, zb + 8.5], [hx + i * P, hy + 5, zb + 17], [108 + o, hy + 8, 36], [126, 92 + o, 46], [128, 60 + o, 54], [px + 10, py0 + i * P, zPcb - 16], [px, py0 + i * P, zPcb - 10]], 0.55, mat([0xd32f2f, 0xf57c00, 0xfbc02d, 0x388e3c, 0x1976d2, 0x7b1fa2, 0x6d4c41, 0x455a64, 0xc2185b, 0x00897b, 0x5d4037, 0x9e9d24][i]), "ribbon"); }
  label("TFT ribbon, 20 cm, slack to lift the lid", 122, 86, 56, "ribbon");
}
// ---- antenna keep-out: a translucent red block around the antenna end
{ const k = D.dk, cy = (k.y0 + k.y1) / 2; const ko = new THREE.MeshStandardMaterial({ color: 0xe53935, transparent: true, opacity: 0.18, side: THREE.DoubleSide });
  slab(k.x0 - 12 - 18, k.x0 - 12 + 16, cy - 32, cy + 32, w, baseTop + 10, ko, "keepout");
  label("antenna keep-out: no metal, no PCB, no cable", k.x0 - 2, cy - 36, baseTop + 8, "keepout");
}
// ---- labels as sprites
function label(text, x, y, z, g) {
  const s = 7, cv = document.createElement("canvas"); const ctx = cv.getContext("2d"); ctx.font = `600 22px "Source Sans 3", Arial, sans-serif`;
  const tw = Math.ceil(ctx.measureText(text).width) + 16; cv.width = tw; cv.height = 32; const c2 = cv.getContext("2d");
  c2.fillStyle = "rgba(255,253,247,.88)"; c2.fillRect(0, 0, tw, 32); c2.fillStyle = "#1d1b16"; c2.font = `600 22px "Source Sans 3", Arial, sans-serif`; c2.textBaseline = "middle"; c2.fillText(text, 8, 16);
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), depthTest: false, transparent: true })); sp.scale.set(tw / s, 32 / s, 1); sp.position.set(X(x), z, Z(y)); sp.userData.group = g; G("labels").add(sp);
}
function applyToggles() {
  const on = {}; document.querySelectorAll('input[data-g]').forEach(i => on[i.dataset.g] = i.checked);
  for (const [n, g] of Object.entries(groups)) if (n !== "labels") g.visible = on[n] !== false;
  G("labels").visible = on.labels; for (const sp of G("labels").children) sp.visible = on[sp.userData.group] !== false;
}
document.querySelectorAll('input[data-g]').forEach(i => i.addEventListener("change", applyToggles));
// ---- camera: orbit (drag), zoom (wheel), pan (right/shift drag). "Front" looks at the lid; "Inside" hides the lid and looks in.
const target = new THREE.Vector3(0, 30, 0); let theta = 0.7, phi = 0.9, dist = 420;
function placeCamera() { camera.position.set(target.x + dist * Math.sin(phi) * Math.sin(theta), target.y + dist * Math.cos(phi), target.z + dist * Math.sin(phi) * Math.cos(theta)); camera.lookAt(target); camera.up.set(0, 1, 0); if (phi < 0.01) camera.up.set(0, 0, -1); }
const views = { iso: [0.7, 0.9, 420], front: [0, 0.001, 360], left: [-Math.PI / 2, 1.3, 400], bottom: [Math.PI, 1.3, 400], inside: [0.5, 0.6, 330] };
function setView(v) { [theta, phi, dist] = views[v]; target.set(0, 30, 0); placeCamera(); for (const k in views) document.getElementById("v-" + k).setAttribute("aria-pressed", k === v);
  const lidBox = document.querySelector('input[data-g="lid"]'); if (v === "inside") { lidBox.checked = false; applyToggles(); } }
for (const k in views) document.getElementById("v-" + k).onclick = () => setView(k);
let drag = null;
canvas.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, b: e.button, t: theta, p: phi, tx: target.clone() }; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener("pointermove", e => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  if (drag.b === 2 || e.shiftKey) { const right = new THREE.Vector3().crossVectors(camera.getWorldDirection(new THREE.Vector3()), camera.up).normalize(); const up = camera.up.clone(); target.copy(drag.tx).addScaledVector(right, -dx * dist / 900).addScaledVector(up, dy * dist / 900); }
  else { theta = drag.t - dx * 0.01; phi = Math.min(Math.PI - 0.02, Math.max(0.02, drag.p - dy * 0.01)); } placeCamera(); });
canvas.addEventListener("pointerup", () => drag = null); canvas.addEventListener("contextmenu", e => e.preventDefault());
canvas.addEventListener("wheel", e => { e.preventDefault(); dist = Math.min(900, Math.max(60, dist * (1 + Math.sign(e.deltaY) * 0.1))); placeCamera(); }, { passive: false });
function resize() { const w = stage.clientWidth, h = stage.clientHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
new ResizeObserver(resize).observe(stage);
resize(); setView(views[location.hash.slice(1)] ? location.hash.slice(1) : "iso"); applyToggles();   // #front, #inside... open a view directly
(function loop() { renderer.render(scene, camera); requestAnimationFrame(loop); })();
</script>
"""
open(OUT_HTML, "w").write(html.replace("__DATA__", data))
print(f"wrote {OUT_HTML} {os.path.getsize(OUT_HTML)} bytes")
