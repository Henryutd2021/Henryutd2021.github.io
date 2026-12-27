// The duality session's lab: the numbers on the page, from the lab's own model, and the model against brute force.
const assert = require("node:assert"), K = require("../../assets/learn/courses/large-scale-optimization/02-duality.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const cost = (a, b) => 0.1 * a * a + 0.025 * b * b, plain = (price, a, b) => cost(a, b) + price * (400 - a - b);      // written out again, not taken from the model

// the two areas at any output: the vote, the example, its table
near(K.dual(12, 0), 3000); near(K.answers(12, 0)[0], 300); near(K.dual(8, 0), 2400); near(K.dual(24, 0), 2400); near(K.dual(15, 0), 3187.5);
let b = K.best(0); near(b.price, 16, 1e-4); near(b.value, 3200, 1e-6); near(K.optimum(0), 3200);
K.split(400, 0).forEach((p, i) => near(p, [80, 320][i])); near(K.cost(K.split(300, 0)), 1800);
// one block of 400 MW: two best answers at $10, a gap of $250; the forgone profit of area 1 is the gap
b = K.best(400); near(b.price, 10, 1e-4); near(b.value, 3750, 1e-3); near(K.optimum(400), 4000); assert.deepEqual(K.answers(10, 400), [50, 450]);
near(10 * 50 - 0.1 * 50 * 50, K.optimum(400) - K.dual(10, 400)); assert.equal(K.answers(9.5, 400).length, 1); near(K.answers(9.5, 400)[0], 47.5); near(K.answers(10.5, 400)[0], 452.5);
// one block of 350 MW: the same decision without a gap
b = K.best(350); near(b.price, 10, 1e-4); near(b.value, 3312.5, 1e-3); near(K.optimum(350), 3312.5); assert.deepEqual(K.answers(10, 350), [400]);

let seed = 7; const rnd = (a, z) => { seed = (seed * 48271) % 2147483647; return a + (z - a) * seed / 2147483647; };
for (let i = 0; i < 300; i++) {
  const price = rnd(0, 30), block = [0, 350, 400, rnd(20, 400)][i % 4];
  // the dual function against every pair of outputs on a grid: never above it, and as low as the grid can show
  let low = Infinity;
  for (let p1 = 0; p1 <= 160; p1 += 0.5) for (const p2 of block ? [0, block] : [20 * price, 20 * price - 1, 20 * price + 1]) low = Math.min(low, plain(price, p1, Math.max(0, p2)));
  assert.ok(K.dual(price, block) <= low + 1e-9 && low - K.dual(price, block) < 0.1 * 0.25 * 0.25 + 1e-9, "dual at " + price + ", block " + block);
  // every answer attains it and is a plan of its own problem
  K.answers(price, block).forEach(s => { const p = K.split(s, block); near(p[0] + p[1], s); near(plain(price, p[0], p[1]), K.dual(price, block), 1e-7); if (block) assert.ok(p[1] === 0 || p[1] === block); });
  // the cheapest way to serve s megawatts: no other split is cheaper
  const s = rnd(0, 540), c = K.cost(K.split(s, block));
  for (let p2 = 0; p2 <= s; p2 += 5) if (!block || p2 === 0) assert.ok(c <= cost(s - p2, p2) + 1e-9);
  if (block && block <= s) assert.ok(c <= cost(s - block, block) + 1e-9);
  // weak duality for a random plan that serves the load, concavity for a random triple
  const q2 = block ? (rnd(0, 1) < 0.5 ? 0 : block) : rnd(0, 400), q1 = Math.max(0, 400 - q2) + rnd(0, 40);
  assert.ok(K.dual(price, block) <= cost(q1, q2) + 1e-9); assert.ok(K.optimum(block) <= cost(q1, q2) + 1e-9);
  const other = rnd(0, 30), t = rnd(0, 1); assert.ok(K.dual(t * price + (1 - t) * other, block) >= t * K.dual(price, block) + (1 - t) * K.dual(other, block) - 1e-7);
}
// the gap opens at a block of 3200/9 MW and grows as 0.1 (400 - 1.125 B)^2
for (let B = 20; B <= 400; B += 5) near(K.optimum(B) - K.best(B).value, B <= 3200 / 9 ? 0 : 0.1 * (400 - 1.125 * B) ** 2, 1e-3);
// every state that the controls can reach has numbers, and the lowest point always lies in the picture
for (const block of [0, 350, 400]) for (let price = 5; price <= 20; price += 0.5) {
  K.answers(price, block).forEach(s => assert.ok(s >= 0 && s <= 540)); const v = K.dual(price, block); assert.ok(v >= 1600 && v <= 4900 && v <= K.optimum(block) + 1e-9);
  for (let s = 0; s <= 540; s += 10) { const y = K.value(price, s, block); assert.ok(Number.isFinite(y) && y >= v - 1e-9); }
  near(K.value(price, 400, block), K.optimum(block));      // every curve passes through the optimal plan
}
console.log("c2-02-duality: ok");
