// The market session's two labs: the numbers on the page, from the labs' own model, and the model against a second method.
const assert = require("node:assert"), M = require("../../assets/learn/courses/energy-optimization/14-markets.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const asks = (x, rest) => Array.from({ length: 8 }, (_, i) => (x[i] == null ? rest == null ? 10 : rest : x[i]));
const gain = (r, id, paid) => (paid - 10) * r.sold[id];

// everybody at cost: 650 MW at 40, Base 400 and Mid 250; the load pays 26,000, production costs 14,000
const o = M.clear(M.fleet(asks([])));
near(o.price, 40); near(o.q, 650); near(o.sold.Mid, 250); near(o.sold.Peaker, 0); near(o.uniform, 26000); near(o.asBid, 14000); near(o.cost, 14000); near(o.value, 5009000); near(o.welfare, 4995000); near(o.top, 40);

// one unit, the others at cost: 1,500 for every offer up to 40 (at 40 the lower cost goes first), nothing above; pay-as-bid
for (const b of [0, 5, 10, 25, 39, 39.99, 40]) { const r = M.clear(M.fleet(asks([b]))); near(r.price, 40); near(gain(r, "1", r.price), 1500); near(gain(r, "1", b), 50 * (b - 10)); near(r.cost, 14000); }
for (const b of [40.01, 45, 59.99, 60, 100, 200]) { const r = M.clear(M.fleet(asks([b]))); near(r.price, 40); near(r.sold["1"], 0); near(r.cost, 15500); near(r.uniform, 26000); }
// no single unit of any plant moves the price, whatever it asks: the condition under which the price-taker of the page is exact
const units = M.fleet(asks([])).slice(0, 8).concat(Array.from({ length: 6 }, (_, i) => ({ id: "M" + i, b: 40, q: 50, c: 40 })), Array.from({ length: 4 }, (_, i) => ({ id: "P" + i, b: 100, q: 50, c: 100 })));
units.forEach((u, k) => { for (let b = 0; b <= 200; b += 0.5) near(M.clear(units.map((x, i) => i === k ? Object.assign({}, x, { b }) : x)).price, 40); });

// all at 39.99 paid as bid; two units above Mid move the price, and the one that asked less earns the most
near(M.clear(M.fleet(asks([], 39.99))).asBid, 25996);
let r = M.clear(M.fleet(asks([59, 58]))); near(r.price, 58); near(r.sold["1"], 0); near(r.sold["2"], 50); near(r.uniform, 37700);
r = M.clear(M.fleet(asks([59, 59]))); near(r.price, 59); near(r.sold["1"], 25); near(r.sold["2"], 25);
r = M.clear(M.fleet(asks([], 200))); near(r.price, 100); near(r.q, 500); near(r.cost, 32000); near(r.sold["4"], 0);

// simulated owners: halfway to the highest accepted offer, in whole cents; the payment climbs back to that of the uniform price
let sim = 10; const path = [], pays = [];
for (let k = 0; k < 40; k++) { r = M.clear(M.fleet(asks([39], sim))); path.push(sim); pays.push(r.asBid); near(r.top, 40); sim = M.learn(sim, r.top); }
assert.deepEqual(path.slice(0, 7), [10, 25, 32.5, 36.25, 38.13, 39.07, 39.54]); assert.deepEqual(pays.slice(0, 3), [15450, 20700, 23325]);
assert.ok(pays.every((p, i) => !i || p >= pays[i - 1]) && pays[39] <= 26000 && pays[39] > 25900); near(M.learn(60, 40), 50); assert.ok(26000 - pays[4] < 1000 && 26000 - pays[3] > 1000);

// one owner of 400 MW: [offer, capacity, price, sold, profit, load pays, welfare lost]
for (const [b, q, price, sold, profit, pay, loss] of [[10, 400, 40, 400, 12000, 26000, 0], [40, 400, 40, 400, 12000, 26000, 0], [59, 400, 59, 350, 17150, 38350, 1500], [59.99, 400, 59.99, 350, 17496.5, 38993.5, 1500],
  [99, 400, 99, 200, 17800, 49500, 9000], [99.99, 400, 99.99, 200, 17998, 49995, 9000], [101, 400, 100, 0, 0, 50000, 27000], [10, 300, 60, 300, 15000, 36000, 4000], [10, 350, 40, 350, 10500, 26000, 1500], [10, 200, 60, 200, 10000, 30000, 9000]]) {
  r = M.alone(b, q); near(r.price, price); near(r.sold.own, sold); near(r.profit, profit, 1e-6); near(r.uniform, pay, 1e-6); near(4995000 - r.welfare, loss, 1e-6);
}
// the best offer of the owner lies just under 100; the goals of the lab can be reached only as the page says
let best = 0; for (let c = 0; c <= 20000; c++) { const x = M.alone(c / 100, 400); if (c < 10000) best = Math.max(best, x.profit); if (x.profit > 17000 && x.sold.own >= 350) assert.ok(c / 100 > 58.57 && c / 100 <= 60); if (x.profit >= 17800) assert.ok(c / 100 >= 99); }
near(best, 17998);
// what the others leave, drawn as a staircase: every result of the owner lies on it
const stairs = M.left(); assert.deepEqual(stairs.map(s => [s.price, s.from, s.to]), [[100, 0, 200], [60, 200, 350], [40, 350, 650], [30, 650, 750]]);
for (let q = 200; q <= 400; q += 50) for (let b = 0; b <= 200; b += 0.25) {
  const x = M.alone(b, q), s = stairs.find(k => k.price === x.price), above = stairs.filter(k => k.price > x.price).pop();
  assert.ok(s ? x.sold.own >= s.from - 1e-9 && x.sold.own <= s.to + 1e-9 : Math.abs(x.sold.own - above.to) < 1e-9, b + " " + q);
}

// second method, on random markets with many ties: match the cheapest 5 MW with the best 5 MW as long as the value is at least the
// offer; and the KKT conditions of the auction at the price found, with no lower price that satisfies them
let seed = 7; const rnd = n => { seed = (seed * 16807) % 2147483647; return seed % n; };
for (let k = 0; k < 3000; k++) {
  const S = Array.from({ length: 2 + rnd(7) }, (_, i) => ({ id: "s" + i, b: 5 * rnd(20), q: 5 * (1 + rnd(20)), c: 5 * rnd(20) })), B = Array.from({ length: 1 + rnd(5) }, () => ({ v: 5 * (1 + rnd(24)), d: 5 * (1 + rnd(30)) }));
  const x = M.clear(S, B), sum = a => a.reduce((s, v) => s + v, 0), total = sum(S.map(s => x.sold[s.id]));
  const up = S.flatMap(s => Array(s.q / 5).fill(s.b)).sort((a, b) => a - b), down = B.flatMap(b => Array(b.d / 5).fill(b.v)).sort((a, b) => b - a);
  let n = 0, w = 0; while (n < up.length && n < down.length && down[n] >= up[n]) { w += 5 * (down[n] - up[n]); n++; }
  near(total, x.q, 1e-9); near(x.q, 5 * n, 1e-9); near(x.value - x.asBid, w, 1e-6);
  S.forEach(s => { const p = x.sold[s.id]; assert.ok(p >= -1e-9 && p <= s.q + 1e-9); if (s.b < x.price) near(p, s.q); if (s.b > x.price) near(p, 0); });
  const served = B.slice().sort((a, b) => b.v - a.v); let rest = x.q; served.forEach(b => { const t = Math.min(b.d, rest); rest -= t; if (b.v > x.price) near(t, b.d); if (b.v < x.price) near(t, 0); });
  [...S.map(s => s.b), ...B.map(b => b.v), 0].filter(l => l < x.price).forEach(l => assert.ok(sum(S.filter(s => s.b <= l).map(s => s.q)) < sum(B.filter(b => b.v > l).map(b => b.d))));
  // equal offers: a unit with a higher cost runs only when all units with a lower cost run in full
  S.forEach(s => S.forEach(t => { if (s.b === t.b && s.c < t.c && x.sold[t.id] > 1e-9) near(x.sold[s.id], s.q, 1e-9); if (s.b === t.b && s.c === t.c) near(x.sold[s.id] / s.q, x.sold[t.id] / t.q, 1e-9); }));
}
// a typed offer counts as a price from 0 to 200 in whole cents; a negative one is 0 and not a missing offer; a blank field is no offer
assert.deepEqual(["-5", "250", "39.999", "40", "0", "1e1", "", "abc"].map(M.counts), [0, 200, 40, 40, 0, 10, null, null]);
console.log("c1-14-markets: ok");
