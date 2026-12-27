/* 07-duality.js — the lab of the duality session: one multiplier for each limit of the plant. The weighted sum of the limits is a
   single line in the plane of the two sales. While no multiplier is negative, the whole region lies on its lower side; when the sum
   also counts every sale with at least what it earns, its right-hand side is a bound on the earnings of every feasible plan. The
   reader lowers the bound with the sliders and raises the earnings by dragging a plan. The strip below the plane shows what is still
   open between the two, split as in the proof of weak duality: unused limits, and sales that the sum counts too high.
   Pure model (Node: _tests/courses/test_c1-07-duality.js): GAIN, limits, sum, slack, earns, gap, judge. */
(function () {
  "use strict";
  const GAIN = [30, 40], TURBINES = [100, 110];
  const LIMITS = [{ name: "turbine", short: "turbine", a: [1, 1], b: TURBINES[0], cls: "s2" }, { name: "export line", short: "export", a: [1, 0], b: 70, cls: "s3" }, { name: "cooling", short: "cooling", a: [1, 2], b: 160, cls: "s4" }];
  const limits = turbine => LIMITS.map((l, i) => i ? l : Object.assign({}, l, { b: turbine }));
  const dot = (u, v) => u.reduce((s, q, i) => s + q * v[i], 0);
  // the sum of the limits, each times its multiplier: a x <= b
  const sum = (lim, y) => ({ a: [0, 1].map(j => dot(y, lim.map(l => l.a[j]))), b: dot(y, lim.map(l => l.b)) });
  const slack = (lim, x) => lim.map(l => l.b - dot(l.a, x)), earns = x => dot(GAIN, x);
  // b y - c x as the two sums of products: unused limits times multipliers, and excess coefficients times sales
  const gap = (lim, y, x) => ({ unused: dot(y, slack(lim, x)), excess: dot(sum(lim, y).a.map((a, j) => a - GAIN[j]), x) });
  function judge(lim, y, x) {
    const s = sum(lim, y), negative = lim.filter((l, i) => y[i] < 0), low = [0, 1].filter(j => s.a[j] < GAIN[j]);
    const broken = lim.filter((l, i) => slack(lim, x)[i] < 0), below = x.some(v => v < 0), feasible = !broken.length && !below;
    return { negative, low, broken, below, feasible, proves: !negative.length && !low.length, refuted: !!negative.length && !low.length && feasible && earns(x) > s.b };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { GAIN, TURBINES, limits, sum, slack, earns, gap, judge };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, fmt = CX.fmt, X = ["x\u2081", "x\u2082"], BUYER = ["the grid", "the factory"], END = 5000;
  const and = a => a.length > 1 ? a.slice(0, -1).join(", ") + " and " + a[a.length - 1] : a[0], signed = v => (v < 0 ? " \u2212 " : " + ") + fmt(Math.abs(v));
  const money = v => (v < 0 ? "\u2212$" : "$") + fmt(Math.abs(v)), those = l => "the " + and(l.map(q => q.short)) + (l.length > 1 ? " limits" : " limit");
  CX.lab("c1-07-duality", function (L) {
    let lim = limits(TURBINES[0]), y = [40, 0, 0], plan = [20, 30];

    // ---- the plane: the region, the three limits, their weighted sum, and the plan with all plans that earn the same
    const plane = CX.Plane(L.stage, {
      x: [-8, 172], y: [-8, 112], xlabel: "Sold to the grid, x\u2081, MW", ylabel: "Sold to the factory, x\u2082, MW", equal: true,
      draw(P) {
        const s = sum(lim, y), J = judge(lim, y, plan), tag = (i, x, yy, dx, dy) => P.text(x, yy, lim[i].name, { dx, dy });
        P.half([[-1, 0, 0], [0, -1, 0]].concat(lim.map(l => [l.a[0], l.a[1], l.b])), "paper");
        P.wall(1, 0, 0, "soft"); P.wall(0, 1, 0, "soft"); P.wall(GAIN[0], GAIN[1], earns(plan), "soft dash");
        lim.forEach((l, i) => P.wall(l.a[0], l.a[1], l.b, l.cls + (y[i] ? " thick" : "")));
        if (s.a.some(Boolean)) P.wall(s.a[0], s.a[1], s.b, (J.negative.length ? "bad" : "cx") + " thick" + (J.low.length ? " dash" : ""));
        tag(0, lim[0].b - 92, 92, 4, -2); tag(1, 70, 107, 7, 4); tag(2, 126, 17, 6, -8);
        const east = plan[0] > 130; P.dot(plan[0], plan[1], { r: 8, cls: !J.feasible ? "bad" : J.proves && s.b === earns(plan) ? "good" : "ink", label: "plan", dx: east ? -12 : 12, anchor: east ? "end" : "start" });
      }
    });

    // ---- the strip: earnings of the plan, the bound, and what is still open between them
    const strip = CX.Plane(L.stage, {
      x: [0, END], y: [0, 1], ratio: 0.3, max: 92, ticks: false, margin: { l: 14, r: 14, t: 4, b: 4 },
      draw(S) {
        const s = sum(lim, y), J = judge(lim, y, plan), v = earns(plan), g = gap(lim, y, plan), at = q => Math.max(0, Math.min(END, q)), h = 0.42, tags = [];
        const bar = (a, b, cls) => at(b) > at(a) && S.poly([[at(a), h - 0.07], [at(b), h - 0.07], [at(b), h + 0.07], [at(a), h + 0.07]], cls + " solid");
        S.line([[0, h], [END, h]], "soft"); for (let t = 0; t <= END; t += S.small ? 2000 : 1000) S.text(t, h, fmt(t), { dy: 25, anchor: t ? t < END ? "middle" : "end" : "start", cls: "soft" });
        if (J.proves && J.feasible) { bar(v, v + g.unused, "s1"); bar(v + g.unused, s.b, "s5"); }
        // a value with its label above it; a value beyond the end of the strip is an arrow
        const mark = (q, text, cls, tone, draw) => { if (q > END) S.arrow([0.94 * END, h], [0.06 * END, 0], cls); else draw(); const e = S.text(at(q), h, text, { dy: -24, anchor: "middle", cls: tone }); tags.push({ e, q, w: e.getComputedTextLength() / 2, x: S.px(at(q)) }); };
        if (!J.low.length) mark(s.b, (J.proves ? "bound " : "no bound ") + fmt(s.b), J.proves ? "cx" : "bad", J.proves ? "ink" : "bad", () => S.line([[s.b, h - 0.13], [s.b, h + 0.2]], (J.proves ? "cx" : "bad") + " thick"));
        mark(v, "plan " + fmt(v), J.feasible ? "ink" : "bad", "ink", () => S.dot(at(v), h, { r: 7, cls: J.feasible ? "ink" : "bad" }));
        tags.sort((a, b) => a.q - b.q); const inside = t => { t.x = Math.max(t.w + 14, Math.min(S.w - t.w - 14, t.x)); }; tags.forEach(inside);
        if (tags[1]) { const [a, b] = tags, d = a.w + b.w + 12 - (b.x - a.x); if (d > 0) { b.x += d / 2; inside(b); a.x = b.x - a.w - b.w - 12; } }
        tags.forEach(t => t.e.setAttribute("x", t.x));
      }
    });

    L.reads({ sum: ["Sum of the limits", "cx"], bound: "Bound, $/h", earns: "Earnings of the plan, $/h", unused: ["Gap from unused limits", "s1"], excess: ["Gap from sales counted high", "s5"] });
    function tell() {
      const s = sum(lim, y), J = judge(lim, y, plan), v = money(earns(plan)), b = money(s.b), many = J.negative.length > 1, j = J.low[0];
      if (J.refuted) return ["This feasible plan earns " + v + ", more than " + b + ". So the sum is no bound: the negative multiplier" + (many ? "s have" : " has") + " reversed " + those(J.negative) + ".", "no"];
      if (J.negative.length) return [(many ? "Negative multipliers reverse " : "A negative multiplier reverses ") + those(J.negative) + ", from \u201cat most\u201d to \u201cat least\u201d. The sum no longer follows from the limits and proves nothing.", "no"];
      if (J.low.length) return ["The sum counts a megawatt sold to " + BUYER[j] + " at " + fmt(s.a[j]) + ", less than the " + money(GAIN[j]) + " that it earns. So it does not bound the earnings yet.", "no"];
      if (!J.feasible) return ["No feasible plan earns more than " + b + ". This plan earns " + v + ", but it is not feasible: it breaks " + and((J.broken.length ? [those(J.broken)] : []).concat(J.below ? ["the condition x\u00a0\u2265\u00a00"] : [])) + ".", "no"];
      if (s.b === earns(plan)) return ["The plan earns " + v + ", and the sum proves that no feasible plan earns more. So the plan is optimal, and no multipliers prove a smaller bound.", "ok"];
      return ["No feasible plan earns more than " + b + ", and this one earns " + v + ". The optimal value lies between the two."];
    }
    function paint() {
      const s = sum(lim, y), J = judge(lim, y, plan), g = gap(lim, y, plan), t = tell(), open = J.proves && J.feasible;
      L.say(t[0], t[1]); L.read("sum", fmt(s.a[0]) + X[0] + signed(s.a[1]) + X[1] + " \u2264 " + fmt(s.b), J.negative.length ? "no" : "");
      L.read("bound", J.proves ? fmt(s.b) : "none", J.proves ? "" : "no"); L.read("earns", fmt(earns(plan)) + (J.feasible ? "" : ", not feasible"), J.feasible ? "" : "no");
      L.read("unused", open ? fmt(g.unused) : "\u2013"); L.read("excess", open ? fmt(g.excess) : "\u2013");
      if (lim[0].b === TURBINES[0]) { if (J.proves && s.b <= 3800) L.win("a"); if (open && s.b === earns(plan)) L.win("b"); if (J.refuted) L.win("c"); } else if (open && s.b === earns(plan)) L.win("d");
      plane.aria("The plane of the two sales. The plan is at (" + plan.map(fmt).join(", ") + ") and earns " + money(earns(plan)) + ". Arrow keys move it."); strip.aria("Earnings of the plan: " + money(earns(plan)) + ". " + (J.proves ? "Bound: " + money(s.b) + "." : "No bound."));
      plane.render(); strip.render();
    }
    const sliders = LIMITS.map((l, i) => L.slider({ label: "Multiplier, " + l.name, min: -10, max: 50, step: 1, value: y[i], color: "var(--cx-" + l.cls + ")", fmt: v => CX.fmt(v), onChange: v => { y[i] = v; paint(); } }));
    const size = L.choice("Turbine", TURBINES.map(b => [b, b + " MW"]), b => { lim = limits(b); paint(); });
    plane.drag({ at: () => plan, set: (a, b, key) => { plan = key ? [a, b] : [Math.round(a), Math.round(b)]; paint(); }, step: 5 });
    L.goals([["a", "Prove that no feasible plan earns more than $3,800."],
      ["b", "Close the gap: find multipliers and a plan with the same value."],
      ["c", "Make one multiplier negative and let the sum still count 30 or more for x<sub>1</sub> and 40 or more for x<sub>2</sub>. Which feasible plan refutes the supposed bound?"],
      ["d", "Choose the turbine of " + TURBINES[1] + " MW and keep the multipliers of the second task. What do they prove now, and which plan earns it?"]]);
    paint();
    L.demo(st => {
      const to = { mid: [100, [30, 0, 5], [50, 50]], proof: [100, [20, 0, 10], [40, 60]], wrong: [100, [40, -10, 0], [40, 60]], low: [100, [0, 0, 20], [20, 30]], outside: [100, [30, 0, 5], [60, 70]], larger: [110, [20, 0, 10], [40, 60]], start: [100, [40, 0, 0], [20, 30]] }[st];
      if (!to) return false; size.set(to[0], true); lim = limits(to[0]); y = to[1].slice(); sliders.forEach((q, i) => q.set(y[i])); plan = to[2].slice(); paint(); return true;
    });
  });
})();
