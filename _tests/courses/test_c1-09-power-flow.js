// The lab of the session on the DC power flow: the numbers of the page from the lab's own model, then the same results by other methods.
const assert = require("node:assert"), M = require("../../assets/learn/courses/energy-optimization/09-power-flow.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-9), a + " is not " + b), all = (a, b, t) => { assert.equal(a.length, b.length); a.forEach((v, k) => near(v, b[k], t)); };

// flows on lines 1-2, 1-3, 2-3: the two sales, both together, and the dispatches in the table behind the lab
[[[300, 0, -300], [100, 200, 100]], [[0, 150, -150], [-50, 50, 100]], [[300, 150, -450], [50, 250, 200]],
  [[150, 150, -300], [0, 150, 150]], [[225, 75, -300], [50, 175, 125]], [[75, 225, -300], [-50, 125, 175]]].forEach(([p, f]) => all(M.flows(p), f, 1e-9));
// factors as printed on the page, for the three reference buses
const third = r => M.factors(r).map(row => row.map(h => Math.round(h * 3) + 0));
assert.deepEqual(third(2), [[1, -1, 0], [2, 1, 0], [1, 2, 0]]);
assert.deepEqual(third(0), [[0, -2, -1], [0, -1, -2], [0, 1, -1]]);
assert.deepEqual(third(1), [[2, 0, 1], [1, 0, -1], [-1, 0, -2]]);

// any balanced injections: every bus passes on what it gets, the flows around the triangle add up to zero (equal reactances),
// and the factors of each reference bus give the same flows
let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
for (let k = 0; k < 300; k++) {
  const a = 800 * rnd() - 400, b = 800 * rnd() - 400, p = [a, b, -a - b], [f12, f13, f23] = M.flows(p);
  near(f12 + f13, a, 1e-9); near(f23 - f12, b, 1e-9); near(-f13 - f23, p[2], 1e-9); near(f12 + f23 - f13, 0, 1e-9);
  for (const r of [0, 1, 2]) all(M.apply(M.factors(r), p), [f12, f13, f23], 1e-9);
}

// the least cost at every position of the two sliders, against trying every whole megawatt of plant 1
let none = 0, free = 0, full = 0;
for (let load = 200; load <= 400; load += 10) for (let limit = 100; limit <= 250; limit += 10) {
  let top = null;
  for (let p1 = 0; p1 <= M.CAP; p1++) { const p2 = load - p1; if (p2 < 0 || p2 > M.CAP || Math.abs(M.flows([p1, p2, -load])[1]) > limit + 1e-9) continue; const c = 10 * p1 + 30 * p2; if (!top || c < top.c) top = { p1, c }; }
  const b = M.best(load, limit), r = M.range(load, limit);
  assert.equal(b === null, top === null); assert.equal(r === null, top === null);
  if (!b) { none++; continue; }
  near(b.p1, top.p1); near(b.cost, top.c); near(M.cost(b.p1, load), top.c);
  const f = M.flows([b.p1, load - b.p1, -load])[1]; assert.equal(b.full, Math.abs(f - limit) < 1e-9);
  if (b.full) full++; else { free++; near(b.p1, load); }   // a limit that is not reached leaves plant 1 with the whole load
}
assert.ok(none > 0 && free > 0 && full > 0);
// the states named in the tasks
let b = M.best(300, 150); near(b.p1, 150); near(b.cost, 6000); near(M.cost(300, 300), 3000);
b = M.best(400, 150); near(b.p1, 50); near(b.cost, 11000);
assert.equal(M.best(400, 130), null); near(M.flows([0, 400, -400])[1], 400 / 3);
console.log("c1-09-power-flow: ok");
