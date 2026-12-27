// The Benders session's lab: its model gives the numbers of the page, its lines are bounds, and its goals can be reached.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/25-benders.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-9), a + " is not " + b);
const plans = []; for (let x = 0; x <= K.XMAX; x += 5) plans.push(x);
const N = (...xs) => xs.map(K.note);
// the operator's replies: the table of the page
assert.deepEqual([0, 70, 60].map(x => [K.cost(x), K.saves(x)]), [[8400, 120], [900, 30], [1200, 30]]);
// a saving is what the next megawatt really saves, and every line stays below the cost of every plan
plans.forEach(x => { near(K.saves(x), K.cost(x) - K.cost(x + 1), 1e-9); plans.forEach(y => assert.ok(K.at(K.note(x), y) <= K.cost(y) + 1e-9)); near(K.at(K.note(x), x), K.cost(x)); });
// the three rounds of the example, with the plan the graph proposes each time
let notes = [], seen = [];
for (let k = 0; k < 3; k++) { const x = K.bounds(50, notes).next; notes = notes.concat(N(x)); seen.push([x, K.master(50, notes.slice(0, -1)).v, K.bounds(50, notes).ub]); }
assert.deepEqual(seen, [[0, 0, 8400], [70, 3500, 4400], [60, 4200, 4200]]); near(K.bounds(50, notes).lb, 4200);
// the lower bound of the graph against a fine grid of plans, for every cost of the slider and several sets of notes
const sets = [[], N(0), N(20), N(0, 70), N(60), N(20, 60), N(100), N(0, 100), N(75, 100)];
K.COSTS.forEach(F => sets.forEach(s => { let low = Infinity; for (let i = 0; i <= 2400; i++) low = Math.min(low, F * i / 10 + K.floor(s, i / 10)); const m = K.master(F, s); near(m.v, low, 1e-6); near(F * m.x + K.floor(s, m.x), m.v, 1e-6); }));
// costs without savings give no lower bound
near(K.bounds(50, N(0, 40, 80), true).lb, 0);
// two replies prove the optimum: 60 MW and any plan below it; 60 MW alone, or with a plan above it, does not
plans.forEach(x => { if (x === 60) return; const b = K.bounds(50, N(60, x)); assert.equal(b.ub - b.lb < 1e-6, x < 60, "60 and " + x); });
near(K.bounds(50, N(60)).lb, 3000);
// the notes stay valid when building changes its cost: 100 MW needs one new reply after 20 and 60, and no cost on the slider leaves a tie
near(K.bounds(20, N(20, 60)).next, 100); near(K.bounds(20, N(20, 60, 100)).lb, 2000); near(K.bounds(20, N(20, 60, 100)).ub, 2000);
K.COSTS.forEach(F => { const t = plans.map(x => F * x + K.cost(x)), m = Math.min(...t); assert.equal(t.filter(v => v < m + 1e-9).length, 1, "tie at " + F); assert.equal(plans[t.indexOf(m)], F < 30 ? 100 : F < 120 ? 60 : 0); });
near(K.bounds(130, N(0)).lb, 8400);
console.log("c1-25-benders: ok");
