// The lab of the session on faster Benders decomposition: the page's numbers from the lab's own model; then its operator against difference
// quotients, its interior-point method against a search that knows only the model, and the claims of the page on every run the controls allow.
const assert = require("node:assert"), K = require("../../assets/learn/courses/large-scale-optimization/08-faster-benders.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const RHO = [0, 0.1, 0.3, 1, 3, 10, 30], runs = [false, true].map(many => RHO.map(rho => K.run(many, rho)));
const worse = R => R.log.filter(r => r.cost > r.before + 1e-6).length;

// rounds and plans without improvement, as in the table under the lab and in the text after round 1
assert.deepEqual(runs.map(l => l.map(R => R.log.length)), [[12, 12, 10, 6, 5, 12, 37], [4, 4, 4, 4, 5, 7, 15]]);
assert.deepEqual(runs.map(l => l.map(worse)), [[5, 5, 5, 2, 1, 2, 1], [0, 0, 0, 0, 0, 0, 0]]);

// the first plans without the term, and with rho = 3
const at = R => R.log.map(r => r.x.map(v => +v.toFixed(2)));
assert.deepEqual(at(runs[0][0]).slice(0, 5), [[10, 10], [29.85, 30], [39.46, 0], [27.14, 17.14], [32.96, 16.13]]);
assert.deepEqual(at(runs[0][4]), [[10, 10], [32.97, 24.34], [28.04, 17.77], [30.68, 19.79], [32.23, 20.21]]);
assert.deepEqual(at(runs[1][0]), [[10, 10], [28.67, 30], [32.14, 18.31], [32.14, 19.64]]);
near(runs[1][0].log[3].best, 7876.5457, 1e-3); near(runs[1][4].log[0].value, 8367.8, 0.05); near(runs[0][0].log[0].low, 6249.8, 0.05);

// the data: a year of days, loads and shares within reason
assert.equal(K.DAYS.reduce((s, d) => s + d[0], 0), 365);
K.DAYS.forEach(d => { assert.equal(d.length, 13); d.slice(1, 5).forEach(v => assert.ok(v >= 15 && v <= 26)); d.slice(5).forEach(v => assert.ok(v >= 0 && v <= 63)); });

let seed = 7; const rnd = (a, b) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * seed / 2147483647; };
// the operator: every reply is exact at its own plan and nowhere above the cost; the slope is the difference quotient where no period is at a kink
for (let i = 0; i < 400; i++) {
  const d = K.DAYS[i % 12], x = [rnd(0, 60), rnd(0, 30)], r = K.reply(d, x), y = [rnd(0, 60), rnd(0, 30)], q = K.reply(d, y);
  const hand = [1, 2, 3, 4].reduce((s, t) => s + Math.max(0, d[t] - d[t + 4] / 100 * x[0] - d[t + 8] / 100 * x[1]), 0) * d[0] * 6 * 80 / 1000;
  near(r.cost, hand, 1e-9); near(r.a[0] * x[0] + r.a[1] * x[1] + r.c, r.cost, 1e-9); assert.ok(q.cost >= r.a[0] * y[0] + r.a[1] * y[1] + r.c - 1e-9);
  const kink = [1, 2, 3, 4].some(t => Math.abs(d[t] - d[t + 4] / 100 * x[0] - d[t + 8] / 100 * x[1]) < 1e-3);
  if (!kink) [0, 1].forEach(j => { const z = x.slice(); z[j] += 1e-4; near((K.reply(d, z).cost - r.cost) / 1e-4, r.a[j], 1e-3); });
}

// the least cost, from the true cost alone: a search in one direction inside a search in the other
const gold = (f, lo, hi) => { const g = (Math.sqrt(5) - 1) / 2; for (let k = 0; k < 90; k++) { const a = hi - g * (hi - lo), b = lo + g * (hi - lo); if (f(a) <= f(b)) hi = b; else lo = a; } return Math.min(f(lo), f(hi)); };
const least = f => gold(w => gold(s => f([w, s]), 0, 30), 0, 60), LEAST = least(K.price);
near(LEAST, runs[1][0].log[3].best, 1e-3);

