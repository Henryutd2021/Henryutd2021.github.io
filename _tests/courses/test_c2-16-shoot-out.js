/* The model of the lab of session 16, against the definitions, the hand example of the page and a second way to read the record. */
"use strict";
const assert = require("assert"), fs = require("fs"), path = require("path");
const root = path.join(__dirname, "..", "..");
const M = require(path.join(root, "assets/learn/courses/large-scale-optimization/16-shoot-out.js"));
const file = JSON.parse(fs.readFileSync(path.join(root, "assets/learn/courses/data/race_runs.json"), "utf8"));
const page = fs.readFileSync(path.join(root, "learn/courses/large-scale-optimization/16-shoot-out.qmd"), "utf8").replace(/\s+/g, " ");
const near = (a, b, tol) => assert(Math.abs(a - b) <= (tol || 1e-9) * (1 + Math.abs(b)), a + " is not " + b);
const D = M.unpack(file), C = file.columns, STOPS = [0.2, 0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001], four = [0, 1, 2, 3];

// the record: twelve instances, five methods, bounds that never get worse, times that grow; the optimum inside every interval
assert.strictEqual(D.cases.length, 12); assert.deepStrictEqual(D.names, ["Benders", "Columns", "ADMM", "First order", "Whole model"]);
D.runs.forEach(row => { const best = row[4][0][1]; row.forEach(run => run.forEach((r, k) => {
  assert(r[1] <= best + 0.15 && r[2] >= best - 0.15); if (k) assert(r[0] > run[k - 1][0] && r[1] >= run[k - 1][1] && r[2] <= run[k - 1][2]);
})); });

// the time to a gap: read a second way, directly from the columns of the file
STOPS.forEach(g => { const T = M.timesTo(D.runs, g); T.forEach((row, i) => row.forEach((t, s) => {
  let best = Infinity; C.case.forEach((c, k) => { if (c === i && C.method[k] === s && (C.upper[k] - C.lower[k]) / C.upper[k] <= g + 1e-15) best = Math.min(best, C.seconds[k]); });
  assert.strictEqual(t, best); assert(t === Infinity || t <= M.LIMIT);
})); });

// the proposition, on the record and on random times: (a) M(r) M(1/r) >= 1, (b) and (c) for the geometric mean; the ratio of totals turns around as well
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const tables = STOPS.map(g => M.timesTo(D.runs, g)).concat(Array.from({ length: 200 }, () => Array.from({ length: 5 }, () => four.map(() => 0.01 + 9 * rnd()))));
tables.forEach(T => four.forEach(a => four.forEach(b => {
  assert(M.against(T, "mean", a, b) * M.against(T, "mean", b, a) >= 1 - 1e-12);
  near(M.against(T, "geo", a, b) * M.against(T, "geo", b, a), 1, 1e-12); near(M.against(T, "total", a, b) * M.against(T, "total", b, a), 1, 1e-12);
  four.forEach(c => near(M.against(T, "geo", b, c) / M.against(T, "geo", a, c), M.against(T, "geo", b, a), 1e-12));
})));
near(M.against([[2, 1], [1, 2], [1, 2], [2, 1]], "mean", 1, 0), 1.25); near(M.against([[2, 1], [1, 2], [1, 2], [2, 1]], "mean", 0, 1), 1.25);

// the hand example of the page: A, B, C on four instances
const E = [[10, 20, Infinity], [60, 30, 15], [80, 60, 20], [32, 24, 8]], F = (s, set, tau) => M.share(M.ratios(E, s, set), tau), all = [0, 1, 2];
assert.deepStrictEqual([1, 2, 3, 4].map(t => all.map(s => F(s, all, t))), [[0.25, 0, 0.75], [0.25, 0.5, 0.75], [0.25, 1, 0.75], [1, 1, 0.75]]);
assert.deepStrictEqual(M.wins(E, all), [1, 0, 3]); assert.deepStrictEqual(M.wins(E, [0, 1]).slice(0, 2), [1, 3]);

// every task of the lab can be reached
const W = STOPS.map(g => M.wins(M.timesTo(D.runs, g), four));
assert(W.some(w => w[3] > 6) && W.some(w => w[0] > 6), "one method, then another, is the fastest on most instances");
assert(STOPS.every(g => { const w = M.wins(M.timesTo(D.runs, g), [0, 1, 2, 3, 4]); return w[4] === 12 && four.every(s => w[s] === 0); }), "the whole model wins everywhere");
const twice = STOPS.filter(g => { const T = M.timesTo(D.runs, g); return four.some(a => four.some(b => a !== b && M.against(T, "mean", a, b) > 1 && M.against(T, "mean", b, a) > 1)); });
assert(twice.length >= 1 && twice.length < STOPS.length, "two methods that each look slower: at some gaps, not at all");
{ const T = M.timesTo(D.runs, 0.05); assert(M.against(T, "mean", 2, 1) > 1.05 && M.against(T, "mean", 1, 2) > 1.05, "the state mid of the lab"); }

// the table behind the lab
[[0.1, "10%"], [0.01, "1%"], [0.001, "0.1%"]].forEach(([g, name]) => {
  const T = M.timesTo(D.runs, g), v = M.summary(T, "geo", 0), miss = s => T.filter(r => r[s] === Infinity).length;
  const row = "<tr><td>" + name + "</td>" + [1, 2, 3].map(s => "<td>" + v[s].toFixed(1) + (miss(s) ? ", " + miss(s) + " missed" : "") + "</td>").join("") + "</tr>";
  assert(page.includes(row), "the page has no row " + row);
});
console.log("c2-16-shoot-out: ok (" + C.case.length + " rounds, gaps with a double loser: " + twice.map(g => g * 100 + "%").join(", ") + ")");
