/* 08-faster-benders.js — the lab of the session on faster Benders decomposition: the path of the trial plans on a map.
   Planners add wind in the Plains and solar at the Coast to a gas fleet that can serve every hour. Twelve typical days stand
   for the year. A round prices one plan, and every day replies with a cut. The master keeps the sum of the twelve cuts or all
   twelve. It takes the next plan where its model is lowest or, with a proximal weight, near the best plan so far. The lower
   bound always comes from the master without the term.
   Pure model (Node: _tests/courses/test_c2-08-faster-benders.js): DAYS, reply, price, minimize, begin, round, run, model. */
(function () {
  "use strict";
  // days of the year that a typical day stands for; then for four periods of six hours: load, GW; wind and solar, % of what is built.
  // Averages over Meridia's year (hourly shapes: EIA-930, 2025): four seasons, in each the windiest, the middle and the calmest third of the days
  const DAYS = [[31, 16, 18, 18, 18, 62, 63, 61, 61, 0, 31, 38, 2], [31, 18, 20, 19, 19, 51, 45, 43, 47, 0, 29, 42, 2], [30, 18, 20, 18, 19, 36, 23, 23, 42, 0, 28, 42, 1],
    [31, 15, 18, 20, 18, 58, 55, 56, 59, 0, 46, 55, 4], [30, 15, 18, 19, 18, 43, 36, 38, 44, 0, 45, 57, 4], [30, 15, 17, 20, 18, 28, 21, 21, 29, 0, 50, 62, 5],
    [31, 18, 21, 26, 23, 50, 40, 43, 52, 0, 49, 62, 4], [30, 17, 20, 24, 21, 33, 19, 20, 35, 0, 46, 58, 3], [30, 17, 19, 23, 20, 19, 11, 11, 21, 0, 42, 57, 3],
    [31, 16, 18, 18, 18, 58, 56, 53, 56, 0, 27, 35, 0], [30, 16, 18, 18, 18, 47, 40, 36, 50, 0, 29, 39, 0], [30, 16, 18, 18, 17, 34, 25, 23, 33, 0, 26, 35, 0]];
  const BUILD = [138, 71], GAS = 80, TOP = [60, 30], START = [10, 10], TOL = 1e-3, HOURS = 6;   // M$/GW-yr, $/MWh, GW
  // the operator of one day: least cost under the plan x in M$ a year, and its cut a0 x0 + a1 x1 + c
  function reply(day, x) {
    const k = day[0] * HOURS * GAS / 1000, a = [0, 0]; let cost = 0;
    for (let t = 1; t < 5; t++) {
      const w = day[t + 4] / 100, s = day[t + 8] / 100, rest = day[t] - w * x[0] - s * x[1];
      if (rest > 1e-6) { cost += k * rest; a[0] -= k * w; a[1] -= k * s; }                   // gas serves the rest
    }
    return { cost, a, c: cost - a[0] * x[0] - a[1] * x[1] };
  }
  const price = x => BUILD[0] * x[0] + BUILD[1] * x[1] + DAYS.reduce((s, d) => s + reply(d, x).cost, 0);

  // minimize BUILD x + sum of theta + rho/2 |x - center|^2 under the cuts (interior-point method; costs in 1,000 M$)
  function minimize(cuts, G, rho, center) {
    const n = G + 2, S = 1000, c = [BUILD[0] / S, BUILD[1] / S, ...Array(G).fill(1)], h = c.map((_, i) => i < 2 ? rho / S : 0);
    if (rho) [0, 1].forEach(i => { c[i] -= rho * center[i] / S; });
    const unit = (i, v) => c.map((_, j) => j === i ? v : 0), A = [], b = [], add = (row, r) => { A.push(row); b.push(r); };
    cuts.forEach(q => { const row = unit(q.g + 2, 1); row[0] = -q.a[0] / S; row[1] = -q.a[1] / S; add(row, q.c / S); });
    c.forEach((_, i) => add(unit(i, 1), 0)); [0, 1].forEach(i => add(unit(i, -1), -TOP[i]));
    const m = A.length, dot = (u, v) => u.reduce((s, e, i) => s + e * v[i], 0), back = y => c.map((_, j) => A.reduce((s, r, i) => s + r[j] * y[i], 0));
    let z = c.map((_, i) => i < 2 ? TOP[i] / 2 : 10), s = A.map((r, i) => Math.max(1, dot(r, z) - b[i])), y = Array(m).fill(0.1);
    for (let it = 0; it < 80; it++) {
      const rp = A.map((r, i) => dot(r, z) - b[i] - s[i]), At = back(y), rd = c.map((v, j) => h[j] * z[j] + v - At[j]), mu = dot(s, y) / m;
      if (mu < 1e-13 && Math.max(...rp.map(Math.abs), ...rd.map(Math.abs)) < 1e-10) break;
      const K = c.map((_, i) => c.map((_, j) => (i === j ? h[i] : 0) + A.reduce((t, r, q) => t + r[i] * r[j] * y[q] / s[q], 0)));
      for (let i = 0; i < n; i++) for (let j = 0; j <= i; j++) {                               // Cholesky factor in the lower half
        let t = K[i][j]; for (let q = 0; q < j; q++) t -= K[i][q] * K[j][q];
        K[i][j] = i === j ? Math.sqrt(Math.max(t, 1e-300)) : t / K[j][j];
      }
      const step = rc => {
        const g = back(rc.map((v, i) => (v - y[i] * rp[i]) / s[i])), d = g.map((v, j) => v - rd[j]);
        for (let i = 0; i < n; i++) { for (let q = 0; q < i; q++) d[i] -= K[i][q] * d[q]; d[i] /= K[i][i]; }
        for (let i = n - 1; i >= 0; i--) { for (let q = i + 1; q < n; q++) d[i] -= K[q][i] * d[q]; d[i] /= K[i][i]; }
        const ds = A.map((r, i) => dot(r, d) + rp[i]), dy = rc.map((v, i) => (v - y[i] * ds[i]) / s[i]);
        const far = (v, dv) => v.reduce((t, e, i) => dv[i] < 0 ? Math.min(t, -e / dv[i]) : t, 1 / 0.995);
        return { d, ds, dy, t: 0.995 * Math.min(far(s, ds), far(y, dy)) };
      };
      const p = step(s.map((v, i) => -v * y[i])), after = s.reduce((t, v, i) => t + (v + p.t * p.ds[i]) * (y[i] + p.t * p.dy[i]), 0) / m;
      const q = step(s.map((v, i) => mu * Math.pow(after / mu, 3) - v * y[i] - p.ds[i] * p.dy[i]));
      z = z.map((v, i) => v + q.t * q.d[i]); s = s.map((v, i) => v + q.t * q.ds[i]); y = y.map((v, i) => v + q.t * q.dy[i]);
    }
    const x = [0, 1].map(i => Math.min(TOP[i], Math.max(0, z[i])));
    return { x, model: S * (BUILD[0] / S * x[0] + BUILD[1] / S * x[1] + z.slice(2).reduce((t, v) => t + v, 0)) };
  }
  // one run: many: twelve cuts a round, or one; rho: the proximal weight, M$/GW^2
  const begin = (many, rho) => ({ many, rho, cuts: [], log: [], next: START, over: false });
  function round(R) {
    const x = R.next, replies = DAYS.map(d => reply(d, x)), before = R.log.length ? R.log[R.log.length - 1].best : Infinity;
    const cost = BUILD[0] * x[0] + BUILD[1] * x[1] + replies.reduce((s, r) => s + r.cost, 0), G = R.many ? DAYS.length : 1;
    if (cost < before) R.center = x;
    const best = Math.min(before, cost), promised = R.promised;
    if (R.many) replies.forEach((r, g) => R.cuts.push({ g, a: r.a, c: r.c }));
    else R.cuts.push({ g: 0, a: [0, 1].map(i => replies.reduce((s, r) => s + r.a[i], 0)), c: replies.reduce((s, r) => s + r.c, 0) });
    const plain = minimize(R.cuts, G, 0), low = plain.model, near = R.rho ? minimize(R.cuts, G, R.rho, R.center) : plain;
    const far = Math.hypot(near.x[0] - R.center[0], near.x[1] - R.center[1]);
    R.over = best - low <= TOL * best; R.next = near.x; R.promised = near.model;
    R.log.push({ x, cost, before, best, low, promised, center: R.center, plain: plain.x, next: near.x, value: R.rho ? near.model + R.rho / 2 * far * far : null });
    return R;
  }
  function run(many, rho, most) { const R = begin(many, rho); while (!R.over && R.log.length < (most || 99)) round(R); return R; }
  // the model of a run at any plan: the building cost and the highest cut of each estimate
  function model(R, x) {
    const top = Array(R.many ? DAYS.length : 1).fill(0);
    R.cuts.forEach(q => { top[q.g] = Math.max(top[q.g], q.c + q.a[0] * x[0] + q.a[1] * x[1]); });
    return BUILD[0] * x[0] + BUILD[1] * x[1] + top.reduce((s, v) => s + v, 0);
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { DAYS, BUILD, GAS, TOP, START, TOL, reply, price, minimize, begin, round, run, model };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, LX = window.LX, RHO = [0, 0.1, 0.3, 1, 3, 10, 30];
  CX.lab("c2-08-faster-benders", function (L) {
    const LEAST = run(true, 0).log.pop().best, PLAIN = [false, true].map(m => run(m, 0).log.length);   // the least cost; rounds without the term
    const val = v => v.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 }), pct = r => (100 * Math.max(0, r.best - r.low) / r.best).toFixed(2) + "%";
    const done = {}, key = R => (R.many ? "day" : "one") + R.rho, worse = R => R.log.filter(r => r.cost > r.before + 1e-6).length;
    const above = r => r.value > LEAST * (1 + TOL), far = i => Math.hypot(R.log[i].x[0] - R.log[i - 1].center[0], R.log[i].x[1] - R.log[i - 1].center[1]);   // a step starts at the best plan
    let R = begin(false, 0);
    const last = () => R.log[R.log.length - 1];

    // the map of all plans: curves of equal cost, the plans that the cuts leave open, the path of the trial plans
    const seen = {}, truth = (x, y) => { const k = x.toFixed(4) + " " + y.toFixed(4); return seen[k] == null ? seen[k] = price([x, y]) : seen[k]; };
    const map = CX.Plane(L.stage, {
      x: [0, TOP[0]], y: [0, TOP[1]], xlabel: "Wind in the Plains, GW", ylabel: "Solar at the Coast, GW", get ratio() { return L.stage.clientWidth < 480 ? 0.82 : 0.495; },
      draw(P) {
        const r = last(), taken = [];
        P.contour(truth, [0.01, 0.03, 0.07, 0.13, 0.2, 0.3, 0.4].map(p => LEAST * (1 + p)), "soft thin", 60);
        P.svg.querySelectorAll(".ln.soft").forEach(e => { e.style.opacity = 0.6; });
        P.region((x, y) => model(R, [x, y]) - r.best, "cx", 60);
        P.line(R.log.map(q => q.x), "ink thin");
        if (!R.over && R.rho) P.line([r.center, r.next], "s3 dash");
        R.log.map((q, i) => [q.x, i]).reverse().forEach(([x, i]) => {          // where a later number stands, the plan is a small dot without a number
          const X = P.px(x[0]), Y = P.py(x[1]), free = !taken.some(p => Math.abs(p[0] - X) < 25 && Math.abs(p[1] - Y) < 14), edge = x[0] > 0.93 * TOP[0], top = x[1] > 0.93 * TOP[1];
          const c = P.dot(x[0], x[1], { r: free ? 4 : 2, cls: "ink", label: free ? String(i + 1) : null, dx: edge ? -7 : 7, dy: top ? 17 : -7, anchor: edge ? "end" : "start" });
          if (free) taken.push([X, Y]); else c.style.stroke = "none";
        });
        P.dot(r.center[0], r.center[1], { r: 6, cls: "s1" });
        if (R.over) return;
        P.dot(r.plain[0], r.plain[1], { r: 6, cls: "cx ring" }); if (R.rho) P.dot(r.next[0], r.next[1], { r: 6, cls: "s3 ring" });
      }
    });
    LX.H("p", { class: "lx-hint", style: "margin:-6px 0 0", text: "Curves: equal true cost. Shaded: plans left open by the cuts. Rings: next plan, lowest point of the model." }, L.stage);
    // both bounds and the value of the proximal master, round by round
    const bounds = CX.Plane(L.stage, {
      x: [1, 12], y: [6200, 8700], xlabel: "Round", ylabel: "M$ a year", get ratio() { return L.stage.clientWidth < 480 ? 0.62 : 0.27; },
      draw(P) {
        const row = f => R.log.map((r, i) => [i + 1, f(r)]).filter(p => p[1] != null), one = (f, cls) => { P.line(row(f), cls); if (R.log.length < 16) row(f).filter(p => p[1] <= P.y[1]).forEach(p => P.dot(p[0], p[1], { r: 3.5, cls })); };
        P.line([[P.x[0], LEAST], [P.x[1], LEAST]], "ink dash thin"); P.text(P.x[1], LEAST, P.small ? "least cost" : "least cost, unknown to the method", { dx: -4, dy: -7, anchor: "end" });
        one(r => r.low, "cx"); one(r => r.value, "s3"); one(r => r.best, "s1");
      }
    });

    L.reads({ best: ["Best plan", "s1"], low: ["Lower bound", "cx"], value: ["Proximal master", "s3"], gap: "Gap" });
    const kind = L.choice("Cuts in a round", [["one", "One, the sum"], ["day", "One a day"]], () => steps.reset(), "one");
    const weight = L.slider({ label: "Weight ρ, M$/GW²", min: 0, max: RHO.length - 1, step: 1, value: 0, color: "var(--cx-s3)", fmt: i => String(RHO[i]), onChange: () => steps.reset() });
    const steps = L.steps({ next: "Next round", run: "To the end", every: 700, step: () => { round(R); tasks(); paint(); return !R.over; },
      reset: () => { R = begin(kind.value === "day", RHO[weight.val()]); round(R); tasks(); paint(); } });
    const book = L.table(L.side);
    L.goals([["zero", "Finish a run of each kind with ρ = 0. Which one has more plans without improvement?"],
      ["half", "One cut a round: find a ρ that closes the gap in at most half as many rounds as ρ = 0."],
      ["slow", "Find a ρ with which a run takes longer than with ρ = 0. How long are its steps?"],
      ["above", "Find a round in which the value of the proximal master lies above the least cost."]]);
    function tasks() {
      const n = R.log.length; if (above(last())) L.win("above");
      if (!R.over) return;
      done[key(R)] = [n, worse(R)];
      if (done.one0 && done.day0) L.win("zero");
      if (!R.many && R.rho && n <= PLAIN[0] / 2) L.win("half");
      if (n > PLAIN[+R.many]) L.win("slow");
    }

    // what the last round means
    function meaning() {
      const r = last(), n = R.log.length, w = worse(R), bad = r.cost > r.before + 1e-6;
      if (R.over) {
        const mean = R.log.slice(1).reduce((t, _, i) => t + far(i + 1), 0) / (n - 1);
        return "After " + n + " rounds the bounds are within 0.1%. " + (w ? ["One plan was", "Two plans were", "Three plans were", "Four plans were", "Five plans were"][w - 1] + " no improvement." : "Every plan was an improvement.") + " On average a plan lay " + mean.toFixed(1) + " GW from the best one before it.";
      }
      if (n === 1) return "Plan 1 costs " + val(r.cost) + " M$ a year. " + (R.many ? "Each of the twelve days returned a cut of its own." : "The cuts of the twelve days are added up to one.") + " The next plan is " + (R.rho ? "a step from here." : "where the model is lowest.");
      return "Plan " + n + " lies " + far(n - 1).toFixed(1) + " GW from the best one before it. The model promised " + val(r.promised) + " M$. The plan costs " + val(r.cost) + (bad ? ", no improvement." : ", the best so far.") + (above(r) ? " The value of the proximal master is above the least cost." : "");
    }
    function paint() {
      const r = last(), n = R.log.length, small = L.stage.clientWidth < 480;
      L.read("best", val(r.best) + " M$"); L.read("low", val(r.low) + " M$"); L.read("value", r.value == null ? "none" : val(r.value) + " M$", above(r) ? "no" : ""); L.read("gap", pct(r), R.over ? "ok" : "");
      book.set({ caption: "Rounds (plans without improvement)", head: ["ρ", "One, the sum", "One a day"], rows: RHO.map(q => [String(q), ...["one", "day"].map(k => {
        const d = done[k + q], now = k + q === key(R); return { t: d ? d[0] + " (" + d[1] + ")" : now ? "round " + n : "", nr: true, cls: now ? "on" : "" };
      })]) });
      book.el.querySelector("caption").style.textAlign = "left";
      L.say(meaning(), R.over ? "ok" : ""); bounds.x = [1, n <= 12 ? 12 : 10 * Math.ceil(n / 10)];
      map.aria("Map of all plans, wind from 0 to 60 and solar from 0 to 30 gigawatts, with curves of equal cost. Trial plans so far: " + R.log.map(q => q.x[0].toFixed(1) + " and " + q.x[1].toFixed(1)).join("; ") + ".");
      bounds.aria("After round " + n + ": lower bound " + val(r.low) + ", best plan " + val(r.best) + (r.value ? ", value of the proximal master " + val(r.value) : "") + " million dollars a year. Least cost " + val(LEAST) + ".");
      map.render(); bounds.render();
    }
    steps.reset();
    L.demo(st => {
      const set = (k, i, n) => { kind.set(k, true); weight.set(i); steps.reset(); for (let j = 1; j < n; j++) if (!steps.step()) break; return true; };
      if (st === "start") return set("one", 0, 1);
      if (st === "mid") return set("one", 0, 4);
      if (st === "end") return set("one", 0, 99);
      if (st === "good") return set("one", 4, 99);
      if (st === "step") return set("one", 4, 2);
      if (st === "large") return set("one", 6, 99);
      if (st === "day") return set("day", 0, 99);
      if (st === "above") return set("day", 4, 1);
    });
  });
})();
