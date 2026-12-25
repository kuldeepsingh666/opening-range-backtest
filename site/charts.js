// Two SVG charts: a line of the running total, and a histogram. Both redraw at the width they are given.

const NS = "http://www.w3.org/2000/svg";

function add(parent, name, attributes = {}, text) {
  const el = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attributes)) el.setAttribute(key, value);
  if (text !== undefined) el.textContent = text;
  parent.append(el);
  return el;
}

function size(svg) {
  const { width, height } = svg.getBoundingClientRect();
  return { width: Math.round(width) || 640, height: Math.round(height) || 250 };
}

export function dollars(value) {
  const amount = Math.abs(Math.round(value)).toLocaleString("en-US");
  return `${value <= -0.5 ? "\u2212" : ""}$${amount}`;
}

function short(value) {
  const amount = Math.abs(value);
  const text = amount >= 1e6 ? `${+(amount / 1e6).toFixed(1)}M` : amount >= 1000 ? `${+(amount / 1000).toFixed(1)}k` : amount.toFixed(0);
  return `${value < 0 ? "\u2212" : ""}$${text}`;
}

/** Round axis values that cover low to high. */
export function ticks(low, high, about = 5) {
  const span = high - low || 1;
  const rough = span / about;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * power).find((s) => s >= rough);
  const out = [];
  for (let v = Math.ceil(low / step) * step; v <= high + step * 1e-9; v += step) out.push(Math.abs(v) < step / 1e6 ? 0 : v);
  return out;
}

/**
 * The running total over the trades. `split` is the first trade after publication, or null.
 * `labels` names each trade, such as its month.
 */
export function drawLine(svg, tip, { totals, labels, split, splitLabel }) {
  const { width, height } = size(svg);
  svg.replaceChildren();
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  const box = { left: 56, right: width - 12, top: 26, bottom: height - 28 };
  const points = [0, ...totals];
  const values = ticks(Math.min(...points), Math.max(...points));
  const step = values.length > 1 ? values[1] - values[0] : 1;
  const low = Math.min(...points, values[0]), high = Math.max(...points, values.at(-1)) + step * 0.05;
  const x = (i) => box.left + ((box.right - box.left) * i) / (points.length - 1);
  const y = (v) => box.bottom - ((box.bottom - box.top) * (v - low)) / (high - low);

  for (const v of values) {
    add(svg, "line", { x1: box.left, x2: box.right, y1: y(v), y2: y(v), class: v === 0 ? "zero" : "grid" });
    add(svg, "text", { x: box.left - 8, y: y(v) + 4, "text-anchor": "end" }, short(v));
  }
  if (labels) {
    let lastX = -Infinity, year = "";
    labels.forEach((label, i) => {
      if (label.slice(0, 4) === year) return;
      year = label.slice(0, 4);
      if (x(i) - lastX < 44 || x(i) > box.right - 26) return;
      lastX = x(i);
      add(svg, "text", { x: x(i), y: height - 8 }, year);
    });
  } else {
    add(svg, "text", { x: box.left, y: height - 8 }, "First trade");
    add(svg, "text", { x: box.right, y: height - 8, "text-anchor": "end" }, `Trade ${totals.length.toLocaleString("en-US")}`);
  }

  const path = (from, to) => points.slice(from, to + 1)
    .map((v, i) => `${i ? "L" : "M"}${x(from + i).toFixed(1)} ${y(v).toFixed(1)}`).join("");
  const last = points.length - 1;
  if (split === null) add(svg, "path", { d: path(0, last), class: "line" });
  else {
    if (split > 0) {
      add(svg, "path", { d: path(0, split), class: "line" });
      add(svg, "line", { x1: x(split), x2: x(split), y1: box.top - 6, y2: box.bottom, class: "split" });
    }
    add(svg, "path", { d: path(split, last), class: "line after" });
    if (split > 0) add(svg, "text", { x: box.right, y: 14, "text-anchor": "end", class: "strong" }, splitLabel);
  }

  const cross = add(svg, "line", { y1: box.top, y2: box.bottom, class: "cross", visibility: "hidden" });
  const dot = add(svg, "circle", { r: 5, class: "dot", visibility: "hidden" });
  const show = (i) => {
    const on = i !== null;
    for (const el of [cross, dot]) el.setAttribute("visibility", on ? "visible" : "hidden");
    tip.hidden = !on;
    if (!on) return;
    cross.setAttribute("x1", x(i));
    cross.setAttribute("x2", x(i));
    dot.setAttribute("cx", x(i));
    dot.setAttribute("cy", y(points[i]));
    const where = i === 0 ? "Start" : `Trade ${i.toLocaleString("en-US")}${labels ? `, ${monthName(labels[i - 1])}` : ""}`;
    place(tip, svg, x(i), y(points[i]), dollars(points[i]), where);
  };
  hover(svg, points.length, (px) => ((px - box.left) / (box.right - box.left)) * (points.length - 1), show);
}

