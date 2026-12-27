// The reserve session's lab: the numbers on the page, from the lab's own model, and the model against the conditions of an optimum.
const assert = require("node:assert"), M = require("../../assets/learn/courses/energy-optimization/20-reserves.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b), sum = a => a.reduce((s, v) => s + v, 0);
const fill = (x, rest) => Array.from({ length: 8 }, (_, i) => (x[i] == null ? rest : x[i])), market = (need, e, r, rest) => M.clear(M.fleet(fill(e || [], 10), fill(r || [], rest || 0)), M.LOAD, need);
const needs = []; for (let v = M.NEEDS[0]; v <= M.NEEDS[1]; v += M.NEEDS[2]) needs.push(v);
assert.equal(M.LOAD, 525); assert.equal(needs.length, 11); [50, 110, 210].forEach(v => assert.ok(needs.includes(v)));

// everybody at cost: [requirement, energy price, reserve price, Base makes, Mid makes, Peaker makes, held by Base, load pays, production costs]
for (const [need, lam, rho, base, mid, peak, held, pays, cost] of [[0, 40, 0, 400, 125, 0, 0, 21000, 9000], [10, 40, 0, 400, 125, 0, 0, 21000, 9000], [50, 40, 0, 400, 125, 0, 0, 21000, 9000], [70, 40, 30, 390, 135, 0, 10, 23100, 9300],
  [110, 40, 30, 350, 175, 0, 50, 24300, 10500], [170, 40, 30, 290, 235, 0, 110, 26100, 12300], [190, 100, 90, 270, 240, 15, 130, 69600, 13800], [210, 100, 90, 250, 240, 35, 150, 71400, 15600]]) {
  const r = market(need); near(r.lam, lam); near(r.rho, rho); near(sum(r.units.slice(0, 8).map(u => u.P)), base); near(r.units[8].P, mid); near(r.units[9].P, peak); near(r.held, held); near(r.pays, pays); near(r.cost, cost);
  near(r.last.margin, rho); r.units.slice(0, 8).forEach(u => near(u.profit, 50 * (lam - 10)));        // a unit of Base earns the same with energy and with reserve
}
assert.equal(market(230), null);                                                                         // more than all units can hold ready

// all ask 30: the lost margin is counted twice; one unit that asks nothing holds as much as it can
let r = market(50, [], [], 30); near(r.rho, 0); near(r.pays, 21000);
r = market(110, [], [], 30); near(r.lam, 40); near(r.rho, 60); near(r.last.ask, 30); near(r.last.margin, 30); near(r.pays, 27600); near(r.units[0].R, 6.25); near(r.units[0].profit, 1687.5); near(r.cost, 10500);
r = market(110, [], [0], 30); near(r.rho, 60); near(r.units[0].R, 20); near(r.units[0].profit, 2100); near(r.units[1].R, 30 / 7);
r = market(110, [], [29], 30); near(r.units[0].profit, 2100); r = market(110, [], [31], 30); near(r.units[0].R, 0); near(r.units[0].profit, 1500);
r = market(110, [45], [0], 15); near(r.units[0].P, 0); near(r.units[0].R, 20); near(r.units[0].profit, 900);
r = market(110, [45], [0], 0); near(r.rho, 30); near(r.units[0].profit, 600); near(r.cost, 11400);
r = market(110, [40], [0], 0); near(r.units[0].P + r.units[0].R, 50);                                    // an offer equal to that of Mid: Base goes first

// the simulated owners: half of the last ask after each clearing, in whole cents; the price falls towards 30 and stays above it
let ask = 30; const asks = [], prices = [];
for (let k = 0; k < 12; k++) { r = market(110, [], [], ask); asks.push(ask); prices.push(r.rho); near(r.rho, 30 + ask, 1e-9); ask = M.half(ask); }
assert.deepEqual(asks.slice(0, 8), [30, 15, 7.5, 3.75, 1.87, 0.93, 0.46, 0.23]); assert.deepEqual(prices.slice(0, 4), [60, 45, 37.5, 33.75]);
r = market(110, [], [0], 15); near(r.rho, 45); near(r.units[0].profit, 1800);

// at 110 MW no single unit moves a price when the others offer their costs; at 210 MW a unit that asks more than 100 for energy could
for (let e = 0; e <= 200; e += 4) for (let a = 0; a <= 200; a += 4) { r = market(110, [e + 0.5], [a + 0.5]); near(r.lam, 40); near(r.rho, 30); assert.ok(r.units[0].profit <= 1500 + 1e-9); }

// random offers, many of them equal: limits, balances, every unit's best quantities at the two prices, equal shares for equal offers,
// and prices that are the same for one more and for one less megawatt, at every position of the slider
let seed = 11; const rnd = n => { seed = (seed * 16807) % 2147483647; return seed % n; }, E = [0, 5, 10, 10, 10, 10, 15, 20, 30, 39.99, 40, 45, 60, 100, 120], A = [0, 0, 1, 5, 10, 20, 29.5, 30, 30, 40, 60];
for (let k = 0; k < 700; k++) {
  const e = fill([], 0).map(() => E[rnd(E.length)]), a = fill([], 0).map(() => A[rnd(A.length)]), units = M.fleet(e, a);
  for (const need of needs) {
    const x = M.clear(units, 525, need); near(sum(x.units.map(u => u.P)), 525); near(sum(x.units.map(u => u.R)), need); near(sum(x.units.map(u => u.profit)), x.pays - x.cost, 1e-6);
    units.forEach((u, i) => {
      const { P, R } = x.units[i], m = x.lam - u.b, h = x.rho - u.r; assert.ok(P >= -1e-9 && R >= -1e-9 && P + R <= u.K + 1e-9 && R <= u.Q + 1e-9);
      near(m * P + h * R, Math.max(0, m * u.K, h * u.Q, m * (u.K - u.Q) + h * u.Q), 1e-6);              // the corners of the unit's own region
      if (P > 1e-9 && R > 1e-9 && R < u.Q - 1e-9) near(x.rho, u.r + x.lam - u.b, 1e-9);                 // the reserve price: the ask plus the margin given up
      units.forEach((v, j) => { if (u.b === v.b && u.r === v.r && u.K === v.K) near(x.units[j].P, P, 1e-9); });
    });
    const f = (d, n) => M.clear(units, 525 + d, need + n).asked - x.asked; near(f(1, 0), x.lam, 1e-6); near(-f(-1, 0), x.lam, 1e-6); near(f(0, 1), x.rho, 1e-6); near(-f(0, -1), x.rho, 1e-6);
  }
}
// a typed offer counts as a price from 0 to 200 with whole cents; a negative one is 0 and not a missing offer; a blank field is no offer
assert.deepEqual(["-5", "250", "39.999", "40", "0", "1e1", "", "abc"].map(M.counts), [0, 200, 40, 40, 0, 10, null, null]);
console.log("c1-20-reserves: ok");
