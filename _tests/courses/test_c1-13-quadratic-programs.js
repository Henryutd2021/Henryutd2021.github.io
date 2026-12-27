// The lab on equal incremental cost: the numbers on the page, from the lab's own model, and the claims the lab makes about them.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/13-quadratic-programs.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-9), a + " is not " + b);
const free = { held: false, answers: false }, held = { held: true, answers: false }, buyers = { held: false, answers: true }, both = { held: true, answers: true };
// the table of Round 1 (and the static table shown without JavaScript)
for (const [price, p1, p2] of [[10, 0, 0], [16, 60, 0], [20, 100, 80], [24, 140, 160], [30, 200, 280]]) {
  const s = K.at(price, free); near(s.p[0], p1); near(s.p[1], p2); near(s.gap, p1 + p2 - 300);
}
// the two cases of the example, and the costs $5,580 and $5,700
let s = K.at(24, free); near(s.gap, 0); near(s.cost, 5580); near(s.mc[0], 24); near(s.mc[1], 24); near(s.mult[1], 0);
s = K.at(28, held); near(s.gap, 0); near(s.p[0], 180); near(s.p[1], 120); near(s.cost, 5700); near(s.mc[1], 22); near(s.mult[1], 6);
// a load that answers the price: 25.5 at 345 MW, with the limit 29 at 310 MW
s = K.at(25.5, buyers); near(s.gap, 0); near(s.load, 345); near(s.p[0], 155); near(s.p[1], 190);
s = K.at(29, both); near(s.gap, 0); near(s.load, 310); near(s.p[0], 190);
// at a lower limit the multiplier is the marginal cost minus the price
s = K.at(12, free); near(s.p[1], 0); near(s.mult[1], 4); near(s.mult[0], 0); s = K.at(7, free); near(s.mult[0], 3); near(s.mult[1], 9);
// the search: the calls of the page, nine of them in both cases until the sum is within 1 MW
const list = K.search(free, 1), limited = K.search(held, 1);
assert.deepEqual(list.slice(0, 5).map(c => c.s.price), [30, 15, 22.5, 26.25, 24.375]); assert.equal(list.length, 9); assert.equal(limited.length, 9);
assert.ok(Math.abs(list[8].s.gap) <= 1 && Math.abs(list[7].s.gap) > 1); near(K.search(both, 1e-6).pop().s.price, 29, 1e-6);
for (const o of [free, held, buyers, both]) for (const c of K.search(o, 1e-6)) assert.ok(K.at(c.ends[0], o).gap <= 1e-9 && K.at(c.ends[1], o).gap >= -1e-9);   // the price stays inside
// "No other split of these MW costs less", at every price
const cost = (a, b) => 10 * a + 0.05 * a * a + 16 * b + 0.025 * b * b;
for (const o of [free, held]) for (let price = 0; price <= 30; price += 0.7) {
  const r = K.at(price, o); near(r.cost, cost(r.p[0], r.p[1]));
  for (let a = 0; a <= Math.min(400, r.total); a += 1) { const b = r.total - a; if (b <= (o.held ? 120 : 400)) assert.ok(cost(a, b) >= r.cost - 1e-9); }
}
// more price, never less output
for (const o of [free, held]) for (let v = 0, last = -1; v <= 30; v += 0.1) { const t = K.at(v, o).total; assert.ok(t >= last - 1e-9); last = t; }
// the sentence for a price set by hand is true at every price of the slider, also at 10 and 16, where the first megawatt-hours cost the price
for (const o of [free, held, buyers, both]) for (let k = 0; k <= 300; k++) {
  const price = k / 10, t = K.at(price, o), served = Math.abs(t.gap) <= 0.49, [text, tone] = K.byHand(t, served);
  assert.equal(tone, served ? "ok" : undefined);
  if (served) assert.match(text, o.held && price > 22 ? /plant 1 sets the price/ : /Both marginal costs equal the price/);
  else if (price <= 10) assert.match(text, /^Both plants are idle\. .* cost 10 and 16, and the price is not above either\.$/);
  else if (price <= 16) assert.equal(text, "Plant 2 is idle: its first megawatt-hour costs 16. Plant 1 produces " + Math.round(t.total) + " MW.");
  else assert.match(text, t.gap < 0 ? /^No other split .* the price has to rise\.$/ : /^No other split .* the price has to fall\.$/);
}
console.log("c1-13-quadratic-programs: ok");
