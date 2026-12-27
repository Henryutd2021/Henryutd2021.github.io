// The lab of the capacity expansion session: the numbers of the page, and the plan and the margins by a second method.
const assert = require("node:assert"), fs = require("node:fs"), path = require("node:path");
const A = path.join(__dirname, "../../assets/learn/courses"), M = require(path.join(A, "energy-optimization/21-capacity-expansion.js"));
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const both = (r, a, b, t) => { near(r[0], a, t); near(r[1], b == null ? a : b, t); };
const F = M.PLANTS.map(p => p.F), C = M.PLANTS.map(p => p.c), V = M.V, T = M.T, toy = { low: 562 };
const sum = (q, top, h) => [0, 1, 2].map(i => M.margin(i, h == null ? T : h, q.H, top));

// ---- the page: hours at each price, plants, margins, a cap of 1,000 with and without a reaction
let q = M.plan(toy, V);
[6000, 1000, 10].forEach((h, i) => near(q.H[i], h)); [700, 250, 49.5].forEach((k, i) => both(q.K[i], k)); both(M.unserved(toy, q), 2.5);
[[10, 99900, 99600, 99000], [1000, 189000, 159000, 99000], [6000, 339000, 159000, 99000], [8760, 339000, 159000, 99000]].forEach(r => sum(q, V, r[0]).forEach((m, i) => near(m, r[i + 1])));
sum(q, 1000).forEach((m, i) => near(m, [249000, 69000, 9000][i])); near(F[2] - M.margin(2, T, q.H, 1000), 90000);
q = M.plan(toy, 1000); near(q.H[2], 110); [700, 250, 44.5].forEach((k, i) => both(q.K[i], k)); both(M.unserved(toy, q), 302.5); sum(q, 1000).forEach((m, i) => near(m, F[i]));

// ---- the margin is the sum over the hours of price minus running cost, counted hour by hour
const price = (h, H, top) => h < H[2] ? top : h < H[1] ? C[2] : h < H[0] ? C[1] : C[0];
for (const [top, n] of [[V, 3000], [1000, 777], [500, 8760], [7000, 400]]) for (const q of [M.plan(toy, V), M.plan(toy, top)]) [0, 1, 2].forEach(i => {
  let s = 0; const d = 0.05; for (let k = 0; k < n / d; k++) s += d * Math.max(0, price((k + 0.5) * d, q.H, top) - C[i]); near(M.margin(i, n, q.H, top), s, d * V); });

// ---- the yearly cost of any plants in merit order; the plan of the lab must be the cheapest, and a megawatt must earn its fixed cost
function cost(K, loads, dt, top) {
  let s = 0; for (const D of loads) { let d = D; K.forEach((k, i) => { const p = Math.min(k, d); s += p * C[i] * dt; d -= p; }); s += Math.max(0, d) * top * dt; }
  return [s, s + K.reduce((a, k, i) => a + k * F[i], 0)];
}
let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
for (let c = 0; c < 12; c++) {
  const y = { low: 200 + 2 * Math.floor(251 * rnd()) }, top = [500, 1000, 2000, 5000, V][c % 5], q = M.plan(y, top), K = q.K.map(k => k[0]), dt = 0.5, loads = [];
  for (let h = dt / 2; h < T; h += dt) loads.push(M.loadAt(h, y));
  const best = cost(K, loads, dt, top);
  for (let j = 0; j < 12; j++) { const L = K.map(k => Math.max(0, k + 8 * (rnd() - 0.5))); assert.ok(cost(L, loads, dt, top)[1] >= best[1] - 1, "a cheaper plan: " + L); }
  [0, 1, 2].forEach(i => { const up = K.slice(), dn = K.slice(); up[i] += 0.5; dn[i] -= 0.5; near((cost(dn, loads, dt, top)[0] - cost(up, loads, dt, top)[0]) / F[i], 1, 0.01); });
  sum(q, top).forEach((m, i) => near(m, F[i], 1e-6)); [0, 1, 2].forEach(i => near(q.K[i][0], q.K[i][1]));   // a load that falls strictly has one plan
}

// ---- the island's year: hours with equal load, so the plan is a range; every plan in it costs the same, and one step outside costs more
const load = JSON.parse(fs.readFileSync(path.join(A, "data/island_2025.json"))).columns.load, isl = { sorted: load.slice().sort((a, b) => b - a) };
assert.equal(load.length, T); assert.equal(isl.sorted[0], M.PEAK);
q = M.plan(isl, V); both(q.K[0], 566); both(q.K[1], 194, 195); both(q.K[2], 228, 229); both(M.unserved(isl, q), 41);
const c0 = cost([566, 194, 229], load, 1, V)[1]; near(c0 / 1e6, 324.78695, 1e-4); near(cost([566, 195, 228], load, 1, V)[1], c0, 1e-3); near(cost([566, 194.4, 228.6], load, 1, V)[1], c0, 1e-3);
for (const top of [500, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, V]) {
  const q = M.plan(isl, top), ends = [[q.up[0], q.up[1], q.up[2]], [q.most[0], q.most[1], q.most[2]]].map(u => [u[0], u[1] - u[0], u[2] - u[1]]), b = cost(ends[0], load, 1, top)[1];
  near(cost(ends[1], load, 1, top)[1], b, 1e-3);
  for (const [i, up] of [[0, 1], [1, 1], [2, 1], [0, 0], [1, 0], [2, 0]]) {        // move one border by 1 MW beyond its range
    const u = (up ? q.most : q.up).slice(); u[i] += up ? 1 : -1; assert.ok(cost([u[0], u[1] - u[0], u[2] - u[1]], load, 1, top)[1] > b + 1, top + ": the range of border " + i + " is too narrow");
  }
  const [a, z] = M.unserved(isl, q); assert.ok(a <= z); [[a, q.most[2]], [z, q.up[2]]].forEach(([e, k]) => { let n = 0; for (let x = k + 1; x <= M.PEAK; x++) n += load.filter(D => D >= x).length; near(e, n); });   // megawatt by megawatt
  if (top !== 1000) near(a, z); else assert.ok(a === 3309 && z === 3419);
}

// ---- every end of every control: finite numbers, falling borders, sums that never pass the axis or the fixed cost
for (const y of [{ low: 200 }, { low: 386 }, { low: 562 }, { low: 700 }, isl]) for (const top of [500, 1000, 5000, V]) for (const react of [0, 1]) {
  const q = M.plan(y, react ? top : V); assert.ok(T >= q.H[0] && q.H[0] > q.H[1] && q.H[1] > q.H[2] && q.H[2] > 0); q.K.forEach(k => assert.ok(k[0] > 0 && k[1] >= k[0]));
  let last = [0, 0, 0]; for (const h of [0, 1, 9, 10, 100, 1000, 6000, T]) { const m = sum(q, top, h); m.forEach((v, i) => assert.ok(v >= last[i] - 1e-9 && v <= F[i] + 1e-6 && isFinite(v))); last = m; }
}
assert.ok(M.plan({ low: 386 }, V).K[1][0] > 350 && M.plan({ low: 388 }, V).K[1][0] < 350);        // the second goal lies inside the slider
console.log("c1-21-capacity-expansion: ok");
