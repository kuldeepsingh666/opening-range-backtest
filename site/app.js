import { drawBars, drawChance, drawLine, dollars } from "./charts.js";
import { chanceToNotice, netResults, random, readTrades, resample, runningTotal, runsFor, spread, summary, tradesToNotice } from "./stats.js";

const $ = (id) => document.getElementById(id);
const COSTS = {
  none: { commission: 0, slippage: 0, note: "No commission, and every order fills at the price it asked for." },
  usual: { commission: 4.5, slippage: 5, note: "Costs as published: $4.50 a side in commission, and $5 for each order that isn't a limit order." },
  high: { commission: 4.5, slippage: 15, note: "$4.50 a side in commission, and $15 for each order that isn't a limit order. That's two price steps worse than published." },
};
const LARGEST_FILE = 2_000_000;
const redraw = new Map();       // svg id -> how to draw it again when its width changes

// ---------------------------------------------------------------- random runs, in a worker where there is one

let worker = null, lastId = 0;
const waiting = new Map();
try {
  worker = new Worker("worker.js", { type: "module" });
  worker.onmessage = ({ data }) => { waiting.get(data.id)?.done(data.result); waiting.delete(data.id); };
  worker.onerror = () => {
    worker = null;
    for (const { net, options, done } of waiting.values()) done(resample(net, options));
    waiting.clear();
  };
} catch { worker = null; }

function runMany(net) {
  const options = { runs: runsFor(net.length) };
  if (!worker) return new Promise((done) => setTimeout(() => done(resample(net, options))));
  return new Promise((done) => {
    waiting.set(++lastId, { net, options, done });
    worker.postMessage({ id: lastId, net, options });
  });
}

// ---------------------------------------------------------------- parts shared by both sets of trades

const percent = (share) => `${(100 * share).toFixed(1)}%`;
const lineChart = (id, options) => draw(id, () => drawLine($(`${id}-chart`), $(`${id}-tip`), options));
const barChart = (id, options) => draw(id, () => drawBars($(`${id}-chart`), $(`${id}-tip`), options));

function draw(id, how) {
  redraw.set(`${id}-chart`, how);
  how();
}

function showFigures(list, net) {
  const s = summary(net);
  const figures = [
    [dollars(s.total), "Net result"],
    [dollars(s.average), "Average trade"],
    [percent(s.winners), "Winners"],
    [Number.isFinite(s.profitFactor) ? `$${s.profitFactor.toFixed(2)}` : "No losses", "Won per $1 lost"],
    [dollars(s.worstFall), "Worst fall"],
    [s.trades.toLocaleString("en-US"), "Trades"],
  ];
  list.replaceChildren(...figures.map(([value, name]) => {
    const row = document.createElement("div");
    row.append(Object.assign(document.createElement("dt"), { textContent: name }), Object.assign(document.createElement("dd"), { textContent: value }));
    return row;
  }));
}

export function averageSentence({ low, high }) {
  const range = `In 95% of the runs, the average trade was between ${dollars(low)} and ${dollars(high)}.`;
  if (low > 0) return `${range} That stays above zero, so luck alone is an unlikely reason for the profit.`;
  if (high < 0) return `${range} That stays below zero, so bad luck alone is an unlikely reason for the loss.`;
  return `${range} That includes zero, so these trades can't show whether there's an edge.`;
}

export function fallSentence({ fallMedian, fallBad, fallRank }, actual) {
  const share = Math.round(100 * fallRank);
  return `Half of the runs had a worst fall of more than ${dollars(fallMedian)}, and 1 in 20 had one of more than ${dollars(fallBad)}. ` +
    `The real one was ${dollars(actual)}, larger than in ${share}% of the runs.`;
}

const newest = {};
async function showLuck(prefix, net) {
  const mine = (newest[prefix] = (newest[prefix] ?? 0) + 1);
  const result = await runMany(net);
  if (mine !== newest[prefix]) return;          // the visitor has chosen something else since
  const s = summary(net);
  $(`${prefix}average-text`).textContent = averageSentence(result);
  $(`${prefix}fall-text`).textContent = fallSentence(result, s.worstFall);
  barChart(`${prefix}average`, { bars: result.averageBars, runs: result.runs, below: 0, marks: [[s.average, `Real average ${dollars(s.average)}`]], unit: "Average of" });
  barChart(`${prefix}fall`, { bars: result.fallBars, runs: result.runs, marks: [[s.worstFall, `Real worst fall ${dollars(s.worstFall)}`]], unit: "Worst fall of" });
}

// ---------------------------------------------------------------- the strategy

