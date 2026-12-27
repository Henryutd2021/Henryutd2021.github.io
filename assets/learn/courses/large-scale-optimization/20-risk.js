/* 20-risk.js — the lab of the session on conditional value-at-risk: the tail of a plan, and the weight a planner puts on it.
   A district builds x MW at 20 dollars per megawatt and pays 50 dollars for every megawatt that is missing. The demand is
   80 MW in an ordinary year and 120 MW in a bad one, which has probability 0.2. Many districts can share one budget; their
   bad years come independently or all at the same time. Left: the cost per district, sorted from cheap to costly, with the
   tail beyond the level. Right: mean against tail mean for every plan, and the best plan for the weight.
   Pure model (Node: _tests/courses/test_c2-20-risk.js): years, risk, chance, best. */
(function () {
  "use strict";
  const BUILD = 20, SHORT = 50, USUAL = 80, BAD = 120, CHANCE = 0.2, EPS = 1e-9;
  // the cost of a district, averaged over n districts with one budget: [{cost, prob}] from cheap to costly
  function years(x, n, together) {
    const usual = BUILD * x + SHORT * Math.max(0, USUAL - x), bad = BUILD * x + SHORT * Math.max(0, BAD - x), N = together ? 1 : n;
    if (bad - usual < EPS) return [{ cost: usual, prob: 1 }];
    let p = Math.pow(1 - CHANCE, N); const out = [];      // j of the N districts have their bad year: binomial probabilities
    for (let j = 0; j <= N; j++) { out.push({ cost: usual + (bad - usual) * j / N, prob: p }); p *= (N - j) / (j + 1) * CHANCE / (1 - CHANCE); }
    return out;
  }
  // mean, value-at-risk and mean of the tail; the outcome at the level counts only with the part that the tail still needs
  function risk(list, alpha) {
    let below = 0, k = 0; const mean = list.reduce((s, o) => s + o.prob * o.cost, 0);
    while (below + list[k].prob < alpha - EPS && k < list.length - 1) below += list[k++].prob;
    let tail = Math.max(0, below + list[k].prob - alpha) * list[k].cost;
    for (let i = k + 1; i < list.length; i++) tail += list[i].prob * list[i].cost;
    return { mean, value: list[k].cost, tail: tail / (1 - alpha) };
  }
  const chance = (list, cost) => list.reduce((s, o) => s + (o.cost > cost + 1e-6 ? o.prob : 0), 0);
  // the plans with the least (1 - beta) mean + beta tail mean: it is piecewise linear in x, with its kinks at 80 and 120 MW
  function best(beta, alpha, n, together) {
    const at = x => { const r = risk(years(x, n, together), alpha); return (1 - beta) * r.mean + beta * r.tail; }, a = at(USUAL), b = at(BAD);
    return { cost: Math.min(a, b), from: a <= b + 1e-6 ? USUAL : BAD, to: b <= a + 1e-6 ? BAD : USUAL };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { USUAL, BAD, years, risk, chance, best };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, SIZES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 25, 50, 100], TOP = 4400;
  CX.lab("c2-20-risk", function (L) {
    let x = 80, alpha = 0.8, beta = 0.1, size = 0, together = false;
    const n0 = v => Math.round(v).toLocaleString("en-US"), usd = v => "$" + n0(v), pct = v => Math.round(100 * v) + "%";
    const N = () => SIZES[size], own = () => years(x, N(), together);
    const flat = () => L.stage.clientWidth < 640 ? 0.85 : 0.6;
    L.wide(); L.stage.style.gridTemplateColumns = "repeat(auto-fit, minmax(min(100%, 300px), 1fr))";

    const left = CX.Plane(L.stage, {
      x: [0, 1], y: [0, TOP], xlabel: "Probability, from cheap to costly", ylabel: "Cost of a district, $ a year", margin: { l: 68 }, get ratio() { return flat(); },
      draw(P) {
        const list = own(), r = risk(list, alpha), end = alpha > 0.55; let a = 0;
        list.forEach(o => {
          const b = a + o.prob, cut = Math.min(b, Math.max(a, alpha)), bar = (u, v, cls) => { if (v - u > 1e-7) P.poly([[u, 0], [v, 0], [v, o.cost], [u, o.cost]], cls); };
          bar(a, cut, "soft"); bar(cut, b, "cx"); if (o.prob > 0.01) P.line([[a, 0], [a, o.cost], [b, o.cost], [b, 0]], "soft thin"); a = b;
        });
        const same = r.tail - r.mean < 0.5, first = alpha > 0.49 || alpha === 0;      // equal: one label for both, on the longer side of the level
        P.line([[0, r.mean], [1, r.mean]], "ink dash");
        if (same) (P.small ? ["mean and", "tail mean "] : ["mean and tail mean "]).reverse().forEach((t, i) => P.text(first ? 0 : 1, r.mean, i ? t : t + n0(r.mean), { dx: first ? 7 : -4, dy: -8 - 16 * i, anchor: first ? "start" : "end" }));
        else P.text(0, r.mean, "mean " + n0(r.mean), { dx: 7, dy: end && r.tail - r.mean < 900 ? 17 : -7 });
        P.line([[alpha, r.tail], [1, r.tail]], "cx thick");
        if (!same) P.text(end ? alpha : 1, r.tail, (P.small ? "tail mean " : "mean of the tail ") + n0(r.tail), { dx: end ? -9 : -4, dy: end ? 3 : -9, anchor: "end" });
        P.line([[alpha, 0], [alpha, TOP]], "ink");
        P.text(alpha, 0, "level " + pct(alpha), { dx: end ? -14 : 14, dy: -9, anchor: end ? "end" : "start" });
        P.dot(alpha, 0, { r: 8 });
      }
    });
    left.drag({ at: () => [alpha, 0], set: v => { alpha = Math.min(0.95, Math.round(v * 20) / 20); paint(); }, step: 0.05 });

    const right = CX.Plane(L.stage, {
      x: [1700, 2850], y: [1800, TOP], xlabel: "Mean, $ a year", ylabel: "Mean of the tail, $ a year", margin: { l: 68 }, get ratio() { return flat(); },
      draw(P) {
        const point = v => { const r = risk(years(v, N(), together), alpha); return [r.mean, r.tail]; }, b = best(beta, alpha, N(), together), p = point(x);
        P.half([[-1, 1, 0]], "soft"); P.text(2850, 1800, "below the mean", { dx: -8, dy: -10, anchor: "end", cls: "soft" });
        P.wall(1 - beta, beta, b.cost, "s1 dash");
        P.line([60, USUAL].map(point), "ink"); P.line([USUAL, BAD].map(point), "ink thick"); P.line([BAD, 140].map(point), "ink");
        [[60, "soft", -7, -7, "end"], [USUAL, "ink", -13, 6, "end"], [BAD, "ink", 10, 18, "start"], [140, "soft", 10, P.small ? 34 : 24, "end"]].forEach(([v, cls, dx, dy, anchor]) => { const q = point(v); P.text(q[0], q[1], v + " MW", { dx, dy, cls, anchor }); });
        (b.from === b.to ? [b.from] : [80, 90, 100, 110, 120]).forEach(v => { const q = point(v); P.dot(q[0], q[1], { r: 10, cls: "good" }); });
        P.dot(p[0], p[1], { r: 5.5 });
      }
    });

    L.reads({ mean: "Mean, $", tail: ["Mean of the tail (CVaR), $", "cx"], value: "Value-at-risk, $", cost: "Weighted cost, $", best: ["Best plan for this weight", "good"] });
    const plan = L.slider({ label: "Capacity of the plan", min: 60, max: 140, step: 5, value: x, unit: "MW", onChange: v => { x = v; paint(); } });
    const weight = L.slider({ label: "Weight \u03b2 on the tail", min: 0, max: 1, step: 0.05, value: beta, fmt: v => v.toFixed(2), onChange: v => { beta = v; paint(); } });
    const pool = L.slider({ label: "Districts with one budget", min: 0, max: SIZES.length - 1, step: 1, value: size, fmt: v => String(SIZES[v]), onChange: v => { size = v; paint(); } });
    // the controls stand beside the readouts, two by two on a wide screen
    L.side.querySelector(".cxl-ctl").style.display = "contents"; L.side.querySelector(".cxl-readbox").style.gridRow = "span 2";
    const when = L.choice("Their bad years come", [[0, "independently"], [1, "all at once"]], v => { together = !!v; paint(); }, 0);

    function tailSays(r) {
      if (x >= BAD) return "This plan costs the same in every year, so the tail has the same mean as all years together.";
      if (alpha === 0) return "At level 0% the tail is the whole distribution, and its mean is the expected cost.";
      if (together && N() > 1) return "All " + N() + " districts have the same bad year, so the shared budget changes nothing: the mean of the tail is " + usd(r.tail) + ".";
      if (N() > 1) { const p = chance(own(), 2400); return "With " + N() + " independent districts the average cost of a district exceeds $2,400 in " + (p < 0.0005 ? "fewer than 0.1" : (100 * p).toFixed(1)) + "% of the years."; }
      if (alpha > 0.8 - EPS) return "The tail holds nothing but the bad year, so its mean is " + usd(r.tail) + ".";
      return "The bad year is " + pct(CHANCE / (1 - alpha)) + " of this tail, and ordinary years fill the rest. The mean of the tail is " + usd(r.tail) + ".";
    }
    function paint() {
      const r = risk(own(), alpha), b = best(beta, alpha, N(), together), tie = b.from !== b.to, at = v => risk(years(v, N(), together), alpha), B = at(USUAL);
      const mine = (1 - beta) * r.mean + beta * r.tail, extra = mine - b.cost, good = extra < 0.5, alone = together || N() === 1;
      L.read("mean", Math.round(r.mean)); L.read("tail", Math.round(r.tail)); L.read("value", alpha ? Math.round(r.value) : "not defined"); L.read("cost", Math.round(mine), good ? "ok" : "");
      L.read("best", tie ? "80 to 120 MW, a tie" : b.from + " MW");
      L.say(tailSays(r) + " " + (tie ? "With this weight all plans from 80 to 120 MW tie." : good ? "This is the best plan for the weight " + beta.toFixed(2) + "."
        : "For the weight " + beta.toFixed(2) + " the plan of " + b.from + " MW is better by " + usd(extra) + "."));
      if (alone && x === USUAL && Math.abs(r.tail - 2400) < 0.5) L.win("a");
      if (alone && Math.abs(alpha - 0.8) < EPS && tie) L.win("b");
      if (!together && Math.abs(alpha - 0.8) < EPS && beta === 1 && N() === 9 && b.to === USUAL) L.win("c");
      if (together && N() > 1 && Math.abs(alpha - 0.8) < EPS && beta === 1 && B.tail > 3599) L.win("d");
      left.aria("Cost of a district from cheap to costly years. Level " + pct(alpha) + ", mean of the tail " + n0(r.tail) + " dollars. The left and right arrow keys move the level.");
      right.aria("Mean against mean of the tail for plans from 60 to 140 MW. The plan of " + x + " MW has " + n0(r.mean) + " and " + n0(r.tail) + " dollars. " +
        (tie ? "All plans from 80 to 120 MW tie." : "Best for this weight: " + b.from + " MW."));
      left.render(); right.render();
    }
    L.goals([["a", "One district, 80 MW: move the level until the tail has the mean of the plan of 120 MW, $2,400. What is in this tail?"],
      ["b", "One district, level 80%: find the weight at which every plan from 80 to 120 MW is equally good."],
      ["c", "Level 80%, weight 1: find the smallest number of independent districts for which 80 MW is the best plan again."],
      ["d", "Let the bad years come all at once. What does sharing the budget change now?"]]);
    paint();
    L.demo(st => {
      const put = (v, a, w, s, t) => { x = v; alpha = a; beta = w; size = SIZES.indexOf(s); together = t; plan.set(v, true); weight.set(w, true); pool.set(size, true); when.set(t ? 1 : 0, true); paint(); return true; };
      if (st === "mid") return put(80, 0.5, 0.25, 1, false);
      if (st === "tie") return put(80, 0.8, 0.25, 1, false);
      if (st === "pool") return put(80, 0.8, 1, 9, false);
      if (st === "hundred") return put(80, 0.8, 1, 100, false);
      if (st === "once") return put(80, 0.8, 1, 100, true);
    });
  });
})();
