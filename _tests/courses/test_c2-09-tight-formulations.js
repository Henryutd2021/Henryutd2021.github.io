// The lab of the session on tight formulations: the page's numbers from the lab's own model, then that model against a scan of the binary on random data.
const assert = require("node:assert"), T = require("../../assets/learn/courses/large-scale-optimization/09-tight-formulations.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const at = (r, x, y) => { near(r.p[0], x); near(r.p[1], y); };
let seed = 11; const rnd = (a, b) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * seed / 2147483647; };

// the page: store, site, unit, product
let r = T.store(-20, 10); near(r.value, 3.8); at(r, 1, 0.81); r = T.store(-20, 1); near(r.value, 20 * 0.19 / 1.81); at(r, 1 / 1.81, 0.81 / 1.81); assert.equal(r.plan, 0);
r = T.site(10, 10); near(r.value, 180); at(r, 4, 6); r = T.site(4, 2); near(r.value, 100); at(r, 0, 2); assert.equal(r.plan, 100);
[[1000, 1470, 0.07, 70], [100, 2100, 0.7, 70], [70, 2400, 1, 70], [60, 2700, 1, 60]].forEach(([M, cost, u, P]) => { r = T.unit(M); near(r.value, cost); at(r, u, P); });
[[0, 2, 3, 1], [0, 1, 1.5, 1], [1, 2, 1.5, 1]].forEach(([a, b, w, x]) => { r = T.product(a, b); near(r.value, w); at(r, x, w); });

// second method: fix the binary at many values, solve what is left in closed form, take the best. The step of the scan bounds the difference.
const scan = (f, n = 20000) => { let v = -Infinity; for (let i = 0; i <= n; i++) v = Math.max(v, f(i / n)); return v; };
const storeAt = (price, M) => z => Math.max(0, -price * 0.19) * Math.min(1, M * z, M * (1 - z) / 0.81);
const siteAt = (Mb, Ms) => z => { const cb = Math.min(10, Mb * z), cs = Math.min(10, Ms * (1 - z)), b = Math.min(cb, Math.max(0, cs - 2)); return 50 * Math.min(cs, b + 2) - 30 * b; };
const unitAt = M => u => { const P = Math.min(70, M * u); return P < 40 * u - 1e-12 ? -Infinity : -(1000 * u + 20 * P + 50 * (70 - P)); };
const productAt = (a, b) => t => { const x = a + (b - a) * t, y = 3 - 1.5 * x, lo = 3 - 1.5 * b, hi = 3 - 1.5 * a; return Math.min(b * y + lo * x - b * lo, a * y + hi * x - a * hi); };
for (let i = 0; i < 60; i++) {
  const price = rnd(-60, 60), M = rnd(0.3, 12), Mb = rnd(0.5, 12), Ms = rnd(0.5, 12), Mu = rnd(41, 1200), a = rnd(0, 1.7), b = rnd(a + 0.1, 2);
  near(T.store(price, M).value, scan(storeAt(price, M)), 0.02); near(T.site(Mb, Ms).value, scan(siteAt(Mb, Ms)), 0.1); near(T.unit(Mu).value, -scan(unitAt(Mu)), 2); near(T.product(a, b).value, scan(productAt(a, b)), 1e-3);
  // the point of each model lies in its relaxation, and the value belongs to the point
  [T.store(price, M), T.site(Mb, Ms), T.unit(Mu), T.product(a, b)].forEach(q => q.rows.forEach(w => assert.ok(w[0] * q.p[0] + w[1] * q.p[1] <= w[2] + 1e-7)));
  let q = T.store(price, M); near(q.p[1], 0.81 * q.p[0], 1e-9); near(q.value, price * (q.p[1] - q.p[0]), 1e-9); q = T.site(Mb, Ms); near(q.value, 50 * q.p[1] - 30 * q.p[0]); q = T.unit(Mu); near(q.value, 3500 + 1000 * q.p[0] - 30 * q.p[1]);
}

