// The Lagrangian relaxation session's lab: the numbers of the page from the lab's own model, and that model against a search of all schedules.
const assert = require("node:assert"), M = require("../../assets/learn/courses/large-scale-optimization/11-lagrangian-relaxation.js");
const near = (a, b, t) => assert.ok(a === b || Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const total = (p, d) => M.bills(p, d).reduce((s, x) => s + x.total, 0), part = (p, d, k) => M.bills(p, d).reduce((s, x) => s + x[k], 0);
assert.deepEqual(M.UNITS.map(M.even), [30, 22]);

// the table of the page: answers, bound, total bill at 80 MW
for (const [p, lo, hi, bound, bill] of [[10, 0, 0, 800, 1200], [16, 0, 0, 1280, 720], [22, 0, 100, 1760, 240], [25, 100, 100, 1700, 300], [30, 100, 200, 1600, 400], [35, 200, 200, 1000, 1000]]) {
  const s = M.supply(p); assert.deepEqual([s.lo, s.hi], [lo, hi]); near(M.dual(p, 80), bound); near(total(p, 80), bill);
}
// who bears the bill: a loss up to the average cost of 25 dollars, a lost opportunity from there on
near(part(10, 80, "whole"), 1200); near(part(22, 80, "whole"), 240); near(part(22, 80, "lost"), 0); near(part(25, 80, "whole"), 0); near(part(25, 80, "lost"), 300); near(part(30, 80, "lost"), 400);
assert.deepEqual([40, 80, 150].map(d => M.cheapest(d)), [{ P: [40, 0], cost: 1200 }, { P: [0, 80], cost: 2000 }, { P: [50, 100], cost: 3700 }]);
assert.deepEqual([40, 50, 80, 150].map(d => [M.highest(d).price, Math.round(M.highest(d).value)]), [[22, 880], [22, 1100], [22, 1760], [30, 3700]]);

// the steps of the page: 0.1/k from 16, and the constant step from 17, which repeats
function run(price, rule, load, n) { const seen = [price]; for (let k = 1; k <= n; k++) seen.push(price = M.next(price, k, rule, load)); return seen; }
assert.deepEqual(run(16, "shrink", 80, 6).map(p => +p.toFixed(3)), [16, 24, 23, 22.333, 21.833, 23.433, 23.1]);
assert.deepEqual(run(17, "constant", 80, 10).map(p => +p.toFixed(6)), [17, 25, 23, 21, 29, 27, 25, 23, 21, 29, 27]);
near(Math.max(...run(17, "constant", 80, M.ROUNDS).map(p => M.dual(p, 80))), 1740);
near(Math.max(...run(16, "shrink", 50, 3).map(p => M.dual(p, 50))), 1091.6667, 1e-3);

// a second method: every pair of outputs in steps of 10 MW, each unit on or off
const outs = Array.from({ length: 11 }, (_, i) => 10 * i), plans = u => [[0, 0]].concat(outs.map(P => [P, u.run * P + u.fixed]));
const [one, two] = M.UNITS.map(plans);
for (const d of M.LOADS.concat([0, 50, 60, 100, 200])) {
  let least = Infinity; one.forEach(a => two.forEach(b => { if (a[0] + b[0] >= d) least = Math.min(least, a[1] + b[1]); }));
  near(M.cheapest(d).cost, least); near(M.cheapest(d).P.reduce((a, b) => a + b), d);
  let top = -Infinity;
  for (let i = 0; i <= 160; i++) {
    const p = i / 4, profit = [one, two].map(o => Math.max(...o.map(x => p * x[0] - x[1]))), g = p * d - profit[0] - profit[1]; top = Math.max(top, g);
    near(M.dual(p, d), g); near(total(p, d), least - g);                                            // the bills add up to the gap at every price
    M.bills(p, d).forEach(x => { assert.ok(x.whole >= 0 && x.lost >= -1e-9); near(x.whole + x.lost, x.total); });
    const best = [one, two].map((o, j) => o.filter(x => p * x[0] - x[1] > profit[j] - 1e-7).map(x => x[0])); let fits = false;
    best[0].forEach(a => best[1].forEach(b => { if (a + b === d) fits = true; }));
    assert.equal(M.clears(p, d), fits, "price " + p + ", load " + d);
    if (fits) near(total(p, d), 0);                                                                  // a price that clears: nobody sends a bill
  }
  near(M.highest(d).value, top);
}

// the tasks of the lab, and both ends of the slider: no path of prices leaves the picture
const half = Array.from({ length: 81 }, (_, i) => i / 2);
assert.ok(half.every(p => !M.clears(p, 80) && !M.clears(p, 40))); assert.deepEqual(half.filter(p => M.clears(p, 150)), [30]);
assert.deepEqual(half.filter(p => part(p, 80, "whole") < 0.5), half.filter(p => p >= 25)); assert.ok(half.every(p => total(p, 80) >= 240 - 1e-9));
for (const d of M.LOADS) for (const rule of ["shrink", "constant"]) for (const p of half) run(p, rule, d, M.ROUNDS).forEach(q => assert.ok(q >= 0 && q <= 40, d + " " + rule + " " + p + ": " + q));
console.log("c2-11-lagrangian-relaxation: ok");
