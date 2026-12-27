// The lab of the session on caps and taxes: the numbers of the page, and both rules by a second method.
const assert = require("node:assert"), path = require("node:path");
const M = require(path.join(__dirname, "../../assets/learn/courses/energy-optimization/24-carbon.js"));
const near = (a, b, t) => assert.ok(a === b || Math.abs(a - b) <= (t || 1e-6), a + " is not " + b), each = (a, b, t) => { near(a.length, b.length); a.forEach((x, i) => near(x, b[i], t)); };
const F = (gas, clean) => M.frontier(M.plants(gas, clean));

// ---- the page: the cap, the tax, the tie, and the table that stands in for the lab
const two = F(50, false), three = F(50, true);
[[95, 80, 20, 88, 2600, 0, 0], [70, 50, 50, 70, 3500, 50, 50], [60, 100 / 3, 200 / 3, 60, 4000, 50, 50], [61, 35, 65, 61, 3950, 50, 50], [52, 20, 80, 52, 4400, 50, Infinity], [88, 80, 20, 88, 2600, 0, 50]].forEach(([cap, a, b, e, c, lo, hi]) => {
  const r = M.underCap(two, cap); each(r.at.p, [a, b]); near(r.at.e, e); near(r.at.c, c); near(r.lo, lo); near(r.hi, hi);
});
assert.equal(M.underCap(two, 51), null);
[[0, 0, 0, 2600], [49, 0, 0, 2600 + 49 * 88], [50, 0, 1, 7000], [51, 1, 1, 4400 + 51 * 52], [140, 1, 1, 4400 + 140 * 52]].forEach(([tax, i, j, least]) => { const r = M.underTax(two, tax); near(r.i, i); near(r.j, j); near(r.least, least); });
each(three.map(q => q.e), [88, 52, 32, 24]); each(three.map(q => q.c), [2600, 4400, 6000, 7000]); each(three.slice(0, -1).map(q => q.slope), [50, 80, 125]);
for (const tax of [51, 60, 79]) { const r = M.underTax(three, tax); near(r.i, 1); near(r.j, 1); }        // the last goal: from 51 to 79 dollars no tonne is saved

// ---- the closing board: gas at 35 or 65 dollars under a cap of 70 t and under a tax of 50 dollars
const cases = [35, 65].map(g => { const f = F(g, false), a = M.underCap(f, 70), b = M.underTax(f, 50); near(b.i, b.j); return [a.at.e, a.at.c, a.lo, f[b.i].e, f[b.i].c]; });
each(cases[0], [70, 2750, 25, 52, 3200]); each(cases[1], [70, 4250, 75, 88, 2900]);
each(cases[0].map((x, i) => (x + cases[1][i]) / 2), [70, 3500, 50, 70, 3050]);

// ---- the figure: nine caps give nine points, nine weights give the four corners
const caps = [24, 32, 40, 48, 56, 64, 72, 80, 88].map(c => M.underCap(three, c).at.c); each(caps, [7000, 6000, 5360, 4720, 4200, 3800, 3400, 3000, 2600]);
each([15, 30, 45, 60, 75, 90, 105, 120, 135].map(w => { const r = M.underTax(three, w); near(r.i, r.j); return three[r.i].e; }), [88, 88, 88, 52, 52, 32, 32, 32, 24]);

// ---- a second method: the outputs of plants 1 and 2 fix the third, so a rule is a plane problem. Its optimum lies where two limits meet
function plane(S, cap, tax) {
  const S3 = S.concat(Array(3 - S.length).fill({ c: 0, e: 0, max: 0 })), [A, B, C] = S3, L = M.LOAD;     // x: plant 1, y: plant 2, L - x - y: plant 3
  const rows = [[1, 0, A.max], [-1, 0, 0], [0, 1, B.max], [0, -1, 0], [-1, -1, C.max - L], [1, 1, L], [A.e - C.e, B.e - C.e, cap - C.e * L]];
  let best = null;
  rows.forEach((r, i) => rows.slice(0, i).forEach(q => {
    const d = r[0] * q[1] - r[1] * q[0]; if (Math.abs(d) < 1e-12) return;
    const x = (r[2] * q[1] - r[1] * q[2]) / d, y = (r[0] * q[2] - r[2] * q[0]) / d; if (rows.some(w => w[0] * x + w[1] * y > w[2] + 1e-7)) return;
    const p = [x, y, L - x - y], f = p.reduce((s, v, k) => s + v * (S3[k].c + tax * S3[k].e), 0); if (best === null || f < best) best = f;
  }));
  return best;
}
let seed = 24; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, pick = (a, b) => a + (b - a) * rnd();
for (let n = 0; n < 400; n++) {
  const S = [0, 1, 2].slice(0, n % 3 ? 3 : 2).map(() => ({ c: pick(10, 120), e: pick(0, 1.1), max: pick(55, 95) })), f = M.frontier(S), last = f[f.length - 1];
  f.slice(0, -1).forEach((q, k) => { assert.ok(q.e > f[k + 1].e && q.c < f[k + 1].c && q.slope > (k ? f[k - 1].slope : 0)); });         // falls to the left, and is convex
  for (let m = 0; m < 12; m++) {
    const cap = pick(last.e, f[0].e + 8), r = M.underCap(f, cap), tax = pick(0, 150), u = M.underTax(f, tax);
    near(plane(S, cap, 0), r.at.c, 1e-5); near(r.at.p.reduce((a, b) => a + b, 0), M.LOAD);
    near(plane(S, 1e6, tax), u.least, 1e-5);
    if (r.inside && f.every(q => Math.abs(q.e - cap) > 0.01)) near((plane(S, cap - 1e-3, 0) - plane(S, cap + 1e-3, 0)) / 2e-3, r.lo, 0.05);        // the shadow price is a slope of the least cost
    for (const price of [r.lo, r.hi]) if (price < Infinity) near(r.at.c + price * r.at.e, plane(S, 1e6, price), 1e-5);   // Theorem, part 1: the plan of the cap is optimal under the tax
    const x = f[u.i]; near(plane(S, x.e, 0), x.c, 1e-5);                                                                  // part 2: the plan of the tax is optimal under the cap of its emissions
  }
  near(plane(S, last.e - 1e-3, 0) === null ? 1 : 0, 1);                                                 // nothing emits less than the last corner
}

// ---- every position of every control: finite, the load met, and each rule moves in one direction
for (let gas = 30; gas <= 70; gas += 5) for (const clean of [false, true]) {
  const f = F(gas, clean), low = Math.round(f[f.length - 1].e); let cost = Infinity, tonnes = Infinity;
  near(low, clean ? 24 : 52);
  for (let cap = low; cap <= 100; cap++) { const r = M.underCap(f, cap); assert.ok(r && isFinite(r.at.c) && r.at.c <= cost + 1e-9 && r.at.e <= cap + 1e-9 && r.lo >= 0 && r.hi >= r.lo); near(r.at.p.reduce((a, b) => a + b, 0), 100); cost = r.at.c; }
  for (let tax = 0; tax <= 140; tax++) { const r = M.underTax(f, tax); assert.ok(r.i <= r.j && f[r.j].e <= tonnes + 1e-9 && isFinite(r.least)); tonnes = f[r.j].e; }
  f.slice(0, -1).forEach(q => { const r = M.underTax(f, q.slope); near(r.j, r.i + 1); });                // at the slope of an edge the whole edge is optimal
}
console.log("c1-24-carbon: ok");
