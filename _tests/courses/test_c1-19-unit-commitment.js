// The unit commitment session's lab: the numbers on the page, from the lab's own model, and the model against second methods.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/19-unit-commitment.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const { UNITS, LOAD } = K, IDS = ["A", "B"], best = { A: [1, 0, 0], B: [0, 1, 1] }, late = { A: [1, 1, 0], B: [0, 0, 1] };

// the example: least cost 8,400 against 9,500, prices 50, 20 and 20, a loss of 2,500 for unit B, 4,500 on its own
near(K.cost(best), 8400); near(K.LEAST, 8400); near(K.cost(late), 9500);
let d = K.dispatch(best); assert.deepEqual(d.price, [50, 20, 20]); assert.deepEqual(d.out, { A: [30, 0, 0], B: [0, 70, 150] });
let s = K.settle(best, d.price); near(s.energy, 5900); near(s.unit.B.paid, 4400); near(s.unit.B.cost, 6900); near(s.unit.B.profit, -2500); near(s.unit.B.best, 4500); near(s.unit.A.profit, 0); near(s.whole, 2500); near(s.lost, 4500);
assert.ok(s.unit.A.content); assert.deepEqual(s.unit.B.wants, [200, 0, 0]);
// the other rows of the page's table, and the late start
s = K.settle(best, [50, 30, 32]); near(s.unit.A.profit, 0); near(s.unit.B.profit, 0); near(s.unit.B.best, 6900); near(s.whole + s.lost, 6900); assert.deepEqual(s.unit.B.wants, [200, 200, 200]);
s = K.settle(best, [25, 25, 27.5]); near(s.unit.A.profit, -750); near(s.unit.B.profit, -1025); near(s.unit.B.best, 0); near(s.whole + s.lost, 1775); near(K.SMALLEST, 1775); assert.deepEqual(s.unit.B.wants, [0, 0, 0]);
d = K.dispatch(late); assert.deepEqual(d.price, [50, 50, 20]); s = K.settle(late, d.price); near(s.unit.B.profit, -1500); near(s.unit.B.best, 9500);
// six of the 64 patterns are feasible; what fails is said with its amount: 50 MW short, 30 MW too much
const ok = K.all.filter(o => K.dispatch(o).ok); assert.equal(K.all.length, 64); assert.equal(ok.length, 6); ok.forEach(o => assert.ok(K.cost(o) === 8400 || K.cost(o) === 9500));
assert.equal(K.dispatch({ A: [1, 1, 1], B: [0, 0, 0] }).gap[2], 50); assert.equal(K.dispatch({ A: [1, 1, 1], B: [1, 0, 0] }).gap[0], -30); assert.equal(K.dispatch({ A: [0, 0, 0], B: [0, 1, 1] }).gap[0], 30);

// second method for the least cost and for the unit's own choice: go through the hours with every output on a grid of 10 MW
const steps = i => [0].concat(Array.from({ length: 21 }, (_, k) => 10 * k).filter(p => p >= UNITS[i].lo && p <= UNITS[i].hi).map(p => p + 1e-9)), isOn = p => p > 0;   // 1e-9: on at 0 MW
const pays = (i, p, was) => isOn(p) ? UNITS[i].c * p + UNITS[i].on + (was ? 0 : UNITS[i].st) : 0;
let front = new Map([["00", 0]]);
LOAD.forEach(D => { const next = new Map(); front.forEach((c, k) => steps("A").forEach(a => steps("B").forEach(b => { if (Math.abs(a + b - D) > 1e-6) return; const to = (isOn(a) ? "1" : "0") + (isOn(b) ? "1" : "0"), v = c + pays("A", a, k[0] === "1") + pays("B", b, k[1] === "1"); if (!(next.get(to) <= v)) next.set(to, v); }))); front = next; });
near(Math.min(...front.values()), K.LEAST, 1e-4);
const alone = (i, prices) => { let v = [0, -Infinity]; prices.forEach(l => { const w = [Math.max(...v), -Infinity]; steps(i).forEach(p => { if (isOn(p)) [0, 1].forEach(was => { w[1] = Math.max(w[1], v[was] + l * p - pays(i, p, was)); }); }); v = w; }); return Math.max(...v); };
let seed = 11; const rnd = n => { seed = (seed * 16807) % 2147483647; return seed % n; }, value = q => LOAD.reduce((t, D, k) => t + D * q[k], 0) - IDS.reduce((t, i) => t + K.own(i, q).profit, 0);
for (let k = 0; k < 4000; k++) {
  const q = [0, 1, 2].map(() => rnd(121) / 2); IDS.forEach(i => near(K.own(i, q).profit, alone(i, q), 1e-4));
  ok.forEach(o => {
    const r = K.settle(o, q); near(r.whole + r.lost, K.cost(o) - value(q), 1e-6);                                  // the uplift is the cost minus the bound of these prices
    assert.ok(r.whole + r.lost >= K.SMALLEST - 1e-6); assert.ok(!(r.unit.A.content && r.unit.B.content));           // no prices support any schedule
    IDS.forEach(i => assert.ok(r.unit[i].whole >= 0 && r.unit[i].lost >= -1e-9 && r.unit[i].best >= 0));
  });
}
// the bound is concave in the prices, so a point that no small step improves is the best one: 6,625 at 25, 25 and 27.50
near(value([25, 25, 27.5]), 6625);
for (let k = 0; k < 4000; k++) assert.ok(value([25, 25, 27.5].map(l => l + (rnd(2001) - 1000) / 1e4)) <= 6625 + 1e-6);
// what the drawing shows as the unit's own choice is a best choice: its profit, counted again from the outputs
for (let k = 0; k < 500; k++) { const q = [0, 1, 2].map(() => rnd(121) / 2), w = K.own("B", q); near(w.p.reduce((t, p, h) => t + p * (q[h] - 20) - (p ? 1000 : 0) - (p && !(h && w.p[h - 1]) ? 500 : 0), 0), w.profit); }
console.log("c1-19-unit-commitment: ok");
