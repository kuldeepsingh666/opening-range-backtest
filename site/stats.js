// The statistics, with no page code in them, so they run in the page, in a worker and in the tests.

/** A small seeded generator (mulberry32), so the same inputs always give the same result. */
export function random(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** The value below which a share `p` of the sorted numbers lies, interpolated as numpy does. */
export function quantile(sorted, p) {
  const at = (sorted.length - 1) * p;
  const low = Math.floor(at);
  return sorted[low] + (sorted[Math.ceil(at)] - sorted[low]) * (at - low);
}

/** Net result of each trade: `trades` are [month, pnl, slipped fills, equal-risk size]. */
export function netResults(trades, { commission = 0, slippage = 0, equalRisk = false } = {}) {
  return trades.map(([, pnl, fills, size]) => (pnl - 2 * commission - slippage * fills) * (equalRisk ? size : 1));
}

/** Running total after each trade. */
export function runningTotal(net) {
  let total = 0;
  return net.map((x) => (total += x));
}

/** The largest fall of the running total from an earlier high, counting the start as a high. */
export function worstFall(net) {
  let total = 0, high = 0, worst = 0;
  for (const x of net) {
    total += x;
    if (total > high) high = total;
    if (high - total > worst) worst = high - total;
  }
  return worst;
}

export function summary(net) {
  let won = 0, lost = 0, winners = 0;
  for (const x of net) {
    if (x > 0) { won += x; winners++; } else lost -= x;
  }
  return {
    trades: net.length,
    total: won - lost,
    average: (won - lost) / net.length,
    winners: winners / net.length,
    profitFactor: lost ? won / lost : Infinity,
    worstFall: worstFall(net),
  };
}

/**
 * Draws the trades again at random, with replacement, `runs` times. Each run gives one average trade and one
 * worst fall, which shows how much of the result could be luck and which falls to be ready for.
 */
export function resample(net, { runs = 10000, seed = 7 } = {}) {
  const next = random(seed), n = net.length;
  const averages = new Float64Array(runs), falls = new Float64Array(runs);
  for (let r = 0; r < runs; r++) {
    let total = 0, high = 0, worst = 0;
    for (let i = 0; i < n; i++) {
      total += net[Math.floor(next() * n)];
      if (total > high) high = total;
      else if (high - total > worst) worst = high - total;
    }
    averages[r] = total / n;
    falls[r] = worst;
  }
  let losing = 0;
  for (const a of averages) if (a <= 0) losing++;
  averages.sort();
  falls.sort();
  const actual = worstFall(net);
  let smaller = 0;
  while (smaller < runs && falls[smaller] < actual) smaller++;
  return {
    runs,
    low: quantile(averages, 0.025),
    high: quantile(averages, 0.975),
    noEdge: losing / runs,
    fallMedian: quantile(falls, 0.5),
    fallBad: quantile(falls, 0.95),
    fallRank: smaller / runs,
    averageBars: histogram(averages),
    fallBars: histogram(falls),
  };
}

/** Standard deviation, with n - 1 as numpy's ddof=1. */
export function spread(net) {
  const mean = net.reduce((a, b) => a + b, 0) / net.length;
  return Math.sqrt(net.reduce((a, x) => a + (x - mean) ** 2, 0) / (net.length - 1));
}

/** Share of a normal distribution below z (Abramowitz and Stegun 7.1.26, right to about 1e-7). */
export function below(z) {
  const x = Math.abs(z) / Math.SQRT2, t = 1 / (1 + 0.3275911 * x);
  const tail = ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x) / 2;
  return z < 0 ? tail : 1 - tail;
}

const Z95 = 1.6448536, Z80 = 0.8416212;

/**
 * If an average result of `edge` a trade has gone to zero, the chance that a one-sided 5% test on this many new
 * trades notices. It takes `edge` as known exactly, so the real chance is lower.
 */
export function chanceToNotice(edge, sd, trades) {
  return below((edge * Math.sqrt(trades)) / sd - Z95);
}

/** New trades needed before that chance reaches 80%. */
export function tradesToNotice(edge, sd) {
  return (((Z95 + Z80) * sd) / edge) ** 2;
}

/** Counts in equal steps between the 0.1% and 99.9% points; the outermost steps take what lies beyond. */
export function histogram(sorted, steps = 40) {
  const from = quantile(sorted, 0.001), to = quantile(sorted, 0.999);
  const width = (to - from) / steps || 1;
  const counts = new Array(steps).fill(0);
  for (const x of sorted) counts[Math.min(steps - 1, Math.max(0, Math.floor((x - from) / width)))]++;
  return { from, width, counts };
}

/** How many runs to do so that a long trade list doesn't keep the visitor waiting. */
export function runsFor(trades, wanted = 10000) {
  return Math.max(1000, Math.min(wanted, Math.floor(3e7 / trades)));
}

export const MIN_TRADES = 30;
export const MAX_TRADES = 20000;
const RESULT_NAMES = ["pnl", "pl", "netpnl", "netpl", "net", "netprofit", "profit", "profitloss", "result", "gross"];   // letters only

/** Reads one result per line from a CSV file, or throws an Error whose message can be shown to the visitor. */
export function readTrades(text) {
  const lines = text.replace(/^\uFEFF/, "").split(/\r?\n/).filter((line) => line.trim());
  if (!lines.length) throw new Error("This file is empty.");
  const mark = [";", "\t", ","].find((m) => lines[0].includes(m)) ?? ",";
  const rows = lines.map((line) => cells(line, mark));
  const names = rows[0].map((name) => name.toLowerCase().replace(/\(.*\)|[^a-z]/g, ""));
  const headed = rows[0].some((cell) => Number.isNaN(amount(cell)));
  let column = 0;
  if (headed) {
    column = RESULT_NAMES.map((name) => names.indexOf(name)).find((at) => at >= 0) ?? (names.length === 1 ? 0 : -1);
    if (column < 0) throw new Error("No column with the results was found. Name it pnl.");
    rows.shift();
  } else if (rows[0].length > 1) {
    throw new Error("The first line should name the columns, and the one with the results should be called pnl.");
  }
  const net = rows.map((row, i) => {
    const value = amount(row[column] ?? "");
    if (Number.isNaN(value)) throw new Error(`Line ${i + (headed ? 2 : 1)} has no number in the results column.`);
    return value;
  });
  if (net.length < MIN_TRADES) throw new Error(`That's ${net.length} trades. At least ${MIN_TRADES} are needed.`);
  if (net.length > MAX_TRADES) throw new Error(`That's more than ${MAX_TRADES.toLocaleString("en-US")} trades.`);
  if (net.every((x) => x === net[0])) throw new Error("Every trade has the same result, so there is nothing to test.");
  return net;
}

/** A number from "$1,234.50", "(80)" or "-12", or NaN. */
function amount(cell) {
  const text = cell.trim().replace(/[$\s]/g, "").replace(/,(?=\d{3}(\D|$))/g, "").replace("\u2212", "-");
  const inner = text.match(/^\((.+)\)$/);
  if (!/^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i.test(inner ? inner[1] : text)) return NaN;
  return inner ? -Number(inner[1]) : Number(text);
}

function cells(line, mark) {
  const out = [];
  let cell = "", quoted = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (quoted && c === '"' && line[i + 1] === '"') { cell += '"'; i++; }
    else if (c === '"') quoted = !quoted;
    else if (c === mark && !quoted) { out.push(cell); cell = ""; }
    else cell += c;
  }
  out.push(cell);
  return out;
}
