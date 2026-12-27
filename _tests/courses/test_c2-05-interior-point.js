// The interior-point session's lab: the numbers on the page from the lab's own model, and the model against slower methods.
const assert = require("node:assert"), K = require("../../assets/learn/courses/large-scale-optimization/05-interior-point.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-7), a + " is not " + b);
const all = (a, b, t) => { assert.equal(a.length, b.length); a.forEach((v, i) => near(v, b[i], t)); };
const C = [10, 30, 50], dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
// runs the method from a start until the gap is below 1 $, at most 60 steps, as the lab does
function run(c, start, sigma) {
  let x = start, z = K.multipliers(c); const log = [];
  while (K.gapOf(x, z) >= 1 && log.length < 60) { const n = K.step(c, x, z, sigma[Math.min(log.length, sigma.length - 1)]); log.push(Object.assign({ from: x, before: z }, n)); x = n.x; z = n.z; }
  return { x, z, log, steps: log.length };
}

// the region: six limits, their slacks, six vertices, the least cost among them
K.VERTEX.forEach(v => { const s = K.slack(v); assert.ok(s.every(q => q >= -1e-12)); assert.equal(s.filter(q => q < 1e-12).length, 2); });
all(K.slack([2, 58]), [2, 78, 58, 2, 40, 20]); near(K.cost(C, [2, 58]), 10 * 2 + 30 * 58 + 50 * 40);
const best = c => Math.min(...K.VERTEX.map(v => K.cost(c, v)));
near(best(C), 1400); near(K.cost(C, [80, 20]), 1400);
for (let a = 0; a <= 80; a += 2) for (let b = 0; b <= 60; b += 2) if (K.slack([a, b]).every(s => s >= 0)) assert.ok(K.cost(C, [a, b]) >= 1400 && K.cost([10, 10, 50], [a, b]) >= 1000);

// a point of the path: the barrier problem is least there (compared with its neighbors), and slacks times mu/slack solve the dual equations
for (const c2 of [10, 15, 20, 25, 30, 35, 40]) for (const mu of [1e4, 1000, 100, 1, 0.01]) {
  const c = [10, c2, 50], x = K.center(c, mu), f = p => K.cost(c, p) / mu - K.slack(p).reduce((s, v) => s + Math.log(v), 0), s = K.slack(x), h = 0.2 * Math.min(...s), at = f(x);
  assert.ok(s.every(v => v > 0)); for (let k = 0; k < 16; k++) assert.ok(f([x[0] + h * Math.cos(k * Math.PI / 8), x[1] + h * Math.sin(k * Math.PI / 8)]) >= at - 1e-9);
  const z = s.map(v => mu / v); [0, 1].forEach(j => near(c[j] - c[2] + K.G.reduce((v, g, i) => v + g[j] * z[i], 0), 0, 1e-6));
  const bound = K.cost(c, x) - 6 * mu; assert.ok(bound <= best(c) + 1e-6);                          // the gap on the path is six times mu
}
all(K.center(C, 1e9), K.center([10, 10, 50], 1e9), 1e-4); all(K.center(C, 0.001), [80, 20], 1e-3); // equal costs of plants 1 and 2: the end of the path has the largest product of slacks on the edge from (40, 60) to (80, 20)
let lo = 40, hi = 80; const product = p => p * (80 - p) * (100 - p) * (p - 40); for (let k = 0; k < 200; k++) { const a = lo + (hi - lo) / 3, b = hi - (hi - lo) / 3; if (product(a) < product(b)) lo = a; else hi = b; }
all(K.center([10, 10, 50], 1e-4), [lo, 100 - lo], 1e-3); near(lo, 58.59, 0.005);

// one step against the whole Newton system with 14 unknowns: dx, ds, dz (elimination with pivoting)
function solve(M, r) {
  const n = r.length, A = M.map((row, i) => row.concat(r[i]));
  for (let k = 0; k < n; k++) {
    let p = k; for (let i = k + 1; i < n; i++) if (Math.abs(A[i][k]) > Math.abs(A[p][k])) p = i; [A[k], A[p]] = [A[p], A[k]];
    for (let i = 0; i < n; i++) if (i !== k) { const q = A[i][k] / A[k][k]; for (let j = k; j <= n; j++) A[i][j] -= q * A[k][j]; }
  }
  return A.map((row, i) => row[n] / row[i]);
}
function whole(x, z, sigma) {
  const s = K.slack(x), mu = sigma * dot(s, z) / 6, M = [], r = [];
  [0, 1].forEach(j => { const row = Array(14).fill(0); K.G.forEach((g, i) => { row[8 + i] = g[j]; }); M.push(row); r.push(0); });         // the multipliers keep solving the dual equations
  K.G.forEach((g, i) => { const row = Array(14).fill(0); row[0] = g[0]; row[1] = g[1]; row[2 + i] = 1; M.push(row); r.push(0); });           // the slacks follow the outputs
  K.G.forEach((g, i) => { const row = Array(14).fill(0); row[2 + i] = z[i]; row[8 + i] = s[i]; M.push(row); r.push(mu - s[i] * z[i]); });   // the products, without the products of two changes
  const d = solve(M, r); return { dx: d.slice(0, 2), ds: d.slice(2, 8), dz: d.slice(8), s, mu };
}
// every start that the reader can choose, on a coarser grid, with several centerings
let walls = 0, prices = 0;
for (let a = 1; a <= 79; a += 6) for (let b = Math.max(1, 41 - a); b <= Math.min(59, 99 - a); b += 6) for (const sigma of [0, 0.1, 0.5, 1]) {
  let r = run(C, [a, b], [sigma]);
  if (sigma < 1) assert.ok(r.steps <= 16, [a, b, sigma, r.steps].join()); else assert.equal(r.steps, 60);
  r.log.slice(0, 12).forEach((n, k) => {
    const w = whole(n.from, n.before, sigma), g0 = K.gapOf(n.from, n.before);
    all([n.full[0] - n.from[0], n.full[1] - n.from[1]], w.dx, 1e-5);
    const far = Math.min(...w.s.map((v, i) => w.ds[i] < 0 ? -v / w.ds[i] : Infinity), ...n.before.map((v, i) => w.dz[i] < 0 ? -v / w.dz[i] : Infinity)); near(n.share, Math.min(1, 0.99 * far), 1e-6);
    const s = K.slack(n.x); assert.ok(s.every(v => v > 0) && n.z.every(v => v > 0));
    near(K.gapOf(n.x, n.z), (1 - n.share * (1 - sigma)) * g0, 1e-6 * g0);                             // a full step leaves sigma times the gap
    assert.ok(K.cost(C, n.x) - K.gapOf(n.x, n.z) <= 1400 + 1e-6 && K.cost(C, n.x) >= 1400 - 1e-6);    // the bound is a bound
    if (n.stop < 0) assert.equal(n.share, 1); else {                                                   // the named number keeps one percent of its value
      near(n.wall ? s[n.stop] / w.s[n.stop] : n.z[n.stop] / n.before[n.stop], 0.01, 1e-6); if (n.wall) walls++; else prices++;
    }
  });
}
assert.ok(walls > 50 && prices > 50);

// the table behind the lab, and the numbers of the tasks
const pc = v => Math.round(100 * v), shares = r => r.log.slice(0, 3).map(n => pc(n.share)), from = [2, 58];
near(K.gapOf(from, K.multipliers(C)), 7386.6, 0.05);
let r = run(C, from, [0]); assert.equal(r.steps, 12); assert.deepEqual(shares(r), [39, 12, 18]);
r = run(C, from, [0.1]); assert.equal(r.steps, 8); assert.deepEqual(shares(r), [45, 49, 48]);
r = run(C, from, [0.5]); assert.equal(r.steps, 13); assert.deepEqual(shares(r), [100, 100, 100]);
r = run(C, from, [1, 0]); assert.equal(r.steps, 5); assert.deepEqual(shares(r), [100, 88, 81]); near(K.gapOf(r.log[0].x, r.log[0].z), 7386.6, 0.05);
for (let q = 0; q <= 19; q++) assert.ok(run(C, from, [q / 20]).steps > 6);                              // the second task needs a change of sigma
assert.equal(run(C, from, [1, 0.1]).steps, 6);
// the answer to the discussion after the lab: two products are small at the start, their multipliers end the first nine steps, and one step with sigma 1 evens the six out
const relative = (x, z) => K.slack(x).map((v, i) => 6 * v * z[i] / K.gapOf(x, z));
assert.deepEqual(relative(from, K.multipliers(C)).map(v => v < 0.06), [true, false, false, true, false, false]);
r = run(C, from, [0]); r.log.slice(0, 9).forEach(n => assert.ok(!n.wall && (n.stop === 0 || n.stop === 3))); near(K.gapOf(r.log[2].x, r.log[2].z) / 7386.6, 0.44, 0.005);
r = run(C, from, [1, 0]); assert.ok(relative(r.log[0].x, r.log[0].z).every(v => v > 0.6 && v < 1.6)); near(K.gapOf(r.log[2].x, r.log[2].z) / 7386.6, 0.02, 0.005);
// a step is stopped by a multiplier first, and by a wall near the end
r = run(C, from, [0]); assert.ok(!r.log[0].wall && r.log[0].stop === 0 && r.log[9].wall && r.log[9].stop === 1);

// equal costs: the method stops between two vertices for every centering of the slider, crossover leads to a vertex
for (let q = 0; q <= 19; q++) { r = run([10, 10, 50], from, [q / 20]); assert.ok(r.steps < 60 || q > 17, String(q)); if (r.steps < 60) { near(r.x[0] + r.x[1], 100, 0.1); assert.ok(r.x[0] > 40.5 && r.x[0] < 79); assert.equal(K.inner(r.x), 2); } }
assert.equal(run([10, 10, 50], from, [0.2]).steps, 8); all(run([10, 10, 50], from, [0.5]).x, [58.59, 41.41], 0.02);
assert.equal(K.inner([80, 20]), 1); assert.equal(K.inner([40, 60]), 1); assert.equal(K.inner([40, 30]), 3);
console.log("c2-05-interior-point: ok");
