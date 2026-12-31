# Builds docs/perfboard-build.html: a step-by-step soldering guide for the perfboard, from the
# same placement/wiring data as the drawings. Each step lists its parts, wires and bridges,
# highlights them on the board (top or underside), gives the test to run before moving on,
# and keeps a tick per step in the browser.
# Usage: python3 -I gen_perfboard_build.py ../perfboard-build.html
import sys, io, json, os, contextlib
OUT_HTML = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
ns = {}
sys.argv = ["x", os.devnull]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(os.path.join(here, "draw_perfboard_wiring.py")).read(), ns)
wires = [{"n": i, "net": net, "a": a, "ha": list(ha), "b": b, "hb": list(hb), "c": c, "kind": ns["KIND"][i]} for i, (net, a, ha, b, hb, c) in enumerate(ns["W"], 1)]
buses = [{"name": n, "a": list(a), "b": list(b), "c": c} for n, a, b, c in ns["BUSES"]]
bridges = [{"name": n, "a": list(a), "b": list(b)} for n, a, b in ns["BRIDGES"]]
dk = {k: list(v) for k, v in ns["DK"].items() if ":" in k}
headers = {"J_DK top": [4, 3, 22], "J_DK bottom": [4, 12, 22], "J_SHT41": [50, 22, 4], "J_RTC": [42, 27, 4], "J_SD": [43, 19, 6], "J_BUZ": [46, 3, 3], "J_TFT": [22, 27, 12]}
terminals = {"J1": [14, 27, 2], "J2": [16, 27, 2], "J3": [18, 27, 2], "J4": [20, 27, 2]}
parts = {"R1 10k": [12, 15, 12, 20], "R2 10k": [12, 22, 12, 26], "C1 100uF": [16, 20, 17, 20], "C6 10000uF": [4, 18, 7, 18], "C7 10000uF": [4, 25, 7, 25], "R8 10k": [10, 17, 10, 20], "R9 10k": [10, 21, 10, 24],
         "R4 1k": [14, 25, 14, 23], "R5 1k": [16, 25, 16, 23], "R6 1k": [18, 25, 18, 23], "R7 1k": [20, 25, 20, 23],
         "C2 104": [14, 22, 15, 22], "C3 104": [16, 22, 17, 22], "C4 104": [18, 22, 19, 22], "C5 104": [20, 22, 21, 22]}

def wsel(pred): return [w["n"] for w in wires if pred(w)]
def starts(*p): return lambda w: any(w["a"].startswith(x) for x in p)

