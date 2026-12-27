/* The model of the lab of session 19, against the tables of the page, a search over all plans in whole MWh, stage problems on a fine grid, and random passes. */
"use strict";
const assert = require("assert"), fs = require("fs"), path = require("path");
const root = path.join(__dirname, "..", "..");
const M = require(path.join(root, "assets/learn/courses/large-scale-optimization/19-sddp.js"));
const page = fs.readFileSync(path.join(root, "learn/courses/large-scale-optimization/19-sddp.qmd"), "utf8").replace(/\s+/g, " ");
const near = (a, b, tol) => assert(Math.abs(a - b) <= (tol || 1e-9) * (1 + Math.abs(b)), a + " is not " + b);
const CHANCES = [1, 2, 3, 4, 5, 6, 7, 8, 9].map(i => i / 10), STATES = Array.from({ length: 10 }, (_, i) => i);

// a stage from the statement of the problem: demand 10, turbine 8, the first 5 MWh at $20, the rest at $100, the water kept in steps of 1/60
const heat = g => 20 * Math.min(g, 5) + 100 * Math.max(g - 5, 0);
const stage = (v, later) => { let m = Infinity; for (let i = 0; i <= 60 * v; i++) { const k = i / 60; if (v - k <= 8 + 1e-9) m = Math.min(m, heat(10 - (v - k)) + later(k)); } return m; };
[0, 1, 4.5, 5, 5.5, 10].forEach(g => near(M.fuel(g), heat(g)));

// the true later costs at the chance p, by the recursion on the fine grid, against the model; at one half against the table of the page
CHANCES.forEach(p => {
  const q3 = k => (1 - p) * heat(10 - Math.min(8, k)) + p * 40, q2 = k => (1 - p) * stage(k, q3) + p * stage(9, q3);
  STATES.forEach(k => { near(M.height(M.exact3(p), k), q3(k), 1e-6); near(M.height(M.exact2(p), k), q2(k), 1e-6); });
  [0.35, 4.7, 6.1, 8.4].forEach(k => near(M.height(M.exact3(p), k), q3(k), 1e-6));
});
assert(page.includes("| Mean, $Q_3$ | " + [0, 1, 4, 5, 7, 8, 9].map(k => M.height(M.exact3(0.5), k)).join(" | ") + " |"));
assert.deepStrictEqual(STATES.map(k => M.height(M.exact2(0.5), k)), [570, 520, 470, 420, 370, 320, 295, 270, 245, 220]);

// the first backward pass and the bounds of the page
const a = M.cut(0.5, 1, []), b = M.cut(0.5, 1, [a]);
assert.deepStrictEqual([a.dry, a.wet, a.value, a.worth, a.at], [500, 40, 270, 50, 320]); assert.deepStrictEqual([b.dry, b.wet, b.value, b.worth, b.at], [820, 220, 520, 50, 570]);
near(M.best(9, []), 40); near(M.best(9, [b]), 470); assert.deepStrictEqual([M.release(9, []), M.release(9, [b]), M.release(4, [a]), M.release(9, [a])], [8, 5, 4, 5]);

// the paths, one by one, against the table of the page
const walk = x => [[0, 0], [0, 9], [9, 0], [9, 9]].map(([s2, s3]) => { let v = 9 - x.one, c = heat(10 - x.one); v = Math.min(9, v + s2); const r = s2 ? x.wet : x.dry; c += heat(10 - r); v = Math.min(9, v - r + s3); return c + heat(10 - Math.min(8, v)); });
const first = { one: 8, dry: 1, wet: 8 }, second = { one: 5, dry: 4, wet: 5 };
[first, second].forEach(x => assert.deepStrictEqual(M.paths(x), walk(x)));
["Dry, dry", "Dry, wet", "Wet, dry", "Wet, wet"].forEach((n, i) => assert(page.includes("| " + [n, "¼", walk(first)[i].toLocaleString("en-US"), walk(second)[i]].join(" | ") + " |"), n));
near(M.cost(0.5, first), 605); near(M.cost(0.5, second), 470);

