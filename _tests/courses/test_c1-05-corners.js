// The lab of session 5: the feasible region of two plants, its vertices, the slide of the proof, and the cheapest plan.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/05-corners.js");
const near = (a, b, tol) => assert.ok(Math.abs(a - b) <= (tol || 1e-7), a + " is not " + b), same = (p, q) => { near(p[0], q[0]); near(p[1], q[1]); };
const set = (P, Q) => { const s = L => L.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]); assert.equal(P.length, Q.length); s(P).forEach((p, i) => same(p, s(Q)[i])); };
let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, pick = (a, b) => a + (b - a) * rnd();
const C = [20, 50], R70 = K.limits(70), names = (R, p) => K.active(R, p).map(l => l.id).sort().join(" ");

// the example of the page: three vertices, their costs, and what is active at each
set(K.vertices(R70), [[50, 50], [20, 80], [38, 80]]);
assert.deepEqual(K.vertices(R70).map(v => Math.round(K.dot(C, v))).sort(), [3500, 4400, 4760]);
assert.equal(names(R70, [50, 50]), "cap load"); assert.equal(names(R70, [20, 80]), "gas load"); assert.equal(names(R70, [38, 80]), "cap gas"); assert.equal(names(R70, [36, 78]), "");
assert.ok(!K.feasible(R70, [80, 20]) && K.feasible(R70, [36, 78]) && !K.feasible(R70, [36, 85]));

// the slide of Figure 5.2 and of the discussion
let m = K.slide(R70, C, [36, 78]); same(m.to, [32, 68]); assert.equal(m.hit.id, "load"); near(K.dot(C, [36, 78]), 4620); near(K.dot(C, m.to), 4040);
m = K.slide(R70, C, m.to); same(m.to, [50, 50]); assert.equal(m.hit.id, "cap"); assert.equal(K.slide(R70, C, m.to), null);
m = K.slide(R70, C, [30, 80]); same(m.to, [20, 80]); assert.equal(K.slide(R70, C, m.to), null); near(K.dot(C, m.to), 4400);

// the least cost for every cap and every cost of coal the sliders can reach, against formulas derived by hand
near(K.CLEAN.cost, 52); same(K.CLEAN.at[0], [20, 80]);
for (let cap = 46; cap <= 100; cap++) for (let coal = 0; coal <= 100; coal++) {
  const b = K.best(K.limits(cap), [coal, K.GAS]);
  if (cap < 52) { assert.equal(b, null); continue; }
  const most = Math.min(80, (cap - 40) / 0.6), plan = coal < 50 ? [[most, 100 - most]] : coal > 50 || cap === 52 ? [[20, 80]] : [[20, 80], [most, 100 - most]];
  set(b.at, plan); near(b.cost, coal * plan[0][0] + 50 * plan[0][1], 1e-6);
  if (coal === 20) near(b.cost, cap <= 88 ? 7000 - 50 * cap : 2600, 1e-6);
}

// the table on the page (without JavaScript)
for (const [cap, coal, at, cost, on] of [[95, 20, [[80, 20]], 2600, "coal load"], [70, 20, [[50, 50]], 3500, "cap load"], [58, 20, [[30, 70]], 4100, "cap load"], [52, 20, [[20, 80]], 4400, "cap gas load"],
  [70, 50, [[20, 80], [50, 50]], 5000, null], [70, 80, [[20, 80]], 5600, "gas load"]]) {
  const R = K.limits(cap), b = K.best(R, [coal, 50]); set(b.at, at); near(b.cost, cost); if (on) assert.equal(names(R, b.at[0]), on);
}
assert.equal(K.best(K.limits(50), C), null); assert.equal(names(R70, [35, 65]), "load");

// a grid of plans: none is cheaper than the best vertex, and one comes close
for (let i = 0; i < 40; i++) {
  const R = K.limits(pick(53, 100)), c = [pick(0, 100), 50], b = K.best(R, c); let low = Infinity;
  for (let x = 0; x <= 80; x += 0.25) for (let y = 0; y <= 80; y += 0.25) if (K.feasible(R, [x, y])) low = Math.min(low, K.dot(c, [x, y]));
  assert.ok(low >= b.cost - 1e-6 && low <= b.cost + 40, low + " " + b.cost);
}

// the theorem on random plans, also at a tie: the slide never raises the cost, adds an active constraint, stays feasible, ends at a vertex after two moves at most
const V = R => p => K.vertices(R).some(v => Math.hypot(v[0] - p[0], v[1] - p[1]) < 1e-6);
for (let i = 0; i < 3000; i++) {
  const R = K.limits(pick(52.5, 100)), c = [i % 5 ? pick(0, 100) : 50, 50]; let p = K.nearest(R, [pick(0, 90), pick(0, 90)]), moves = 0, next;
  while ((next = K.slide(R, c, p))) {
    assert.ok(K.feasible(R, next.to)); assert.ok(K.dot(c, next.to) <= K.dot(c, p) + 1e-6); assert.ok(K.active(R, next.to).length > K.active(R, p).length); assert.ok(K.active(R, next.to).includes(next.hit));
    assert.ok(K.active(R, p).every(l => K.active(R, next.to).includes(l))); p = next.to; assert.ok(++moves <= 2);
  }
  assert.ok(V(R)(p), "ends at " + p); assert.ok(K.dot(c, p) >= K.best(R, c).cost - 1e-6);
}

// the hand of the reader: the nearest feasible plan, against a fine search along the boundary
for (let i = 0; i < 400; i++) {
  const R = K.limits(pick(53, 100)), q = [pick(0, 114), pick(0, 100)], p = K.nearest(R, q), d = Math.hypot(p[0] - q[0], p[1] - q[1]), W = K.vertices(R); let low = K.feasible(R, q) ? 0 : Infinity;
  assert.ok(K.feasible(R, p));
  W.forEach(u => W.forEach(v => { for (let t = 0; t <= 1; t += 0.002) low = Math.min(low, Math.hypot(u[0] + t * (v[0] - u[0]) - q[0], u[1] + t * (v[1] - u[1]) - q[1])); }));
  assert.ok(d <= low + 1e-6 && d >= low - 0.1, d + " " + low);
}
assert.equal(K.nearest(K.limits(48), [36, 78]), null); same(K.nearest(R70, [52, 46]), [50, 50]);

// the strongly shaded area: its share of the region, against counting random plans; none is left at the optimum
near(K.share(R70, C, [50, 50]), 0); near(K.share(R70, C, [38, 80]), 1); near(K.share(K.limits(52), C, [20, 80]), 0);
near(K.share(R70, C, [36, 78]), 1 - 0.5 * (38 - 31) * (80 - 3220 / 42) / 270);   // by hand: the line for $4,620 cuts the gas limit at 31 MW and the cap at 76.7 MW
for (let i = 0; i < 30; i++) {
  const R = K.limits(pick(56, 100)), c = [pick(0, 100), 50], p = K.nearest(R, [pick(20, 80), pick(20, 80)]), s = K.share(R, c, p); let all = 0, less = 0;
  for (let k = 0; k < 40000; k++) { const q = [pick(20, 80), pick(20, 80)]; if (K.feasible(R, q)) { all++; if (K.dot(c, q) < K.dot(c, p)) less++; } }
  near(s, less / all, 0.05);
}
console.log("c1-05-corners: ok");
