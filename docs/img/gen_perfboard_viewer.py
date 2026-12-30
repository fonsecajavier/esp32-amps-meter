# Builds docs/perfboard-viewer.html: an interactive view of the perfboard wiring where each
# net group can be shown/hidden, the board can be flipped, and wires ticked off as soldered.
# Usage: python3 -I gen_perfboard_viewer.py ../perfboard-viewer.html
import sys, io, json, os, contextlib
here = os.path.dirname(os.path.abspath(__file__))
OUT_HTML = sys.argv[1]
ns = {}
sys.argv = ["x", os.devnull]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(os.path.join(here, "draw_perfboard_wiring.py")).read(), ns)

GROUP = lambda net: ("3V3" if net == "3V3" else "GND" if net.startswith("GND") else "5V" if net.startswith("5V") else
                     "midrail" if net == "mid-rail" else "clamps" if net.startswith("clamp") else "i2c" if net in ("SDA", "SCL") else
                     "sd" if net.startswith("SD") else "buzzer" if net == "buzzer" else
                     "tftdisp" if net in ("TFT VDD", "TFT GND", "TFT SCL", "TFT SDA", "TFT CS", "TFT DC", "TFT RES", "TFT BLK") else "tftenc")
wires = [{"n": i, "net": net, "a": a, "ha": list(ha), "b": b, "hb": list(hb), "c": c, "g": GROUP(net), "kind": ns["KIND"][i]}
         for i, (net, a, ha, b, hb, c) in enumerate(ns["W"], 1)]
buses = [{"name": n, "a": list(a), "b": list(b), "c": c, "g": "3V3" if "3V3" in n else "GND" if "GND" in n else "midrail" if "mid" in n else "5V"} for n, a, b, c in ns["BUSES"]]
dk = {k: list(v) for k, v in ns["DK"].items() if ":" in k}
parts = {  # top-side parts for the top view: label, holes
  "headers": [["J_DK top", 4, 3, 22], ["J_DK bottom", 4, 12, 22], ["J_SHT41", 23, 18, 4], ["J_RTC", 28, 18, 4], ["J_SD", 23, 22, 6], ["J_BUZ", 30, 22, 3], ["J_TFT", 22, 27, 12]],
  "terminals": [["J1", 14, 27, 2], ["J2", 16, 27, 2], ["J3", 18, 27, 2], ["J4", 20, 27, 2]],
  "parts": [["R1 10k", 12, 15, 12, 20], ["R2 10k", 12, 22, 12, 26], ["C1 100µF", 16, 20, 17, 20], ["C6 10000µF", 4, 18, 7, 18], ["C7 10000µF", 4, 25, 7, 25], ["R8 10k", 10, 17, 10, 20], ["R9 10k", 10, 21, 10, 24],
            ["R4 1k", 14, 25, 14, 23], ["R5 1k", 16, 25, 16, 23], ["R6 1k", 18, 25, 18, 23], ["R7 1k", 20, 25, 20, 23],
            ["C2 104", 14, 22, 15, 22], ["C3 104", 16, 22, 17, 22], ["C4 104", 18, 22, 19, 22], ["C5 104", 20, 22, 21, 22]],
  "bridges": [[14, 22, 14, 23], [16, 22, 16, 23], [18, 22, 18, 23], [20, 22, 20, 23], [10, 20, 10, 21]],
}
data = json.dumps({"wires": wires, "buses": buses, "dk": dk, "parts": parts, "cols": 34, "rows": 28})

GROUPS = [("3V3", "3V3 (red)", "#e53935"), ("GND", "GND (black)", "#222"), ("5V", "5 V bus, optional (pink)", "#c2185b"),
          ("midrail", "1.65 V mid-rail (yellow)", "#e0b000"), ("clamps", "Clamp tips → GPIO4-7", "#2e9e4f"),
          ("i2c", "I2C: SHT41 + DS3231 → 8/9", "#5c7a8a"), ("sd", "SD card SPI → 47/39/40/42", "#777"),
          ("buzzer", "Buzzer → 41", "#e0b000"), ("tftdisp", "TFT display → 10-12, 15-17", "#00acc1"), ("tftenc", "Encoder + K0 → 13/14/18/21", "#d81b60")]
