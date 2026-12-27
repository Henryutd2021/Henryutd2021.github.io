// The lab of session 4: sentences, typed rows, and the plans on which they disagree.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/04-words-to-algebra.js");
const S = Object.fromEntries(K.SENTENCES.map(s => [s.id, s])), rows = (...t) => t.flatMap(K.parse), near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, a + " is not " + b);
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

// the half-planes of a sentence and its plan-by-plan rule are two descriptions of the same set
for (const s of K.SENTENCES) for (let i = 0; i < 4000; i++) {
  const p = [rnd() * s.size, rnd() * s.size];
  assert.equal(s.allows(p), s.pieces.some(h => K.accepts(h, p)), s.id + " at " + p);
}

// rows that say the sentence, in several forms that a student may type
const right = { ramp: [["y - x <= 15", "x - y <= 15"], ["y <= x + 15", "y ≥ x − 15"], ["-15 <= y - x <= 15"]], solar: [["y >= 0.3(x + y)"], ["y >= 30% (x+y)"], ["0.7y >= 0.3x"], ["0.3·x − 0.7·y ≤ 0"]],
  tank: [["20 + 2x - 2y <= 50", "20 + 2x - 2y >= 0"], ["0 <= 20 + 2(x - y) <= 50"], ["x - y <= 15", "y - x <= 10"]], gas: [["2.5x + 1.25y <= 100"], ["x/0.4 + y/0.8 <= 100"], ["2x + y <= 80"]], most: [["x <= 7", "y <= 7"], ["7 >= x", "7 >= y", "x + y <= 14"]] };
for (const id in right) for (const t of right[id]) assert.ok(K.compare(S[id], rows(...t)).exact, id + ": " + t);

// wrong rows: the plan the lab names is one on which sentence and rows disagree, in the right direction
const wrong = [["ramp", ["y - x <= 15"], true], ["solar", ["y >= 0.3x"], true], ["tank", ["20 + x - y <= 50", "20 + x - y >= 0"], true], ["tank", ["20 + 2x - 2y <= 50"], true], ["gas", ["0.4x + 0.8y <= 100"], true],
  ["most", ["x + y <= 14"], true], ["most", ["x + y <= 7"], false], ["least", ["x >= 7"], false], ["least", ["x + y >= 7"], true], ["least", ["x >= 7", "y >= 7"], false], ["ramp", ["y - x = 15"], false], ["least", [], true]];
for (const [id, t, through] of wrong) {
  const r = rows(...t), d = K.compare(S[id], r);
  assert.ok(!d.exact, id + ": " + t); assert.equal(K.accepts(r, d.plan), through, id + ": " + t); assert.equal(S[id].allows(d.plan), !through, id + ": " + t);
}
assert.ok(!K.compare(S.ramp, rows("y - x <= 15", "x - y <= 15", "x <= 150")).exact);   // a limit outside the picture counts too

// the table on the page (without JavaScript): plan, what the sentence says about it, what the wrong row says
for (const [id, t, p, said] of [["ramp", "y - x <= 15", [60, 30], "30 MW"], ["solar", "y >= 0.3x", [76, 24], "24%"], ["tank", "20 + x - y <= 50", [20, 0], "60 MWh"], ["gas", "0.4x + 0.8y <= 100", [60, 60], "225 MWh"]]) {
  assert.ok(K.accepts(rows(t), p) && !S[id].allows(p), id); assert.ok(S[id].short(p).includes(said), S[id].short(p));
}
assert.ok(!K.accepts(rows("x >= 7"), [0, 7]) && S.least.allows([0, 7]));

// random rows: "exact" means no disagreement on a grid, and otherwise the named plan is a disagreement
for (const s of K.SENTENCES) for (let i = 0; i < 150; i++) {
  const r = Array.from({ length: 1 + Math.floor(rnd() * 3) }, () => { const a = [rnd() * 4 - 2, rnd() * 4 - 2]; return [a[0], a[1], a[0] * rnd() * s.size + a[1] * rnd() * s.size]; }), d = K.compare(s, r);
  let gap = false; for (let x = 0; x <= 20; x++) for (let y = 0; y <= 20; y++) { const p = [x * s.size / 20, y * s.size / 20]; gap = gap || s.allows(p) !== K.accepts(r, p); }
  if (gap) assert.ok(!d.exact, s.id); if (!d.exact) assert.notEqual(s.allows(d.plan), K.accepts(r, d.plan), s.id + " " + JSON.stringify([r, d.plan]));
  if (s.id === "least") assert.ok(!d.exact, "no rows can say: at least one of the two");
}
// the midpoint test: rows that accept two plans accept their midpoint; "at least 7" allows two plans and forbids their midpoint
for (let i = 0; i < 500; i++) {
  const r = [0, 1, 2].map(() => [rnd() - 0.5, rnd() - 0.5, rnd() * 4]), p = [rnd() * 12, rnd() * 12], q = [rnd() * 12, rnd() * 12];
  if (K.accepts(r, p) && K.accepts(r, q)) assert.ok(K.accepts(r, K.middle(p, q)));
  for (const id of ["ramp", "solar", "tank", "gas", "most"]) if (S[id].allows(p) && S[id].allows(q)) assert.ok(S[id].allows(K.middle(p, q)), id);
}
assert.ok(S.least.allows([7, 0]) && S.least.allows([0, 7]) && !S.least.allows(K.middle([7, 0], [0, 7]))); near(K.middle([7, 0], [0, 7])[0], 3.5);

// what the lab refuses, and the sentence it gives
for (const [t, why] of [["y/(x+y) >= 0.3", /divides by a variable/], ["x*y <= 5", /multiplied by a variable/], ["2xy <= 5", /multiplied by a variable/], ["(x+1)(y+1) <= 5", /multiplied by a variable/], ["max(x, y) <= 7", /not linear/], ["|y - x| <= 15", /not linear/], ["x² <= 4", /not linear/],
  ["x >= 7 or y >= 7", /or/], ["x <= 7 and y <= 7", /own/], ["x + y", /sign is missing/], ["x <=", /missing at the end/], ["(x <= 3", /parenthesis/], ["z <= 3", /not understood/], ["x/0 <= 1", /zero/]]) assert.throws(() => K.parse(t), e => why.test(e.message), t);
assert.deepEqual(K.parse("3x - (y - 2) >= 2(x + 1)"), [[-1, 1, 0]]);
console.log("c1-04-words-to-algebra: ok");
