// The lab of the session on cuts and lazy constraints: the page's numbers from the lab's own model, then that model against second methods:
// the network without the lost line solved again by relaxation of the angles, and the cheapest corner against a scan of all dispatches.
const assert = require("node:assert"), path = require("node:path"), root = path.join(__dirname, "../../assets/learn/courses/");
const { grid, tidy } = require(root + "large-scale-optimization/10-lazy-constraints.js");
const buses = require(root + "data/island_buses.json").columns, lines = require(root + "data/island_lines.json").columns, G = grid(buses, lines), ids = [0, 1, 2, 3, 4, 5, 6, 7];
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b), all = (a, b, t) => { assert.equal(a.length, b.length); a.forEach((v, i) => near(v, b[i], t)); };
let seed = 10; const rnd = (a, b) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * seed / 2147483647; }, some = a => a[Math.floor(rnd(0, a.length - 1e-9))];
const PAIRS = [].concat(...ids.map(k => [].concat(...ids.filter(l => l !== k).map(l => [{ l, k, s: 1 }, { l, k, s: -1 }]))));
const rows = (list, r) => G.fixed.concat(list.map(q => G.row(q, r))), bad = (P, r) => ids.map(k => G.worst(P, k, r)).filter(q => q.over > 1e-6).sort((a, b) => b.over - a.over);
const anywhere = () => { for (;;) { const P = [rnd(100, 400), rnd(0, 300)]; if (P[0] + P[1] <= 600 && P[0] + P[1] >= 400) return P; } };

// the page: factors for the loss of line 1, the flows before and after it, the five solves
all(ids.map(l => G.F[l][0]), [-1, 2 / 3, 1 / 3, -1 / 3, -2 / 3, -1 / 3, 0, -1 / 3]);
all(G.flows([377.5, 222.5]), [125, 120, 132.5, 172.5, 115, 52.5, 55, -42.5]);
all(G.after([377.5, 222.5], 0), [0, 203.3333, 174.1667, 130.8333, 31.6667, 10.8333, 55, -84.1667], 1e-4);
// one limit in a round, the most violated: [rating, [cost, Base, Mid, line, lost line, excess] of each solve]
[[1.25, [[12675, 377.5, 222.5, 2, 1, 53.33], [15245.45, 297.27, 300, 5, 4, 47.44], [20659.24, 290.05, 220.60, 2, 5, 15.57], [26887.5, 186.25, 272.5, 5, 6, 12.14], [28162.5, 228.75, 187.5]]],
  [1.2, [[12675], [16129.09], [22078.70], [29550], null]], [1.3, [[12675], [14805], [18824.86], [23775], [24225, 217.5, 270]]], [1.5, [[12675], [13725], [15529.91, 340.09, 231.03]]]].forEach(([r, page]) => {
  const list = [];
  page.forEach((w, i) => {
    const P = G.solve(rows(list, r)); if (!w) return assert.equal(P, null, "infeasible");
    [G.price(P), P[0], P[1]].forEach((v, j) => { if (w[j] !== undefined) near(v, w[j], 0.006); });
    const q = bad(P, r)[0]; assert.equal(!q, i === page.length - 1, r + " solve " + (i + 1)); if (!q) return;
    if (w[3]) { assert.deepEqual([q.l + 1, q.k + 1], [w[3], w[4]]); near(q.over, w[5], 0.006); } list.push(q);
  });
});
[[1, 0, 1.25, [11, -1, 2970, "\u2264"]], [4, 3, 1.25, [1, 2, 731.25, "\u2264"]], [1, 4, 1.25, [2, 1, 645, "\u2264"]], [4, 5, 1.25, [1, 0, 228.75, "\u2265"]], [4, 5, 1.2, [1, 0, 255, "\u2265"]]].forEach(([l, k, r, w]) => assert.deepEqual(tidy(G.row({ l, k, s: 1 }, r)), w));
near(G.price([377.5, 222.5]), 12675); near(G.price([228.75, 187.5]), 60000 - 90 * 228.75 - 60 * 187.5); assert.equal(bad([230, 180], 1.25).length, 0); near(G.price([230, 180]), 28500);

// second method for the flows: angles by relaxation in the network that is left, no factors
const flowsWithout = (P, k) => {
  const p = G.outputs(P).concat(0, 0, 0).map((v, i) => v - G.D[i]), a = p.map(() => 0), y = lines.x.map((x, l) => l === k ? 0 : 1 / x);
  for (let n = 0, step = 1; n < 6000 && step > 1e-12; n++) {
    step = 0; for (let i = 1; i < 6; i++) { let s = p[i], d = 0; G.at.forEach(([u, v], l) => { if (u === i) { s += y[l] * a[v]; d += y[l]; } if (v === i) { s += y[l] * a[u]; d += y[l]; } }); step = Math.max(step, Math.abs(s / d - a[i])); a[i] = s / d; }
  }
  return G.at.map(([u, v], l) => y[l] * (a[u] - a[v]));
};
for (let i = 0; i < 25; i++) { const P = anywhere(); all(G.flows(P), flowsWithout(P, -1), 1e-6); ids.forEach(k => all(G.after(P, k), flowsWithout(P, k), 1e-6)); }

