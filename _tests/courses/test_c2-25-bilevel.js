/* The market model of session 25: the numbers of the page, the rule of dispatch against a second one, and the best answers
   against every offer in whole cents. */
"use strict";
const assert = require("node:assert");
const m = require("../../assets/learn/courses/large-scale-optimization/25-bilevel.js");
const near = (a, b, tol = 1e-6) => assert.ok(Math.abs(a - b) <= tol, a + " is not " + b);
let seed = 7;
const random = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
const cent = (a, b) => Math.round((a + random() * (b - a)) * 100) / 100;

// Example 25.1: every offer and its profit, with the rival first at equal offers
[[10, 30, 100, 2000, 4500], [29.99, 30, 100, 2000, 4500], [30.01, 30.01, 50, 1000.5, 4501.5], [45, 45, 50, 1750, 6750],
  [59, 59, 50, 2450, 8850], [59.99, 59.99, 50, 2499.5, 8998.5], [60, 60, 0, 0, 9000], [70, 60, 0, 0, 9000]].forEach(([b, price, q, profit, pays]) => {
  const r = m.clear([b, 30, 60], false);
  near(r.price, price); near(r.sold[0], q); near(r.profit[0], profit); near(r.pays, pays);
});
// the ties: at 30 and at 60 the order decides
near(m.clear([30, 30, 60], true).profit[0], 2000); near(m.clear([30, 30, 60], false).profit[0], 1000);
near(m.clear([60, 30, 60], true).profit[0], 2500); near(m.clear([60, 30, 60], false).profit[0], 0);
// who pays: the load's extra payment is the gain of the two owners and the extra cost of production
{
  const a = m.clear([10, 30, 60], false), b = m.clear([59.99, 30, 60], false);
  near(b.pays - a.pays, 4498.5); near(b.profit[0] - a.profit[0], 499.5); near(b.profit[1] - a.profit[1], 2999); near(b.cost - a.cost, 1000);
}
// random offers: the load is served, nobody is accepted above the price, nobody below it is held back, and money adds up
for (let k = 0; k < 4000; k++) {
  const o = [cent(0, m.CAP), cent(0, m.CAP), 60], first = random() < 0.5;
  if (random() < 0.2) o[1] = o[0];
  const r = m.clear(o, first);
  near(r.sold.reduce((s, q) => s + q, 0), 150);
  o.forEach((b, i) => {
    assert.ok(r.sold[i] >= 0 && r.sold[i] <= 100);
    if (r.sold[i] > 0) assert.ok(b <= r.price);
    if (b < r.price) near(r.sold[i], 100);
  });
  // the least cost of the accepted offers over all splits in steps of 50 MW
  let least = Infinity;
  for (let p = 0; p <= 100; p += 50) for (let q = 0; q <= 100; q += 50) { const s = 150 - p - q; if (s >= 0 && s <= 100) least = Math.min(least, p * o[0] + q * o[1] + s * o[2]); }
  near(r.sold.reduce((s, q, i) => s + q * o[i], 0), least, 1e-6);
  near(r.profit.reduce((s, v) => s + v, 0), r.pays - r.cost, 0.03);
  near(r.price, o[r.setter]); assert.ok(r.sold[r.setter] > 0);
}
// the drawn curve agrees with the market inside every piece and at every jump
for (const other of [30, 20, 45.5]) for (const first of [true, false]) {
  const c = m.pieces(other, first);
  c.lines.forEach(([[x0, y0], [x1, y1]]) => { for (let s = 0.1; s < 1; s += 0.2) { const x = Math.round((x0 + s * (x1 - x0)) * 100) / 100; near(m.clear([x, other, 60], first).profit[0], y0 + (y1 - y0) * (x - x0) / (x1 - x0), 0.02); } });
  assert.strictEqual(c.jumps.length, 2);
  c.jumps.forEach(j => { near(j.y, m.clear([j.x, other, 60], first).profit[0]); near(j.else, m.clear([j.x, other, 60], !first).profit[0]); });
}
// the best answer against the search over every offer in whole cents
const search = (i, o, first) => { let best = -Infinity; for (let b = 0; b <= m.CAP * 100; b++) { const t = o.slice(); t[i] = b / 100; best = Math.max(best, m.clear(t, first).profit[i]); } return best; };
for (let k = 0; k < 60; k++) for (const i of [0, 1]) {
  const o = [cent(0, m.CAP), cent(0, m.CAP), 60], first = k % 2 === 0, a = m.answer(i, o, first), t = o.slice(); t[i] = a;
  assert.ok(a >= 0 && a <= m.CAP); near(m.clear(t, first).profit[i], search(i, o, first), 0.006);
  near(m.gain(i, o, first), search(i, o, first) - m.clear(o, first).profit[i], 0.006);
}
// round 2: the table of the page, the two equilibria, the offers from which an owner undercuts, the pair 40 and 55 that is none
near(m.clear([10, 30, 60], false).profit[1], 0);
near(m.clear([59.99, 30, 60], false).profit[1], 2999);
near(m.clear([10, 59.99, 60], false).profit[0], 4999); near(m.clear([10, 59.99, 60], false).profit[1], 1499.5);
[[10, 59.99], [59.99, 30], [44.99, 59.99], [59.99, 34.99]].forEach(p => [0, 1].forEach(i => near(m.gain(i, [p[0], p[1], 60], false), 0)));
[[45, 59.99], [59.99, 35], [59.99, 59.99], [40, 55], [10, 30]].forEach(p => assert.ok(m.gain(0, [p[0], p[1], 60], false) > 0 || m.gain(1, [p[0], p[1], 60], false) > 0));
assert.ok(m.answer(0, [10, 35, 60], false) < 35 && m.answer(0, [10, 34, 60], false) === 59.99);
assert.ok(m.answer(1, [45, 30, 60], false) < 45 && m.answer(1, [44, 30, 60], false) === 59.99);
console.log("c2-25-bilevel: ok");