// every plan in whole MWh: the best one costs what the model says; the first goal has four solutions at one half
const plans = []; for (let one = 0; one <= 8; one++) for (let dry = 0; dry <= Math.min(8, 9 - one); dry++) for (let wet = 0; wet <= 8; wet++) plans.push({ one, dry, wet });
const chance = p => [(1 - p) ** 2, (1 - p) * p, p * (1 - p), p * p], mean = (p, x) => walk(x).reduce((s, c, i) => s + c * chance(p)[i], 0);
CHANCES.forEach(p => { const least = Math.min(...plans.map(x => mean(p, x))); near(M.best(9, M.exact2(p)), least, 1e-7); plans.forEach(x => near(M.cost(p, x), mean(p, x))); });
assert.deepStrictEqual(plans.filter(x => mean(0.5, x) < 500).map(x => mean(0.5, x)).sort((u, v) => u - v), [470, 485, 495, 495]);
[[0, 820], [3, 595], [5, 470], [8, 560]].forEach(([one, c]) => near(Math.min(...plans.filter(x => x.one === one).map(x => mean(0.5, x))), c));

// passes from random states, for every chance: no cut above the true cost, no bound above the optimum, no bound that falls
let seed = 7; const rnd = n => { seed = (seed * 48271) % 2147483647; return seed % n; };
CHANCES.forEach(p => { for (let run = 0; run < 40; run++) {
  let c2 = [], c3 = [], low = M.best(9, c2); const top = M.best(9, M.exact2(p));
  for (let i = 0; i < 5; i++) {
    c3 = [...c3, M.cut(p, rnd(10), [])]; c2 = [...c2, M.cut(p, rnd(10), c3)];
    STATES.concat(0.5, 4.75, 6.4).forEach(k => { assert(M.height(c3, k) <= M.height(M.exact3(p), k) + 1e-6 && M.height(c2, k) <= M.height(M.exact2(p), k) + 1e-6, "a cut above the true cost"); });
    const now = M.best(9, c2); assert(now >= low - 1e-9 && now <= top + 1e-6); low = now;
  }
} });

// the goals. Passes alone: one backward pass closes the gap for every chance, whichever season was sampled
CHANCES.forEach(p => ["dry", "wet"].forEach(way => {
  const k1 = 1, k2 = way === "dry" ? 0 : 1, c3 = [M.cut(p, k2, [])], c2 = [M.cut(p, k1, c3)], one = M.release(9, c2), x = { one, dry: M.release(9 - one, c3), wet: M.release(9, c3) };
  near(M.cost(p, x), M.best(9, c2), 1e-7);
  assert.strictEqual(one === 8, p >= 0.8);                                    // the last goal: 8 MWh from a chance of 80% on
}));
// the third goal: one backward pass gives less than $300 exactly from states with much water, which the best plan never keeps
STATES.slice(1).forEach(k1 => STATES.forEach(k2 => { const low = M.best(9, [M.cut(0.5, k1, [M.cut(0.5, k2, [])])]); assert.strictEqual(low < 300, k1 === 9 || k2 >= 8 || (k1 >= 5 && k2 >= 5)); if (k1 <= 4 && k2 <= 4) near(low, 470); }));
near(M.best(9, [M.cut(0.5, 7, [M.cut(0.5, 7, [])])]), 265);                   // the first exercise
// between 5 and 8 MWh every release in stage 1 costs the same at 80%
near(M.best(9, M.exact2(0.8)), 308); [5, 6, 7, 8].forEach(one => near(Math.min(...plans.filter(x => x.one === one).map(x => mean(0.8, x))), 308, 1e-7));

// the table behind the lab
[0.1, 0.5, 0.7, 0.9].forEach(p => {
  const q2 = M.exact2(p), one = M.release(9, q2), k = 9 - one, worth = (M.height(q2, k) - M.height(q2, k + 1));
  const usd = v => "$" + Math.round(v).toLocaleString("en-US"), rowText = "<tr><td>" + [Math.round(100 * p) + "%", one + " MWh", usd(worth) + " per MWh", usd(M.best(9, q2)), usd(mean(p, first))].join("</td><td>") + "</td></tr>";
  assert(page.includes(rowText), "the page has no row " + rowText);
});
console.log("c2-19-sddp: ok");
