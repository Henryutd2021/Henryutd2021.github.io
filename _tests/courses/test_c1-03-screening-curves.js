// The third session's lab: the numbers of the page from the lab's own model, and its plan against two other methods: every megawatt of the load given to its cheapest
// option, and a dispatch hour by hour of capacities that are not the best ones.
const assert = require("node:assert"), fs = require("node:fs"), path = require("node:path");
const K = require("../../assets/learn/courses/energy-optimization/03-screening-curves.js");
const near = (a, b, e, m) => assert.ok(Math.abs(a - b) <= e, (m || "") + " " + a + " is not " + b);
const year = JSON.parse(fs.readFileSync(path.join(__dirname, "../../assets/learn/courses/data/island_2025.json"), "utf8")).columns.load.slice().sort((a, b) => b - a);
const set = o => Object.assign({ F: [339, 159, 99], c: [10, 40, 100], V: 10000 }, o || {});
assert.deepEqual(set(), K.ISLAND); assert.equal(year.length, K.T);

// changed costs, load: breakeven hours from the last to the first plant, capacities, cost in million $ (the table behind the lab and Example 3.2)
for (const [o, load, h, mw, cost] of [
  [{}, null, [6000, 1000, 10], [700, 250, 49.5], 378.891], [{ c: [10, 60, 100] }, null, [3600, 1500, 10], [820, 105, 74.5], 388.941],
  [{ c: [10, 77.5, 100] }, null, [2666.667, 10], [866.667, 0, 132.833], 391.391], [{ c: [10, 85, 100] }, null, [2666.667, 10], [866.667, 0, 132.833], 391.391],
  [{ V: 42000 }, null, [6000, 1000, 2.3628], [700, 250, 49.882], 378.910], [{ F: [99, 159, 99] }, null, [9.9099], [999.504, 0, 0], 167.391],
  [{}, year, [6000, 1000, 10], [566, 194, 229], 324.787], [{ c: [10, 60, 100] }, year, [3600, 1500, 10], [625, 96, 268], 332.289]]) {
  const r = K.plan(set(o), load), cuts = r.span.filter(p => p && p[1] < K.T).map(p => p[1]).sort((a, b) => b - a);
  assert.equal(cuts.length, h.length); cuts.forEach((c, i) => near(c, h[i], 1e-3, "hours")); mw.forEach((m, i) => near(r.K[i], m, 1e-3, "MW")); near(r.cost, cost, 5e-4, "cost");
}
near(K.plan(set(), null).E[3], 2.5, 1e-9); near(K.plan(set(), year).E[3], 41, 1e-9);
near(K.plan(set({ V: 41350 }), null).dark, 2.4, 1e-9); assert.ok(K.plan(set({ V: 41000 }), null).dark > 2.4 && K.plan(set({ V: 42000 }), null).dark < 2.4);      // the second task
assert.ok(K.plan(set({ F: [100, 159, 99] }), null).span[2] && !K.plan(set({ F: [99, 159, 99] }), null).span[2]);                                                   // the third task
assert.ok(K.plan(set({ c: [10, 77, 100] }), null).span[1] && !K.plan(set({ c: [10, 77.5, 100] }), null).span[1]);                                                  // the first task

// a random generator with a fixed seed, so that a failure can be repeated
let seed = 7; const rnd = (a, b, step) => { seed = (seed * 16807) % 2147483647; return a + Math.floor(seed / 2147483647 * ((b - a) / step + 1)) * step; };
const some = () => ({ F: [rnd(20, 400, 1), rnd(20, 400, 1), rnd(20, 400, 1)], c: [rnd(0, 150, 0.5), rnd(0, 150, 0.5), rnd(0, 150, 0.5)], V: rnd(1000, 50000, 1000) });
// second method: the slices of the load, one by one, each d thick; hours[k] is the duration of slice k (of its middle in the toy year, which leaves an error of less than 500 $)
const slices = (s, hours, d) => { const opt = K.options(s); return hours.reduce((v, h) => v + d * Math.min(...opt.map(o => 1000 * o.F + o.c * h)), 0) / 1e6; };
const hoursYear = []; for (let y = 0, k = year.length; y < year[0]; y++) { while (k > 0 && year[k - 1] <= y) k--; hoursYear.push(k); }
const hoursToy = []; for (let k = 0; k < 20000; k++) hoursToy.push(Math.min(K.T, (1000 - (k + 0.5) * 0.05) / 0.05));
// third method: any capacities, dispatched in the order of the running cost, cannot be cheaper
function dispatch(s, mw) {
  const order = [0, 1, 2].sort((i, j) => s.c[i] - s.c[j]); let v = mw.reduce((a, k, i) => a + 1000 * s.F[i] * k, 0);
  for (const d of year) { let left = d; for (const i of order) { const p = Math.min(left, mw[i]); v += s.c[i] * p; left -= p; } v += s.V * left; }
  return v / 1e6;
}
let built = [0, 0, 0, 0];
for (let t = 0; t < 1500; t++) {
  const s = some(), a = K.plan(s, null), b = K.plan(s, year);
  for (const [r, peak, energy] of [[a, 1000, 6841560], [b, year[0], 5486957]]) {
    r.K.forEach(k => assert.ok(k >= -1e-9)); near(r.K.reduce((x, y) => x + y, 0), peak, 1e-6, "blocks fill the load"); near(r.E.reduce((x, y) => x + y, 0), energy, 1e-3, "energy");
    // the ranges of hours lie side by side from 0 to the whole year
    const p = r.span.filter(Boolean).sort((x, y) => x[0] - y[0]); assert.equal(p[0][0], 0); assert.equal(p[p.length - 1][1], K.T); p.slice(1).forEach((q, i) => near(q[0], p[i][1], 1e-6, "ranges"));
    assert.ok(r.dark > 0 && r.dark < 600);
  }
  near(a.cost, slices(s, hoursToy, 0.05), 5e-4, "toy year"); near(b.cost, slices(s, hoursYear, 1), 1e-6, "2025");
  built[a.span.slice(0, 3).filter(Boolean).length]++;
  if (t < 60) { near(dispatch(s, b.K.slice(0, 3)), b.cost, 1e-6, "dispatch of the plan"); for (let k = 0; k < 4; k++) { const other = b.K.slice(0, 3).map(m => Math.max(0, m + rnd(-60, 60, 1))); assert.ok(dispatch(s, other) >= b.cost - 1e-9, "a cheaper mix"); } }
}
assert.ok(built[0] === 0 && built[1] > 50 && built[2] > 50 && built[3] > 50);        // one, two and three plants: every kind of picture occurs, and some plant is always built
console.log("c1-03-screening-curves: ok");
