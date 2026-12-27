// The labs of the session on binary variables: every sentence, every constraint of the controls, every load and every M.
const assert = require("node:assert"), S = require("../../assets/learn/courses/energy-optimization/17-integers.js"), { polygon } = require("../../assets/learn/courses/components/lab.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const by = id => S.SENTENCES.find(s => s.id === id), con = (a, rel, b) => ({ a, rel, b }), none = c => !c.open.length && !c.lost.length;

// the constraints of the page say what the sentences say; so does the single line for "D runs only if B and C both run"
for (const [id, forbids, ...cs] of [["implies", 2, con([1, -1, 0], "≤", 0)], ["never", 2, con([1, 1, 0], "≤", 1)], ["some", 1, con([1, 1, 1], "≥", 1)], ["two", 1, con([1, 1, 1], "≤", 2)],
  ["either", 1, con([1, -1, -1], "≤", 0)], ["only", 3, con([-1, -1, 2], "≤", 0)], ["both", 1, con([1, 1, -1], "≤", 1), con([-1, -1, 1], "≥", -1)]])
  for (const c of cs) { const r = S.compare(by(id), c); assert.ok(none(r), id); assert.equal(r.bad.length, forbids); }
// two lines together do the same, each of them alone leaves one combination open
const pair = [con([-1, 0, 1], "≤", 0), con([0, -1, 1], "≤", 0)]; S.CORNERS.forEach(u => assert.equal(pair.every(c => S.holds(c, u)), !!by("only").ok(...u)));
pair.forEach(c => { const r = S.compare(by("only"), c); assert.equal(r.open.length, 1); assert.equal(r.lost.length, 0); });
// the common error, and the reading "with zeros": the equation cuts off C on with B off, twice (D on or off)
{ const r = S.compare(by("implies"), con([1, -1, 0], "=", 0)); assert.equal(r.open.length, 0); assert.deepEqual(r.lost, [[0, 1, 0], [0, 1, 1]]); }

// all constraints that the controls allow: each sentence can be written; "always in the same state" cannot, except as an equation
const same = { ok: (b, c) => b === c }, found = {}; let planes = 0;
for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) for (let c = -2; c <= 2; c++) for (let d = -2; d <= 3; d++) for (const rel of ["≤", "=", "≥"]) {
  const r = con([a, b, c], rel, d);
  S.SENTENCES.forEach(s => { if (none(S.compare(s, r))) found[s.id] = (found[s.id] || 0) + 1; });
  if (none(S.compare(same, r))) assert.equal(rel, "=");
  // the drawn polygon lies on the plane and in the cube, goes around once, and separates the corners as the constraint does
  const q = S.section(r); if (rel !== "≤" || !q.length) continue; planes++;
  q.forEach(p => { near(a * p[0] + b * p[1] + c * p[2], d); p.forEach(x => assert.ok(x > -1e-9 && x < 1 + 1e-9)); });
  assert.ok(q.length <= 6);
  if (q.length > 2) { let sign = 0; q.forEach((p, i) => { const s = q[(i + 1) % q.length], t = q[(i + 2) % q.length], u = [0, 1, 2].map(k => s[k] - p[k]), v = [0, 1, 2].map(k => t[k] - s[k]), w = a * (u[1] * v[2] - u[2] * v[1]) + b * (u[2] * v[0] - u[0] * v[2]) + c * (u[0] * v[1] - u[1] * v[0]); if (Math.abs(w) > 1e-9) { if (sign) assert.ok(sign * w > 0); sign = w; } }); assert.ok(sign); }
}
S.SENTENCES.forEach(s => assert.ok(found[s.id] > 0, s.id));

// one unit: the page's numbers
const is = (D, M, u, z, best, round) => { const r = S.relax(D, M), k = S.rounded(D, M); near(r.u, u); near(r.z, z); near(S.least(D).z, best); if (round === null) assert.equal(k, null); else near(k.z, round); };
is(70, 1000, 0.07, 1470, 2400, 3500); is(70, 200, 0.35, 1750, 2400, 3500); is(70, 70, 1, 2400, 2400, 2400); is(110, 1000, 0.11, 2310, 3200, null); is(110, 200, 0.55, 2750, 3200, 3200);
is(30, 200, 0.15, 750, 1500, 1500); is(30, 1000, 0.03, 630, 1500, 1500); is(30, 30, 0, 1500, 1500, 1500); near(S.solve(70, 60).z, 2700); near(S.relax(70, 60).z, 2700);
// every position of the two sliders against the corners of the drawn region and against a count over whole outputs
const seen = { tight: [], small: 0, fails: 0, luck: 0, high: [] };
for (let D = 10; D <= 300; D += 10) {
  let best = Infinity, top = null;
  for (let p = 0; p <= 200; p++) if (D - p >= 0 && D - p <= 100 && (p === 0 || p >= 60)) { best = Math.min(best, 50 * (D - p) + 20 * p + (p ? 1000 : 0)); if (p) top = p; }
  near(S.least(D).z, best); assert.equal(S.need(D), top);
  let last = Infinity;
  for (let M = 20; M <= 1000; M += 10) {
    const r = S.relax(D, M), q = polygon(S.rows(D, M), { x: [0, 1.06], y: [0, 222] }), z = q.map(v => S.cost(D, v[0], v[1])), valid = top === null || M >= top, x = S.solve(D, M), k = S.rounded(D, M);
    if (!r) assert.ok(!q.length || Math.max(...q.map(v => S.rows(D, M).reduce((m, w) => Math.max(m, w[0] * v[0] + w[1] * v[1] - w[2]), -1))) > 1e-6); else near(Math.min(...z), r.z, 1e-5);
    if (valid) { near(x.z, best); assert.ok(r.z <= best + 1e-9); assert.ok(r.z <= last + 1e-9); last = r.z; }              // a larger valid M never gives a better bound
    else assert.ok(!x || x.z > best + 1);                                                                                  // an M that is not valid never finds the least cost
    if (valid && r && Math.abs(r.u - Math.round(r.u)) < 1e-9) near(r.z, best);                                             // an integer solution of the relaxation is optimal
    if (k) assert.ok(k.z >= best - 1e-9);
    if (valid && r && !k) {                                                                                                // the reason that the lab prints: u rounded up at a load below 60 MW, or rounded down above 100 MW
      const up = r.u >= 0.5; assert.ok(up ? D < 60 : D > 100); assert.ok(S.unfit(D, M).startsWith(up ? "Rounded to 1, B would have to produce at least 60 MW" : "Rounded to 0, A alone cannot serve " + D + " MW")); if (up) seen.high.push([D, M]);
    }
    if (D === 70 && valid && Math.abs(r.z - best) < 1e-6) seen.tight.push(M); if (D === 70 && !valid) seen.small++; if (valid && !k) seen.fails++; if (valid && k && Math.abs(k.z - best) < 1e-6 && best - r.z > 1) seen.luck++;
  }
}
assert.deepEqual(seen.high, [[30, 60], [40, 60], [40, 70], [40, 80], [50, 60], [50, 70], [50, 80], [50, 90], [50, 100]]);
assert.deepEqual(seen.tight, [70]); assert.ok(seen.small && seen.fails && seen.luck);                                      // every task of the lab can be done
console.log("c1-17-integers: ok, " + planes + " planes through the cube, " + seen.fails + " positions where rounding has no plan");
