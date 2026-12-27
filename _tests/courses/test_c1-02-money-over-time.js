// The second session's lab: the numbers of the page from the lab's own model, and its right values against an account that pays the contract out year by year.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/02-money-over-time.js");
const near = (a, b, e, m) => assert.ok(Math.abs(a - b) <= e, (m || "") + " " + a + " is not " + b);
// the factors of the page
for (const [r, n, f] of [[0.07, 20, 0.09439], [0.07, 40, 0.07501], [0.07, 30, 0.08059], [0.07, 15, 0.10979], [0.07, 25, 0.08581], [0.09675, 15, 0.12904], [0.09675, 25, 0.10743]]) near(K.crf(r, n), f, 5e-6, "crf");
assert.equal(K.crf(0, 20), 0.05);
near(K.crf(1e-7, 20), 0.05, 1e-6);                                                    // the limit r -> 0 is 1/n
near(K.nominal(0.04, 0.025), 0.066, 1e-12); near(K.nominal(0.07, 0.025), 0.09675, 1e-12);

// real rate, inflation, years, payment, rate in the analysis: value, right value, direction, error in whole percent (table behind the lab, both memos, both last tasks)
for (const [r, g, n, pay, rate, v, w, is, e] of [
  [4, 2.5, 20, "same", "nominal", 1093, 1093, "right", 0], [4, 2.5, 20, "same", "real", 1359, 1093, "high", 24], [4, 2.5, 20, "rising", "real", 1359, 1359, "right", 0], [4, 2.5, 20, "rising", "nominal", 1093, 1359, "low", 20],
  [7, 2.5, 15, "same", "real", 911, 775, "high", 18], [7, 2.5, 25, "rising", "nominal", 931, 1165, "low", 20], [7, 0, 25, "rising", "nominal", 1165, 1165, "right", 0], [7, -1, 15, "same", "real", 911, 976, "low", 7]]) {
  const j = K.judge(r / 100, g / 100, n, pay, rate);
  assert.deepEqual([Math.round(j.value), Math.round(j.truth), j.is, Math.round(100 * Math.abs(j.error))], [v, w, is, e]);
}

// a second method for the right value: a sum that earns the nominal rate pays every payment in the dollars of its year and is empty at the end
function account(start, r, g, n, pay) {
  let b = start;
  for (let t = 1; t <= n; t++) b = b * (1 + r) * (1 + g) - (pay === "rising" ? K.PAY * Math.pow(1 + g, t) : K.PAY);
  return b;
}
let seen = 0;
for (let r = 1; r <= 10; r += 0.5) for (let g = -1; g <= 8; g += 0.5) for (let n = 5; n <= 30; n++) for (const pay of ["same", "rising"]) for (const rate of ["real", "nominal"]) {
  const j = K.judge(r / 100, g / 100, n, pay, rate), mixed = (pay === "same") === (rate === "real");
  near(account(j.truth, r / 100, g / 100, n, pay) / Math.pow(1 + j.nom, n), 0, 1e-6, "account");
  // the bars add up to the values, and what a payment buys, discounted at the real rate, is its right value
  let v = 0, w = 0;
  for (let t = 1; t <= n; t++) { v += K.today(j.used, t); w += K.today(j.right, t); near(K.buys(pay, g / 100, t) / Math.pow(1 + r / 100, t), K.today(j.right, t), 1e-9); }
  near(v, j.value, 1e-8); near(w, j.truth, 1e-8);
  // the direction: none for a pair that matches or without inflation; otherwise it follows the sign of inflation
  assert.equal(j.is, !mixed || g === 0 ? "right" : (pay === "same") === (g > 0) ? "high" : "low");
  if (mixed && g !== 0) assert.ok(Math.abs(j.error) > 0.005, "an error that would be shown as 0%");
  // no bar leaves the picture
  assert.ok(K.today(j.used, 1) <= 110 && K.today(j.right, n) <= 110 && K.buys(pay, g / 100, n) <= (g < 0 && pay === "same" ? 140 : 110));
  seen++;
}
assert.ok(seen > 37000);
// the error of a mixed pair grows with the number of years
for (let n = 6; n <= 30; n++) assert.ok(K.judge(0.07, 0.025, n, "same", "real").error > K.judge(0.07, 0.025, n - 1, "same", "real").error);
console.log("c1-02-money-over-time: ok");