STEPS = [
  {"id": "socket", "title": "DevKit socket", "side": "top", "headers": ["J_DK top", "J_DK bottom"],
   "do": ["Needs a pins-DOWN DevKit. Plug the two 1x22 female headers onto the DevKit's pins, then push the whole assembly into rows 3 and 12, columns 4-25, antenna end to the left (column 1 side), USB ports to the right.",
          "Solder one end pin of each header, check the headers sit flat and the DevKit goes in and out straight, then solder the other end pin, then the rest. Short touches: the plastic softens."],
   "test": ["Pull the DevKit out and push it back in: straight, no force on one side.",
            "Multimeter in continuity: the DevKit's 3V3 pin (top row, column 4) to that header's solder tail under the board. Beep. Same for GND (top row, column 25)."]},
  {"id": "buses", "title": "Power buses", "side": "under", "buses": ["3V3 bus", "GND bus", "5 V bus"], "wires": wsel(lambda w: w["a"] in ("DevKit 3V3", "DevKit GND (top row)", "DevKit 5V")),
   "do": ["Underside. Lay a bare wire along row 15 from column 2 to 53 and solder it at every hole it will feed (the list marks them); same along row 16 for GND, and along row 14 from column 2 to 24 for 5 V. Keep the three parallel and apart: rows 14, 15 and 16 are neighbours.",
          "Then the three insulated wires from the DevKit socket tails: 3V3 (column 4, row 3) to the 3V3 bus at (4,15); GND (column 25, row 3) to the GND bus at (25,16); 5V (column 24, row 3) to the 5 V bus at (24,14)."],
   "test": ["Ohms between each pair of buses with nothing plugged in: open (OL). Anything under a few kΩ is a bridge between two rows: find it before powering.",
            "DevKit in, USB power on: 3.3 V between the 3V3 and GND buses and about 5 V between the 5 V and GND buses, measured at the far ends."]},
  {"id": "holdup", "title": "Hold-up capacitors and VBUS divider (optional)", "side": "top", "parts": ["C6 10000uF", "C7 10000uF", "R8 10k", "R9 10k"], "bridges": ["divider node"],
   "wires": wsel(lambda w: w["a"] in ("C6 + leg", "C6 − leg", "C7 + leg", "C7 − leg", "R8 top leg", "divider node (R8 bottom leg)", "R9 bottom leg")),
   "do": ["Top side: C6 and C7, two 10 000 µF 10 V 105 °C capacitors (16 x 25 mm, leads 7.5 mm apart) in parallel. C6: + leg at (4,18), − leg at (7,18). C7: + leg at (4,25), − leg at (7,25). The stripe marks −, and + must go to the 5 V side on both. The two cans sit 1.8 mm apart; if one leans, straighten it before soldering the second leg. R8 10k in column 10, legs at rows 17 and 20; R9 10k in column 10, legs at rows 21 and 24.",
          "Underside: solder bridge (10,20)-(10,21) joins the two resistors into the divider node. Wires: C6 + to the 5 V bus, C6 − to the GND bus, C7 + to C6 + and C7 − to C6 − (short bare runs along columns 4 and 7), R8's top leg to the 5 V bus, the node to GPIO2 on the DevKit socket (bottom row, column 8), R9's bottom leg to the GND bus.",
          "Optional: nothing later depends on it. The firmware arms itself only when it sees the divider on GPIO2, so without this step the board works like the breadboard. Add it later on the bench if you skip it now, before the board goes in the box (the cans get in the way of the iron once installed). Two capacitors rather than one: the first covers the SD flush, the second gives the margin for the confirmation beeps and for the current draw being higher than estimated."],
   "test": ["Ohms, power off: 5 V bus to GND bus climbing towards about 20 kΩ (R8 + R9) as the meter charges the capacitors; GPIO2 pin to GND about 10 kΩ. If it reads near 0 Ω a capacitor is in backwards or bridged.",
            "Power on: the boot log says the power-fail handler is ARMED and `vbus` prints about 5 V. Pull the USB plug: a short falling chirp, then two beeps (data flushed) or one long low tone (write failed). Plug back in and check the last line of today's seconds file with `tail sec`."]},
  {"id": "bias", "title": "Mid-rail bias divider", "side": "top", "parts": ["R1 10k", "R2 10k", "C1 100uF"], "buses": ["mid-rail bus"],
   "wires": wsel(lambda w: w["a"] in ("R1 bottom leg", "R2 top leg", "R2 bottom leg", "C1 + leg", "C1 − leg")),
   "do": ["Top side: R1 10k in column 12, legs at rows 15 and 20 (the row-15 leg lands on the 3V3 bus). R2 10k in column 12, rows 22 and 26. C1 100 µF with its + leg at (16,20) and − leg at (17,20); the stripe is the − side.",
          "Underside: bare mid-rail wire along row 21 from column 12 to 21. Then the wires listed: R1's bottom leg and R2's top leg to the mid-rail, R2's bottom leg to GND, C1 + to the mid-rail, C1 − to GND."],
   "test": ["Ohms, power off: mid-rail bus to GND bus about 10 kΩ (R2). Mid-rail to 3V3 bus about 10 kΩ (R1).",
            "Power on: 1.65 V between the mid-rail bus (row 21) and the GND bus. 3.3 V means R2 or its GND wire is open; 0 V means R1 or the 3V3 side is."]},
]
for k in range(4):
    tc = 14 + 2 * k; gp = 4 + k
    STEPS.append({"id": "clamp%d" % (k + 1), "title": "Clamp channel %d (GPIO%d)" % (k + 1, gp), "side": "top",
      "terminals": ["J%d" % (k + 1)], "parts": ["R%d 1k" % (k + 4), "C%d 104" % (k + 2)], "bridges": ["filter node %d" % (k + 1)],
      "wires": wsel(starts("J%d tip" % (k + 1), "filter node (R%d" % (k + 4), "C%d − leg" % (k + 2), "J%d sleeve" % (k + 1))),
      "do": ["Top side: the 2-pin screw terminal J%d at row 27, columns %d (tip) and %d (sleeve), wire entry facing the board edge. R%d 1k in column %d, legs at rows 25 and 23. C%d 100 nF (104) with legs at (%d,22) and (%d,22)." % (k + 1, tc, tc + 1, k + 4, tc, k + 2, tc, tc + 1),
             "Underside: solder bridge between (%d,22) and (%d,23): the capacitor's leg and the resistor's top leg become one node. Then the wires: terminal tip to the resistor's bottom leg, the node to GPIO%d on the DevKit socket, the capacitor's other leg to the GND bus, the terminal's sleeve to the mid-rail bus." % (tc, tc, gp)],
      "test": ["Ohms, power off: terminal tip to the DevKit's GPIO%d pin about 1 kΩ; terminal sleeve to the mid-rail bus 0 Ω; the node to GND open (OL)." % gp,
               "Power on, jack lead screwed in, clamp plugged into the jack: 1.65 V at the node (row 23) against GND. Flash ac_panel, `src clamp`, `clamps`: AC%d shows `biased ok` with a mean near 1650 mV." % (k + 1),
               "Clamp the fan with the Kill-A-Watt in series: `cal %d <reference/raw>`, then record the factor in docs/calibration.md." % (k + 1)]})