/** A curve of chances from 0 to 1 over a number of trades. `marks` are [trades, label] points on it. */
export function drawChance(svg, tip, { chance, most, marks }) {
  const { width, height } = size(svg);
  svg.replaceChildren();
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  const box = { left: 44, right: width - 12, top: 14, bottom: height - 28 };
  const x = (n) => box.left + ((box.right - box.left) * n) / most;
  const y = (p) => box.bottom - (box.bottom - box.top) * p;
  for (const p of [0, 0.25, 0.5, 0.75, 1]) {
    add(svg, "line", { x1: box.left, x2: box.right, y1: y(p), y2: y(p), class: p ? "grid" : "zero" });
    add(svg, "text", { x: box.left - 8, y: y(p) + 4, "text-anchor": "end" }, `${100 * p}%`);
  }
  for (const n of ticks(0, most, 4)) {
    const end = n > most * 0.95;
    add(svg, "text", { x: x(n), y: height - 8, "text-anchor": end ? "end" : n ? "middle" : "start" }, n ? n.toLocaleString("en-US") : "0 trades");
  }
  const steps = Array.from({ length: 121 }, (_, i) => (most * i) / 120);
  add(svg, "path", { d: steps.map((n, i) => `${i ? "L" : "M"}${x(n).toFixed(1)} ${y(chance(n)).toFixed(1)}`).join(""), class: "line" });
  for (const [n, label] of marks) {
    add(svg, "circle", { cx: x(n), cy: y(chance(n)), r: 5, class: "dot hot" });
    add(svg, "text", { x: x(n) + 10, y: y(chance(n)) + 18, class: "strong" }, label);
  }
  const dot = add(svg, "circle", { r: 5, class: "dot", visibility: "hidden" });
  hover(svg, most + 1, (px) => ((px - box.left) / (box.right - box.left)) * most, (n) => {
    dot.setAttribute("visibility", n === null ? "hidden" : "visible");
    tip.hidden = n === null;
    if (n === null) return;
    dot.setAttribute("cx", x(n));
    dot.setAttribute("cy", y(chance(n)));
    place(tip, svg, x(n), y(chance(n)), `${Math.round(100 * chance(n))}%`, `After ${n.toLocaleString("en-US")} trades`);
  });
}

/** Bars of how often each value came up. `marks` are [value, label] lines; bars left of `below` are accented. */
export function drawBars(svg, tip, { bars, runs, marks, below = -Infinity, unit }) {
  const { width, height } = size(svg);
  svg.replaceChildren();
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  const box = { left: 6, right: width - 6, top: 30, bottom: height - 28 };
  const { from, width: step, counts } = bars;
  const to = from + step * counts.length;
  const low = Math.min(from, ...marks.map(([v]) => v)), high = Math.max(to, ...marks.map(([v]) => v));
  const x = (v) => box.left + ((box.right - box.left) * (v - low)) / (high - low || 1);
  const most = Math.max(...counts);

  counts.forEach((count, i) => {
    const left = x(from + step * i), wide = Math.max(1, x(from + step * (i + 1)) - left - 1.5);
    const tall = count ? Math.max(1, ((box.bottom - box.top) * count) / most) : 0;
    add(svg, "rect", {
      x: left, y: box.bottom - tall, width: wide, height: tall, rx: Math.min(2, wide / 2),
      class: from + step * (i + 0.5) < below ? "bar losing" : "bar", "data-i": i,
    });
  });
  add(svg, "line", { x1: box.left, x2: box.right, y1: box.bottom, y2: box.bottom, class: "zero" });
  for (const v of ticks(low, high, Math.max(3, Math.floor(width / 110)))) {
    if (x(v) > box.left + 14 && x(v) < box.right - 18) add(svg, "text", { x: x(v), y: height - 8, "text-anchor": "middle" }, short(v));
  }
  for (const [value, label] of marks) {
    const at = x(value), end = at > width * 0.62;
    add(svg, "line", { x1: at, x2: at, y1: 20, y2: box.bottom, class: "mark" });
    add(svg, "text", { x: at + (end ? 4 : -4), y: 13, "text-anchor": end ? "end" : "start", class: "strong" }, label);
  }
  const rects = [...svg.querySelectorAll("rect")];
  hover(svg, counts.length, (px) => (low + ((px - box.left) / (box.right - box.left)) * (high - low) - from) / step - 0.5, (i) => {
    rects.forEach((r, k) => r.classList.toggle("on", k === i));
    tip.hidden = i === null;
    if (i === null) return;
    const share = (100 * counts[i]) / runs;
    place(tip, svg, x(from + step * (i + 0.5)), box.bottom - ((box.bottom - box.top) * counts[i]) / most,
      `${share < 0.1 ? "Under 0.1" : share.toFixed(1)}% of runs`,
      `${unit} ${dollars(from + step * i)} to ${dollars(from + step * (i + 1))}`);
  });
}

export function monthName(label) {
  const [year, month] = label.split("-").map(Number);
  return `${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][month - 1]} ${year}`;
}

/** Pointer and arrow keys pick a point; leaving, Escape or losing focus lets go of it. */
function hover(svg, count, indexAt, show) {
  let now = null;
  const pick = (i) => show((now = i === null ? null : Math.max(0, Math.min(count - 1, Math.round(i)))));
  svg.onpointermove = svg.onpointerdown = (e) => pick(indexAt(e.clientX - svg.getBoundingClientRect().left));
  svg.onpointerleave = svg.onblur = () => pick(null);
  svg.onkeydown = (e) => {
    const move = { ArrowLeft: -1, ArrowRight: 1, PageDown: -20, PageUp: 20 }[e.key];
    if (move) pick((now ?? (move > 0 ? -1 : count)) + move);
    else if (e.key === "Home") pick(0);
    else if (e.key === "End") pick(count - 1);
    else if (e.key === "Escape") pick(null);
    else return;
    e.preventDefault();
  };
}

function place(tip, svg, x, y, value, where) {
  tip.replaceChildren(Object.assign(document.createElement("b"), { textContent: value }), where);
  const half = tip.offsetWidth / 2;
  tip.style.left = `${Math.max(half, Math.min(size(svg).width - half, x))}px`;
  tip.style.top = `${Math.max(0, y - tip.offsetHeight - 12)}px`;
}
