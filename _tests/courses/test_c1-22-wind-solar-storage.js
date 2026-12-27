// The lab of the session on wind, solar and storage: the numbers of the page, and the value of a megawatt by a second method.
const assert = require("node:assert"), fs = require("node:fs"), path = require("node:path");
const A = path.join(__dirname, "../../assets/learn/courses"), M = require(path.join(A, "energy-optimization/22-wind-solar-storage.js")), T = M.T;
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);

// ---- the page: the staircase, its average prices, what all solar saves, and the step of a store
[[0, 64000, 40, 40], [374, 64000, 40, 40], [375, 16000, 10, 33.15], [1249, 16000, 10, 33.15], [1250, 0, 0, 30.87], [1500, 0, 0, 30.87]].forEach(([k, v, p, a]) => { const s = M.toy(k, 0); near(s.v, v); near(s.earned, p); near(s.avg, a, 0.005); });
near(M.toy(375, 0).saved - 375 * 50000, 5.25e6); near(10 / M.toy(375, 0).avg, 0.30, 0.005);
[[375, 54400], [499, 54400], [500, 16000], [1374, 16000], [1375, 0]].forEach(([k, v]) => near(M.toy(k, 100).v, v));

// ---- the toy system as a dispatch: the store takes c MW in the sunny hours and gives 85% of it back in the dark
const merit = D => { const b = Math.min(D, 700); return 10 * b + 40 * (D - b); };          // $/h of Base, then Mid
function cost(K, B) {
  const surplus = c => Math.max(0, 1000 + c - 0.8 * K), out = c => 0.85 * c * 2000 / 6760, year = c => 2000 * merit(surplus(c)) + 6760 * merit(1000 - out(c));
  const free = [0, B, 0.8 * K - 300, 0.8 * K - 1000].map(c => Math.max(0, Math.min(B, c)));  // the cost is piecewise linear in c: the best c is at a kink
  return Math.min(...free.map(year));
}
let seed = 11; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
for (let i = 0; i < 400; i++) {
  const K = 1500 * rnd(), B = 20 * Math.floor(11 * rnd()), s = M.toy(K, B);
  near(cost(0, B) - cost(K, B), s.saved, 1e-3);
  if (M.steps(B).every(x => Math.abs(x.to - K) > 1)) near((cost(K, B) - cost(K + 0.5, B)) / 0.5, s.v, 1e-3);
}

// ---- the island: the least cost of the other plants from horizontal slices of the residual load, each served by its cheapest plant
const col = JSON.parse(fs.readFileSync(path.join(A, "data/island_2025.json"))).columns, mean = col.solar.reduce((s, a) => s + a, 0) / T;
const SRC = { solar: col.solar, wind: col.wind, even: col.solar.map(() => mean) };
function slices(D, a, K) {
  const s = D.map((d, t) => Math.max(0, d - K * a[t])).sort((x, y) => y - x).concat([0]); let c = 0;
  for (let h = 1; h <= T; h++) c += (s[h - 1] - s[h]) * Math.min(1e4 * h, 99000 + 100 * h, 159000 + 40 * h, 339000 + 10 * h);
  return c;
}
near(slices(col.load, col.solar, 0) / 1e6, 324.78695, 1e-4);
for (const name in SRC) {
  const a = SRC[name];
  for (const K of [0, 20, 40, 100, 200, 260, 380, 500, 800, 1000, 1200]) {
    const y = M.year(col.load, a, K), d = 0.02, z = slices(col.load, a, K);
    near(y.cost, z, 1);                                                                       // what the load pays is what the plan costs
    const next = (z - slices(col.load, a, K + d)) / d; assert.ok(next <= y.v + 1 && next >= M.year(col.load, a, K + d).v - 1, name + " " + K + ": " + next + " " + y.v);
    if (K) assert.ok((slices(col.load, a, K - d) - z) / d >= y.v - 1);                        // the last megawatt was worth at least as much
    near(y.hours[0], 10); near(y.hours[1], 990); near(y.hours[2], 5000); near(y.hours.reduce((s, h) => s + h, 0), T);
    near(y.earned * a.reduce((s, x) => s + x, 0), y.v, 1e-3);
  }
}

// ---- the page's table without JavaScript, the plan of the island, and the source that keeps its value
const k$ = v => Math.round(v / 1000), at = (n, K) => M.year(col.load, SRC[n], K);
[["solar", 100, 122, 58, 48.70], ["solar", 1000, 27, 13, 47.61], ["wind", 1000, 91, 31, 48.32], ["even", 1000, 102, 49, 48.70]].forEach(([n, K, v, e, m]) => { const y = at(n, K); near(k$(y.v), v); near(Math.round(y.earned), e); near(y.avg, m, 0.005); });
assert.ok(at("solar", 240).v > 71000 && at("solar", 260).v < 71000);                          // the full model builds 259.6 MW
near((at("solar", 0).cost - at("solar", 260).cost) / 1e6 - 0.071 * 260, 11.647, 0.001);

// ---- every position of every control: finite, never negative, never rising with the capacity
for (let B = 0; B <= 200; B += 20) { let last = Infinity; for (let n = 0; n <= 60; n++) { const s = M.toy(25 * n, B); assert.ok(isFinite(s.v) && s.v >= 0 && s.v <= last && s.avg > 0 && s.saved >= 0); last = s.v; }
  M.steps(B).slice(0, -1).forEach(x => near(x.to / 25, Math.round(x.to / 25))); }             // every step lies on a position of the slider
for (const n in SRC) { let last = Infinity; for (let i = 1; i <= 60; i++) { const y = at(n, 20 * i); assert.ok(isFinite(y.v) && y.v > 0 && y.v <= last + 1e-6 && y.avg > 40 && y.avg < 48.7 + 1e-2); last = y.v; } }
console.log("c1-22-wind-solar-storage: ok");
