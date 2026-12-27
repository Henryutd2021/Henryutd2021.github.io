// The lab of session 22: the numbers of the page from the lab's own model, and the model against a second method.
const assert = require("node:assert"), M = require("../../assets/learn/courses/large-scale-optimization/22-adaptive-robust.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const harm = (x, c, L) => M.MISS * M.missing(x, c, L), worstCost = (x, L) => M.build(x) + Math.max(...[0, 1, 2].map(c => harm(x, c, L)));

// the game of the page: demands, the vote, and the three iterations with their bounds
assert.deepEqual([0, 1, 2].map(M.needs), [[50, 40], [90, 40], [50, 70]]);
near(M.missing([0, 0], 1, 10), 130); near(M.missing([0, 0], 2, 10), 120); near(M.missing([90, 40], 1, 10), 0); near(M.missing([90, 40], 2, 10), 20);
[[[], [0, 0], 0, 1, 3900], [[1], [80, 50], 1380, 2, 1680], [[1, 2], [80, 60], 1480, 0, 1480], [[2], [40, 80], 1240, 1, 2440], [[0], [40, 50], 940, 1, 2140]].forEach(([list, x, low, c, up]) => {
  assert.deepEqual(M.plan(list, 10), x); near(M.build(x), low); assert.equal(M.worst(x, 10), c); near(worstCost(x, 10), up);
});

// second method for the operation: the cheapest flow, tried on a fine grid and at every point where the cost can bend
let seed = 7; const rnd = n => { seed = (seed * 16807) % 2147483647; return Math.floor(n * seed / 2147483647); };
function cheapest(x, c, L) {
  const e = M.needs(c).map((d, i) => d - x[i]), at = f => Math.max(0, e[0] - f) + Math.max(0, e[1] + f), tries = [-L, L, 0, e[0], -e[1]];
  for (let k = -40; k <= 40; k++) tries.push(L * k / 40);
  return Math.min(...tries.filter(f => Math.abs(f) <= L).map(at));
}
for (let n = 0; n < 4000; n++) {
  const x = [rnd(1101) / 10, rnd(1101) / 10], L = rnd(31), c = rnd(3), d = M.needs(c), o = M.operate(x, c, L);
  near(M.missing(x, c, L), cheapest(x, c, L));
  assert.ok(Math.abs(o.f) <= L + 1e-9 && o.miss.every(v => v >= 0)); near(o.miss[0] + o.miss[1], M.missing(x, c, L));
  assert.ok(x[0] + o.f + o.miss[0] >= d[0] - 1e-9 && x[1] - o.f + o.miss[1] >= d[1] - 1e-9);          // both regions are served
  const w = M.worst(x, L), most = Math.max(...[0, 1, 2].map(k => M.missing(x, k, L))); near(M.missing(x, w, L), most); assert.ok(most > 1e-6 || w === 0);
}

// second method for the plan: every pair of whole megawatts, for every list and every limit of the slider
const LISTS = [[], [0], [1], [2], [0, 1], [0, 2], [1, 2], [0, 1, 2]];
for (let L = 0; L <= 30; L++) for (const list of LISTS) {
  let low = Infinity, arg = null, ties = 0;
  for (let a = 0; a <= 100; a++) for (let b = 0; b <= 130; b++) {
    const v = M.build([a, b]) + Math.max(0, ...list.map(c => harm([a, b], c, L)));
    if (v < low - 1e-9) { low = v; arg = [a, b]; ties = 0; } else if (v < low + 1e-9) ties++;
  }
  assert.deepEqual(M.plan(list, L), arg); near(M.build(arg), low); assert.equal(ties, 0);
}

// the algorithm for every limit: bounds in order, never more than N + 1 iterations, one case enough from 15 MW on
for (let L = 0; L <= 30; L++) {
  let list = [], low = -1, up = Infinity, k = 0;
  while (up - low > 1e-9) {
    const x = M.plan(list, L), b = M.build(x); assert.ok(b >= low); low = b; up = Math.min(up, worstCost(x, L)); k++;
    assert.ok(low <= up + 1e-9); if (up - low > 1e-9) { const c = M.worst(x, L); assert.ok(!list.includes(c)); list = list.concat(c); }
  }
  assert.ok(k <= 4); assert.equal(list.length, L >= 15 ? 1 : 2); near(low, L <= 15 ? 1690 - 21 * L : 1390 - L);
}

// the tasks of the lab: a plan of one's own below 1,500; the ends of the fields and of the slider
assert.ok(worstCost([80, 60], 10) <= 1500 && worstCost([79, 60], 10) <= 1500 && worstCost([90, 40], 10) === 1990 && worstCost([75, 60], 10) > 1500);
near(M.missing([110, 110], 1, 0), 0); near(M.missing([0, 110], 1, 0), 90); near(M.missing([110, 0], 2, 0), 70); near(M.missing([110, 0], 2, 30), 40); near(M.missing([0, 0], 0, 30), 90);
console.log("c2-22-adaptive-robust: ok");
