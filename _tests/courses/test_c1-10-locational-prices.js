// The lab of the session on locational prices: the numbers of the page from the lab's own model, then the same results by other methods.
const assert = require("node:assert"), M = require("../../assets/learn/courses/energy-optimization/10-locational-prices.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-9), a + " is not " + b), all = (a, b, t) => { assert.equal(a.length, b.length); a.forEach((v, k) => near(v, b[k], t)); };

// the example: 150 MW from each plant, prices 10, 30 and 50, shadow price 60, and how the outputs move for one more megawatt
let s = M.state([10, 30], 150);
all(s.P, [150, 150]); all(s.f, [0, 150, 150]); near(s.cost, 6000); all(s.price, [10, 30, 50]); near(s.mu, 60); assert.ok(s.full);
near(s.pays, 15000); all(s.gets, [1500, 4500]); near(s.rent, 9000);
[[[1, 0], 10], [[0, 1], 30], [[-1, 2], 50], [[3, -3], -60]].forEach(([dP, cost], k) => { const q = M.probe([10, 30], 150, k); all(q.dP, dP); near(q.cost, cost); });
all(M.probe([10, 30], 150, 2).df, [-1, 0, 1]);                       // what the figure on the page shows
// the table behind the lab
[[110, 15000, 8400, 6600], [150, 15000, 6000, 9000], [190, 15000, 3600, 11400], [210, 3000, 3000, 0], [250, 3000, 3000, 0]].forEach(([limit, pays, gets, rent]) => {
  const q = M.state([10, 30], limit); near(q.pays, pays); near(q.gets[0] + q.gets[1], gets); near(q.rent, rent);
});
// the tasks: the prices become one at the flow without a limit, the largest rent below it, 100 $/MWh from an offer of 55
near(M.flows([M.LOAD, 0])[1], 200); near(M.state([10, 55], 150).price[2], 100); near(M.state([10, 55], 150).mu, 135);
assert.equal([110, 120, 130, 140, 150, 160, 170, 180, 190, 210, 220, 230, 240, 250].reduce((a, b) => (M.state([10, 30], b).rent > M.state([10, 30], a).rent ? b : a)), 190);

// least cost by trying every whole megawatt of plant 1, with loads at all buses
const brute = (c, D, limit) => {
  let top = null; const T = D[0] + D[1] + D[2];
  for (let a = 0; a <= M.CAP; a++) { const b = T - a; if (b < 0 || b > M.CAP) continue; const f = (2 * (a - D[0]) + (b - D[1])) / 3; if (Math.abs(f) > limit + 1e-9) continue; const cost = c[0] * a + c[1] * b; if (top === null || cost < top - 1e-9) top = cost; }
  return top;
};
let z = 11; const rnd = (a, b) => a + (z = (z * 16807) % 2147483647) % (b - a + 1);
for (let k = 0; k < 400; k++) {
  const c = [rnd(5, 60), rnd(5, 60)], D = [rnd(0, 100), rnd(0, 100), rnd(100, 400)], limit = rnd(60, 260), a = M.least(c, D, limit), b = brute(c, D, limit);
  if (b === null) { assert.equal(a, null); continue; }
  near(a.cost, b, 1e-6); near(a.P[0] + a.P[1], D[0] + D[1] + D[2], 1e-9); assert.ok(Math.abs(a.f[1]) <= limit + 1e-9);
}

// every position of the two sliders: prices from one more megawatt against the formula of the page, and the three ways to the rent
const H = [[1, -1, 0], [2, 1, 0], [1, 2, 0]].map(r => r.map(v => v / 3));
let full = 0, free = 0;
for (let limit = 110; limit <= 250; limit += 10) for (let offer = 20; offer <= 60; offer += 5) {
  if (limit === 200) continue;                                       // the slider leaves this value out: the prices are not unique
  const q = M.state([M.OFFER1, offer], limit);
  [0, 1, 2].forEach(n => near(q.price[n], q.price[2] - q.mu * H[1][n], 1e-9));
  near(q.rent, q.mu * limit, 1e-6);
  near(q.rent, M.LINES.reduce((t, [i, j], k) => t + q.f[k] * (q.price[j] - q.price[i]), 0), 1e-6);
  if (q.full) { full++; near(q.price[2], 2 * offer - M.OFFER1); near(q.mu, 3 * (offer - M.OFFER1)); near(q.pays, M.LOAD * q.price[2]); near(q.price[1], (q.price[0] + q.price[2]) / 2); }
  else { free++; all(q.price, [10, 10, 10]); near(q.mu, 0); }
}
assert.ok(full > 0 && free > 0);
// one more megawatt is inside the range of every price: ten more cost ten times as much
for (const limit of [110, 150, 190, 210]) [0, 1, 2].forEach(n => { const D = [0, 0, M.LOAD], E = D.map((d, i) => d + (i === n ? 5 : 0)); near(M.least([10, 30], E, limit).cost - M.least([10, 30], D, limit).cost, 5 * M.state([10, 30], limit).price[n], 1e-6); });
console.log("c1-10-locational-prices: ok");
