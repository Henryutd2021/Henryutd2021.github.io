/* 18-scenario-decomposition.js — the lab of the session on progressive hedging: two demands, 80 or 120 MW with equal chance, and one
   capacity plan for both. Above: what each scenario minimizes next, its own cost plus the multiplier plus the penalty on the distance
   from the average plan. Below: the expected cost of every plan, the average plan on it, and the best lower bound that the multipliers
   have proven so far. In one case a shortfall is bought by the megawatt, in the other a peaker must start for it, so that the cost has
   jumps: then a large penalty makes both scenarios agree for good on a plan that is not the best.
   Pure model (Node: _tests/courses/test_c2-18-scenario-decomposition.js): DEMAND, RHO, CASES, own, expected, answer, bound, start, next, gap, stuck. */
(function () {
  "use strict";
  const DEMAND = [80, 120], TOP = 200, HAIR = 1e-3, TOL = 1e-3, RHO = [0.25, 0.5, 1, 2, 4];       // MW; a shortfall below HAIR counts as none
  const CASES = { buy: { build: 20, start: 0, short: 50 }, peaker: { build: 5, start: 400, short: 10 } };   // $ per MW built, $ per start, $ per MW short
  const own = (c, d, x) => c.build * x + (d - x > HAIR ? c.start + c.short * (d - x) : 0);         // the cost of scenario d alone
  const expected = (c, x) => (own(c, DEMAND[0], x) + own(c, DEMAND[1], x)) / 2;
  // the plan that scenario d names: the least of own cost + w x + rho/2 (x - mean)^2; between two equal ones the plan nearer to the mean
  function answer(c, d, w, rho, mean) {
    const goal = x => own(c, d, x) + w * x + (rho ? rho / 2 * (x - mean) ** 2 : 0), keep = (v, a, b) => Math.min(Math.max(v, a), b);
    const at = rho ? [keep(mean - (c.build + w) / rho, d, TOP), keep(mean - (c.build - c.short + w) / rho, 0, d)] : [d, 0, TOP];
    return at.reduce((a, b) => { const g = goal(b) - goal(a); return g < -1e-9 || (g < 1e-9 && rho && Math.abs(b - mean) < Math.abs(a - mean)) ? b : a; });
  }
  // the lower bound: both scenarios answer the multipliers alone, over 0 to TOP; the cost is linear between its kinks
  const bound = (c, w) => DEMAND.reduce((s, d, i) => s + Math.min(...[0, d, TOP].map(x => own(c, d, x) + w[i] * x)) / 2, 0);
  function look(c, rho, k, x, w, last) {
    const mean = (x[0] + x[1]) / 2, v = w.map((u, i) => u + rho * (x[i] - mean)), low = bound(c, v), cost = expected(c, mean);
    return { k, x, mean, w: v, low, cost, best: Math.max(last.best, low), top: Math.min(last.top, cost), plan: cost < last.top - 1e-9 ? mean : last.plan };
  }
  const start = (c, rho) => look(c, rho, 0, DEMAND.map(d => answer(c, d, 0)), [0, 0], { best: bound(c, [0, 0]), top: Infinity });
  const next = (c, rho, s) => look(c, rho, s.k + 1, DEMAND.map((d, i) => answer(c, d, s.w[i], rho, s.mean)), s.w, s);
  const gap = s => (s.top - s.best) / s.top, same = (a, b) => Math.abs(a - b) < 1e-6;
  const stuck = (c, rho, s) => { const t = next(c, rho, s); return same(s.x[0], s.x[1]) && same(s.mean, t.mean) && same(s.w[0], t.w[0]) && gap(s) > TOL; };
  if (typeof module !== "undefined" && module.exports) module.exports = { DEMAND, RHO, CASES, TOL, own, expected, answer, bound, start, next, gap, stuck };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, H = window.LX.H, X = [60, 140], HUE = ["s1", "s2"];
  CX.lab("c2-18-scenario-decomposition", function (L) {
    let kind = "buy", at = RHO.indexOf(2), path = [];
    const won = {}, c = () => CASES[kind], rho = () => RHO[at], now = () => path[path.length - 1];
    const num = (v, d) => (v < 0 ? "−" : "") + Math.abs(v).toLocaleString("en-US", { maximumFractionDigits: d == null ? 2 : d }), mw = v => num(v) + " MW";
    const usd = v => { const d = Math.abs(v - Math.round(v)) < 0.0051 ? 0 : 2; return (v < 0 ? "−$" : "$") + Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }); };
    const narrow = () => L.stage.clientWidth < 480;
    // a cost with a jump at d: the piece below d and the piece from d on
    const pieces = (P, f, jumps, cls) => { const e = [X[0], ...jumps, X[1]]; e.slice(1).forEach((b, i) => { const a = e[i], n = 60, pts = []; for (let j = 0; j <= n; j++) { const x = a + (b - a) * j / n; pts.push([x, f(j === n && i < jumps.length ? b - 2 * HAIR : x)]); } P.line(pts, cls); }); };

    const pair = H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:6px 18px" }, L.stage);
    const heads = [], seats = DEMAND.map((d, i) => { const box = H("div", null, pair); heads[i] = H("p", { style: "margin:0;font:500 14px/1.4 var(--lx-f-display)" }, box); return CX.Plane(H("div", null, box), {
      x: X, y: [0, 1200], xlabel: "Plan, MW", ylabel: "$ above the least", ratio: 0.68, max: 226,
      draw(P) {
        const s = now(), goal = x => own(c(), d, x) + s.w[i] * x + rho() / 2 * (x - s.mean) ** 2, to = answer(c(), d, s.w[i], rho(), s.mean), least = goal(to), alone = own(c(), d, d), top = P.y[1];
        P.line([[s.mean, 0], [s.mean, top]], "cx dash");
        pieces(P, x => own(c(), d, x) - alone, [d], "soft"); pieces(P, x => goal(x) - least, [d], HUE[i] + " thick");
        P.arrow([s.mean, 0.8 * top], [-0.4 * s.w[i], 0], HUE[i]);           // $40 per megawatt are 16 MW on the axis
        P.dot(to, 0, { cls: HUE[i] + " ring", r: 8 }); P.dot(s.x[i], Math.min(goal(s.x[i]) - least, top), { cls: HUE[i], r: 5 });
      }
    }); });
    H("p", { class: "lx-hint", style: "margin:0", text: "Thin: own cost. Thick: with multiplier and penalty. Dot: plan now. Ring: next plan." }, L.stage);
    const costs = CX.Plane(H("div", null, L.stage), {
      x: X, y: [1900, 2700], xlabel: "Plan, MW", ylabel: "Expected cost, $", get ratio() { return narrow() ? 0.72 : 0.38; }, max: 240,
      draw(P) {
        const s = now(), low = Math.max(s.best, P.y[0]), y = Math.min(s.top, P.y[1]), right = X[1] - 0.05 * (X[1] - X[0]);
        P.poly([[X[0], P.y[0]], [X[1], P.y[0]], [X[1], low], [X[0], low]], "good"); P.line([[X[0], low], [X[1], low]], "good");
        pieces(P, x => expected(c(), x), kind === "peaker" ? DEMAND : [], "ink thick");
        P.line([[s.mean, P.y[0]], [s.mean, P.y[1]]], "cx dash");
        if (s.top - s.best > 1e-6) P.line([[right, low], [right, y]], "bad thick");
        path.slice(0, -1).forEach(q => P.dot(q.mean, expected(c(), q.mean), { cls: "cx", r: 2.5 }));
        P.dot(s.mean, s.cost, { cls: "cx", r: 6.5 });
        P.text(X[0], low, "no plan costs less than " + usd(s.best), { dx: 8, dy: low - P.y[0] > 0.12 * (P.y[1] - P.y[0]) ? 17 : -7, cls: "good" });
      }
    });

    L.reads({ x: "Plans of the scenarios", mean: ["Average plan", "cx"], w: "Multipliers, $ per MW", cost: "Cost of the average plan", low: ["Best bound", "good"], gap: ["Gap to the best plan so far", "bad"] });
    const pick = L.choice("A shortfall", [["buy", "is bought at $50 a MW"], ["peaker", "needs a peaker"]], v => { kind = v; T.reset(); }, kind);
    const dial = L.slider({ label: "Penalty ρ", min: 0, max: RHO.length - 1, step: 1, value: at, fmt: i => String(RHO[i]), onChange: v => { at = v; T.reset(); } });
    const over = () => gap(now()) <= TOL || stuck(c(), rho(), now()) || now().k >= 60;
    const T = L.steps({ next: "Next round", run: "Run", again: "Start again", every: 500, reset: () => { path = [start(c(), rho())]; paint(); }, step: () => { if (!over()) { path.push(next(c(), rho(), now())); paint(); } return !over(); } });
    L.goals([["more", "With $50 for a megawatt and ρ = 2, both scenarios soon name the same plan. Go on until the gap is closed."],
      ["fast", "Find the two penalties that close the gap in four rounds or fewer."],
      ["stuck", "With the peaker, make both scenarios agree for good on a plan that is not the best one."],
      ["peaker", "With the peaker, find a penalty that leads to the best plan and proves it."]]);

    function says(s) {
      const both = same(s.x[0], s.x[1]), best = kind === "buy" ? 2400 : 600, names = "Scenario 80 names " + mw(s.x[0]) + ", scenario 120 names " + mw(s.x[1]) + ". ";
      if (gap(s) <= TOL) return [s.top - s.best < 0.005 ? "Cost and bound meet at " + usd(s.top) + " after " + s.k + " rounds. The plan of " + mw(s.plan) + " is proven to be the best." : "After " + s.k + " rounds the plan of " + mw(s.plan) + " costs " + usd(s.top) + ". The bound proves that no plan costs less than " + usd(s.best) + ".", "ok"];
      if (s.k === 0) return ["Each scenario has planned for itself, and the average plan costs " + usd(s.cost) + ". Now both hear this average and a multiplier, which pulls in the direction of the arrow; the rings show their answers."];
      if (stuck(c(), rho(), s)) return ["Both scenarios name " + mw(s.mean) + ", and nothing moves any more. A jump to 120 MW would save scenario 120 $400, but its penalty is " + (rho() === 2 ? "equally large" : usd(200 * rho())) + ". Only the bound shows that up to " + usd(s.top - s.best) + " are missing.", "no"];
      if (both && s.cost <= best + 1e-6) return ["Both scenarios name the best plan, " + mw(s.mean) + ". The multipliers do not prove it yet: they allow for a cost of " + usd(s.best) + ".", "no"];
      if (both) return ["Both scenarios name " + mw(s.mean) + ", yet the bound leaves " + usd(s.top - s.best) + " open. More capacity still pays on average, so the average plan goes on rising, by " + mw(5 / rho()) + " a round.", "no"];
      if (kind === "peaker" && s.mean < DEMAND[1] - HAIR) return [names + "At " + mw(s.mean) + " the peaker must still start for a demand of 120 MW, so the average plan costs " + usd(s.cost) + "."];
      if (s.cost > s.top + 1e-6) return [names + "Their average costs " + usd(s.cost - s.top) + " more than the best plan so far. Neither cost nor bound improves in every round, so the best of each is kept."];
      return [names + (s.w[0] < 0 ? "The new multipliers pay the first " + usd(-s.w[0]) + " for every megawatt and charge the second as much." : "")];
    }
    function paint() {
      const s = now(), t = says(s), done = gap(s) <= TOL;
      L.say(t[0], t[1] || "");
      L.read("x", num(s.x[0]) + " and " + mw(s.x[1])); L.read("mean", mw(s.mean)); L.read("w", num(s.w[0]) + " and " + num(s.w[1]));
      L.read("cost", usd(s.cost)); L.read("low", usd(s.best)); L.read("gap", usd(s.top - s.best) + ", " + num(100 * gap(s), 1) + "%", done ? "ok" : "");
      if (done && kind === "buy") { if (rho() === 2) L.win("more"); if (s.k <= 4) won[rho()] = true; if (Object.keys(won).length === 2) L.win("fast"); }
      if (done && kind === "peaker") L.win("peaker");
      if (s.k > 0 && stuck(c(), rho(), s)) L.win("stuck");
      costs.y = kind === "buy" ? [1900, 2700] : [400, 1100];
      seats.forEach((P, i) => { heads[i].textContent = "Scenario " + DEMAND[i] + ", w = " + num(s.w[i]); P.aria("What scenario " + DEMAND[i] + " minimizes next. Its plan is " + mw(s.x[i]) + ", its multiplier " + num(s.w[i]) + " dollars per megawatt, the average plan " + mw(s.mean) + ". Its next plan is " + mw(answer(c(), DEMAND[i], s.w[i], rho(), s.mean)) + "."); P.render(); });
      costs.aria("Expected cost of plans from 60 to 140 megawatts. The average plan of " + mw(s.mean) + " costs " + usd(s.cost) + ". The best bound is " + usd(s.best) + "."); costs.render();
    }
    T.reset();
    L.demo(st => {
      const put = (k, r, n) => { kind = k; at = RHO.indexOf(r); pick.set(k, true); dial.set(at); T.reset(); for (let i = 0; i < n; i++) T.step(); return true; };
      if (st === "mid") return put("buy", 2, 1);
      if (st === "agree") return put("buy", 2, 2);
      if (st === "done") return put("buy", 1, 4);
      if (st === "stuck") return put("peaker", 4, 2);
      if (st === "peaker") return put("peaker", 1, 3);
      if (st === "slow") return put("peaker", 0.5, 7);
    });
  });
})();
