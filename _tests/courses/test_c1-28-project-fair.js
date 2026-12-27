// The lab of the project fair: the costs that it computes from the stored plans, the estimates from the printed numbers, the side on which each new run lies,
// and the goals. A second method for the four prices: at the new prices no other plan of the list is cheaper, because every plan with the same limits can still be built.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/28-project-fair.js"), { PLAN, POSTER, CASES } = K;
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= t, a + " is not " + b), by = k => CASES.find(c => c.key === k), r1 = v => +v.toFixed(1), r2 = v => +v.toFixed(2);

// the poster: its numbers are those of the plan, rounded; the parts add up to the cost, up to the rounding
near(K.cost(PLAN), 31.832, 0.001); assert.equal(r1(K.cost(PLAN)), POSTER.cost);
K.PARTS.forEach(k => assert.equal(r1(PLAN[k] * K.PRICE[k]), POSTER[k], k));
near(K.PARTS.reduce((v, k) => v + POSTER[k], 0), POSTER.cost, 0.15);

// the eight rows of the page's table
const rows = { share95: [3.8, 5.76], share85: [-3.8, -2.7], use: [3.18, 3.18], line: [0, 3.43], wind: [4.16, 3.99], dear: [1.2, 0.29], cheap: [-0.6, -1.28], buy: [1.65, 1.65] };
assert.deepEqual(CASES.map(c => c.key), Object.keys(rows));
CASES.forEach(c => assert.deepEqual([r2(c.guess), r2(K.change(c))], rows[c.key], c.key));

// a limit or a need is never below its estimate, a price never above (the printed numbers are rounded to 0.05 million)
CASES.forEach(c => { const gap = K.change(c) - c.guess; assert.ok(c.kind === "limit" ? gap >= -0.05 : gap <= 0.05, c.key); assert.equal(c.kind === "price", !!c.price, c.key); });
assert.equal(CASES.filter(c => c.kind === "limit").length, 4);

// the limit on purchases: a tenth of 548.696 GWh, or what the changed share or the larger use allows; only the line and the prices leave it as it is
const USE = PLAN.bought / 0.1, allowed = { share95: 0.05 * USE, share85: 0.15 * USE, use: 0.11 * USE };
CASES.forEach(c => near(c.run.bought, allowed[c.key] || PLAN.bought, 0.001));
// every plan of a price case, the plan of the poster and the plan of the line keep the limits of the poster: at any of these prices the listed plan is the cheapest of them
const same = [PLAN].concat(CASES.filter(c => c.price || c.key === "line").map(c => c.run));
same.forEach(p => assert.ok(K.cost(PLAN) <= K.cost(p) + 1e-3));
CASES.filter(c => c.price).forEach(c => same.forEach(p => assert.ok(K.cost(c.run, c.price) <= K.cost(p, c.price) + 1.5e-3, c.key)));
// a larger town: every number of the plan grows by a tenth
K.PARTS.forEach(k => near(by("use").run[k], 1.1 * PLAN[k], 0.01));

// the goals: which changes a careful estimate hits to within a tenth; the price that leaves the plan; the one that costs less than a quarter of its estimate
const hit = CASES.filter(c => Math.abs(r1(c.guess) - K.change(c)) <= 0.1 * Math.abs(K.change(c))).map(c => c.key); assert.deepEqual(hit, ["use", "wind", "buy"]);
assert.deepEqual(CASES.filter(c => c.kind === "price" && K.PARTS.every(k => Math.abs(c.run[k] - PLAN[k]) < 0.01)).map(c => c.key), ["buy"]);
assert.deepEqual(CASES.filter(c => c.guess > 0 && K.change(c) < c.guess / 4).map(c => c.key), ["dear"]); assert.equal(by("dear").run.battery, 0);
assert.ok(by("buy").price.bought === 1.5 && Math.abs(K.change(by("buy")) - 1.6) < 0.2 && by("line").run.battery > 5 * PLAN.battery && by("cheap").run.battery > 4 * PLAN.battery && by("cheap").run.wind < PLAN.wind);
// every new run and every estimate can be set on the slider and drawn in the picture
CASES.forEach(c => [c.guess, K.change(c)].forEach(v => assert.ok(v > -5 && v < 8)));
console.log("c1-28-project-fair: ok");
