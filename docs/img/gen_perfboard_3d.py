# Builds docs/perfboard-3d.html: a Three.js model of the main node's perfboard assembly from
# the same placement/wiring data as the drawings. Usage: python3 -I gen_perfboard_3d.py ../perfboard-3d.html
import sys, io, json, os, contextlib
OUT_HTML = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
ns = {}
sys.argv = ["x", os.devnull]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(os.path.join(here, "draw_perfboard_wiring.py")).read(), ns)
wires = [{"n": i, "net": net, "ha": list(ha), "hb": list(hb), "c": c, "kind": ns["KIND"][i]} for i, (net, a, ha, b, hb, c) in enumerate(ns["W"], 1)]
buses = [{"name": n, "a": list(a), "b": list(b), "c": c} for n, a, b, c in ns["BUSES"]]
bridges = [{"a": list(a), "b": list(b)} for n, a, b in ns["BRIDGES"]]
dk = {k: list(v) for k, v in ns["DK"].items() if ":" in k}
headers = {"J_DK top": [4, 3, 22], "J_DK bottom": [4, 12, 22], "J_SHT41": [50, 22, 4], "J_RTC": [42, 27, 4], "J_SD": [43, 19, 6], "J_BUZ": [46, 3, 3], "J_TFT": [22, 27, 12]}
terminals = {"J1": [14, 27, 2], "J2": [16, 27, 2], "J3": [18, 27, 2], "J4": [20, 27, 2]}
resistors = {"R1 10k": [12, 15, 12, 20], "R2 10k": [12, 22, 12, 26], "R8 10k": [10, 17, 10, 20], "R9 10k": [10, 21, 10, 24], "R4 1k": [14, 25, 14, 23], "R5 1k": [16, 25, 16, 23], "R6 1k": [18, 25, 18, 23], "R7 1k": [20, 25, 20, 23]}
caps = {"C2 104": [14, 22, 15, 22], "C3 104": [16, 22, 17, 22], "C4 104": [18, 22, 19, 22], "C5 104": [20, 22, 21, 22]}
# modules beside the board: name, header they plug into, size (w,d,h) mm, position offset (x,z) mm from the board centre, colour, lead colours
modules = [
  {"id": "sht41", "name": "SHT41", "hdr": "J_SHT41", "size": [13, 11, 1.6], "stand": True, "color": "#2e7d32", "pins": 4},
  {"id": "rtc", "name": "DS3231", "hdr": "J_RTC", "size": [38, 22, 1.6], "stand": True, "color": "#1f5fa8", "pins": 4},
  {"id": "sd", "name": "SD reader", "hdr": "J_SD", "size": [22, 24, 1.6], "stand": True, "color": "#1f5fa8", "pins": 6},
  {"id": "buzzer", "name": "Buzzer", "hdr": "J_BUZ", "size": [18, 30, 1.6], "flat": True, "color": "#1f5fa8", "pins": 3},
  {"id": "tft", "name": "TFT + encoder (on the lid)", "hdr": "J_TFT", "size": [58, 64, 1.6], "pos": [0, -78], "color": "#1e5aa8", "pins": 12, "lift": 40},
]
data = json.dumps({"wires": wires, "buses": buses, "bridges": bridges, "dk": dk, "headers": headers, "terminals": terminals,
                   "resistors": resistors, "caps": caps, "modules": modules, "cols": 54, "rows": 28})