// a limit as a row in the two outputs says the same as the flow, and its tidy form the same as the row. Lake has two lines and no plant:
// if one line is lost, the other carries the load of 90 MW whatever the plants do, and that limit always holds
let fixed = 0; const gcd = (a, b) => b ? gcd(b, a % b) : Math.abs(a);
[1.2, 1.25, 1.3, 1.5].forEach(r => PAIRS.forEach(q => {
  const w = G.row(q, r), t = tidy(w), P = anywhere(), slack = w[2] - w[0] * P[0] - w[1] * P[1];
  near(slack, r * G.limit[q.l] - q.s * G.after(P, q.k)[q.l], 1e-6);
  if (Math.hypot(w[0], w[1]) < 1e-9) { fixed++; assert.equal(t, null); return assert.ok(w[2] > 0); }
  assert.ok(t && Number.isInteger(t[0]) && Number.isInteger(t[1]) && gcd(t[0], t[1]) === 1 && (t[0] || t[1]) > 0, "tidy " + JSON.stringify(q));
  const f = (t[0] || t[1]) / (t[0] ? w[0] : w[1]); near(t[1], f * w[1], 1e-6); near(t[2], f * w[2], 1e-3); assert.equal(t[3], f > 0 ? "\u2264" : "\u2265");
}));
assert.equal(fixed, 4 * 4);
ids.forEach(l => { const P = anywhere(), w = G.row({ l, k: -1, s: 1 }, 1.25); near(w[2] - w[0] * P[0] - w[1] * P[1], G.limit[l] - G.flows(P)[l], 1e-6); });   // with all lines in service: the normal limit
for (let i = 0; i < 200; i++) { const P = anywhere(), k = some(ids), q = G.worst(P, k, 1.25), f = G.after(P, k); near(q.over, Math.max(...ids.filter(l => l !== k).map(l => Math.abs(f[l]) - 1.25 * G.limit[l])), 1e-9); near(q.flow, Math.abs(f[q.l]), 1e-9); assert.ok(q.l !== k && q.s * f[q.l] >= 0); }

// second method for the solver: a scan of all dispatches in steps of 2 MW. No scanned point beats the corner, and an empty region stays empty
for (let i = 0; i < 60; i++) {
  const r = some([1.2, 1.25, 1.3, 1.5]), list = Array.from({ length: Math.floor(rnd(0, 6)) }, () => some(PAIRS)), R = rows(list, r), P = G.solve(R); let low = Infinity;
  for (let b = 100; b <= 400; b += 2) for (let m = 0; m <= 300; m += 2) if (R.every(w => w[0] * b + w[1] * m <= w[2] + 1e-9)) low = Math.min(low, G.price([b, m]));
  if (P) { assert.ok(G.holds(R, P) && G.price(P) <= low + 1e-6); if (low < Infinity) assert.ok(low - G.price(P) < 700, "gap " + (low - G.price(P))); } else assert.equal(low, Infinity);
}

// however the checkers choose, the bounds rise and the game ends at the same least cost, that of the complete model
[[1.2, null], [1.25, 28162.5], [1.3, 24225], [1.5, 15529.91]].forEach(([r, cost]) => {
  const full = G.solve(rows(PAIRS, r)); if (cost) near(G.price(full), cost, 0.006); else assert.equal(full, null);
  for (let i = 0; i < 40; i++) {
    const list = []; let last = 0;
    for (;;) { const P = G.solve(rows(list, r)); if (!P) { assert.equal(cost, null); break; } assert.ok(G.price(P) >= last - 1e-6); last = G.price(P); const v = bad(P, r); if (!v.length) { near(last, cost, 0.006); break; } list.push(some(v)); assert.ok(list.length < 30); }
  }
});
// the goal with two limits: one pair of the 112 suffices, line 2 without line 5 and line 5 without line 6; no single limit does
const enough = list => { const P = G.solve(rows(list, 1.25)); return P && Math.abs(G.price(P) - 28162.5) < 1e-6; }, name = q => (q.l + 1) + "|" + (q.k + 1), two = [];
PAIRS.forEach((p, i) => { assert.ok(!enough([p])); PAIRS.slice(i + 1).forEach(q => { if (enough([p, q])) two.push([name(p), name(q)].sort().join(" ")); }); });
assert.deepEqual(two, ["2|5 5|6"]);
console.log("c2-10-lazy-constraints: ok");