STEPS += [
  {"id": "i2c", "title": "I2C headers (SHT41, DS3231)", "side": "top", "headers": ["J_SHT41", "J_RTC"], "wires": wsel(starts("J_SHT41", "J_RTC")),
   "do": ["Top side, on the module shelf: two 1x4 female headers, J_SHT41 at row 22, columns 50-53 and J_RTC at row 27, columns 42-45. Pin order on both: 3V3, GND, SDA, SCL. The modules will stand up in them, boards along the row, so leave the rows above each header clear.",
          "Underside: each header's 3V3 and GND to the buses; J_SHT41's SDA to GPIO8 and SCL to GPIO9 on the socket; J_RTC's SDA and SCL chained to J_SHT41's SDA and SCL pins."],
   "test": ["Ohms, power off: 3V3 pin of each header to the 3V3 bus 0 Ω; GND likewise; 3V3 to GND open.",
            "Plug the SHT41 into J_SHT41 and the DS3231 into J_RTC (battery holder facing away from the SD header), power on: `i2c` prints `0x44 0x57 0x68`. The top bar shows the climate and the clock."]},
  {"id": "sd", "title": "SD reader header", "side": "top", "headers": ["J_SD"], "wires": wsel(starts("J_SD")),
   "do": ["Top side, on the shelf: 1x6 female header at row 19, columns 43-48: 3V3, GND, CS, SCK, MOSI, MISO. The reader stands in it with the card slot up.",
          "Underside: 3V3 and GND to the buses; CS to GPIO47, SCK to GPIO39, MOSI to GPIO40, MISO to GPIO42, all on the socket's bottom row."],
   "test": ["Ohms: each signal pin to its DevKit pin 0 Ω, and no signal pin to 3V3 or GND.",
            "Plug the reader in with a card in it, power on: `sd` prints `ok` with the card size. `tail fine 3` after a few minutes shows rollup lines."]},
  {"id": "buzzer", "title": "Buzzer header", "side": "top", "headers": ["J_BUZ"], "wires": wsel(starts("J_BUZ")),
   "do": ["Top side, on the shelf: 1x3 female header at row 3, columns 46-48: 3V3, GND, I/O. The MH-FMD's right-angle pins go in and the module lies flat towards row 15.", "Underside: 3V3 and GND to the buses; I/O to GPIO41 on the socket's bottom row."],
   "test": ["Plug the MH-FMD in, power on: the boot melody plays. If it buzzes continuously the I/O wire is on the wrong pin or the module's VCC is on 5V."]},
  {"id": "tft", "title": "TFT ribbon header", "side": "top", "headers": ["J_TFT"], "wires": wsel(starts("J_TFT")),
   "do": ["Top side: 1x12 female header at row 27, columns 22-33, in the module's pin order: VDD, GND, SCL, SDA, CS, DC, RES, BLK, TRA, TRB, PSH, K0.",
          "Underside: VDD and GND to the buses; the ten signals to their DevKit pins as listed. These are the longest wires: lay them flat, away from the clamp area on the left."],
   "test": ["Ohms: every signal pin to its DevKit pin 0 Ω; none to 3V3 or GND; adjacent pins not shorted (12 pins close together: check neighbours).",
            "Plug the ribbon, power on: the colour test, then the panel. Turn the encoder: the highlight moves; push: expands; K0 on the grid: Settings."]},
  {"id": "final", "title": "Everything together", "side": "top",
   "do": ["All modules in their headers, the TFT ribbon plugged, DevKit in, card in, clamps on their jacks. Zip-tie or hot-glue each plug once the checks below pass. Note the big capacitor's height when the lid goes on.",
          "Record the four calibration factors in docs/calibration.md and the mid-rail voltage measured on this board."],
   "test": ["`h` lists the commands; `s` shows the settings and factors; `i2c`, `sd`, `clamps` all report their devices; the top bar shows clock, climate and WiFi; the grid shows four frames reading 0.00 with OFF badges when nothing is clamped."]},
]
data = json.dumps({"wires": wires, "buses": buses, "bridges": bridges, "dk": dk, "headers": headers, "terminals": terminals, "parts": parts, "steps": STEPS, "cols": 54, "rows": 28})

