// Draws the lead-time chart from the table beneath it, so both always show the same numbers.
(function () {
  const box = document.getElementById("lead"), table = document.getElementById("lead-data");
  const total = Number(table.dataset.total);
  const rows = [...table.tBodies[0].rows].map(r => [...r.cells].map(c => Number(c.textContent)));
  const series = [{ name: "Score", css: "score", at: 1 }, { name: "Equity / assets", css: "ratio", at: 2 }];
  const NS = "http://www.w3.org/2000/svg";
  const add = (parent, tag, attrs, text) => {
    const e = parent.appendChild(document.createElementNS(NS, tag));
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  };
  const tip = document.createElement("div");
  tip.className = "tip";
  tip.hidden = true;

  function draw() {
    const w = box.clientWidth, h = 320, m = { l: 40, r: w < 480 ? 14 : 116, t: 14, b: 46 };
    const x = q => m.l + 10 + (8 - q) / 7 * (w - m.l - m.r - 20);
    const y = v => m.t + (1 - v) * (h - m.t - m.b);
    box.replaceChildren(tip);
    const svg = add(box, "svg", { width: w, height: h, role: "img", "aria-label": "Line chart. The numbers are in the table below." });
    for (const v of [0, .25, .5, .75, 1]) {
      add(svg, "line", { x1: m.l, x2: w - m.r, y1: y(v), y2: y(v), class: "grid" });
      add(svg, "text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, Math.round(v * 100) + "%");
    }
    rows.forEach(r => add(svg, "text", { x: x(r[0]), y: h - m.b + 20, "text-anchor": "middle" }, r[0]));
    add(svg, "text", { x: (m.l + w - m.r) / 2, y: h - 6, "text-anchor": "middle" }, "Quarters before failure");
    const cross = add(svg, "line", { y1: m.t, y2: h - m.b, class: "cross", visibility: "hidden" });
    for (const s of series) {
      add(svg, "polyline", { points: rows.map(r => x(r[0]) + "," + y(r[s.at] / total)).join(" "), class: "line " + s.css });
      rows.forEach(r => add(svg, "circle", { cx: x(r[0]), cy: y(r[s.at] / total), r: 4.5, class: "dot " + s.css }));
      const last = rows.find(r => r[0] === 1);
      if (w >= 480) add(svg, "text", { x: x(1) + 12, y: y(last[s.at] / total) + 4, class: "label" }, s.name);
    }
    svg.addEventListener("pointermove", e => {
      const px = e.clientX - svg.getBoundingClientRect().left;
      const r = rows.reduce((a, b) => Math.abs(x(b[0]) - px) < Math.abs(x(a[0]) - px) ? b : a);
      cross.setAttribute("x1", x(r[0])); cross.setAttribute("x2", x(r[0])); cross.setAttribute("visibility", "visible");
      tip.hidden = false;
      tip.replaceChildren(...[`${r[0]} quarter${r[0] > 1 ? "s" : ""} before`, ...series.map(s => `${s.name}: ${r[s.at]} of ${total}`)]
        .map(t => Object.assign(document.createElement("div"), { textContent: t })));
      tip.style.left = Math.min(Math.max(x(r[0]) - tip.offsetWidth / 2, 0), w - tip.offsetWidth) + "px";
    });
    svg.addEventListener("pointerleave", () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); });
  }
  let width = 0;
  new ResizeObserver(() => { if (box.clientWidth !== width) { width = box.clientWidth; draw(); } }).observe(box);
})();
