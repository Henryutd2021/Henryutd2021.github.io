// The lab on Newton's parabolas: the runs on the page, from the lab's own model, and the claims the lab makes about them.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/11-convexity.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-9), a + " is not " + b);
const same = (path, list) => { assert.equal(path.length - 1, list.length, path.join(" ")); list.forEach((v, i) => near(path[i + 1], v, 5.1e-4)); };
// the runs of the page and of the static table shown without JavaScript
same(K.run(1, false), [1.444, 1.999, 2.555, 2.906, 2.996, 3]); same(K.run(4, false), [2.444, 2.855, 2.99, 3]); same(K.run(6, false), [-3]);
same(K.run(6.5, false), [-5.507, 1.018, 1.468, 2.026, 2.577, 2.915, 2.996, 3]); same(K.run(6, true), [1.5, 2.063, 2.606, 2.926, 2.997, 3]);
same(K.run(5.5, false), [-0.993, -1.435, -1.989, -2.546, -2.902, -2.995, -3]); near(K.run(5.5, true)[1], 2.253, 5e-4); near(K.run(5.5, true)[2], 2.744, 5e-4);
// the parabola touches the cost: same value, slope and second derivative (differences of the cost itself), and `vertex` is where it is flat
const model = (A, x) => K.cost(A) + K.slope(A) * (x - A) + K.bend(A) / 2 * (x - A) ** 2, h = 1e-4;
for (const A of [0.7, 1, 2, 3, 4.4, 6, -1.2, -3, -5.5]) {
  near((K.cost(A + h) - K.cost(A - h)) / (2 * h), K.slope(A), 1e-5); near((K.cost(A + h) - 2 * K.cost(A) + K.cost(A - h)) / (h * h), K.bend(A), 1e-4 * Math.max(1, Math.abs(K.bend(A))));
  const v = K.vertex(A), sign = Math.sign(A); near(v, 1.5 * A - A ** 3 / 18, 1e-9);
  for (const d of [-1, -0.01, 0.01, 1]) assert.ok(sign * model(A, v + d) > sign * model(A, v));          // lowest for a positive area, highest for a negative one
}
// the marked zone: a start below the square root of 27 keeps a positive area, every other one does not; 5.19 is the last on the slider
near(K.EDGE ** 2, 27); near(K.vertex(K.EDGE), 0, 1e-12); assert.ok(K.vertex(5.19) > 0 && K.vertex(5.2) < 0);
for (let i = 60; i <= 660; i++) {
  const A = i / 100, plain = K.run(A, false), tested = K.run(A, true), last = tested[tested.length - 1];
  assert.equal(K.vertex(A) > 0, A < K.EDGE); near(last, 3, 1e-3); assert.ok(tested.length < 60 && tested.every(a => a > 0));       // with the test: every start
  assert.ok(tested.every(a => K.step(a, true).halved <= 1));                                                    // the lab says "half of the step"
  if (A < K.EDGE) { assert.deepEqual(plain, tested); assert.ok(plain.slice(1).every(a => a <= 3 + 1e-12)); }          // "every later one comes from below"
  else assert.ok(plain[1] <= 0);
}
// what the lab says at the two stationary points
near(K.slope(3), 0); near(K.slope(-3), 0); near(K.cost(3), 17); near(K.cost(-3), -7); near(K.bend(-3), -4 / 3);
for (let A = 0.01; A < 40; A += 0.01) assert.ok(K.cost(A) >= 17 - 1e-9 && K.cost(-A) <= -7 + 1e-9);
// convex for positive areas: every chord lies above, every tangent below
for (let i = 0; i < 400; i++) {
  const a = 0.1 + 9 * ((i * 0.618034) % 1), b = 0.1 + 9 * ((i * 0.754878) % 1), t = (i * 0.569840) % 1;
  assert.ok(K.cost((1 - t) * a + t * b) <= (1 - t) * K.cost(a) + t * K.cost(b) + 1e-9 && K.cost(b) >= K.cost(a) + K.slope(a) * (b - a) - 1e-9);
}
// quadratic: each distance to 3 is about half the square of the one before
const p = K.run(1, false).map(a => 3 - a); near(p[5] / p[4] ** 2, 0.5, 0.01); near(p[6] / p[5] ** 2, 0.5, 0.001);
assert.ok(K.done(3) && !K.done(2.99) && !K.done(1));
console.log("c1-11-convexity: ok");