html = """<title>Perfboard Build Guide</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap">
<style>
/* layout: step rail on the left, board + instructions on the right; stacks on phones */
:root { --bg:#f6f4ee; --fg:#1d1b16; --muted:#6b665b; --panel:#fffdf7; --line:#d9d3c3; --board:#d9c58a; --board-edge:#8a7a55; --hole:#fff; --accent:#1e5aa8; --done:#2e9e4f; --test:#fff3c4; --test-edge:#b26a00;
  --display:"Source Sans 3", "Helvetica Neue", Arial, sans-serif; --mono:"JetBrains Mono", Menlo, Consolas, monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#15140f; --fg:#ece8dc; --muted:#a39d8e; --panel:#1f1d16; --line:#3a372c; --board:#8b7d4e; --board-edge:#d4c48a; --hole:#2a2718; --accent:#7fb0ff; --done:#6fd48e; --test:#332b12; --test-edge:#e0a040; color-scheme:dark } }
:root[data-theme="dark"] { --bg:#15140f; --fg:#ece8dc; --muted:#a39d8e; --panel:#1f1d16; --line:#3a372c; --board:#8b7d4e; --board-edge:#d4c48a; --hole:#2a2718; --accent:#7fb0ff; --done:#6fd48e; --test:#332b12; --test-edge:#e0a040; color-scheme:dark }
body { background:var(--bg); color:var(--fg); font-family:var(--display); font-size:15px; line-height:1.45;
  padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); padding-block:16px 32px; }
h1 { font-size:24px; margin:0 0 4px; text-wrap:balance } .sub { color:var(--muted); margin:0 0 16px; max-width:72ch }
.wrap { display:grid; grid-template-columns:260px minmax(0,1fr); gap:20px } @media (max-width:860px) { .wrap { grid-template-columns:1fr } }
.rail { min-width:0 } .card { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:12px }
.card h2 { font-size:12px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin:0 0 8px }
.steps { list-style:none; margin:0; padding:0 } .steps li { display:flex; gap:8px; align-items:center; padding:6px 8px; border-radius:6px; cursor:pointer }
.steps li.cur { background:var(--accent); color:var(--bg) } .steps li.done:not(.cur) { color:var(--muted) } .steps li.done .t { text-decoration:line-through }
.steps .n { font-family:var(--mono); font-size:12px; width:18px; flex:none } .steps input { margin:0 }
.main { min-width:0; display:flex; flex-direction:column; gap:14px }
.boardwrap { overflow-x:auto; background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:8px } svg { display:block; max-width:100%; height:auto }
.btns { display:flex; flex-wrap:wrap; gap:6px; align-items:center } button { font:inherit; font-size:13px; padding:6px 10px; border-radius:6px; border:1px solid var(--line); background:var(--panel); color:var(--fg); cursor:pointer }
button[aria-pressed="true"] { background:var(--accent); color:var(--bg); border-color:var(--accent) } button:focus-visible { outline:2px solid var(--accent); outline-offset:2px }
.step h3 { margin:0 0 8px; font-size:20px } .step p { margin:0 0 8px; max-width:72ch } .step ol, .step ul { margin:0 0 8px; padding-left:22px; max-width:72ch }
.test { background:var(--test); border:1px solid var(--test-edge); border-radius:6px; padding:10px 12px } .test h4 { margin:0 0 6px; font-size:13px; letter-spacing:.05em; text-transform:uppercase; color:var(--test-edge) }
table { border-collapse:collapse; width:100%; font-size:13px } th, td { text-align:left; padding:5px 8px; border-bottom:1px solid var(--line); vertical-align:top } th { font-size:11px; letter-spacing:.05em; text-transform:uppercase; color:var(--muted) }
td.m { font-family:var(--mono); font-variant-numeric:tabular-nums; white-space:nowrap } .tablewrap { overflow-x:auto } code { font-family:var(--mono); font-size:.92em }
.sw { display:inline-block; width:18px; height:7px; border-radius:3px; vertical-align:middle; margin-right:6px; border:1px solid var(--line) }
.lbl { font-family:var(--mono); font-size:9px; fill:var(--fg) } .prog { font-family:var(--mono); font-size:13px; color:var(--muted) }
</style>
<h1>Perfboard Build Guide</h1>
<p class="sub">Solder the main-node perfboard one step at a time, testing after each. Each wire says <b>bare</b> (tinned solid core laid straight along the row or column named, nothing in its way) or insulated (a crossing: use thin insulated wire). The drawing highlights only the parts and wires of the current step; everything else is faded. Coordinates are (column, row) from the top view; the underside view is mirrored. Ticks are saved in this browser.</p>
<div class="wrap">
  <div class="rail"><div class="card"><h2>Steps</h2><ol class="steps" id="steps"></ol><div class="prog" id="prog" style="margin-top:8px"></div></div></div>
  <div class="main">
    <div class="btns"><button id="b-prev">◀ Previous</button><button id="b-next">Next ▶</button><span style="flex:1"></span><button id="b-top" aria-pressed="true">Top</button><button id="b-under" aria-pressed="false">Underside</button><button id="b-all" aria-pressed="false">Show all wires</button></div>
    <div class="boardwrap"><svg id="board" xmlns="http://www.w3.org/2000/svg"></svg></div>
    <div class="card step" id="step"></div>
  </div>
</div>
<script>
const D = __DATA__;
const P = 20, C0 = 50, R0 = 50;
let cur = 0, mirror = false, showAll = false;
let done = {}; try { done = JSON.parse(localStorage.getItem("pb-build") || "{}"); } catch (e) {}
const save = () => { try { localStorage.setItem("pb-build", JSON.stringify(done)); } catch (e) {} };
const X = c => C0 + (mirror ? (D.cols - c) : (c - 1)) * P, Y = r => R0 + (r - 1) * P;
const svg = document.getElementById("board"), el = (n, a, t) => { const e = document.createElementNS("http://www.w3.org/2000/svg", n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; };
const hasCur = (arr, x) => (arr || []).includes(x);
function draw() {
  const st = D.steps[cur]; svg.innerHTML = "";
  const Wd = C0 + D.cols * P + 40, Hd = R0 + D.rows * P + 40;
  svg.setAttribute("viewBox", `0 0 ${Wd} ${Hd}`); svg.setAttribute("width", Wd); svg.setAttribute("height", Hd);
  svg.appendChild(el("rect", { x: C0 - P, y: R0 - P, width: (D.cols + 1) * P, height: (D.rows + 1) * P, rx: 6, fill: "var(--board)", stroke: "var(--board-edge)", "stroke-width": 2 }));
  for (let c = 1; c <= D.cols; c++) for (let r = 1; r <= D.rows; r++) svg.appendChild(el("circle", { cx: X(c), cy: Y(r), r: 3, fill: "var(--hole)", stroke: "var(--board-edge)", "stroke-width": .5 }));
  for (const c of [1, 5, 10, 15, 20, 25, 30, 34]) svg.appendChild(el("text", { x: X(c), y: R0 - P - 6, class: "lbl", "text-anchor": "middle" }, c));
  for (const r of [1, 5, 10, 15, 20, 25, 28]) svg.appendChild(el("text", { x: C0 - P - 6, y: Y(r) + 3, class: "lbl", "text-anchor": "end" }, r));
  svg.appendChild(el("text", { x: C0 - P, y: R0 - P - 20, class: "lbl", "font-size": 12, "font-weight": 600 }, (mirror ? "UNDERSIDE (mirrored)" : "TOP (parts side)") + "  —  step " + (cur + 1) + ": " + st.title));
  const dimOp = showAll ? .35 : .12;
  // headers and terminals
  for (const [name, [c, r, n]] of Object.entries(D.headers)) { const on = hasCur(st.headers, name) || (cur > 0 && name.startsWith("J_DK")); const x1 = Math.min(X(c), X(c + n - 1)); svg.appendChild(el("rect", { x: x1 - P / 2, y: Y(r) - P / 2, width: n * P, height: P, rx: 2, fill: hasCur(st.headers, name) ? "var(--accent)" : "none", stroke: "var(--fg)", "stroke-width": 1, "stroke-dasharray": "3,2", opacity: on ? .9 : dimOp })); svg.appendChild(el("text", { x: x1 - P / 2, y: Y(r) - P / 2 - 3, class: "lbl", opacity: on ? 1 : dimOp }, name)); }
  for (const [name, [c, r, n]] of Object.entries(D.terminals)) { const on = hasCur(st.terminals, name); const x1 = Math.min(X(c), X(c + n - 1)); svg.appendChild(el("rect", { x: x1 - P / 2, y: Y(r) - P / 2 - 4, width: n * P, height: P + 8, rx: 3, fill: on ? "var(--accent)" : "none", stroke: "#2e8b57", "stroke-width": 1.2, opacity: on ? .9 : dimOp })); svg.appendChild(el("text", { x: x1 - P / 2, y: Y(r) + P + 4, class: "lbl", opacity: on ? 1 : dimOp }, name)); }
  for (const [name, [c1, r1, c2, r2]] of Object.entries(D.parts)) { const on = hasCur(st.parts, name); svg.appendChild(el("line", { x1: X(c1), y1: Y(r1), x2: X(c2), y2: Y(r2), stroke: on ? "var(--accent)" : "#8a7a55", "stroke-width": on ? 6 : 4, opacity: on ? .95 : dimOp, "stroke-linecap": "round" })); svg.appendChild(el("text", { x: Math.max(X(c1), X(c2)) + 7, y: (Y(r1) + Y(r2)) / 2 + 3, class: "lbl", opacity: on ? 1 : dimOp }, name)); }
  for (const k in D.dk) { const [c, r] = D.dk[k]; svg.appendChild(el("rect", { x: X(c) - 4, y: Y(r) - 4, width: 8, height: 8, fill: "var(--fg)", opacity: .6 })); svg.appendChild(el("text", { x: X(c), y: Y(r) + (r < 8 ? -7 : 14), class: "lbl", "text-anchor": "middle", "font-size": 7, opacity: .8 }, k.slice(2))); }
  for (const b of D.buses) { const on = hasCur(st.buses, b.name); svg.appendChild(el("line", { x1: X(b.a[0]), y1: Y(b.a[1]), x2: X(b.b[0]), y2: Y(b.b[1]), stroke: b.c, "stroke-width": on ? 7 : 5, "stroke-linecap": "round", opacity: on ? .95 : (showAll ? .5 : .15) })); svg.appendChild(el("text", { x: X(b.a[0] > 20 ? b.b[0] : b.a[0]) + (mirror ? -6 : 6), y: Y(b.a[1]) - 6, class: "lbl", "font-weight": 600, fill: b.c, "text-anchor": mirror ? "end" : "start", opacity: on ? 1 : .4 }, b.name)); }
  for (const b of D.bridges) { const on = hasCur(st.bridges, b.name); svg.appendChild(el("line", { x1: X(b.a[0]), y1: Y(b.a[1]), x2: X(b.b[0]), y2: Y(b.b[1]), stroke: on ? "var(--accent)" : "#aaa", "stroke-width": 7, "stroke-linecap": "round", opacity: on ? .95 : dimOp })); }
  for (const w of D.wires) {
    const on = hasCur(st.wires, w.n); if (!on && !showAll) continue;
    const x1 = X(w.ha[0]), y1 = Y(w.ha[1]), x2 = X(w.hb[0]), y2 = Y(w.hb[1]);
    svg.appendChild(el("line", { x1, y1, x2, y2, stroke: w.c, "stroke-width": on ? 3 : 2, "stroke-linecap": "round", opacity: on ? .9 : .25 }));
    if (on) { for (const [x, y] of [[x1, y1], [x2, y2]]) svg.appendChild(el("circle", { cx: x, cy: y, r: 4.5, fill: w.c, stroke: "var(--fg)", "stroke-width": .8 })); const mx = (x1 + x2) / 2, my = (y1 + y2) / 2; svg.appendChild(el("rect", { x: mx - 8, y: my - 7, width: 16, height: 12, rx: 3, fill: "var(--panel)", stroke: w.c, "stroke-width": .8 })); svg.appendChild(el("text", { x: mx, y: my + 3, class: "lbl", "text-anchor": "middle", "font-weight": 600 }, w.n)); }
  }
}
function renderStep() {
  const st = D.steps[cur]; const box = document.getElementById("step");
  let h = `<h3>Step ${cur + 1} of ${D.steps.length}: ${st.title}</h3>`;
  h += `<p><label><input type="checkbox" id="done-cur" ${done[st.id] ? "checked" : ""}> Done and tested</label></p>`;
  h += "<ol>" + st.do.map(x => `<li>${x}</li>`).join("") + "</ol>";
  const ws = D.wires.filter(w => hasCur(st.wires, w.n));
  if (ws.length) {
    h += `<div class="tablewrap"><table><thead><tr><th>#</th><th>Net</th><th>From</th><th>at</th><th>To</th><th>at</th><th>Wire</th></tr></thead><tbody>`;
    for (const w of ws) h += `<tr><td class="m">${w.n}</td><td><span class="sw" style="background:${w.c}"></span>${w.net}</td><td>${w.a}</td><td class="m">(${w.ha})</td><td>${w.b}</td><td class="m">(${w.hb})</td><td>${w.kind.startsWith("bare") ? "<b>bare</b>" + w.kind.slice(4) : "insulated"}</td></tr>`;
    h += "</tbody></table></div>";
  }
  if (st.bridges && st.bridges.length) { const bs = D.bridges.filter(b => st.bridges.includes(b.name)); h += "<p>Solder bridge: " + bs.map(b => `<code>(${b.a}) – (${b.b})</code>`).join(", ") + "</p>"; }
  h += `<div class="test"><h4>Test before moving on</h4><ul>` + st.test.map(x => `<li>${x.replace(/`([^`]+)`/g, "<code>$1</code>")}</li>`).join("") + "</ul></div>";
  box.innerHTML = h;
  document.getElementById("done-cur").addEventListener("change", e => { done[st.id] = e.target.checked; save(); renderList(); });
}
function renderList() {
  const ol = document.getElementById("steps"); ol.innerHTML = "";
  D.steps.forEach((st, i) => { const li = document.createElement("li"); li.className = (i === cur ? "cur " : "") + (done[st.id] ? "done" : ""); li.innerHTML = `<span class="n">${i + 1}</span><input type="checkbox" ${done[st.id] ? "checked" : ""} aria-label="step ${i + 1} done"><span class="t">${st.title}</span>`; li.querySelector("input").addEventListener("change", e => { done[st.id] = e.target.checked; save(); renderList(); renderStep(); }); li.addEventListener("click", e => { if (e.target.tagName !== "INPUT") { cur = i; go(); } }); ol.appendChild(li); });
  const nd = D.steps.filter(s => done[s.id]).length; document.getElementById("prog").textContent = `${nd} / ${D.steps.length} steps done`;
}
function go() { mirror = D.steps[cur].side === "under"; press("b-top", !mirror); press("b-under", mirror); draw(); renderStep(); renderList(); }
const press = (id, v) => document.getElementById(id).setAttribute("aria-pressed", v);
document.getElementById("b-prev").onclick = () => { if (cur > 0) { cur--; go(); } };
document.getElementById("b-next").onclick = () => { if (cur < D.steps.length - 1) { cur++; go(); } };
document.getElementById("b-top").onclick = () => { mirror = false; press("b-top", true); press("b-under", false); draw(); };
document.getElementById("b-under").onclick = () => { mirror = true; press("b-top", false); press("b-under", true); draw(); };
document.getElementById("b-all").onclick = () => { showAll = !showAll; press("b-all", showAll); draw(); };
try { const t = location.hash.replace("#", ""); const i = D.steps.findIndex(s => s.id === t); if (i >= 0) cur = i; } catch (e) {}
go();
</script>
"""
html = html.replace("__DATA__", data)
open(OUT_HTML, "w").write(html); print("wrote", OUT_HTML, len(html), "bytes", len(STEPS), "steps")
