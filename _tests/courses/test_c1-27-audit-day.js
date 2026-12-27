// The audit day's lab: in all 64 states of the program each check fails exactly as long as its own defect is there, the plans are feasible and the best,
// and every repair moves the value in the direction that the page and the lab state.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/27-audit-day.js"), D = K.DATA;
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b), LOST = ["line", "starts", "end"];
const set = a => new Set(a), all = Array.from({ length: 64 }, (_, m) => K.DEFECTS.filter((_, i) => m >> i & 1)), sum = a => a.reduce((x, y) => x + y, 0);

// the program as reported, the four rows of the page's table that follow, and the report line
const mio = b => +(K.worth(set(b)).npv / 1e6).toFixed(1), day = b => Math.round(K.worth(set(b)).d.profit), ALL = K.DEFECTS, less = (...x) => ALL.filter(k => !x.includes(k));
assert.deepEqual([[], ["units"], ["units", "money"], ["units", "money", "end"], ALL].map(x => [day(less(...x)), mio(less(...x))]), [[3650, 18.6], [3650, -4.2], [3650, 3.6], [2888, -1.9], [1900, -9.1]]);
// the page lists the ten lines as reported, for a reader on paper or without the lab
const page = require("node:fs").readFileSync(require("node:path").join(__dirname, "../../learn/courses/energy-optimization/27-audit-day.qmd"), "utf8"), rows = [...page.matchAll(/<tr><td>(\d+)\. ([^<]*)<\/td><td>([^<]*)<\/td><\/tr>/g)];
assert.deepEqual(rows.map(r => [+r[1], r[2], r[3]]), K.LINES.map((l, i) => [i + 1, l[0], K.line(i, set(ALL)).replace(/\u2060/g, "")]));
near(K.worth(set(ALL)).report, -170); near(K.worth(set([])).report, 240);
near(K.nominal, 0.066, 1e-12); near(K.annuity(0.04), 19.79, 0.005); near(K.annuity(K.nominal), 13.98, 0.005);

// the best day for each set of lost conditions; the page's check script finds the same eight numbers with a mixed-integer program
const best = { "": 1900, line: 2100, starts: 2620, end: 2600, "line starts": 2888, "line end": 2876, "starts end": 3440, "line starts end": 3650 };
Object.keys(best).forEach(k => near(K.worth(set(k ? k.split(" ") : [])).d.profit, best[k], 1e-6));

for (const b of all) {
  const s = set(b), w = K.worth(s), d = w.d, c = K.checks(s);
  K.DEFECTS.forEach(k => assert.equal(c[k].ok, !s.has(k), "the check for " + k + " with the defects " + b)); assert.ok(c.balance.ok);
  // the plan keeps every condition that the program contains, and earns what the program says
  let on = 0, starts = 0, earned = 0;
  D.price.forEach((p, t) => {
    const u = d.pump[t], g = d.turbine[t], run = g > 0 ? 1 : 0;
    assert.ok(!(u > 0 && g > 0) && u <= D.most + 1e-9 && g <= D.line + 1e-9 && (g === 0 || g >= D.least - 1e-9)); if (!s.has("line")) assert.ok(u <= D.line + 1e-9);
    near(d.store[t + 1], d.store[t] + D.hours * (D.eff * u - g)); assert.ok(d.store[t + 1] >= -1e-9 && d.store[t + 1] <= D.full + 1e-9);
    if (run && !on) starts++; on = run; earned += D.hours * p * (g - u);
  });
  assert.equal(starts, d.starts); assert.equal(d.paid, s.has("starts") ? 0 : starts); assert.ok(d.store[0] === D.first && (s.has("end") || d.store[6] >= D.first - 1e-9));
  near(d.profit, earned - D.start * d.paid);
  near(w.npv, 365 * d.profit * w.each - w.invest);
  // every repair: a lost condition never raises the value, the investment lowers it, the rate raises it, the reading leaves it
  b.forEach(k => {
    const v = K.worth(set(b.filter(x => x !== k)));
    if (LOST.includes(k)) assert.ok(v.d.profit < d.profit - 1 && v.npv < w.npv);
    if (k === "units") assert.ok(v.npv < w.npv); if (k === "money") assert.ok(v.npv > w.npv);
    if (k === "sign") { near(v.npv, w.npv, 0); assert.deepEqual(v.d, d); near(v.report, -w.report, 0); }
  });
}
// the grid of 0.8 MWh loses nothing: a finer one finds no better day, with a line of 10 or of 11 MW; and random days that keep the conditions earn less
for (const k of Object.keys(best)) for (const line of [10, 11]) { const s = set(k ? k.split(" ") : []); near(K.day(s, line, null, 0.4).profit, K.day(s, line).profit, 1e-6); near(K.day(s, line, null, 0.2).profit, K.day(s, line).profit, 1e-6); }
let seed = 27; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
for (let n = 0; n < 200000; n++) {
  let e = D.first, on = 0, v = 0; const u = [], g = [];
  D.price.forEach((p, t) => {
    const r = rnd(), pump = r < 0.45 ? Math.min(D.line * (rnd() < 0.5 ? 1 : rnd()), (D.full - e) / (D.hours * D.eff)) : 0, max = Math.min(D.line, e / D.hours), out = r > 0.6 && max >= D.least ? D.least + (max - D.least) * (rnd() < 0.5 ? 1 : rnd()) : 0;
    v += D.hours * p * (out - pump) - (out > 0 && !on ? D.start : 0); on = out > 0 ? 1 : 0; e += D.hours * (D.eff * pump - out); u.push(pump); g.push(out);
  });
  if (e >= D.first - 1e-9) assert.ok(v <= best[""] + 1e-6, "a better day: " + v);
}
// the goals: a failing check at the start; "do not build" with three or more defects left, but only once the investment is right; all six repaired
assert.ok(all.filter(b => b.length >= 3 && K.worth(set(b)).npv < 0).length > 0);
all.forEach(b => { if (b.includes("units")) assert.ok(K.worth(set(b)).npv > 0); });
assert.ok(K.worth(set([])).npv < 0 && sum(K.worth(set([])).d.pump) === 25);
console.log("c1-27-audit-day: ok");
