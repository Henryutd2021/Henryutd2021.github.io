// The KKT session's lab: the numbers on the page, from the lab's own model.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/12-kkt.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const o = { load: 300, cap1: 200 }, s = K.solve(o);
near(s.p[0], 200, 1e-4); near(s.p[1], 100, 1e-4); near(s.price, 32, 1e-4); near(s.cost, 6200, 1e-2); near(s.rent[0], 2, 1e-4); near(s.rent[1], 0);
// the four conditions at the optimum: load pushes 32, the limit of unit 1 pushes 2, nothing left over
let ws = K.touched([200, 100], o), b = K.balance([200, 100], ws);
assert.deepEqual(ws.map(w => w.id), ["load", "cap1"]); near(b.m[0], 32); near(b.m[1], 2); near(b.left, 0);
// without the limit: equal incremental cost 30.67 at 206.67 and 93.33
const u = K.solve({ load: 300, cap1: 1000 }); near(u.p[0], 620 / 3, 1e-3); near(u.price, 92 / 3, 1e-3);
// load 240 at the corner (200, 40): balance needs a wall that pulls with 10; with pushes only, something is left over
ws = K.touched([200, 40], { load: 240, cap1: 200 }); b = K.balance([200, 40], ws, true); near(b.m[ws.findIndex(w => w.id === "cap1")], -10); near(b.left, 0);
assert.ok(K.balance([200, 40], ws, false).left > 1);
const v = K.solve({ load: 240, cap1: 200 }); near(v.p[0], 500 / 3, 1e-3); near(v.price, 80 / 3, 1e-3);
// the limit starts to push at a load of 290
near(K.solve({ load: 290, cap1: 200 }).price, 30, 1e-3); near(K.solve({ load: 290, cap1: 200 }).rent[0], 0, 1e-3);
// the leftover is a direction in which the cost falls (to first order), and it keeps the point inside the touched walls
for (const q of [[150, 150], [180, 120], [200, 130]]) { const t = K.touched(q, o), r = K.balance(q, t).rest, g = K.grad(q); assert.ok(r[0] * g[0] + r[1] * g[1] < 0); t.forEach(w => assert.ok(w.n[0] * r[0] + w.n[1] * r[1] <= 1e-9)); }
// the sentence for every state of the point, in the order in which the lab decides
const says = (p, q, free, pattern, tone) => { const v = K.verdict(p, q, free); assert.match(v.say[0], pattern); assert.equal(v.say[1], tone); return v; };
const low = { load: 240, cap1: 200 }, much = { load: 340, cap1: 160 };
says([200, 100], o, false, /^The forces cancel\. No feasible move/, "ok");
says([150, 150], o, false, /^The forces do not cancel\. The orange arrow/);
says([150, 100], o, false, /^50 MW of the load is not served/, "no");
says([210, 100], o, false, /^A unit runs beyond its limit/, "no");
says([200, 40], low, true, /^The forces cancel, but only because a wall pulls/, "no");
// a load above both limits: the same sentence at every point, also at the corner of the two limits
for (const p of [[160, 150], [170, 170], [100, 100]]) says(p, much, false, /^No dispatch serves this load: .* produce 310 MW\.$/, "no");
says([160, 150], { load: 310, cap1: 160 }, false, /^The forces cancel\. No feasible move/, "ok");   // exactly both limits: one feasible point
// at the limit of unit 1 and above the load the limit pulls, and the cost falls faster away from it than along it
for (const p of [[200, 60], [200, 100], [200, 140]]) {
  const v = says(p, low, true, /^The forces do not cancel, and a wall pulls\. .* the cost falls faster\.$/, "no");
  assert.ok(v.pulls && !v.done && K.balance(p, v.ws, false).left > v.b.left + 1);
  says(p, low, false, /^The forces do not cancel\. The orange arrow/);
}
console.log("c1-12-kkt: ok");
