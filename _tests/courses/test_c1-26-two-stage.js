// The two-stage session's lab: its model gives the numbers of the page, its best plans and three values are right for every record, and its goals can be reached.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/26-two-stage.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-9), a + " is not " + b);
// the example of the page: three plans in two winters, then the three values
assert.deepEqual([60, 80, 100].map(x => [K.cost(x, 60, 30), K.cost(x, 100, 30), K.mean(x, 6, 30)]), [[600, 1800, 1200], [800, 1400, 1100], [1000, 1000, 1000]]);
assert.deepEqual(K.values(6, 30), { plan: 80, rp: 1000, eev: 1100, ws: 800, vss: 100, evpi: 200 });
// the table that stands in for the lab: 3, 4 and 6 cold winters
[[3, [60, 60], 900, 925, 700], [4, [60, 100], 1000, 1000, 2200 / 3], [6, [100, 100], 1000, 1100, 800]].forEach(([n, b, rp, eev, ws]) => {
  const v = K.values(n, 30); assert.deepEqual(K.best(n, 30), b); near(v.rp, rp); near(v.eev, eev, 1e-9); near(v.ws, ws, 1e-9);
});
for (const V of K.PRICES) {
  const evpi = [];
  for (let n = 0; n <= K.YEARS; n++) {
    const v = K.values(n, V), b = K.best(n, V), p = n / K.YEARS, all = [];
    for (let i = 0; i <= 1300; i++) all.push(i / 10);                                            // the second method: every tenth of a megawatt from 0 to 130
    const c = all.map(x => K.F * x + V * ((1 - p) * Math.max(60 - x, 0) + p * Math.max(100 - x, 0))), low = Math.min(...c);
    near(v.rp, low, 1e-9);
    const ties = all.filter((x, i) => c[i] < low + 1e-9); assert.deepEqual([ties[0], ties[ties.length - 1]], b, "best plans at " + n + " of 12 and " + V);
    all.forEach((x, i) => near(K.mean(x, n, V), c[i], 1e-9));
    near(v.ws, (1 - p) * Math.min(...all.map(x => K.cost(x, 60, V))) + p * Math.min(...all.map(x => K.cost(x, 100, V))), 1e-9);
    assert.ok(v.vss >= -1e-9 && v.evpi >= -1e-9, "the order of the three values");
    for (let x = K.X[0]; x < K.X[1]; x += 5) near(K.saves(x, n, V) - K.F, K.mean(x, n, V) - K.mean(x + 1, n, V), 1e-9);   // one more megawatt, by the slope and by the cost
    for (let x = K.X[0]; x <= K.X[1]; x += 5) { assert.ok(K.cost(x, 100, V) <= K.TOP + 1e-9, "a graph leaves the picture"); assert.ok(K.cost(x, 60, V) - 600 >= -1e-9 && K.cost(x, 100, V) - 1000 >= -1e-9, "regret"); }
    // 80 MW is a best plan only where all plans tie
    assert.equal(b[0] <= 80 && b[1] >= 80, n * V === 120);
    evpi.push(v.evpi);
  }
  // what the lab says at a tie: the plan for the mean loses nothing there, and information is worth more than for any other record
  const t = 120 / V; assert.ok(Number.isInteger(t)); near(K.values(t, V).vss, 0, 1e-9); evpi.forEach((e, n) => assert.ok(n === t || e < evpi[t] - 1));
}
// the goals: 60 MW at 3 of 12; a tie at 6 of 12 for one price only; more than $250 for one record and one price only
assert.deepEqual(K.best(3, 30), [60, 60]);
assert.deepEqual(K.PRICES.filter(V => K.values(6, V).vss < 1e-9), [20]);
const rich = []; K.PRICES.forEach(V => { for (let n = 0; n <= 12; n++) if (K.values(n, V).evpi > 250) rich.push([V, n]); });
assert.deepEqual(rich, [[30, 4]]); near(K.values(4, 30).evpi, 800 / 3, 1e-9);
console.log("c1-26-two-stage: ok");
