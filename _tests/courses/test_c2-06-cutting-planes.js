// The cutting-plane session's lab: the page's numbers from the lab's own model, then that model against grids and enumeration on random functions.
const assert = require("node:assert"), K = require("../../assets/learn/courses/large-scale-optimization/06-cutting-planes.js");
const near = (a, b, t) => assert.ok(a === b || Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const show = (list, d) => list.map(v => v.toFixed(d));
// the method as in the lab: two first queries, then always where the model is lowest, until the gap is below tol
function run(o, first, tol, most) {
  const asked = first.slice();
  for (let k = 0; k < (most || 400); k++) {
    const list = K.book(o, asked), last = list[list.length - 1];
    if (last.best - last.low < tol) return list;
    asked.push(last.next);
  }
  return K.book(o, asked);
}

// the nine queries of the cable
const { cable, solar } = K.ORACLES; let list = run(cable, [1, 12], 0.01);
assert.deepEqual(show(list.map(r => r.t), 2), ["1.00", "12.00", "1.85", "3.20", "5.05", "3.92", "4.41", "4.15", "4.03"]);
assert.deepEqual(show(list.map(r => r.value), 2), ["51.00", "40.00", "31.54", "24.60", "24.66", "24.01", "24.12", "24.02", "24.00"]);
assert.deepEqual(show(list.map(r => r.slope), 2), ["-45.00", "2.67", "-11.08", "-1.69", "1.12", "-0.13", "0.54", "0.21", "0.05"]);
assert.deepEqual(show(list.map(r => r.low), 2), ["-444.00", "12.92", "16.53", "21.47", "23.39", "23.94", "23.98", "23.99", "24.00"]);
assert.deepEqual(show(list.map(r => r.best), 2), ["51.00", "40.00", "31.54", "24.60", "24.60", "24.01", "24.01", "24.01", "24.00"]);
near(list[0].next, 12); assert.equal(list[0].was, -Infinity); near(list[2].was, list[1].low); near(list[8].low, 23.9981, 5e-5); near(list[8].best, 24.0007, 5e-5);
assert.deepEqual(list.map((r, i) => i && r.value > r.best0 ? i + 1 : 0).filter(Boolean), [5, 7, 8]);       // the queries that bring no better value
const six = list.slice(0, 6), cuts6 = six.map(r => K.cut(cable, r.t)), [l6, r6] = K.reach(cuts6, six[5].best, cable);
near(l6, 3.92, 5e-3); near(r6, 4.47, 5e-3); near(six[5].best - six[5].low, 0.06, 5e-3);

// the four plans of the solar plant, and one more
list = run(solar, [0, 200], 1e-6);
assert.deepEqual(list.map(r => r.t), [0, 200, 80, 50]); assert.deepEqual(list.map(r => r.value), [7400, 8200, 6520, 6400]);
list.map(r => r.slope).forEach((s, i) => near(s, [-20, 20, 4, 4][i])); list.map(r => r.low).forEach((v, i) => near(v, [3400, 5800, 6400, 6400][i]));
assert.deepEqual([0, 200, 80].map(x => K.operate(x).price), [[50, 50], [0, 50], [20, 50]]); near(solar.ask(100).value, 6600);

// the reader's own queries: one query at 4 closes the gap of the cable; a poor value can raise the lower bound
let own = K.book(cable, [1, 12, 4]); near(own[2].best - own[2].low, 0, 1e-12);
own = K.book(cable, [1, 12, 3, 2.5]); assert.ok(own[3].value > own[3].best0);
const poor = []; for (let t = 1; t <= 12.001; t += 0.1) { const b = K.book(cable, [1, 12, 1.846153846, 3.2, t]).pop(); if (b.value > b.best0 && b.low > b.low0 + 1e-6) poor.push(t); }
assert.ok(poor.length > 10, "many poor values raise the bound after four queries");
assert.ok(!Array.from({ length: 111 }, (_, i) => 1 + i / 10).some(t => { const b = K.book(cable, [1, 12, t]).pop(); return Math.abs(t - 4) > 0.05 && b.best - b.low < 0.01; }));

// the operation of the solar plant: the merit order against the largest value of the dual, one extreme point per price 0, 20 and 50
for (let x = 0; x <= 200; x += 0.5) {
  const q = K.operate(x), dual = K.HOURS.map(h => { const rest = h.load - h.share * x; return Math.max(0, 20 * rest, 50 * rest - 30 * 60); });
  near(q.cost, dual[0] + dual[1], 1e-6);
  const up = K.operate(x + 1e-4).cost, down = K.operate(x - 1e-4).cost; if (x > 0 && x < 200) assert.ok(q.slope >= (q.cost - down) / 1e-4 - 1e-3 && q.slope <= (up - q.cost) / 1e-4 + 1e-3);
}

// random convex functions, smooth and with kinks: every cut is valid, the lowest point and the region that is left are right, the bounds hold and never get worse
let seed = 11; const rnd = (a, b) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * seed / 2147483647; };
for (let i = 0; i < 300; i++) {
  const lo = rnd(-5, 5), hi = lo + rnd(1, 20), c = rnd(lo - 3, hi + 3), a = rnd(0.05, 4), lines = Array.from({ length: 6 }, () => [rnd(-9, 9), rnd(-20, 20)]);
  const smooth = { lo, hi, ask: t => ({ value: a * (t - c) ** 2 + 7, slope: 2 * a * (t - c) }) };
  const kinks = { lo, hi, ask: t => { const all = lines.map(([s, b]) => s * t + b), top = Math.max(...all); return { value: top, slope: lines[all.indexOf(top)][0] }; } };
  const least = [Math.min(...[lo, hi, Math.min(hi, Math.max(lo, c))].map(t => smooth.ask(t).value)),
    Math.min(...[lo, hi, ...lines.flatMap(([s, b], k) => lines.slice(k + 1).map(([r, d]) => (d - b) / (s - r)))].filter(t => t >= lo && t <= hi).map(t => kinks.ask(t).value))];
  [smooth, kinks].forEach((o, kind) => {
    const first = i % 2 ? [lo, hi] : [rnd(lo, hi)], log = run(o, first, 1e-3), end = log[log.length - 1], cuts = log.map(r => K.cut(o, r.t));
    near(end.best, least[kind], 1.1e-3); assert.ok(log.length < (kind ? 12 : 60), log.length + " queries");
    log.forEach((r, k) => {
      const now = cuts.slice(0, k + 1), [l, h] = K.reach(now, r.best, o);
      assert.ok(r.low <= least[kind] + 1e-6 && r.best >= least[kind] - 1e-6);
      if (k) { assert.ok(r.low >= log[k - 1].low - 1e-6 && r.best <= log[k - 1].best); near(r.was, K.model(cuts.slice(0, k), r.t), 1e-9); assert.ok(r.was <= r.value + 1e-7); }
      for (let j = 0; j <= 120; j++) {
        const t = lo + (hi - lo) * j / 120, m = K.model(now, t); assert.ok(m <= o.ask(t).value + 1e-6 && m >= r.low - 1e-6);
        if (t > l + 1e-6 && t < h - 1e-6) assert.ok(m <= r.best + 1e-6); if (t < l - 1e-6 || t > h + 1e-6) assert.ok(m > r.best - 1e-6);
      }
    });
  });
}
console.log("c2-06-cutting-planes: ok");
