import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { below, chanceToNotice, histogram, netResults, quantile, readTrades, resample, runningTotal, runsFor, spread, summary, tradesToNotice, worstFall } from "../../site/stats.js";
import { ticks } from "../../site/charts.js";

const data = JSON.parse(readFileSync(new URL("../../site/data/results.json", import.meta.url)));
const published = data.trades.slice(0, data.published_trades);
const after = data.trades.slice(data.published_trades);
const near = (value, wanted, off) => assert.ok(Math.abs(value - wanted) <= off, `${value} is not within ${off} of ${wanted}`);

// The expected figures are the ones in reports/01 to 03, which the Python code wrote from the market data.
test("the published window matches report 01", () => {
  const s = summary(netResults(published));
  assert.equal(s.trades, 852);
  assert.equal(s.total, 166590);
  assert.equal(s.worstFall, 23190);
  near(s.average, 195.53, 0.01);
  near(100 * s.winners, 57.98, 0.01);
  near(s.profitFactor, 1.29, 0.005);
});

test("the months after it match report 01", () => {
  const s = summary(netResults(after));
  assert.equal(s.trades, 66);
  assert.equal(s.total, -6235);
  near(100 * s.winners, 51.5, 0.05);
});

test("costs match report 02", () => {
  assert.equal(summary(netResults(published, { commission: 4.5, slippage: 5 })).total, 151422);
  assert.equal(summary(netResults(published, { commission: 4.5, slippage: 15 })).total, 136422);
  assert.equal(worstFall(netResults(data.trades, { commission: 4.5, slippage: 5 })), 37369);
});

test("equal-risk sizing matches report 03", () => {
  const net = netResults(data.trades, { equalRisk: true });
  near(net.slice(0, 875).reduce((a, b) => a + b), 155234, 5);
  near(net.slice(875).reduce((a, b) => a + b), -9242, 5);
});

test("random runs agree with the Python bootstrap and Monte Carlo in report 02", () => {
  const plain = resample(netResults(published), { runs: 20000 });
  near(plain.low, 70.41, 6);
  near(plain.high, 321.36, 6);
  near(plain.noEdge, 0.0013, 0.0015);
  const costly = resample(netResults(published, { commission: 2.6 }), { runs: 20000 });   // $5.20 a trade
  near(costly.fallMedian, 29740, 600);
  near(costly.fallBad, 51964, 1500);
});

test("random runs are repeatable and count what they did", () => {
  const net = netResults(after), a = resample(net, { runs: 2000 });
  assert.deepEqual(a, resample(net, { runs: 2000 }));
  assert.equal(a.averageBars.counts.reduce((x, y) => x + y), 2000);
  assert.ok(a.low < 0 && a.high > 0);
});

test("falls count the start as a high", () => {
  assert.equal(worstFall([-50, -25, 100]), 75);
  assert.equal(worstFall([100, -50, -100, 300]), 150);
  assert.equal(worstFall([1, 2, 3]), 0);
  assert.deepEqual(runningTotal([1, 2, -4]), [1, 3, -1]);
});

test("quantiles interpolate as numpy does", () => {
  assert.equal(quantile([1, 2, 3, 4], 0.5), 2.5);
  near(quantile([1, 2, 3, 4], 0.9), 3.7, 1e-9);
  assert.equal(quantile([5], 0.95), 5);
});

test("a histogram of equal values doesn't divide by zero", () => {
  assert.equal(histogram(Float64Array.of(3, 3, 3)).counts.reduce((a, b) => a + b), 3);
});

test("long lists get fewer runs", () => {
  assert.equal(runsFor(850), 10000);
  assert.equal(runsFor(20000), 1500);
});

test("axis values are round and cover the range", () => {
  assert.deepEqual(ticks(-20, 95), [0, 25, 50, 75]);
  assert.deepEqual(ticks(-41000, 9000), [-40000, -30000, -20000, -10000, 0]);
  assert.ok(ticks(0, 0).length > 0);
});

const many = (make) => Array.from({ length: 40 }, (_, i) => make(i));

test("reads the results column by name, whatever is around it", () => {
  const net = readTrades(["Date,Symbol,Net P&L", ...many((i) => `2024-01-0${i % 9 + 1},"NQ, front",${i - 20}`)].join("\r\n"));
  assert.equal(net.length, 40);
  assert.equal(net[0], -20);
});

test("reads money as people write it", () => {
  const net = readTrades(["pnl", '"$1,234.50"', "(80)", "\u221212.5", "+3", ...many((i) => i)].join("\n"));
  assert.deepEqual(net.slice(0, 4), [1234.5, -80, -12.5, 3]);
  assert.equal(readTrades(["\uFEFFday;profit", ...many((i) => `x;${i}`)].join("\n"))[39], 39);
});

test("reads a bare list of numbers", () => assert.equal(readTrades(many((i) => i).join("\n")).length, 40));

test("says what is wrong with a file", () => {
  const says = (text, pattern) => assert.throws(() => readTrades(text), pattern);
  says("", /empty/);
  says("pnl\n1\n2", /2 trades/);
  says(["a,b", ...many((i) => `${i},${i}`)].join("\n"), /Name it pnl/);
  says(many((i) => `${i},${i}`).join("\n"), /name the columns/);
  says(["pnl", ...many((i) => (i === 5 ? "n/a" : i))].join("\n"), /Line 7 has no number/);
  says(["pnl", ...many(() => 5)].join("\n"), /same result/);
  says(["pnl", ...Array.from({ length: 20001 }, (_, i) => i)].join("\n"), /more than 20,000/);
});

test("the published file holds no prices or days", () => {
  assert.deepEqual(data.columns, ["month", "pnl", "slipped_fills", "equal_risk_size"]);
  for (const row of data.trades) {
    assert.equal(row.length, 4);
    assert.match(row[0], /^20\d\d-\d\d$/);
    assert.ok(row[3] < 100);
  }
});

test("the wait for proof matches the Python code and the notebook", () => {
  const net = netResults(published, { commission: 4.5, slippage: 5 });
  const edge = summary(net).average, sd = spread(net);
  near(sd, 1900.92, 0.01);
  near(tradesToNotice(edge, sd), 707.3, 0.1);
  near(chanceToNotice(edge, sd, 66), 0.188, 0.001);
  near(chanceToNotice(edge, sd, tradesToNotice(edge, sd)), 0.8, 1e-5);
  near(below(1.959964), 0.975, 1e-6);
});