groups_html = "".join(f'<label class="g"><input type="checkbox" id="g-{k}" data-g="{k}" checked><span class="sw" style="background:{c}"></span>{t}<span class="cnt" id="cnt-{k}"></span></label>' for k, t, c in GROUPS)

html = """<title>Perfboard Wiring</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap">
<style>
/* layout: controls rail on the left, board drawing + wire table on the right; stacks on phones */
:root { --bg:#f6f4ee; --fg:#1d1b16; --muted:#6b665b; --panel:#fffdf7; --line:#d9d3c3; --board:#d9c58a; --board-edge:#8a7a55; --hole:#fff; --accent:#1e5aa8; --done:#2e9e4f;
  --display:"Source Sans 3", "Helvetica Neue", Arial, sans-serif; --mono:"JetBrains Mono", Menlo, Consolas, monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#15140f; --fg:#ece8dc; --muted:#a39d8e; --panel:#1f1d16; --line:#3a372c; --board:#8b7d4e; --board-edge:#d4c48a; --hole:#2a2718; --accent:#7fb0ff; --done:#6fd48e; color-scheme:dark } }
:root[data-theme="dark"] { --bg:#15140f; --fg:#ece8dc; --muted:#a39d8e; --panel:#1f1d16; --line:#3a372c; --board:#8b7d4e; --board-edge:#d4c48a; --hole:#2a2718; --accent:#7fb0ff; --done:#6fd48e; color-scheme:dark }
body { background:var(--bg); color:var(--fg); font-family:var(--display); font-size:15px; line-height:1.4;
  padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); padding-block:16px 32px; }
h1 { font-size:24px; margin:0 0 4px; text-wrap:balance } .sub { color:var(--muted); margin:0 0 16px; max-width:70ch }
.wrap { display:grid; grid-template-columns:280px minmax(0,1fr); gap:20px } @media (max-width:860px) { .wrap { grid-template-columns:1fr } }
.rail { display:flex; flex-direction:column; gap:12px; min-width:0 }
.card { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:12px }
.card h2 { font-size:12px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin:0 0 8px }
.g { display:flex; align-items:center; gap:8px; padding:4px 0; cursor:pointer } .g input { margin:0 } .sw { width:22px; height:8px; border-radius:3px; border:1px solid var(--line); flex:none }
.cnt { margin-left:auto; color:var(--muted); font-family:var(--mono); font-size:12px }
.btns { display:flex; flex-wrap:wrap; gap:6px } button { font:inherit; font-size:13px; padding:6px 10px; border-radius:6px; border:1px solid var(--line); background:var(--panel); color:var(--fg); cursor:pointer }
button:focus-visible, input:focus-visible { outline:2px solid var(--accent); outline-offset:2px } button[aria-pressed="true"] { background:var(--accent); color:var(--bg); border-color:var(--accent) }
.prog { font-family:var(--mono); font-size:13px } .bar { height:6px; background:var(--line); border-radius:3px; overflow:hidden; margin-top:6px } .bar i { display:block; height:100%; background:var(--done) }
.main { min-width:0; display:flex; flex-direction:column; gap:16px }
.boardwrap { overflow-x:auto; background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:8px } svg { display:block; max-width:100%; height:auto }
.tip { position:fixed; pointer-events:none; background:var(--fg); color:var(--bg); font-family:var(--mono); font-size:12px; padding:6px 8px; border-radius:6px; max-width:320px; z-index:5 }
table { border-collapse:collapse; width:100%; font-size:14px } th, td { text-align:left; padding:6px 8px; border-bottom:1px solid var(--line); vertical-align:top } th { font-size:12px; letter-spacing:.05em; text-transform:uppercase; color:var(--muted) }
td.m { font-family:var(--mono); font-variant-numeric:tabular-nums; white-space:nowrap } tr.done td { color:var(--muted); text-decoration:line-through } tr.done td.chk { text-decoration:none }
.tablewrap { overflow-x:auto } .legend { color:var(--muted); font-size:13px }
.wire { cursor:pointer } .wire.done { opacity:.25 } .wire.hot line { stroke-width:6 } .lbl { font-family:var(--mono); font-size:9px; fill:var(--fg) }
@media (prefers-reduced-motion: no-preference) { .wire line { transition:stroke-width .12s } }
</style>
<h1>Perfboard Wiring</h1>
<p class="sub">Main node perfboard, 7 × 9 cm, 34 × 28 holes. Show one net group at a time, flip to the underside you'll actually solder, hover a wire for its two holes, and click wires to tick them off as you go. Ticks are saved in this browser.</p>
<div class="wrap">
  <div class="rail">
    <div class="card"><h2>View</h2><div class="btns"><button id="b-top" aria-pressed="true">Top (parts side)</button><button id="b-under" aria-pressed="false">Underside (mirrored)</button></div>
      <div class="btns" style="margin-top:8px"><button id="b-nums" aria-pressed="true">Wire numbers</button><button id="b-pins" aria-pressed="true">Part outlines</button></div></div>
    <div class="card"><h2>Net groups</h2>__GROUPS__<div class="btns" style="margin-top:8px"><button id="b-all">All</button><button id="b-none">None</button><button id="b-solo">Power only</button></div></div>
    <div class="card"><h2>Progress</h2><div class="prog"><span id="p-done">0</span> / <span id="p-total">0</span> wires soldered</div><div class="bar"><i id="p-bar" style="width:0"></i></div>
      <div class="btns" style="margin-top:8px"><button id="b-reset">Clear ticks</button></div></div>
    <div class="card legend">Thick lines are bare bus wires soldered at every hole they touch. Thin lines are insulated wires soldered only at their two dots; the path between is free. Dark squares are the DevKit socket pins. Coordinates are (column, row) from the top view; on the underside the columns run right to left.</div>
  </div>
  <div class="main">
    <div class="boardwrap"><svg id="board" xmlns="http://www.w3.org/2000/svg"></svg></div>
    <div class="card"><h2>Wires in the groups shown</h2><div class="tablewrap"><table><thead><tr><th>#</th><th>Net</th><th>From</th><th>at (col,row)</th><th>To</th><th>at (col,row)</th><th>Wire</th><th>Done</th></tr></thead><tbody id="rows"></tbody></table></div></div>
  </div>
</div>
<div class="tip" id="tip" hidden></div>
<script>
const D = __DATA__;
const P = 20, C0 = 50, R0 = 50;
let mirror = false, showNums = true, showParts = true;
let done = {}; try { done = JSON.parse(localStorage.getItem("pb-done") || "{}"); } catch (e) { done = {}; }
const saveDone = () => { try { localStorage.setItem("pb-done", JSON.stringify(done)); } catch (e) {} };
const X = c => C0 + (mirror ? (D.cols - c) : (c - 1)) * P, Y = r => R0 + (r - 1) * P;
const on = () => Object.fromEntries([...document.querySelectorAll('input[data-g]')].map(i => [i.dataset.g, i.checked]));
const svg = document.getElementById("board"), tip = document.getElementById("tip"), rows = document.getElementById("rows");
const el = (n, a, t) => { const e = document.createElementNS("http://www.w3.org/2000/svg", n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; };
function draw() {
  const vis = on(); svg.innerHTML = "";
  const Wd = C0 + D.cols * P + 40, Hd = R0 + D.rows * P + 40;
  svg.setAttribute("viewBox", `0 0 ${Wd} ${Hd}`); svg.setAttribute("width", Wd); svg.setAttribute("height", Hd);
  svg.appendChild(el("rect", { x: C0 - P, y: R0 - P, width: (D.cols + 1) * P, height: (D.rows + 1) * P, rx: 6, fill: "var(--board)", stroke: "var(--board-edge)", "stroke-width": 2 }));
  for (let c = 1; c <= D.cols; c++) for (let r = 1; r <= D.rows; r++) svg.appendChild(el("circle", { cx: X(c), cy: Y(r), r: 3, fill: "var(--hole)", stroke: "var(--board-edge)", "stroke-width": .5 }));
  for (const c of [1, 5, 10, 15, 20, 25, 30, 34]) svg.appendChild(el("text", { x: X(c), y: R0 - P - 6, class: "lbl", "text-anchor": "middle" }, c));
  for (const r of [1, 5, 10, 15, 20, 25, 28]) svg.appendChild(el("text", { x: C0 - P - 6, y: Y(r) + 3, class: "lbl", "text-anchor": "end" }, r));
  svg.appendChild(el("text", { x: C0 - P, y: R0 - P - 20, class: "lbl", "font-size": 12, "font-weight": 600 }, mirror ? "UNDERSIDE (mirrored: column 1 on the right)" : "TOP (parts side)"));
  if (showParts) {
    for (const [name, c, r, n] of D.parts.headers) { const x1 = Math.min(X(c), X(c + n - 1)); svg.appendChild(el("rect", { x: x1 - P / 2, y: Y(r) - P / 2, width: n * P, height: P, rx: 2, fill: "none", stroke: "var(--fg)", "stroke-width": 1, "stroke-dasharray": "3,2", opacity: .7 })); svg.appendChild(el("text", { x: x1 - P / 2, y: Y(r) - P / 2 - 3, class: "lbl" }, name)); }
    for (const [name, c, r, n] of D.parts.terminals) { const x1 = Math.min(X(c), X(c + n - 1)); svg.appendChild(el("rect", { x: x1 - P / 2, y: Y(r) - P / 2 - 4, width: n * P, height: P + 8, rx: 3, fill: "none", stroke: "#2e8b57", "stroke-width": 1.2, opacity: .8 })); svg.appendChild(el("text", { x: x1 - P / 2, y: Y(r) + P + 4, class: "lbl" }, name)); }
    for (const [c1, r1, c2, r2] of (D.parts.bridges || [])) svg.appendChild(el("line", { x1: X(c1), y1: Y(r1), x2: X(c2), y2: Y(r2), stroke: "#aaa", "stroke-width": 7, "stroke-linecap": "round", opacity: .8 }));
    for (const [name, c1, r1, c2, r2] of D.parts.parts) { svg.appendChild(el("line", { x1: X(c1), y1: Y(r1), x2: X(c2), y2: Y(r2), stroke: "#8a7a55", "stroke-width": 4, opacity: .7 })); svg.appendChild(el("text", { x: X(c1) + 8, y: (Y(r1) + Y(r2)) / 2 + 3, class: "lbl" }, name)); }
  }
  for (const k in D.dk) { const [c, r] = D.dk[k]; svg.appendChild(el("rect", { x: X(c) - 4, y: Y(r) - 4, width: 8, height: 8, fill: "var(--fg)", opacity: .75 })); if (showParts) svg.appendChild(el("text", { x: X(c), y: Y(r) + (r < 8 ? -7 : 14), class: "lbl", "text-anchor": "middle", "font-size": 7 }, k.slice(2))); }
  for (const b of D.buses) { if (!vis[b.g]) continue; svg.appendChild(el("line", { x1: X(b.a[0]), y1: Y(b.a[1]), x2: X(b.b[0]), y2: Y(b.b[1]), stroke: b.c, "stroke-width": 5, "stroke-linecap": "round", opacity: .9 })); svg.appendChild(el("text", { x: X(b.a[0] > 20 ? b.b[0] : b.a[0]) + (mirror ? -6 : 6), y: Y(b.a[1]) - 6, class: "lbl", "font-weight": 600, fill: b.c, "text-anchor": mirror ? "end" : "start" }, b.name)); }
  let shown = 0; rows.innerHTML = "";
  for (const w of D.wires) {
    if (!vis[w.g]) continue; shown++;
    const g = el("g", { class: "wire" + (done[w.n] ? " done" : ""), tabindex: 0, role: "button", "aria-label": `wire ${w.n} ${w.net}` });
    const x1 = X(w.ha[0]), y1 = Y(w.ha[1]), x2 = X(w.hb[0]), y2 = Y(w.hb[1]);
    g.appendChild(el("line", { x1, y1, x2, y2, stroke: w.c, "stroke-width": 2.6, "stroke-linecap": "round", opacity: .85 }));
    for (const [x, y] of [[x1, y1], [x2, y2]]) g.appendChild(el("circle", { cx: x, cy: y, r: 4.5, fill: w.c, stroke: "var(--fg)", "stroke-width": .8 }));
    if (showNums) { const mx = (x1 + x2) / 2, my = (y1 + y2) / 2; g.appendChild(el("rect", { x: mx - 8, y: my - 7, width: 16, height: 12, rx: 3, fill: "var(--panel)", stroke: w.c, "stroke-width": .8 })); g.appendChild(el("text", { x: mx, y: my + 3, class: "lbl", "text-anchor": "middle", "font-weight": 600 }, w.n)); }
    const info = `#${w.n} ${w.net}\\n${w.a} (${w.ha}) → ${w.b} (${w.hb})`;
    g.addEventListener("mouseenter", e => { g.classList.add("hot"); tip.textContent = info; tip.hidden = false; });
    g.addEventListener("mousemove", e => { tip.style.left = (e.clientX + 14) + "px"; tip.style.top = (e.clientY + 14) + "px"; });
    g.addEventListener("mouseleave", () => { g.classList.remove("hot"); tip.hidden = true; });
    const toggle = () => { done[w.n] = !done[w.n]; saveDone(); draw(); };
    g.addEventListener("click", toggle); g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } });
    svg.appendChild(g);
    const tr = document.createElement("tr"); if (done[w.n]) tr.className = "done";
    tr.innerHTML = `<td class="m">${w.n}</td><td><span class="sw" style="background:${w.c};display:inline-block;vertical-align:middle;margin-right:6px"></span>${w.net}</td><td>${w.a}</td><td class="m">(${w.ha})</td><td>${w.b}</td><td class="m">(${w.hb})</td><td>${w.kind}</td><td class="chk"><input type="checkbox" id="d-${w.n}" ${done[w.n] ? "checked" : ""} aria-label="wire ${w.n} done"></td>`;
    tr.querySelector("input").addEventListener("change", toggle); rows.appendChild(tr);
  }
  const total = D.wires.length, nd = D.wires.filter(w => done[w.n]).length;
  document.getElementById("p-done").textContent = nd; document.getElementById("p-total").textContent = total; document.getElementById("p-bar").style.width = (100 * nd / total) + "%";
  for (const i of document.querySelectorAll('input[data-g]')) { const ws = D.wires.filter(w => w.g === i.dataset.g); document.getElementById("cnt-" + i.dataset.g).textContent = ws.filter(w => done[w.n]).length + "/" + ws.length; }
}
const press = (id, v) => document.getElementById(id).setAttribute("aria-pressed", v);
document.getElementById("b-top").onclick = () => { mirror = false; press("b-top", true); press("b-under", false); draw(); };
document.getElementById("b-under").onclick = () => { mirror = true; press("b-top", false); press("b-under", true); draw(); };
document.getElementById("b-nums").onclick = e => { showNums = !showNums; press("b-nums", showNums); draw(); };
document.getElementById("b-pins").onclick = e => { showParts = !showParts; press("b-pins", showParts); draw(); };
document.getElementById("b-all").onclick = () => { document.querySelectorAll('input[data-g]').forEach(i => i.checked = true); draw(); };
document.getElementById("b-none").onclick = () => { document.querySelectorAll('input[data-g]').forEach(i => i.checked = false); draw(); };
document.getElementById("b-solo").onclick = () => { document.querySelectorAll('input[data-g]').forEach(i => i.checked = ["3V3", "GND", "5V", "midrail"].includes(i.dataset.g)); draw(); };
document.getElementById("b-reset").onclick = () => { done = {}; saveDone(); draw(); };
document.querySelectorAll('input[data-g]').forEach(i => i.addEventListener("change", draw));
draw();
</script>
"""
html = html.replace("__GROUPS__", groups_html).replace("__DATA__", data)
open(OUT_HTML, "w").write(html); print("wrote", OUT_HTML, len(html), "bytes")
