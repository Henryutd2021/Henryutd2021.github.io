// The lab of session 21: the numbers of the page from the lab's own model, and the model against a second method.
const assert = require("node:assert"), M = require("../../assets/learn/courses/large-scale-optimization/21-robust-counterparts.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const sum = v => v.reduce((a, b) => a + b, 0), arrive = (x, G) => sum(x) - M.worst(x, G);
// the plans of the page: cost, what arrives in the worst case, what arrives if all three fall short
[[0, 1080, 58], [1, 1410, 79.8], [2, 1602.857143, 94], [3, 1700, 100]].forEach(([G, c, all]) => {
  const x = M.BEST[G]; near(M.cost(x), c); near(arrive(x, G), M.NEED); near(arrive(x, 3), all);
});
assert.deepEqual(M.losses(M.BEST[1]).map(v => +v.toFixed(9)), [18, 18, 2.2]);
// second method: the cheapest plan for each budget by trying every corner of the feasible set, with one row for each choice of the adversary
const subsets = G => [0, 1, 2, 3, 4, 5, 6, 7].map(m => [0, 1, 2].filter(i => m >> i & 1)).filter(s => s.length === G);
function solve3(A, b) {          // Cramer's rule
  const det = m => m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
  const d = det(A); if (Math.abs(d) < 1e-9) return null;
  return [0, 1, 2].map(j => det(A.map((r, i) => r.map((v, k) => k === j ? b[i] : v))) / d);
}
for (let G = 0; G <= 3; G++) {
  const rows = subsets(G).map(s => ({ a: [0, 1, 2].map(i => 1 - (s.includes(i) ? M.SHARE[i] : 0)), b: M.NEED }));
  const walls = rows.concat(...[0, 1, 2].map(i => { const e = [0, 1, 2].map(j => +(i === j)); return [{ a: e, b: 0 }, { a: e, b: M.CAP }]; }));
  let low = Infinity, arg = null, ties = 0;
  for (let i = 0; i < walls.length; i++) for (let j = i + 1; j < walls.length; j++) for (let k = j + 1; k < walls.length; k++) {
    const x = solve3([walls[i].a, walls[j].a, walls[k].a], [walls[i].b, walls[j].b, walls[k].b]); if (!x) continue;
    if (x.some(v => v < -1e-7 || v > M.CAP + 1e-7) || rows.some(r => sum(r.a.map((v, q) => v * x[q])) < r.b - 1e-7)) continue;
    const c = M.cost(x); if (c < low - 1e-6) { low = c; arg = x; ties = 0; } else if (c < low + 1e-6 && x.some((v, q) => Math.abs(v - arg[q]) > 1e-6)) ties++;
  }
  near(low, M.cost(M.BEST[G])); arg.forEach((v, i) => near(v, M.BEST[G][i])); assert.equal(ties, 0);
}
// the adversary by trying every choice, and the bound from z: never below the loss, and equal to it at one of the losses
let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
for (let n = 0; n < 500; n++) {
  const x = [0, 1, 2].map(() => Math.floor(61 * rnd())), G = Math.floor(4 * rnd()), l = M.losses(x);
  near(M.worst(x, G), Math.max(...subsets(G).map(s => sum(s.map(i => l[i])))));
  for (let z = 0; z <= 32; z += 0.5) assert.ok(M.certificate(x, G, z) >= M.worst(x, G) - 1e-9);
  near(Math.min(...l.concat(0).map(z => M.certificate(x, G, z))), M.worst(x, G));
}
// the tasks: the first plan needs z from 12 to 30; ten more megawatts from supplier 3 arrive in full, from supplier 1 by half; 1,450 leaves room
near(M.certificate([60, 40, 0], 1, 6), 36); near(M.certificate([60, 40, 0], 1, 12), 30); near(M.certificate([60, 40, 0], 1, 30), 30); assert.ok(M.certificate([60, 40, 0], 1, 11.5) > 30.4 && M.certificate([60, 40, 0], 1, 30.5) > 30.4);
near(arrive([36, 60, 32], 1), 110); near(arrive([46, 60, 22], 1), 105);
assert.ok(arrive([38, 60, 22], 1) >= 100 && M.cost([38, 60, 22]) <= 1450);
// the ends of the controls
near(M.worst([60, 60, 60], 3), 54); near(M.worst([0, 0, 0], 3), 0); near(M.worst([60, 60, 60], 0), 0); near(M.certificate([60, 60, 60], 3, 0), 54); near(M.certificate([60, 60, 60], 0, 32), 0);
console.log("c2-21-robust-counterparts: ok");
