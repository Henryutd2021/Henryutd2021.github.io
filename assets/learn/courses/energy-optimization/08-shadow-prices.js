/* 08-shadow-prices.js — the lab of the session on shadow prices: two hours, a cheap plant G1 with a ramp limit and an expensive one,
   G2, without. The reader moves the load of hour 1; the least cost of both hours appears piece by piece, its slope is the price of
   hour 1, and at a kink the two slopes stand in place of a single price. A price pinned at one load becomes a straight line, whose
   distance to the curve is the error of the forecast. The bars below show the plan, and the range of outputs that G1 can reach.
   Pure model (Node: _tests/courses/test_c1-08-shadow-prices.js): COST, NEXT, plan, cost, rates, kinks, forecast. */
(function () {
  "use strict";
  const COST = [10, 50], NEXT = 200, LOAD = { min: 10, max: 350, step: 10 }, RAMP = { min: 0, max: 150, step: 10 };
  // the cheapest plan: G1 takes as much as its ramp limit R allows. In hour 1 more than NEXT + R would leave too much in hour 2
  function plan(d, R) { const a = Math.min(d, NEXT + R), b = Math.min(NEXT, a + R); return { g1: [a, b], g2: [d - a, NEXT - b] }; }
  const cost = (d, R) => { const p = plan(d, R), sum = v => v[0] + v[1]; return COST[0] * sum(p.g1) + COST[1] * sum(p.g2); };
  // what a megawatt adds to the least cost in an hour with the load d, if the other hour has the load o: [the last one, the next one]
  function rates(d, o, R) { const low = 2 * COST[0] - COST[1]; return [d <= o - R ? low : d <= o + R ? COST[0] : COST[1], d < o - R ? low : d < o + R ? COST[0] : COST[1]]; }
  const kinks = R => R ? [NEXT - R, NEXT + R] : [NEXT];
  const forecast = (from, d, R) => cost(from, R) + rates(from, NEXT, R)[1] * (d - from);
  if (typeof module !== "undefined" && module.exports) module.exports = { COST, NEXT, LOAD, RAMP, plan, cost, rates, kinks, forecast };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, fmt = CX.fmt, TOP = 12000, money = v => (v < 0 ? "\u2212\u2060$" : "$") + fmt(Math.abs(v));
  const price = r => r[0] === r[1] ? fmt(r[0]) : fmt(r[0]) + " to " + fmt(r[1]), one = r => r[0] === r[1], keep = s => s.replace(/(hour) (?=\d)/g, "$1\u00a0");   // "hour 1" stays on one line
  CX.lab("c1-08-shadow-prices", function (L) {
    let d = 100, R = 50, pin = null, seen = [d, d], met = {};

    // ---- the curve: only the part that the reader has visited, the price as a slope, and the pinned price as a line
    const curve = CX.Plane(L.stage, {
      x: [0, 360], y: [0, TOP], ratio: 0.62, max: 340, xlabel: "Load of hour 1, MW", ylabel: "Least cost of both hours, $",
      draw(P) {
        const c = cost(d, R), r = rates(d, NEXT, R), at = kinks(R).filter(k => k > seen[0] && k < seen[1]), through = (x, slope, cls) => P.wall(-slope, 1, cost(x, R) - slope * x, cls);
        if (pin != null) {
          const f = forecast(pin, d, R); through(pin, rates(pin, NEXT, R)[1], "s5 dash");
          if (c > f) { P.line([[d, f], [d, c]], "bad thick"); P.text(d, c, money(c - f) + " too low", { dy: -14, anchor: d < 90 ? "start" : d > 270 ? "end" : "middle", cls: "bad" }); }
        } else r.forEach(q => through(d, q, one(r) ? "ink thin" : "warn thin dash"));
        P.line([seen[0], ...at, seen[1]].map(x => [x, cost(x, R)]), "cx thick");
        kinks(R).filter(k => k >= seen[0] && k <= seen[1]).forEach(k => P.dot(k, cost(k, R), { r: 5, cls: "cx" }));
        if (pin != null) P.dot(pin, cost(pin, R), { r: 6, cls: "s5" });
        P.dot(d, c, { r: 8, cls: one(r) ? "ink" : "warn" });
      }
    });

    // ---- the plan: one bar for each hour, and the outputs that G1 can reach from hour 1 to hour 2
    const bars = CX.Plane(L.stage, {
      x: [0, 10], y: [0, 380], ratio: 0.36, max: 150, ticks: false, margin: { l: 14, r: 14, t: 6, b: 24 },
      draw(P) {
        const p = plan(d, R), box = (a, b, lo, hi, cls) => hi > lo && P.poly([[a, lo], [b, lo], [b, hi], [a, hi]], cls + " solid"), X = [[3.2, 4.3], [5.7, 6.8]], a = p.g1[0], end = [Math.max(0, a - R), a + R];
        P.poly([[X[0][1], a], [X[1][0], end[1]], [X[1][0], end[0]]], "s1");
        [end[0], end[1]].forEach((v, i) => P.line([[X[0][1], a], [X[1][0], v]], v === p.g1[1] && a !== NEXT ? "warn thick" : "s1 thin dash"));
        X.forEach((x, t) => {
          box(x[0], x[1], 0, p.g1[t], "s1"); box(x[0], x[1], p.g1[t], p.g1[t] + p.g2[t], "s2");
          const side = t ? x[1] : x[0], o = { dx: t ? 8 : -8, dy: 5, anchor: t ? "start" : "end" }, low = Math.max(p.g1[t] / 2, 44);
          P.text(side, low, "G1 " + fmt(p.g1[t]) + " MW", o); if (p.g2[t]) P.text(side, Math.max(p.g1[t] + p.g2[t] / 2, low + 80), "G2 " + fmt(p.g2[t]) + " MW", o);
          P.text((x[0] + x[1]) / 2, 0, "Hour " + (t + 1), { dy: 18, anchor: "middle", cls: "soft" });
        });
        P.line([[0.2, 0], [9.8, 0]], "soft");
      }
    });

    L.reads({ cost: ["Least cost of both hours", "cx"], p1: "Price of hour 1, $/MWh", p2: "Price of hour 2, $/MWh", f: ["Forecast with the pinned price", "s5"] });
    function tell() {
      const r = rates(d, NEXT, R), c = cost(d, R), p = plan(d, R), change = v => (v < 0 ? "lowers the cost by " : "raises the cost by ") + money(Math.abs(v));
      if (pin != null && pin !== d) {
        const f = forecast(pin, d, R), head = "The price of " + fmt(rates(pin, NEXT, R)[1]) + " at " + pin + " MW forecasts " + money(f) + " for " + d + " MW. ";
        return c > f ? [head + "The true cost is " + money(c) + ", so the forecast is " + money(c - f) + " too low. This load lies outside the range of the price.", "no"] : [head + "This is the true cost: the load lies in the range of the price.", "ok"];
      }
      if (!one(r)) return ["A kink. One megawatt less " + change(-r[0]) + ", one more " + (r[0] < 0 && r[1] > 0 ? "by " + money(r[1]) : change(r[1])) + ". Every price from " + fmt(r[0]) + " to " + fmt(r[1]) + " is optimal for hour 1.", "no"];
      if (d < NEXT - R) return ["One more megawatt in hour 1 lets G1 run one megawatt higher in both hours. G2 produces one less in hour 2, and the cost falls by " + money(-r[1]) + "."];
      if (d > NEXT + R) return ["G1 cannot fall fast enough to run higher in hour 1, so G2 produces the next megawatt for " + money(r[1]) + ". In hour 2 one more megawatt would save " + money(-rates(NEXT, d, R)[1]) + "."];
      return ["G1 serves both hours alone, and its ramp limit has slack. One more megawatt costs " + money(r[1]) + " in either hour."];
    }
    function paint(note) {
      seen = [Math.min(seen[0], d), Math.max(seen[1], d)];
      const r = rates(d, NEXT, R), q = rates(NEXT, d, R), t = note || tell(), f = pin == null ? null : forecast(pin, d, R);
      L.say(keep(t[0]), t[1]); L.read("cost", money(cost(d, R))); L.read("p1", price(r), one(r) ? "" : "no"); L.read("p2", price(q), one(q) ? "" : "no");
      L.read("f", f == null ? "none pinned" : money(f), f == null || pin === d ? "" : f < cost(d, R) ? "no" : "ok");
      if (R === 50) { if (!one(r)) met[d] = true; if (kinks(R).every(k => met[k])) L.win("a"); if (pin === 100 && cost(d, R) - f > 1000) L.win("b"); if (one(q) && q[1] < 0) L.win("d"); }
      if (d === 100 && one(r) && r[1] >= 0) L.win("c");
      curve.aria("The least cost of both hours against the load of hour 1. At " + d + " MW the cost is " + money(cost(d, R)) + " and the price of hour 1 is " + price(r) + " dollars per megawatt-hour. Arrow keys move the load.");
      const p = plan(d, R); bars.aria("The plan. Hour 1: G1 " + p.g1[0] + " MW, G2 " + p.g2[0] + " MW. Hour 2: G1 " + p.g1[1] + " MW, G2 " + p.g2[1] + " MW.");
      curve.render(); bars.render();
    }
    const move = v => { d = Math.max(LOAD.min, Math.min(LOAD.max, Math.round(v / LOAD.step) * LOAD.step)); load.set(d); paint(); };
    const load = L.slider({ label: "Load of hour 1", min: LOAD.min, max: LOAD.max, step: LOAD.step, value: d, unit: "MW", onChange: v => { d = v; paint(); } });
    const ramp = L.slider({ label: "Ramp limit of G1", min: RAMP.min, max: RAMP.max, step: RAMP.step, value: R, unit: "MW", onChange: v => { R = v; pin = null; seen = [d, d]; paint(); } });
    L.button("Pin this price", () => { if (one(rates(d, NEXT, R))) { pin = d; paint(); } else paint(["At " + d + " MW there is no single price to pin. Move the load a little.", "no"]); }, true);
    L.button("Remove the pin", () => { pin = null; paint(); });
    curve.drag({ at: () => [d, cost(d, R)], set: x => move(x), step: [LOAD.step, TOP] });
    L.goals([["a", "Stop at both loads of hour 1 at which the price jumps."],
      ["b", "Pin the price at 100 MW. Find a load for which its forecast is wrong by more than $1,000."],
      ["c", "Back at 100 MW, find a ramp limit with which the price of hour 1 is not negative."],
      ["d", "With a ramp limit of 50 MW, make the price of hour 2 negative by moving the load of hour 1. Why does this work?"]].map(g => [g[0], keep(g[1])]));
    paint();
    L.demo(st => {
      const to = { mid: [200, 50, 100, [60, 200]], start: [100, 50, null, [100, 100]], kink: [150, 50, null, [60, 150]], fall: [300, 50, null, [10, 300]], whole: [350, 50, 100, [10, 350]], exact: [140, 50, 100, [60, 140]], wide: [100, 110, null, [60, 160]], rigid: [200, 0, null, [40, 260]], rigidfall: [280, 0, null, [40, 280]] }[st];
      if (!to) return false; [d, R, pin] = to; seen = to[3].slice(); load.set(d); ramp.set(R); paint(); return true;
    });
  });
})();