// the master problems: no plan has a lower value than the one returned, with the model written out at every plan
for (let i = 0; i < 60; i++) {
  const many = i % 2 === 1, rho = RHO[i % 7], R = K.begin(many, rho), G = many ? 12 : 1, rounds = 1 + i % 5;
  for (let k = 0; k < rounds; k++) { R.next = [rnd(0, 60), rnd(0, 30)]; K.round(R); }
  const c = R.center, term = x => rho / 2 * ((x[0] - c[0]) ** 2 + (x[1] - c[1]) ** 2), z = K.minimize(R.cuts, G, rho, c), here = K.model(R, z.x) + term(z.x);
  near(z.model, K.model(R, z.x), 1e-4); near(here, least(x => K.model(R, x) + term(x)), 2e-3);
  const plain = K.minimize(R.cuts, G, 0); near(plain.model, least(x => K.model(R, x)), 2e-3); near(plain.model, R.log[rounds - 1].low, 1e-6);
}

// every run of the lab: bounds, order of the four values of the proposition, center, and what the text says about small and large weights
runs.forEach((list, many) => list.forEach((R, i) => {
  const n = R.log.length, end = R.log[n - 1]; assert.ok(R.over && end.best - end.low <= K.TOL * end.best);
  R.log.forEach((r, k) => {
    assert.ok(r.low <= LEAST + 1e-4 && r.best >= LEAST - 1e-4); near(r.cost, K.price(r.x), 1e-6); near(K.price(r.center), r.best, 1e-6);
    if (k) { const p = R.log[k - 1]; assert.ok(r.low >= p.low - 1e-4 && r.best <= p.best + 1e-9); assert.ok(p.best - p.low > K.TOL * p.best); assert.deepEqual(r.x, p.next); near(r.promised, 0, 1e9); assert.ok(r.promised <= r.cost + 1e-4); }
    if (RHO[i]) { const model = r.value - RHO[i] / 2 * ((r.next[0] - r.center[0]) ** 2 + (r.next[1] - r.center[1]) ** 2); assert.ok(r.low <= model + 1e-4 && model <= r.value + 1e-9 && r.value <= r.best + 1e-4); }
    else assert.equal(r.value, null);
  });
  // no run comes so close to the tolerance that a rounding error could change its number of rounds
  const gap = R.log.map(r => (r.best - r.low) / r.best); assert.ok(gap[n - 1] < 0.985e-3 && gap[n - 2] > 1.015e-3, "round count " + many + " " + RHO[i] + ": " + gap.slice(-2));
}));
const step = R => R.log.slice(1).reduce((s, r, k) => s + Math.hypot(r.x[0] - R.log[k].center[0], r.x[1] - R.log[k].center[1]), 0) / (R.log.length - 1);
RHO.slice(1).forEach((_, i) => assert.ok(step(runs[0][i + 1]) < step(runs[0][i]) + 1.5)); assert.ok(step(runs[0][6]) < 1 && step(runs[0][0]) > 8);
// the lab's tasks can be done, and not by accident
assert.deepEqual(RHO.filter((r, i) => r && runs[0][i].log.length <= 6), [1, 3]); assert.deepEqual(RHO.filter((_, i) => runs[0][i].log.length > 12), [30]); assert.deepEqual(RHO.filter((_, i) => runs[1][i].log.length > 4), [3, 10, 30]);
const over = runs.map(l => l.map(R => R.log.filter(r => r.value > LEAST * (1 + K.TOL)).length)); assert.deepEqual(over[0].slice(0, 5), [0, 0, 0, 0, 0]); assert.ok(over[0][6] > 0 && over[1][4] > 0);
console.log("lab of session 8: ok, " + runs.flat().reduce((s, R) => s + R.log.length, 0) + " rounds in 14 runs, average step " + runs[0].map(R => step(R).toFixed(1)).join(", ") + " GW");
