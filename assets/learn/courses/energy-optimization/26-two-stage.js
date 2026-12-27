/* 26-two-stage.js — the lab of the two-stage session: one plan for a winter that needs 60 or 100 MW. A megawatt costs 10
   dollars in advance and V dollars at short notice if it is missing. Left: the cost of every plan in the mild winter, in the
   cold winter and on average; the reader moves the plan. Right: the winters of the record as bars, as wide as their share and
   as high as the cost of the plan; the dark part of a bar is the regret, what a plan made for that winter would have saved.
   Marked on request: the three values of the session (recourse problem, plan for the mean, perfect information).
   Pure model (Node: _tests/courses/test_c1-26-two-stage.js): cost, mean, saves, best, values. */
(function () {
  "use strict";
  const F = 10, LOW = 60, HIGH = 100, YEARS = 12, PRICES = [15, 20, 30], X = [50, 110], TOP = 2200;
  const cost = (x, d, V) => F * x + V * Math.max(d - x, 0);                                      // a plan in one winter
  const mean = (x, n, V) => ((YEARS - n) * cost(x, LOW, V) + n * cost(x, HIGH, V)) / YEARS;      // n of 12 winters are cold
  const saves = (x, n, V) => x < LOW ? V : x < HIGH ? V * n / YEARS : 0;                         // what one more megawatt saves on average
  const best = (n, V) => n * V > F * YEARS ? [HIGH, HIGH] : n * V < F * YEARS ? [LOW, LOW] : [LOW, HIGH];   // the best plans, from and to
  function values(n, V) {
    const plan = ((YEARS - n) * LOW + n * HIGH) / YEARS, rp = mean(best(n, V)[0], n, V), eev = mean(plan, n, V);
    const ws = ((YEARS - n) * cost(LOW, LOW, V) + n * cost(HIGH, HIGH, V)) / YEARS;
    return { plan, rp, eev, ws, vss: eev - rp, evpi: rp - ws };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { F, LOW, HIGH, YEARS, PRICES, X, TOP, cost, mean, saves, best, values };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, usd = v => "$" + CX.fmt(Math.round(v)), cents = v => "$" + (Math.abs(v - Math.round(v)) < 1e-9 ? CX.fmt(Math.round(v)) : v.toFixed(2));
  const mw = v => CX.fmt(Math.round(v * 10) / 10) + " MW";
  CX.lab("c1-26-two-stage", function (L) {
    let x = 80, n = 6, V = 30, show = false;
    L.stage.style.gridTemplateColumns = "repeat(auto-fit, minmax(min(100%, 270px), 1fr))";
    const size = { get ratio() { return L.stage.clientWidth < 560 ? 0.9 : 1.12; }, max: 390 };

    const left = CX.Plane(L.stage, Object.assign({
      x: X, y: [0, TOP], xlabel: "Plan, MW", ylabel: "Cost, $",
      draw(P) {
        const v = values(n, V), b = best(n, V), at = q => mean(q, n, V);
        P.fn(q => cost(q, LOW, V), "s2", 240); P.fn(q => cost(q, HIGH, V), "s1", 240); P.fn(at, "cx thick", 240);
        P.line([[x, show ? 600 : 0], [x, cost(x, HIGH, V)]], "soft thin dash");
        if (show) {
          P.line([[X[0], v.ws], [X[1], v.ws]], "ink dash");
          if (b[0] < b[1]) P.line([[b[0], v.rp], [b[1], v.rp]], "good thick");
        }
        P.dot(x, cost(x, LOW, V), { r: 4.5, cls: "s2" }); P.dot(x, cost(x, HIGH, V), { r: 4.5, cls: "s1" }); P.dot(x, at(x), { r: P.small ? 9 : 10, cls: "cx" });
        if (!show) return;
        b.forEach(q => P.dot(q, v.rp, { r: 6, cls: "good" })); P.dot(v.plan, v.eev, { r: 6, cls: "ink" });
        // the names stand below all graphs: no winter costs less than 600 dollars
        [["good", "best plan " + usd(v.rp)], ["ink", "plan for the mean " + usd(v.eev)], ["", "perfect information " + usd(v.ws)]].forEach(([cls, t], i) => {
          const y = 600 - (14 + 20 * i) * TOP / (P.py(0) - P.py(TOP)), at0 = d => X[0] + d * (X[1] - X[0]) / (P.px(X[1]) - P.px(X[0]));
          if (cls) P.dot(at0(16), y, { r: 6, cls }); else P.line([[at0(7), y], [at0(25), y]], "ink dash");
          P.text(at0(32), y, t, { dy: 5 });
        });
      }
    }, size));

    const right = CX.Plane(L.stage, Object.assign({
      x: [0, 1], y: [0, TOP], xlabel: "Winters in the record", ticks: false, margin: { l: 14 },
      draw(P) {
        const p = n / YEARS, m = mean(x, n, V);
        [[0, 1 - p, LOW, "s2", "mild"], [1 - p, 1, HIGH, "s1", "cold"]].forEach(([a, b, d, cls, name]) => {
          if (b - a < 1e-9) return;
          const least = cost(d, d, V), c = cost(x, d, V), wide = P.px(b) - P.px(a), mid = (a + b) / 2, tall = P.py(least) - P.py(c), box = (lo, hi) => [[a, lo], [b, lo], [b, hi], [a, hi]];
          P.poly(box(0, least), cls); for (let i = 0; i < 3; i++) P.poly(box(least, c), cls);
          P.line(box(0, c).concat([[a, 0]]), cls + " thin");
          if (wide > 62) P.text(mid, c, usd(c), { anchor: "middle", dy: -7 });
          if (wide > 84 && tall > 24 && Math.abs(P.py((least + c) / 2) - P.py(m)) > 14) P.text(mid, (least + c) / 2, "regret " + usd(c - least), { anchor: "middle", dy: 5 });
          const count = (name === "cold" ? n : YEARS - n) + " of " + YEARS;
          if (wide > 96) P.text(mid, 0, name + ", " + count, { anchor: "middle", dy: -9 });
          else if (wide > 44) { P.text(mid, 0, name, { anchor: "middle", dy: -24 }); P.text(mid, 0, count, { anchor: "middle", dy: -9 }); }
        });
        P.line([[0, m], [1, m]], "cx thick");
      }
    }, size));

    L.reads({ low: ["Cost in a mild winter", "s2"], high: ["Cost in a cold winter", "s1"], regret: "Regret, mild and cold winter", mean: ["Expected cost of the plan", "cx"], vss: "Value of the stochastic solution", evpi: "Expected value of perfect information" });
    function says(v, b) {
      const more = saves(x, n, V), of = n + " of " + YEARS, tie = b[0] < b[1];
      if (show && (n === 0 || n === YEARS)) return "Every winter in the record is " + (n ? "cold" : "mild") + ", so nothing is uncertain. The three values are equal.";
      if (show && tie) return "All plans from 60 to 100 MW tie, so the plan for the mean is as good as any. Perfect information would save " + usd(v.evpi) + ", more than for any other record.";
      if (show) return "The plan for the mean, " + mw(v.plan) + ", costs " + usd(v.vss) + " more than the best plan. Perfect information would save another " + usd(v.evpi) + ". No plan reaches the dashed line.";
      if (x < LOW) return "Every winter needs more than " + mw(x) + ". One more megawatt costs $10 and always saves " + usd(V) + ".";
      if (x > HIGH) return "No winter needs more than 100 MW. Each megawatt beyond that costs $10 and saves nothing.";
      if (n === 0) return "The record has no cold winter. " + (x === LOW ? "This is the best plan, and nothing is uncertain." : "The megawatts above 60 are never needed.");
      if (tie) return "One more megawatt costs $10. It saves " + usd(V) + " in " + of + " winters, on average also $10. All plans from 60 to 100 MW tie.";
      if (x === b[0]) return "This is the best plan. " + (x === LOW ? "One more megawatt costs $10 and would save only " + cents(more) + " on average." : "The last megawatt costs $10 and saves " + cents(V * n / YEARS) + " on average. One more would never be needed.");
      return "A megawatt costs $10. It saves " + usd(V) + " in " + of + " winters, " + cents(V * n / YEARS) + " on average, so a " + (b[0] > x ? "larger" : "smaller") + " plan is better.";
    }
    function paint() {
      const v = values(n, V), b = best(n, V), m = mean(x, n, V), good = x >= b[0] && x <= b[1];
      L.read("low", usd(cost(x, LOW, V))); L.read("regret", usd(cost(x, LOW, V) - cost(LOW, LOW, V)) + " and " + usd(cost(x, HIGH, V) - cost(HIGH, HIGH, V))); L.read("high", usd(cost(x, HIGH, V))); L.read("mean", usd(m), good ? "ok" : "");
      L.read("vss", show ? usd(v.vss) : "not marked"); L.read("evpi", show ? usd(v.evpi) : "not marked");
      L.say(says(v, b), good && !show ? "ok" : "");
      if (n === 3 && V === 30 && x === LOW) L.win("a");
      if (n === 6 && V === 20) L.win("b");
      if (show && v.evpi > 250) L.win("c");
      left.aria("Cost of every plan from 50 to 110 MW. The plan of " + x + " MW costs " + usd(cost(x, LOW, V)) + " in a mild winter, " + usd(cost(x, HIGH, V)) + " in a cold one and " + usd(m) + " on average. Left and right arrow keys move the plan.");
      right.aria("The record: " + (YEARS - n) + " mild and " + n + " cold winters, with the cost of the plan in each and its regret. The line is the expected cost, " + usd(m) + ".");
      left.render(); right.render();
    }
    const go = v => { x = Math.round(v / 5) * 5; plan.set(x); paint(); };
    left.drag({ at: () => [x, 0], set: go, step: [5, 500] });
    const plan = L.slider({ label: "Plan", min: X[0], max: X[1], step: 5, value: x, unit: "MW", onChange: v => { x = v; paint(); } });
    const cold = L.slider({ label: "Cold winters in the last 12", min: 0, max: YEARS, step: 1, value: n, fmt: v => v + " of " + YEARS, onChange: v => { n = v; paint(); } });
    const price = L.choice("A missing megawatt costs", PRICES.map(v => [v, "$" + v]), v => { V = v; paint(); }, V);
    const marks = L.check("Mark the three values", v => { show = v; paint(); });
    L.goals([["a", "Only 3 of the last 12 winters were cold. Find the best plan."],
      ["b", "With 6 cold winters in 12, how cheap must a missing megawatt be before the plan for the mean is as good as any other?"],
      ["c", "Mark the three values. Find a record for which perfect information is worth more than $250. What is the choice of the plan worth there?"]]);
    paint();
    L.demo(st => {
      const put = (a, b, c, d) => { x = a; n = b; V = c; show = d; plan.set(a); cold.set(b); price.set(c, true); marks.set(d, true); paint(); return true; };
      if (st === "mid") return put(80, 6, 30, true);
      if (st === "start") return put(80, 6, 30, false);
      if (st === "small") return put(60, 3, 30, false);
      if (st === "tie") return put(80, 4, 30, true);
      if (st === "few") return put(105, 1, 15, true);
    });
  });
})();