// the best plans: the binary at 0 and at 1 only
near(Math.max(storeAt(-20, 1)(0), storeAt(-20, 1)(1)), 0); near(Math.max(siteAt(4, 2)(0), siteAt(4, 2)(1)), 100); near(-Math.max(unitAt(70)(0), unitAt(70)(1)), 2400);
let top = 0; for (let x = 0; x <= 2; x += 0.001) top = Math.max(top, T.curve(x)); near(top, 1.5, 1e-6);

// all values of the controls: a larger M never tightens; the smallest valid ones close the gap of site and unit, and only the invalid ones pass the best plan
for (let i = 1; i < T.MS.length; i++) assert.ok(T.store(-20, T.MS[i]).value >= T.store(-20, T.MS[i - 1]).value - 1e-9);
for (let i = 1; i < T.MU.length; i++) assert.ok(T.unit(T.MU[i]).value <= T.unit(T.MU[i - 1]).value + 1e-9);
T.MU.forEach(M => assert.equal(T.unit(M).value > 2400 + 1e-6, M < 70, "unit " + M));
for (let b = 1; b <= 10; b++) for (let s = 1; s <= 10; s++) { const v = T.site(b, s).value; assert.ok(b === 10 || T.site(b + 1, s).value >= v - 1e-9); assert.ok(s === 10 || T.site(b, s + 1).value >= v - 1e-9); assert.equal(v < 100 - 1e-6, s < 2, b + " " + s); if (s === 2) near(v, 100); }
for (let p = -40; p <= 40; p += 5) T.MS.forEach(M => { const q = T.store(p, M); assert.ok(q.value >= 0 && isFinite(q.value)); if (p >= 0) assert.equal(q.value, 0); });
for (let a = 0; a < 19; a += 2) for (let b = a + 2; b <= 20; b += 2) { const q = T.product(a / 10, b / 10), inside = a < 10 && b > 10; assert.equal(q.value > 1.5 + 1e-6, inside, a + " to " + b); for (let x = a / 10; x <= b / 10; x += 0.01) assert.ok(T.curve(x) <= q.value + 1e-9); }

// the drawn relaxations: what is inside and what is outside
const inside = (q, x, y) => q.rows.every(w => w[0] * x + w[1] * y <= w[2] + 1e-9);
[[4, 0, 1], [4.1, 0, 0], [5, 1, 1], [0, 2, 1], [0, 2.1, 0], [6, 5, 0]].forEach(([x, y, yes]) => assert.equal(inside(T.site(10, 10), x, y), !!yes, "site " + x + " " + y));
[[0.4, 0.6, 1], [0.5, 0.6, 0], [1.1, 0, 0]].forEach(([x, y, yes]) => assert.equal(inside(T.store(-20, 1), x, y), !!yes));
[[0, 0, 1], [1, 40, 1], [1, 39, 0], [0.5, 50, 1], [0.5, 51, 0], [1, 71, 0]].forEach(([x, y, yes]) => assert.equal(inside(T.unit(100), x, y), !!yes));

// the split: the point is the average of its parts, and with the smallest valid limits both parts are solutions for every point of the relaxation
for (let i = 0; i < 400; i++) {
  const M = i % 2 ? [1, 1] : [4, 2], p = [rnd(0, M[0]), rnd(0, M[1])]; if (p[0] / M[0] + p[1] / M[1] > 1) continue;
  const q = T.split(p, M), w = p[0] / q[0]; near(w * q[0], p[0]); near((1 - w) * q[1], p[1]); assert.ok(w > 0 && w < 1 && q[0] <= M[0] + 1e-9 && q[1] <= M[1] + 1e-9);
}
r = T.store(-20, 10); assert.deepEqual(T.split(r.p, r.M).map(v => +v.toFixed(2)), [1.81, 1.81]); assert.equal(T.split([0, 2], [4, 2]), null);
assert.equal(T.covered([[1, 2], [0, 1]]), 2); assert.equal(T.covered([[0, 0.8], [1, 2]]), 0.8); assert.equal(T.covered([]), 0);
console.log("c2-09-tight-formulations: ok");
