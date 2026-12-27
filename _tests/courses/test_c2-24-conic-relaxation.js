// The lab of session 24: the numbers on the page, and both optima against a search that does not use the lab's own method.
const assert = require("node:assert"), M = require("../../assets/learn/courses/large-scale-optimization/24-conic-relaxation.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const go = (goal, charge, limits) => ({ goal, charge, limits });

// the curve: the current that the flow needs, and the voltage from the two components of the voltage drop
for (const g of [-4, -2.2, -0.5, 0, 0.7, 2.96, 4.8]) {
  const l = M.curve(g), P = -g + M.R * l, Q = M.X * l;
  near(l, P * P + Q * Q, 1e-9); near(M.needed(g, l), l, 1e-9);
  near(M.volt(g, l) ** 2, (1 - M.R * P - M.X * Q) ** 2 + (M.X * P - M.R * Q) ** 2, 1e-9);
}
near(M.volt(M.wall(1.05, 13), 13), 1.05, 1e-9);

// the page's cases
let b = M.best(go("export", 0, true)); near(b[0], 3.5625, 1e-6); near(b[1], 20, 1e-6); near(M.needed(b[0], b[1]), 10.6414, 1e-4);
let a = M.onCurve(go("export", 0, true)); near(a[0], 2.9598, 1e-4); near(a[1], 7.9459, 1e-4); near(M.volt(a[0], a[1]), 1.05, 1e-6);
b = M.best(go("export", 0.04, true)); near(b[1], 20, 1e-6);
b = M.best(go("export", 0.06, true)); near(b[0], a[0], 1e-4); near(b[1], a[1], 1e-3);
b = M.best(go("export", 0, false)); near(b[0], 4.8, 1e-6); near(M.needed(b[0], b[1]), 20, 1e-6);
b = M.best(go("load", 0, true)); near(b[0], -2.1753, 1e-4); near(b[1], M.curve(b[0]), 1e-5);

// against a fine grid of the plane (relaxation) and of the curve (AC equations), for every position of the controls
for (const goal of ["export", "load"]) for (const limits of [true, false]) for (let k = 0; k <= 10; k++) {
  const o = go(goal, +(0.02 * k).toFixed(2), limits), p = M.best(o), q = M.onCurve(o);
  const ok = (g, l) => l >= M.needed(g, l) - 1e-7 && l <= M.LMAX + 1e-9 && (!limits || (M.volt(g, l) <= M.HIGH + 1e-7 && M.volt(g, l) >= M.LOW - 1e-7));
  assert.ok(ok(p[0], p[1]), "relaxed optimum is feasible"); assert.ok(ok(q[0], q[1]), "AC optimum is feasible"); near(q[1], M.needed(q[0], q[1]), 1e-7);
  let up = -1e9, on = -1e9;
  for (let i = 0; i <= 900; i++) { const g = -4.5 + i * 0.0105; for (let j = 0; j <= 400; j++) if (ok(g, j * 0.05)) up = Math.max(up, M.value([g, j * 0.05], o)); }
  for (let i = 0; i <= 90000; i++) { const g = -4 + i * 8.8 / 90000, l = M.curve(g); if (ok(g, l)) on = Math.max(on, M.value([g, l], o)); }
  const top = M.value(p, o), ac = M.value(q, o);
  assert.ok(top >= up - 1e-9 && top <= up + 0.03, goal + " " + o.charge + " " + limits + ": " + top + " against the grid " + up);
  assert.ok(ac >= on - 1e-7 && ac <= on + 2e-4, goal + " " + o.charge + " " + limits + ": " + ac + " on the curve " + on);
  assert.ok(top >= ac - 1e-9, "the relaxation bounds the AC optimum");
  // exact in every case but one: export against the voltage limit with a charge below (r² + x²) / (2 r) = 0.05
  const rest = p[1] - M.needed(p[0], p[1]);
  if (goal === "export" && limits && o.charge < M.Z / (2 * M.R)) assert.ok(rest > 9); else near(rest, 0, 1e-4);
}
console.log("c2-24-conic-relaxation: ok");
