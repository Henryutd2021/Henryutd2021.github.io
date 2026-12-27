// The lab on shadow prices: the numbers on the page from the lab's own model, then two other methods at every position of the sliders.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/08-shadow-prices.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-7), a + " is not " + b), N = K.NEXT, [c1, c2] = K.COST;

// ---------------------------------------------------------------- the page: loads of hour 1 with a ramp limit of 50 MW
assert.deepEqual([K.COST, N], [[10, 50], 200]);
const PAGE = [[100, 5000, [-30, -30], [50, 50]], [150, 3500, [-30, 10], [10, 50]], [200, 4000, [10, 10], [10, 10]], [250, 4500, [10, 50], [-30, 10]], [300, 7000, [50, 50], [-30, -30]]];
PAGE.forEach(([d, c, p1, p2]) => { assert.equal(K.cost(d, 50), c); assert.deepEqual(K.rates(d, N, 50), p1); assert.deepEqual(K.rates(N, d, 50), p2); });
assert.deepEqual(K.plan(100, 50), { g1: [100, 150], g2: [0, 50] }); assert.deepEqual(K.plan(101, 50), { g1: [101, 151], g2: [0, 49] }); assert.deepEqual(K.plan(300, 50), { g1: [250, 200], g2: [50, 0] });
assert.deepEqual(K.kinks(50), [150, 250]); assert.deepEqual(K.kinks(0), [200]);
assert.equal(K.forecast(100, 200, 50), 2000); assert.equal(K.forecast(100, 300, 50), -1000); assert.equal(K.forecast(100, 150, 50), K.cost(150, 50));
assert.ok(K.rates(100, N, 100)[0] < 0 && K.rates(100, N, 110)[0] === 10);                                   // the third task: more than 100 MW of ramp

// ---------------------------------------------------------------- the least cost by trying every output of G1 in whole megawatts, for loads a and b
function least(a, b, R) {
  let best = Infinity;
  for (let x = 0; x <= a; x++) for (let y = Math.max(0, x - R); y <= Math.min(b, x + R); y++) { const c = c1 * (x + y) + c2 * (a - x + b - y); if (c < best) best = c; }
  return best;
}
let count = 0; const costs = {};
for (let R = K.RAMP.min; R <= K.RAMP.max; R += K.RAMP.step) for (let d = K.LOAD.min; d <= K.LOAD.max; d += K.LOAD.step) {
  const c = K.cost(d, R), p = K.plan(d, R), one = r => r[0] === r[1]; count++; costs[R + " " + d] = c;
  assert.equal(c, least(d, N, R)); assert.ok(p.g1.concat(p.g2).every(v => v >= 0)); assert.ok(Math.abs(p.g1[1] - p.g1[0]) <= R); assert.equal(p.g1[0] + p.g2[0], d); assert.equal(p.g1[1] + p.g2[1], N);
  // the two slopes for each hour, by one megawatt less and one more
  assert.deepEqual(K.rates(d, N, R), [c - least(d - 1, N, R), least(d + 1, N, R) - c]); assert.deepEqual(K.rates(N, d, R), [c - least(d, N - 1, R), least(d, N + 1, R) - c]);
  assert.equal(one(K.rates(d, N, R)), !K.kinks(R).includes(d));
  // complementary slackness: the prices of a load without a kink belong to a feasible point of the dual with the value of the cost
  if (one(K.rates(d, N, R)) && one(K.rates(N, d, R))) {
    const l1 = K.rates(d, N, R)[0], l2 = K.rates(N, d, R)[0], up = Math.max(0, c1 - l1), down = Math.max(0, c1 - l2);
    assert.ok(l1 + up - down <= c1 && l2 - up + down <= c1 && l1 <= c2 && l2 <= c2); assert.equal(l1 * d + l2 * N - R * (up + down), c);
    near(p.g1[0] * (c1 - l1 - up + down) + p.g1[1] * (c1 - l2 + up - down) + p.g2[0] * (c2 - l1) + p.g2[1] * (c2 - l2) + up * (R + p.g1[0] - p.g1[1]) + down * (R + p.g1[1] - p.g1[0]), 0);
  }
}
// ---------------------------------------------------------------- a pinned price never forecasts more than the true cost, and it is exact on one piece of the curve only
let pins = 0;
for (let R = 0; R <= 150; R += 10) for (let from = 10; from <= 350; from += 10) {
  if (K.kinks(R).includes(from)) continue; pins++;
  const k = [-Infinity, ...K.kinks(R), Infinity], i = k.findIndex(v => v > from);
  for (let d = 10; d <= 350; d += 10) { const e = costs[R + " " + d] - K.forecast(from, d, R); assert.ok(e >= 0); assert.equal(e === 0, d >= k[i - 1] && d <= k[i], [R, from, d].join()); }
}
console.log("c1-08-shadow-prices: ok, " + count + " positions of the sliders against all plans in whole megawatts, " + pins + " pinned prices");