function showStrategy(data) {
  const chosen = Object.fromEntries(new FormData($("controls")));
  const { note, ...costs } = COSTS[chosen.costs];
  const options = { ...costs, equalRisk: chosen.size === "risk" };
  const [from, to] = { all: [0], published: [0, data.published_trades], after: [data.published_trades] }[chosen.period];
  const trades = data.trades.slice(from, to);
  const net = netResults(trades, options);

  $("costs-note").textContent = note + (options.equalRisk
    ? " Each trade is sized to risk the same dollars. The average size from January 2021 to May 2026 is one contract."
    : "") + " The worst fall counts closed trades only.";
  showFigures($("figures"), net);
  lineChart("total", {
    totals: runningTotal(net),
    labels: trades.map(([month]) => month),
    split: { all: data.published_trades, published: null, after: 0 }[chosen.period],
    splitLabel: "After the published test",
  });
  showYears(data.trades, netResults(data.trades, options));
  showLuck("", net);
}

/** How long it takes to know: always the published trades with the published costs, whatever is chosen above. */
function showWait(data) {
  const net = netResults(data.trades.slice(0, data.published_trades), COSTS.usual);
  const edge = summary(net).average, sd = spread(net);
  const chance = (trades) => chanceToNotice(edge, sd, trades);
  const soFar = data.trades.length - data.published_trades, needed = Math.round(tradesToNotice(edge, sd));
  const mark = (trades, name) => [trades, `${name}: ${Math.round(100 * chance(trades))}%`];
  draw("wait", () => drawChance($("wait-chart"), $("wait-tip"), { chance, most: 1200, marks: [mark(soFar, `So far, ${soFar} trades`), mark(needed, `${needed} trades`)] }));
}

function showYears(trades, net) {
  const years = Map.groupBy ? Map.groupBy(net.keys(), (i) => trades[i][0].slice(0, 4)) : groupYears(trades);
  $("years").tBodies[0].replaceChildren(...[...years].map(([year, rows]) => {
    const s = summary([...rows].map((i) => net[i]));
    const tr = document.createElement("tr");
    [year, s.trades, percent(s.winners), dollars(s.total)].forEach((text, i) => {
      tr.append(Object.assign(document.createElement(i ? "td" : "th"), { textContent: text }));
    });
    return tr;
  }));
}

function groupYears(trades) {
  const years = new Map();
  trades.forEach(([month], i) => {
    const year = month.slice(0, 4);
    if (!years.has(year)) years.set(year, []);
    years.get(year).push(i);
  });
  return years;
}

// ---------------------------------------------------------------- the visitor's own trades

function showOwn(net, message) {
  say(message);
  $("own-result").hidden = false;
  showFigures($("own-figures"), net);
  lineChart("own-total", { totals: runningTotal(net), labels: null, split: null });
  showLuck("own-", net);
}

function say(message, wrong = false) {
  $("own-message").textContent = message;
  $("own-message").classList.toggle("wrong", wrong);
}

async function readFile(file) {
  $("own-result").hidden = true;
  newest["own-"] = (newest["own-"] ?? 0) + 1;   // forget runs still under way for the last file
  if (file.size > LARGEST_FILE) return say("This file is larger than 2 MB.", true);
  try {
    const net = readTrades(await file.text());
    showOwn(net, `${file.name}: ${net.length.toLocaleString("en-US")} trades.`);
  } catch (error) {
    say(error.message, true);
  }
}

$("own-file").addEventListener("change", (event) => {
  const [file] = event.target.files;
  if (file) readFile(file);
  event.target.value = "";                      // so that the same file can be chosen again after a change
});

$("own-example").addEventListener("click", () => {
  const next = random(Math.floor(Math.random() * 2 ** 32));
  const net = Array.from({ length: 200 }, () => Math.round((next() + next() + next() - 1.5) * 800));
  showOwn(net, "200 made-up trades with no edge in them. Any profit here is luck.");
});

// ---------------------------------------------------------------- start

const observer = new ResizeObserver((entries) => { for (const { target } of entries) redraw.get(target.id)?.(); });
for (const svg of document.querySelectorAll("svg[id]")) observer.observe(svg);

try {
  const response = await fetch("data/results.json");
  if (!response.ok) throw new Error(response.status);
  const data = await response.json();
  $("controls").addEventListener("change", () => showStrategy(data));
  showStrategy(data);
  showWait(data);
} catch {
  $("costs-note").textContent = "The results couldn't be loaded. Reload the page to try again.";
  $("costs-note").classList.add("wrong");
  $("average-text").textContent = $("fall-text").textContent = "There are no results to show.";
}