html = r"""<title>Perfboard 3D</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap">
<style>
/* layout: a toggle rail on the left, the 3D canvas filling the rest; stacks on phones */
:root { --bg:#f6f4ee; --fg:#1d1b16; --muted:#6b665b; --panel:#fffdf7; --line:#d9d3c3; --accent:#1e5aa8; --scene:#ece8dc;
  --display:"Source Sans 3", "Helvetica Neue", Arial, sans-serif; --mono:"JetBrains Mono", Menlo, Consolas, monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#15140f; --fg:#ece8dc; --muted:#a39d8e; --panel:#1f1d16; --line:#3a372c; --accent:#7fb0ff; --scene:#23211a; color-scheme:dark } }
:root[data-theme="dark"] { --bg:#15140f; --fg:#ece8dc; --muted:#a39d8e; --panel:#1f1d16; --line:#3a372c; --accent:#7fb0ff; --scene:#23211a; color-scheme:dark }
html, body { height:100% } body { margin:0; background:var(--bg); color:var(--fg); font-family:var(--display); font-size:14px; line-height:1.4;
  padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); padding-block:12px 16px; box-sizing:border-box; display:flex; flex-direction:column; gap:10px }
h1 { font-size:20px; margin:0 } .sub { color:var(--muted); margin:0; max-width:80ch }
.wrap { display:grid; grid-template-columns:230px minmax(0,1fr); gap:14px; flex:1; min-height:0 } @media (max-width:860px) { .wrap { grid-template-columns:1fr; grid-template-rows:auto minmax(320px,1fr) } }
.rail { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:10px; overflow:auto; min-width:0 }
.rail h2 { font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin:10px 0 6px } .rail h2:first-child { margin-top:0 }
label.t { display:flex; align-items:center; gap:8px; padding:3px 0; cursor:pointer } label.t input { margin:0 } .sw { width:14px; height:14px; border-radius:3px; border:1px solid var(--line); flex:none }
.btns { display:flex; flex-wrap:wrap; gap:6px } button { font:inherit; font-size:13px; padding:5px 9px; border-radius:6px; border:1px solid var(--line); background:var(--panel); color:var(--fg); cursor:pointer }
button[aria-pressed="true"] { background:var(--accent); color:var(--bg); border-color:var(--accent) } button:focus-visible, input:focus-visible { outline:2px solid var(--accent); outline-offset:2px }
.stage { position:relative; min-height:360px; background:var(--scene); border:1px solid var(--line); border-radius:8px; overflow:hidden } canvas { display:block; width:100%; height:100%; touch-action:none }
.hint { position:absolute; left:10px; bottom:8px; font-family:var(--mono); font-size:11px; color:var(--muted); pointer-events:none }
</style>
<h1>Perfboard 3D</h1>
<p class="sub">The main node as it will sit in the box: perfboard with the DevKit on its socket, connectors, filters, underside wires, the four modules standing in their headers on the shelf, and the TFT on its ribbon. Drag to orbit, wheel or pinch to zoom, right-drag to pan. Toggle anything off to see what's under it.</p>
<div class="wrap">
  <div class="rail">
    <h2>View</h2><div class="btns"><button id="v-iso" aria-pressed="true">Iso</button><button id="v-top">Top</button><button id="v-under">Underside</button><button id="v-side">Side</button></div>
    <h2>Board</h2>
    <label class="t"><input type="checkbox" data-g="devkit" checked><span class="sw" style="background:#1f2a44"></span>DevKit on its socket</label>
    <label class="t"><input type="checkbox" data-g="connectors" checked><span class="sw" style="background:#222"></span>Connectors and terminals</label>
    <label class="t"><input type="checkbox" data-g="passives" checked><span class="sw" style="background:#e8d5a8"></span>Resistors and capacitors</label>
    <label class="t"><input type="checkbox" data-g="buses" checked><span class="sw" style="background:#c9a227"></span>Bare bus wires (underside)</label>
    <label class="t"><input type="checkbox" data-g="wires" checked><span class="sw" style="background:#1e88e5"></span>Insulated wires (underside)</label>
    <label class="t"><input type="checkbox" data-g="labels" checked><span class="sw" style="background:#fff"></span>Labels</label>
    <h2>Modules</h2>
    <label class="t"><input type="checkbox" data-g="sht41" checked><span class="sw" style="background:#2e7d32"></span>SHT41</label>
    <label class="t"><input type="checkbox" data-g="rtc" checked><span class="sw" style="background:#1f5fa8"></span>DS3231</label>
    <label class="t"><input type="checkbox" data-g="sd" checked><span class="sw" style="background:#1f5fa8"></span>SD reader</label>
    <label class="t"><input type="checkbox" data-g="buzzer" checked><span class="sw" style="background:#1f5fa8"></span>Buzzer</label>
    <label class="t"><input type="checkbox" data-g="tft" checked><span class="sw" style="background:#2e7d32"></span>TFT + encoder</label>
    <label class="t"><input type="checkbox" data-g="leads" checked><span class="sw" style="background:#d81b60"></span>TFT ribbon</label>
    <h2>Scale</h2><p class="sub" style="font-size:12px">Board 14 × 7.5 cm (cut from 15 × 9), holes 2.54 mm apart. The modules stand in their headers on the shelf; the TFT floats at lid height.</p>
  </div>
  <div class="stage"><canvas id="c"></canvas><div class="hint" id="hint">drag: orbit · wheel: zoom · right-drag: pan</div></div>
</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script>
const D = __DATA__;
const P = 2.54, BT = 1.6;                              // hole pitch, board thickness (mm)
const BW = (D.cols + 1) * P, BD = (D.rows + 1) * P;    // board width (x) and depth (z)
const hx = c => (c - 1) * P - BW / 2 + P, hz = r => (r - 1) * P - BD / 2 + P;   // hole (col,row) -> x,z; y up
const canvas = document.getElementById("c"), stage = canvas.parentElement;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, 1, 1, 2000);
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7a55, 0.9));
const sun = new THREE.DirectionalLight(0xffffff, 0.7); sun.position.set(80, 140, 60); scene.add(sun);
const sun2 = new THREE.DirectionalLight(0xffffff, 0.35); sun2.position.set(-60, -120, -40); scene.add(sun2);   // lights the underside
const groups = {}; const G = n => groups[n] || (groups[n] = (() => { const g = new THREE.Group(); scene.add(g); return g; })());
const mat = (hex, extra) => new THREE.MeshStandardMaterial(Object.assign({ color: hex, roughness: .7, metalness: .05 }, extra || {}));
const box = (w, h, d, m, x, y, z, g) => { const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); mesh.position.set(x, y, z); G(g).add(mesh); return mesh; };
// ---- the perfboard: a tan slab with hole dots and pads painted on both faces
function boardTexture(bottom) {
  const s = 12, cv = document.createElement("canvas"); cv.width = BW * s; cv.height = BD * s; const g = cv.getContext("2d");
  g.fillStyle = bottom ? "#c9b878" : "#d9c58a"; g.fillRect(0, 0, cv.width, cv.height);
  for (let c = 1; c <= D.cols; c++) for (let r = 1; r <= D.rows; r++) {
    const x = (hx(c) + BW / 2) * s, y = (hz(r) + BD / 2) * s;
    if (bottom) { g.fillStyle = "#d4af37"; g.beginPath(); g.arc(x, y, 1.0 * s, 0, 7); g.fill(); }
    g.fillStyle = "#3a3020"; g.beginPath(); g.arc(x, y, 0.5 * s, 0, 7); g.fill();
  }
  g.fillStyle = "#555"; g.font = `${2 * s}px monospace`; g.textAlign = "center";
  for (const c of [1, 5, 10, 15, 20, 25, 30, 34, 40, 45, 50, 54]) g.fillText(c, (hx(c) + BW / 2) * s, 1.9 * s);
  for (const r of [1, 5, 10, 15, 20, 25, 28]) g.fillText(r, 1.2 * s, (hz(r) + BD / 2) * s + 0.7 * s);
  const t = new THREE.CanvasTexture(cv); if (bottom) { t.wrapS = THREE.RepeatWrapping; t.repeat.x = -1; } return t;
}
{ const mats = [mat(0xb9b5a3), mat(0xb9b5a3), new THREE.MeshStandardMaterial({ map: boardTexture(false), roughness: .8 }), new THREE.MeshStandardMaterial({ map: boardTexture(true), roughness: .8 }), mat(0xb9b5a3), mat(0xb9b5a3)];
  const b = new THREE.Mesh(new THREE.BoxGeometry(BW, BT, BD), mats); G("board").add(b); }
// ---- connectors
const black = mat(0x1a1a1a), gold = mat(0xd4af37, { metalness: .6, roughness: .4 }), green = mat(0x2e8b57);
for (const [name, [c, r, n]] of Object.entries(D.headers)) {
  const w = n * P, x = (hx(c) + hx(c + n - 1)) / 2, isDk = name.startsWith("J_DK");
  box(w, 8.5, P, black, x, BT / 2 + 4.25, hz(r), isDk ? "devkit" : "connectors");
  for (let i = 0; i < n; i++) box(0.6, 3, 0.6, gold, hx(c + i), -BT / 2 - 1.5, hz(r), isDk ? "devkit" : "connectors");   // solder tails
  label(name, x, BT / 2 + 10, hz(r) - 2.2, isDk ? "devkit" : "connectors");
}
for (const [name, [c, r, n]] of Object.entries(D.terminals)) {
  const x = (hx(c) + hx(c + n - 1)) / 2; box(n * P, 7, 7, green, x, BT / 2 + 3.5, hz(r), "connectors");
  for (let i = 0; i < n; i++) box(2, 0.6, 2, mat(0xcccccc, { metalness: .5 }), hx(c + i), BT / 2 + 7.1, hz(r) - 2, "connectors");
  label(name, x, BT / 2 + 9, hz(r) + 3, "connectors");
}
// ---- DevKit on the socket
{ const y0 = BT / 2 + 8.5; const pcb = mat(0x1f2a44); const x0 = (hx(4) + hx(25)) / 2;
  box(69, 1.6, 25.4, pcb, x0 - 3, y0 + 0.8, (hz(3) + hz(12)) / 2, "devkit");
  box(18, 3.2, 25.4, mat(0x8c8c8c, { metalness: .4 }), x0 - 3 - 16, y0 + 1.6 + 1.6, (hz(3) + hz(12)) / 2, "devkit");   // module can
  box(9, 3.3, 7.5, mat(0x999999, { metalness: .5 }), x0 - 3 + 32, y0 + 1.6 + 1.65, hz(3) + 4, "devkit");   // USB-C (UART)
  box(9, 3.3, 7.5, mat(0x999999, { metalness: .5 }), x0 - 3 + 32, y0 + 1.6 + 1.65, hz(12) - 4, "devkit");  // USB-C (USB)
  for (const k in D.dk) { const [c, r] = D.dk[k]; box(0.6, 8.5, 0.6, gold, hx(c), BT / 2 + 4.25, hz(r), "devkit"); }
  label("ESP32-S3-DevKitC-1", x0 - 3, y0 + 7, (hz(3) + hz(12)) / 2, "devkit"); }
// ---- passives
const beige = mat(0xe8d5a8), lead = mat(0x999999, { metalness: .5 });
for (const [name, [c1, r1, c2, r2]] of Object.entries(D.resistors)) {
  const x = (hx(c1) + hx(c2)) / 2, z = (hz(r1) + hz(r2)) / 2, len = Math.hypot(hx(c2) - hx(c1), hz(r2) - hz(r1));
  const body = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.1, 6, 16), beige); body.position.set(x, BT / 2 + 1.4, z); body.rotation.x = c1 === c2 ? Math.PI / 2 : 0; body.rotation.z = r1 === r2 ? Math.PI / 2 : 0; G("passives").add(body);
  const wire = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, len, 8), lead); wire.position.set(x, BT / 2 + 1.4, z); wire.rotation.x = c1 === c2 ? Math.PI / 2 : 0; wire.rotation.z = r1 === r2 ? Math.PI / 2 : 0; G("passives").add(wire);
  for (const [c, r] of [[c1, r1], [c2, r2]]) box(0.5, 1.4 + BT, 0.5, lead, hx(c), BT / 2, hz(r), "passives");
  label(name, x + 2.2, BT / 2 + 3.2, z, "passives");
}
for (const [name, [c1, r1, c2, r2]] of Object.entries(D.caps)) {
  const x = (hx(c1) + hx(c2)) / 2; const d = new THREE.Mesh(new THREE.CylinderGeometry(2.2, 2.2, 1.2, 20), mat(0xe8b04a)); d.rotation.x = Math.PI / 2; d.position.set(x, BT / 2 + 3.5, hz(r1)); G("passives").add(d);
  for (const [c, r] of [[c1, r1], [c2, r2]]) box(0.4, 3.5 + BT, 0.4, lead, hx(c), BT / 2 + 1, hz(r), "passives");
  label(name, x, BT / 2 + 6, hz(r1) - 1.5, "passives");
}
{ const e = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.2, 8, 24), mat(0x1f3a8a)); e.position.set((hx(16) + hx(17)) / 2, BT / 2 + 5, hz(20)); G("passives").add(e); label("C1 100uF", (hx(16) + hx(17)) / 2 + 3.5, BT / 2 + 9.5, hz(20), "passives"); }
for (const [name, r] of [["C6 10000uF", 18], ["C7 10000uF", 25]]) { const e = new THREE.Mesh(new THREE.CylinderGeometry(8, 8, 25, 32), mat(0x1f3a8a)); e.position.set((hx(4) + hx(7)) / 2, BT / 2 + 12.5, hz(r)); G("passives").add(e); label(name, (hx(4) + hx(7)) / 2, BT / 2 + 27, hz(r), "passives"); }
// ---- underside wires
function tube(points, radius, m, g) { const curve = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p))); const mesh = new THREE.Mesh(new THREE.TubeGeometry(curve, Math.max(8, points.length * 6), radius, 8, false), m); G(g).add(mesh); }
for (const b of D.buses) tube([[hx(b.a[0]), -BT / 2 - 0.8, hz(b.a[1])], [hx(b.b[0]), -BT / 2 - 0.8, hz(b.b[1])]], 0.45, mat(0xc9a227, { metalness: .6, roughness: .35 }), "buses");
for (const b of D.bridges) tube([[hx(b.a[0]), -BT / 2 - 0.5, hz(b.a[1])], [hx(b.b[0]), -BT / 2 - 0.5, hz(b.b[1])]], 0.8, mat(0xbbbbbb, { metalness: .7, roughness: .3 }), "buses");
for (const w of D.wires) {
  const x1 = hx(w.ha[0]), z1 = hz(w.ha[1]), x2 = hx(w.hb[0]), z2 = hz(w.hb[1]); const len = Math.hypot(x2 - x1, z2 - z1);
  const bare = w.kind.startsWith("bare"); const y = -BT / 2 - (bare ? 0.8 : 1.2 + Math.min(3, len / 25));
  tube([[x1, -BT / 2, z1], [x1, y, z1], [(x1 + x2) / 2, y - (bare ? 0 : 0.6), (z1 + z2) / 2], [x2, y, z2], [x2, -BT / 2, z2]], bare ? 0.4 : 0.55, mat(parseInt(w.c.slice(1), 16), bare ? { metalness: .6, roughness: .35 } : {}), bare ? "buses" : "wires");
}
// ---- modules on leads
const rainbow = [0xd32f2f, 0xf57c00, 0xfbc02d, 0x388e3c, 0x1976d2, 0x7b1fa2, 0x6d4c41, 0x455a64, 0xc2185b, 0x00897b, 0x5d4037, 0x9e9d24];
for (const m of D.modules) {
  const [c, r, n] = D.headers[m.hdr]; const [w, d, h] = m.size; const lift = m.lift || 0;
  if (m.stand || m.flat) {   // on the shelf: plugged straight into its header
    const cx = (hx(c) + hx(c + n - 1)) / 2, zr = hz(r), top = BT / 2 + 8.5, m3 = mat(parseInt(m.color.slice(1), 16));
    if (m.stand) { box(w, d, 1.6, m3, cx, top + d / 2, zr, m.id); label(m.name, cx, top + d + 4, zr, m.id);
      if (m.id === "sd") box(14, 14, 2.5, mat(0xaaaaaa, { metalness: .6 }), cx, top + 14, zr - 2, m.id);
      if (m.id === "rtc") { const bat = new THREE.Mesh(new THREE.CylinderGeometry(6, 6, 3, 24), mat(0x444444)); bat.rotation.x = Math.PI / 2; bat.position.set(cx + 6, top + 11, zr - 2.5); G(m.id).add(bat); } }
    else { box(w, 1.6, d, m3, cx, top + 0.8, zr + 2 + d / 2, m.id); const can = new THREE.Mesh(new THREE.CylinderGeometry(6, 6, 9, 24), black); can.position.set(cx, top + 1.6 + 4.5, zr + 2 + d / 2 + 3); G(m.id).add(can); label(m.name, cx, top + 14, zr + 2 + d / 2, m.id); }
    continue;
  }
  if (m.id === "tft") {   // the Estardyn module as it is held: screen up, 12 pins down the right edge with tails behind, KEY0 and knob below the screen
    const x = m.pos[0], z = m.pos[1], y = -BT / 2 - 6 + lift, tw = 58, td = 64, zt = z - td / 2;
    box(tw, 1.6, td, mat(0x1e5aa8), x, y, z, m.id);
    box(48, 1.2, 34.5, mat(0x0a1a4a, { roughness: .2, metalness: .3 }), x - 2, y + 1.4, zt + 6 + 17.25, m.id);     // the 2" glass, upper part
    box(42, 0.4, 30, mat(0x123a7a, { roughness: .3 }), x + 1, y + 2.1, zt + 6 + 17.25, m.id);                       // active area
    box(12, 5, 12, black, x - tw / 2 + 20.5, y + 3.3, zt + 58, m.id);                                              // KEY0
    const knob = new THREE.Mesh(new THREE.CylinderGeometry(7.5, 7.5, 10, 28), black); knob.position.set(x - tw / 2 + 38, y + 5.8, zt + 60); G(m.id).add(knob);
    for (const [hx2, hz2] of [[-tw / 2 + 4, 4], [tw / 2 - 4, 4], [-tw / 2 + 4, td - 4], [tw / 2 - 4, td - 4]]) { const h = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.6, 2, 16), mat(0xeeeeee)); h.position.set(x + hx2, y, zt + hz2); G(m.id).add(h); }
    for (let i = 0; i < n; i++) {
      const px = x + tw / 2 - 3, pz = zt + 8 + i * P;
      box(0.6, 11, 0.6, gold, px, y - 4.5, pz, m.id);                                                              // pin tail, pointing behind the module
      const qx = hx(c + i), qz = hz(r);
      tube([[qx, BT / 2 + 8.5, qz], [qx, BT / 2 + 15 + i * 0.3, qz], [(qx + px) / 2 + 20, BT / 2 + 19 + i * 0.3, (qz + pz) / 2 + 12], [px + 14, y - 14, pz + 1], [px, y - 10, pz]], 0.5, mat(rainbow[i % 12]), "leads");   // stays above the board all the way
    }
    label(m.name, x, y + 9, zt + 40, m.id);
    continue;
  }
  const x = m.pos[0], z = m.pos[1], y = -BT / 2 - 6 + lift;          // modules sit on 6 mm standoffs on the box floor, below the perfboard's plane
  box(w, h, d, mat(parseInt(m.color.slice(1), 16)), x, y, z, m.id);
  box(n * P, 2.5, P, black, x, y + h / 2 + 1.25, z - d / 2 + 2, m.id);                 // the module's header
  if (m.id === "tft") { box(50, 1, 32, mat(0x0a1a4a, { roughness: .2, metalness: .3 }), x, y + h / 2 + 0.6, z + 2, m.id); const knob = new THREE.Mesh(new THREE.CylinderGeometry(3.5, 3.5, 9, 24), black); knob.position.set(x + 22, y + h / 2 + 5, z - 12); G(m.id).add(knob); }
  if (m.id === "buzzer") { const can = new THREE.Mesh(new THREE.CylinderGeometry(6, 6, 9, 24), black); can.position.set(x, y + h / 2 + 4.5, z + 4); G(m.id).add(can); }
  if (m.id === "sd") box(14, 2.5, 15, mat(0xaaaaaa, { metalness: .6 }), x, y + h / 2 + 1.25, z + 3, m.id);
  label(m.name, x, y + h / 2 + 8, z, m.id);
  // leads: one tube per pin from the perfboard header pin, up and over to the module's header
  for (let i = 0; i < n; i++) {
    const px = hx(c + i), pz = hz(r); const mx = x - (n - 1) * P / 2 + i * P, mz = z - d / 2 + 2;
    tube([[px, BT / 2 + 8.5, pz], [px, BT / 2 + 14 + i * 0.3, pz], [(px + mx) / 2, Math.max(BT / 2 + 16, y + 10 + lift * 0.3) + i * 0.3, (pz + mz) / 2], [mx, y + h / 2 + 5, mz], [mx, y + h / 2 + 2.5, mz]], 0.5, mat(rainbow[i % 12]), "leads");
  }
}
// ---- text labels as sprites
function label(text, x, y, z, g) {
  const s = 9, cv = document.createElement("canvas"); const ctx = cv.getContext("2d"); ctx.font = `600 ${22}px "Source Sans 3", Arial, sans-serif`;
  const w = Math.ceil(ctx.measureText(text).width) + 16; cv.width = w; cv.height = 32; const c2 = cv.getContext("2d");
  c2.fillStyle = "rgba(255,253,247,.85)"; c2.fillRect(0, 0, w, 32); c2.fillStyle = "#1d1b16"; c2.font = `600 22px "Source Sans 3", Arial, sans-serif`; c2.textBaseline = "middle"; c2.fillText(text, 8, 16);
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), depthTest: false, transparent: true })); sp.scale.set(w / s, 32 / s, 1); sp.position.set(x, y, z); sp.userData.group = g; G("labels").add(sp);
}
// ---- toggles: labels follow their group
function applyToggles() {
  const on = {}; document.querySelectorAll('input[data-g]').forEach(i => on[i.dataset.g] = i.checked);
  for (const [n, g] of Object.entries(groups)) if (n !== "labels" && n !== "board") g.visible = on[n] !== false;
  G("labels").visible = on.labels; for (const sp of G("labels").children) sp.visible = on[sp.userData.group] !== false;
}
document.querySelectorAll('input[data-g]').forEach(i => i.addEventListener("change", applyToggles));
// ---- camera: a small orbit controller (drag = orbit, wheel = zoom, right/two-finger drag = pan)
const target = new THREE.Vector3(10, 0, 5); let theta = 0.8, phi = 0.95, dist = 290;
function placeCamera() { camera.position.set(target.x + dist * Math.sin(phi) * Math.sin(theta), target.y + dist * Math.cos(phi), target.z + dist * Math.sin(phi) * Math.cos(theta)); camera.lookAt(target); camera.up.set(0, phi > Math.PI / 2 ? -1 : 1, 0); }
const views = { iso: [0.8, 0.95, 290], top: [0, 0.001, 240], under: [0, Math.PI - 0.001, 240], side: [Math.PI / 2, 1.35, 290] };
function setView(v) { [theta, phi, dist] = views[v]; target.set(10, 0, 5); placeCamera(); for (const k in views) document.getElementById("v-" + k).setAttribute("aria-pressed", k === v); }
for (const k in views) document.getElementById("v-" + k).onclick = () => setView(k);
let drag = null;
canvas.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, b: e.button, t: theta, p: phi, tx: target.clone() }; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener("pointermove", e => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  if (drag.b === 2 || e.shiftKey) { const right = new THREE.Vector3().crossVectors(camera.getWorldDirection(new THREE.Vector3()), camera.up).normalize(); const up = camera.up.clone(); target.copy(drag.tx).addScaledVector(right, -dx * dist / 900).addScaledVector(up, dy * dist / 900); }
  else { theta = drag.t - dx * 0.01; phi = Math.min(Math.PI - 0.02, Math.max(0.02, drag.p - dy * 0.01)); } placeCamera(); });
canvas.addEventListener("pointerup", () => drag = null); canvas.addEventListener("contextmenu", e => e.preventDefault());
canvas.addEventListener("wheel", e => { e.preventDefault(); dist = Math.min(600, Math.max(40, dist * (1 + Math.sign(e.deltaY) * 0.1))); placeCamera(); }, { passive: false });
function resize() { const w = stage.clientWidth, h = stage.clientHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
new ResizeObserver(resize).observe(stage);
resize(); setView("iso"); applyToggles();
(function loop() { renderer.render(scene, camera); requestAnimationFrame(loop); })();
</script>
"""
html = html.replace("__DATA__", data)
open(OUT_HTML, "w").write(html); print("wrote", OUT_HTML, len(html), "bytes")
