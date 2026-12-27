// The lab on warm starts: the numbers of the page from the lab's own model, then every position of the two sliders against a comparison of all corners,
// and the claims about the two methods (what stays feasible, how far the value moves, which method can start) on every basis that pivots can reach.
const assert = require("node:assert"), fs = require("node:fs"), path = require("node:path");
const K = require("../../assets/learn/courses/large-scale-optimization/04-warm-starts.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-7), a + " is not " + b), last = a => a[a.length - 1];
const page = fs.readFileSync(path.join(__dirname, "../../learn/courses/large-scale-optimization/04-warm-starts.qmd"), "utf8").replace(/\s+/g, " ");
const model = (limit, value) => ({ limit, value }), at = (d, n) => d.constant[d.left.indexOf(n)], row = (d, n) => d.coef[d.left.indexOf(n)];

// ---------------------------------------------------------------- the old model and the four rows of the table below the lab
const old = K.dictionary(K.OLD, K.KEPT);
assert.deepEqual([old.left, old.right, old.constant, old.z, old.reduced], [["x1", "x2", "s3"], ["s1", "s2"], [80, 40, 40], 5600, [-30, -10]]);
assert.deepEqual([row(old, "x1"), row(old, "x2")], [[1, -1], [-2, 1]]);
const minus = v => String(Math.abs(v)).replace(/\B(?=(\d{3})+$)/g, ","), sub = n => "s" + "\u2081\u2082\u2083"[n[1] - 1];
const term = (v, n) => (v < 0 ? " \u2212 " : " + ") + (Math.abs(v) === 1 ? "" : minus(v)) + sub(n), head = v => (v < 0 ? "\u2212" : "") + minus(v);
for (const [limit, value, end] of [[90, 50, "none, (80, 40) stays optimal"], [60, 50, "1 dual, to (60, 60)"], [120, 90, "1 primal, to (100, 0)"], [60, 90, "neither method can start"]]) {
  const m = model(limit, value), d = K.dictionary(m, K.KEPT), s3 = head(at(d, "s3")) + d.right.map((n, j) => term(row(d, "s3")[j], n)).join(""), z = head(d.z) + d.right.map((n, j) => term(d.reduced[j], n)).join("");
  assert.ok(page.includes("<td>" + limit + " MW, " + value + "</td><td>s\u2083 = " + s3 + "</td><td>" + z + "</td><td>" + end + "</td>"), limit + ", " + value + ": " + s3 + " | " + z);
  const way = K.run(m, K.KEPT), p = K.primal(d) || K.dual(d);
  if (end[0] === "n" && end[1] === "e") { assert.equal(way, null); assert.equal(p, null); }
  else { assert.equal(way.length - 1, end[0] === "1" ? 1 : 0); if (p) assert.ok(end.includes(p.how)); const q = K.point(K.dictionary(m, last(way))); assert.ok(end.includes("(" + q.join(", ") + ")")); }
}

// ---------------------------------------------------------------- the tasks of the lab
const steps = (m, b) => K.run(m, b).length - 1;
assert.equal(steps(model(60, 50), K.KEPT), 1); near(K.dictionary(model(60, 50), last(K.run(model(60, 50), K.KEPT))).z, 5400);
assert.equal([120, 100, 85, 80, 75].filter(b => K.primalOk(K.dictionary(model(b, 50), K.KEPT))).pop(), 80);                       // the smallest limit without a pivot
for (let v = 20; v <= 100; v += 5) { const d = K.dictionary(model(120, v), K.KEPT); assert.ok(K.primalOk(d)); assert.equal(K.dualOk(d), v >= 40 && v <= 80); assert.equal(steps(model(120, v), K.KEPT), v >= 40 && v <= 80 ? 0 : 1); }
const limitFirst = last(K.run(model(60, 50), K.KEPT)), valueFirst = last(K.run(model(120, 90), K.KEPT));
assert.equal(1 + steps(model(60, 90), limitFirst), 1); assert.equal(1 + steps(model(60, 90), valueFirst), 3);
near(K.dictionary(model(60, 90), limitFirst).z, 7800);
assert.ok(page.includes("With the limit first, one dual pivot is needed and the new value needs none; the optimum is worth 7,800. With the value first, three pivots are needed."));

// ---------------------------------------------------------------- every position of both sliders, from every basis that a pivot of the lab can leave behind
let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const slack = (m, p) => ({ x1: p[0], x2: p[1], s1: 120 - p[0] - p[1], s2: 200 - 2 * p[0] - p[1], s3: m.limit - p[0] }), worth = (m, p) => m.value * p[0] + 40 * p[1];
function best(m) {                                                                                      // all corners of the feasible set
  const W = [[1, 1, 120], [2, 1, 200], [1, 0, m.limit], [-1, 0, 0], [0, -1, 0]]; let top = -1;
  W.forEach((a, i) => W.slice(i + 1).forEach(b => { const q = a[0] * b[1] - a[1] * b[0]; if (!q) return; const p = [(a[2] * b[1] - a[1] * b[2]) / q, (a[0] * b[2] - a[2] * b[0]) / q]; if (Object.values(slack(m, p)).every(v => v >= -1e-9)) top = Math.max(top, worth(m, p)); }));
  return top;
}
const bases = new Set([K.KEPT, K.FRESH].map(b => b.slice().sort().join())), grid = [];
for (let l = 20; l <= 120; l += 5) for (let v = 20; v <= 100; v += 5) grid.push(model(l, v));
for (let size = 0; size !== bases.size;) { size = bases.size; for (const b of Array.from(bases)) for (const m of grid) for (const how of ["dual", "primal"]) { const p = K[how](K.dictionary(m, b.split(","))); if (p) bases.add(K.swap(b.split(","), p).sort().join()); } }
let pivots = { dual: 0, primal: 0 }, none = 0, zero = 0;
for (const m of grid) for (const name of bases) {
  const b = name.split(","), d = K.dictionary(m, b), p0 = K.point(d), s0 = slack(m, p0), inside = Object.values(s0).every(v => v >= -1e-9);
  near(d.z, worth(m, p0)); d.right.forEach(n => near(s0[n], 0)); assert.equal(K.primalOk(d), inside);                              // the dot of the picture
  let above = false;
  for (let k = 0; k < 40; k++) {                                                                        // the dictionary holds at every point of the plane; the wedge and the dashed line say the same as the row of z
    const p = [rnd() * 260 - 60, rnd() * 260 - 60], s = slack(m, p), rhs = d.right.map(n => s[n]);
    near(worth(m, p), d.reduced.reduce((q, c, j) => q + c * rhs[j], d.z), 1e-6); d.left.forEach((n, i) => near(s[n], d.coef[i].reduce((q, c, j) => q + c * rhs[j], d.constant[i]), 1e-6));
    d.right.forEach(n => { const h = K.allows(m, n); assert.equal(h[0] * p[0] + h[1] * p[1] <= h[2], s[n] >= 0); });
    if (rhs.every(v => v >= 0) && worth(m, p) > d.z + 1e-6) above = true;
  }
  if (K.dualOk(d)) assert.ok(!above); else if (d.reduced.every(c => c > 1e-9)) assert.ok(above || d.right.length === 0);
  // one pivot of each method: what stays feasible, how far the value moves, and what a larger ratio would do
  const u = K.dual(d), w = K.primal(d);
  assert.equal(!!u, !K.primalOk(d) && K.dualOk(d)); assert.equal(!!w, K.primalOk(d) && !K.dualOk(d));   // the feasible set is never empty here, so a method that may start finds its pivot
  if (u) {
    const e = K.dictionary(m, K.swap(b, u)), i = d.left.indexOf(u.leave); pivots.dual++; assert.ok(K.dualOk(e)); near(e.z, d.z + u.change); near(u.change, -u.ratio * Math.abs(d.constant[i])); assert.ok(u.ratio >= 0 && !Object.is(u.ratio, -0));
    assert.equal(d.constant[i], Math.min(...d.constant)); if (!u.ratio) zero++;
    d.right.forEach((n, j) => { const a = d.coef[i][j]; if (a > 0 && -d.reduced[j] / a > u.ratio + 1e-9) assert.ok(!K.dualOk(K.dictionary(m, K.swap(b, { leave: u.leave, enter: n })))); });
  }
  if (w) { const e = K.dictionary(m, K.swap(b, w)); pivots.primal++; assert.ok(K.primalOk(e)); near(e.z, d.z + w.change); near(w.change, w.ratio * Math.max(...d.reduced)); if (!w.ratio) zero++; }
  const way = K.run(m, b);
  if (!way) { assert.ok(!K.primalOk(d) && !K.dualOk(d)); none++; continue; }
  near(K.dictionary(m, last(way)).z, best(m)); assert.ok(K.primalOk(K.dictionary(m, last(way))) && K.dualOk(K.dictionary(m, last(way)))); assert.ok(way.length <= 6);
}
for (const m of grid) { assert.equal(K.run(m, K.KEPT) === null, m.limit < 80 && (m.value < 40 || m.value > 80)); assert.ok(K.run(m, K.FRESH)); }
assert.ok(pivots.dual > 200 && pivots.primal > 200 && none > 50 && zero > 10);
console.log("c2-04-warm-starts: ok, " + grid.length + " positions from " + bases.size + " bases, " + pivots.dual + " dual and " + pivots.primal + " primal pivots, " + none + " starts without a method");
