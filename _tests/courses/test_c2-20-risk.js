// The lab of session 20: the numbers of the page from the lab's own model, and the model against a second method.
const assert = require("node:assert"), M = require("../../assets/learn/courses/large-scale-optimization/20-risk.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const at = (x, a, n, t) => M.risk(M.years(x, n || 1, t), a);
// plans B and A of the page at 80%
near(at(80, 0.8).mean, 2000); near(at(80, 0.8).tail, 3600); near(at(80, 0.8).value, 1600);
near(at(120, 0.8).mean, 2400); near(at(120, 0.8).tail, 2400); near(at(120, 0.8).value, 2400);
near(at(100, 0.8).mean, 2200); near(at(100, 0.8).tail, 3000);
// task a: at 50% the tail of plan B has the mean of plan A; the level cuts the ordinary years
near(at(80, 0.5).tail, 2400); assert.ok(at(80, 0.45).tail < 2399 && at(80, 0.55).tail > 2401);
// task b: the weight at which all plans tie, and one step to either side
assert.deepEqual(M.best(0.25, 0.8, 1), { cost: 2400, from: 80, to: 120 });
assert.equal(M.best(0.2, 0.8, 1).to, 80); assert.equal(M.best(0.3, 0.8, 1).from, 120);
// task c: nine independent districts, not eight; task d: common bad years change nothing
assert.equal(M.best(1, 0.8, 8).from, 120); assert.equal(M.best(1, 0.8, 9).to, 80); near(at(80, 0.8, 9).tail, 2387.36, 0.01);
near(at(80, 0.8, 2).tail, 2800); near(at(80, 0.8, 100).tail, 2114.12, 0.01);
for (const n of [2, 9, 100]) assert.deepEqual(M.years(80, n, true), M.years(80, 1));
near(M.chance(M.years(80, 100), 2400), 0, 1e-4); near(M.chance(M.years(80, 1), 2400), 0.2);
// the five costs of the example, with the split of the year at 150
const five = [100, 120, 150, 200, 400].map(cost => ({ cost, prob: 0.2 }));
[[0.5, 150, 270], [0.6, 150, 300], [0.7, 200, 1000 / 3], [0.8, 200, 400]].forEach(([a, v, t]) => { near(M.risk(five, a).value, v); near(M.risk(five, a).tail, t); });
// second method on random cases: the minimization formula at every outcome, and a grid search over the plans
const formula = (list, a) => Math.min(...list.map(e => e.cost + list.reduce((s, o) => s + o.prob * Math.max(0, o.cost - e.cost), 0) / (1 - a)));
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
for (let k = 0; k < 400; k++) {
  const x = 60 + 5 * Math.floor(17 * rnd()), a = 0.05 * Math.floor(20 * rnd()), b = 0.05 * Math.floor(21 * rnd()), n = 1 + Math.floor(30 * rnd()), t = rnd() < 0.3, list = M.years(x, n, t), r = M.risk(list, a);
  near(list.reduce((s, o) => s + o.prob, 0), 1, 1e-9); near(r.tail, formula(list, a), 1e-6); assert.ok(r.tail >= r.mean - 1e-6);
  let low = Infinity; for (let v = 60; v <= 140; v++) { const q = M.risk(M.years(v, n, t), a); low = Math.min(low, (1 - b) * q.mean + b * q.tail); }
  near(M.best(b, a, n, t).cost, low, 1e-6);
}
// the ends of the controls
near(at(80, 0).tail, 2000); near(at(80, 0.95).tail, 3600); near(at(60, 0.95).tail, 4200); near(at(140, 0.95, 100).tail, 2800); assert.equal(M.best(0, 0.95, 1).to, 80); near(at(60, 0.8).mean, 2600);
console.log("c2-20-risk: ok");
