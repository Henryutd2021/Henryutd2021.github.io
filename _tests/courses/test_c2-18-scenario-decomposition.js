/* The model of the lab of session 18, against the tables of the page, brute force on a fine grid, the condition on the multipliers and the lower bound for every plan. */
"use strict";
const assert = require("assert"), fs = require("fs"), path = require("path");
const root = path.join(__dirname, "..", "..");
const M = require(path.join(root, "assets/learn/courses/large-scale-optimization/18-scenario-decomposition.js"));
const page = fs.readFileSync(path.join(root, "learn/courses/large-scale-optimization/18-scenario-decomposition.qmd"), "utf8").replace(/\s+/g, " ");
const near = (a, b, tol) => assert(Math.abs(a - b) <= (tol || 1e-9) * (1 + Math.abs(b)), a + " is not " + b);
const { buy, peaker } = M.CASES, GRID = Array.from({ length: 8001 }, (_, i) => i / 40);

// the costs, from the statement of the two examples
near(M.expected(buy, 0), 5000); near(M.expected(buy, 80), 2600); near(M.expected(buy, 100), 2500); near(M.expected(buy, 120), 2400); near(M.expected(buy, 140), 2800);
near(M.expected(peaker, 0), 1400); near(M.expected(peaker, 80), 800); near(M.expected(peaker, 119), 1 / 2 * 410 + 595); near(M.expected(peaker, 120), 600); near(M.expected(peaker, 140), 700);
GRID.forEach(x => { assert(M.expected(buy, x) >= 2400 - 1e-9 && M.expected(peaker, x) >= 600 - 1e-9); });

function run(c, rho, max) {
  const path = [M.start(c, rho)];
  while (M.gap(path[path.length - 1]) > M.TOL && !M.stuck(c, rho, path[path.length - 1]) && path.length <= (max || 200)) path.push(M.next(c, rho, path[path.length - 1]));
  return path;
}

// the answer of a scenario: no plan of a fine grid has a smaller cost with multiplier and penalty; the bound: no plan has a smaller cost with the multiplier alone
Object.values(M.CASES).forEach(c => M.RHO.forEach(rho => run(c, rho, 60).forEach((s, k, all) => {
  near(s.w[0] + s.w[1], 0, 1e-9);                                           // the condition of the proposition: the weighted sum is zero in every round
  near(s.mean, (s.x[0] + s.x[1]) / 2);
  const alone = M.DEMAND.map((d, i) => Math.min(...GRID.map(x => M.own(c, d, x) + s.w[i] * x)));
  near(s.low, (alone[0] + alone[1]) / 2, 1e-9);
  assert(s.low <= Math.min(...GRID.map(x => M.expected(c, x))) + 1e-9, "a bound above the optimum");
  assert(s.best >= s.low && s.best <= s.top + 1e-9 && s.top <= s.cost + 1e-9);
  if (k) M.DEMAND.forEach((d, i) => {
    const o = all[k - 1], goal = x => M.own(c, d, x) + o.w[i] * x + rho / 2 * (x - o.mean) ** 2, least = Math.min(...GRID.map(goal));
    assert(goal(s.x[i]) <= least + 1e-9, "a better plan exists"); near(s.w[i], o.w[i] + rho * (s.x[i] - s.mean));
  });
})));

// the table of the page for a penalty of 2, row by row
const num = (v, d) => (v < 0 ? "−" : "") + Math.abs(+v.toFixed(d == null ? 4 : d)).toLocaleString("en-US", { maximumFractionDigits: 4 });
const two = run(buy, 2);
assert.strictEqual(two.length, 11);
[0, 1, 2, 8, 9, 10].forEach(k => { const s = two[k], row = "| " + [k, num(s.x[0]), num(s.x[1]), num(s.mean), num(s.w[0]) + ", " + num(s.w[1]), num(s.cost)].join(" | ") + " |"; assert(page.includes(row), "the page has no row " + row); });
assert.deepStrictEqual(two.map(s => s.low), [1000, 2200, 2200, 2200, 2200, 2200, 2200, 2200, 2200, 2300, 2400]);
for (let k = 2; k < 8; k++) { near(two[k + 1].mean - two[k].mean, 5 / 2); assert(two[k].x[0] === two[k].x[1]); }

// the peaker with a penalty of 4: the table of the page, and nothing moves afterwards
const four = [M.start(peaker, 4)]; for (let k = 0; k < 30; k++) four.push(M.next(peaker, 4, four[k]));
[0, 1, 2].forEach(k => { const s = four[k], row = "| " + [k, num(s.x[0]) + ", " + num(s.x[1]), num(s.w[0]) + ", " + num(s.w[1]), num(s.cost), num(s.low)].join(" | ") + " |"; assert(page.includes(row), "the page has no row " + row); });
four.slice(2).forEach(s => { near(s.x[0], 100); near(s.x[1], 100); near(s.w[1], 5); near(s.top, 800); near(s.best, 600); });
assert(M.stuck(peaker, 4, four[2]) && !M.stuck(peaker, 4, four[1]));

// the goals: rounds to a closed gap for every penalty; two penalties close it in four rounds or fewer; the peaker needs a small one
assert.deepStrictEqual(M.RHO.map(r => run(buy, r).length - 1), [5, 3, 4, 10, 18]);
assert.strictEqual(M.RHO.filter(r => run(buy, r).length - 1 <= 4).length, 2);
M.RHO.forEach(r => { const s = run(buy, r).pop(); near(s.top, 2400, 1e-3); assert(M.gap(s) <= M.TOL); });
assert.deepStrictEqual(M.RHO.map(r => { const p = run(peaker, r), s = p[p.length - 1]; return M.gap(s) <= M.TOL ? p.length - 1 : M.stuck(peaker, r, s) ? "stuck" : "open"; }), [2, 18, 3, "stuck", "stuck"]);

// the table behind the lab
[[buy, "is bought at $50 a megawatt", 0.5], [buy, "is bought at $50 a megawatt", 2], [buy, "is bought at $50 a megawatt", 4], [peaker, "needs a peaker", 1], [peaker, "needs a peaker", 4]].forEach(([c, name, rho]) => {
  const p = run(c, rho), s = p[p.length - 1], plan = p.reduce((a, b) => b.cost < a.cost - 1e-9 ? b : a), over = M.gap(s) > M.TOL;
  near(s.plan, plan.mean); near(s.top, plan.cost);
  const row = "<tr><td>" + [name, rho, over ? "never" : p.length - 1, num(s.mean, 2) + " MW", num(plan.mean) + " MW, $" + num(plan.cost)].join("</td><td>") + "</td></tr>";
  assert(page.includes(row), "the page has no row " + row);
});
console.log("c2-18-scenario-decomposition: ok");
