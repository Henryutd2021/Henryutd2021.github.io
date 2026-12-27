/* 22-adaptive-robust.js — the lab of the session on two-stage robust optimization: a planner against an adversary in two regions.
   Capacity costs 11 and 10 dollars per megawatt, a missing megawatt 30. The regions need 50 and 40 MW; one of them may come in high,
   by 40 or by 30 MW, never both. A tie-line carries up to L megawatts either way, and its flow is chosen after the case is known.
   First drawing: the plane of plans, with the plans that serve every case on the list. Second: the operation in the case that is played.
   Below them the two bounds: what the cheapest plan for the list costs, and the lowest cost of a plan in its own worst case.
   Missing load in a case: max(0, d1 - x1 - L, d2 - x2 - L, d1 + d2 - x1 - x2), one number for each extreme point of the dual.
   Pure model (Node: _tests/courses/test_c2-22-adaptive-robust.js): needs, missing, operate, worst, plan, build, CASES. */
(function () {
  "use strict";
  const BASE = [50, 40], RISE = [40, 30], PRICE = [11, 10], MISS = 30;
  const CASES = [{ z: [0, 0], name: "no rise" }, { z: [1, 0], name: "region 1 high" }, { z: [0, 1], name: "region 2 high" }];
  const needs = c => BASE.map((b, i) => b + RISE[i] * CASES[c].z[i]), build = x => PRICE[0] * x[0] + PRICE[1] * x[1];
  const gap = (x, d, L) => Math.max(d[0] - x[0] - L, d[1] - x[1] - L, d[0] + d[1] - x[0] - x[1]), missing = (x, c, L) => Math.max(0, gap(x, needs(c), L));
  // the operation in a case: flow into region 1 (negative: into region 2) and the missing load of both regions
  function operate(x, c, L) {
    const e = needs(c).map((d, i) => d - x[i]), into = i => Math.min(L, Math.max(0, e[i]), Math.max(0, -e[1 - i])), f = into(0) - into(1);
    return { f, miss: [Math.max(0, e[0] - f), Math.max(0, e[1] + f)] };
  }
  const worst = (x, L) => [0, 1, 2].reduce((a, c) => missing(x, c, L) > missing(x, a, L) + 1e-9 ? c : a, 0);
  // the cheapest plan for the cases on the list. A missing megawatt costs more than one megawatt in both regions, so none is missing.
  function plan(list, L) {
    const most = f => Math.max(0, ...list.map(c => f(needs(c)))), x1 = most(d => d[0] - L);
    return [x1, Math.max(most(d => d[1] - L), most(d => d[0] + d[1]) - x1)];
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { BASE, RISE, PRICE, MISS, CASES, needs, missing, operate, worst, plan, build };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, H = LX.H, TOP = 110, same = (a, b) => Math.abs(a - b) < 0.5;
  const mw = v => String(Math.round(10 * v) / 10), usd = v => "$" + CX.fmt(Math.round(v)), are = v => mw(v) === "1" ? "is" : "are";
  CX.lab("c2-22-adaptive-robust", function (L) {
    let x = [90, 40], T = 10, list = [], played = -1, zones = false, log = [];           // played -1: the worst case of the plan
    const now = () => played < 0 ? worst(x, T) : played, cost = c => build(x) + MISS * missing(x, c, T), own = () => cost(worst(x, T));
    const low = () => build(plan(list, T)), up = () => Math.min(own(), ...log.map(r => r.up));
    const flat = () => L.stage.clientWidth < 614 ? 0.8 : 0.72;
    L.stage.style.gridTemplateColumns = "repeat(auto-fit, minmax(min(100%, 300px), 1fr))";

    const plans = CX.Plane(L.stage, {
      x: [0, TOP], y: [0, TOP], xlabel: "Capacity in region 1, MW", ylabel: "Capacity in region 2, MW", max: 340, get ratio() { return flat(); },
      draw(P) {
        const g = (u, v, c) => gap([u, v], needs(c), T), corner = (a, b) => { if (x[0] > 66 && x[1] > 80) return; P.text(TOP, TOP, a, { dx: -6, dy: 17, anchor: "end" }); P.text(TOP, TOP, b, { dx: -6, dy: 34, anchor: "end" }); };
        if (zones) {
          P.region((u, v) => Math.max(-g(u, v, 1), g(u, v, 2) - g(u, v, 1)), "s2"); P.region((u, v) => Math.max(-g(u, v, 2), g(u, v, 1) - g(u, v, 2)), "s1");
          P.text(3, 4, "region 1 high is worst", { dy: -3, cls: "s2" }); P.text(TOP, 4, "region 2 high", { dx: -6, dy: -20, anchor: "end", cls: "s1" }); P.text(TOP, 4, "is worst", { dx: -6, dy: -3, anchor: "end", cls: "s1" });
        }
        if (list.length) {
          const a = plan(list, T), sum = Math.max(...list.map(c => needs(c)[0] + needs(c)[1])), y = Math.max(0, ...list.map(c => needs(c)[1] - T));
          if (!zones) P.half([[-1, 0, -a[0]], [0, -1, -y], [-1, -1, -sum]], "cx");
          P.line([[a[0], TOP], [a[0], sum - a[0]], [Math.max(a[0], sum - y), y], [TOP, y]], "cx");
        }
        if (zones) corner("no case", "does harm"); else if (list.length) corner("serves every", "listed case");
        log.forEach(r => { if (!same(r.x[0], x[0]) || !same(r.x[1], x[1])) P.dot(r.x[0], r.x[1], { r: 4, cls: "soft" }); });
        P.dot(x[0], x[1], { r: 8 }); P.text(x[0], x[1], mw(x[0]) + ", " + mw(x[1]), { dy: x[1] > 96 ? 26 : -14, anchor: x[0] < 14 ? "start" : x[0] > 96 ? "end" : "middle", cls: "ink b" });
      }
    });
    plans.drag({ at: () => x, step: [5, 5], set: (u, v) => { x = [Math.round(u), Math.round(v)]; paint(); } });

    const map = CX.Plane(L.stage, {
      x: [0, 10], y: [0, 136], ticks: false, max: 340, margin: { l: 10, r: 10, b: 46 }, get ratio() { return flat(); },
      draw(P) {
        const c = now(), d = needs(c), o = operate(x, c, T);
        P.line([[0, 0], [10, 0]], "soft thin");
        [0, 1].forEach(i => {
          const a = 0.35 + 5.7 * i, inn = Math.max(0, i ? -o.f : o.f), out = Math.max(0, i ? o.f : -o.f), home = d[i] - inn - o.miss[i], high = CASES[c].z[i];
          const box = (s, y0, y1, cls) => { if (y1 > y0 + 1e-9) P.poly([[a + s, y0], [a + s + 1.6, y0], [a + s + 1.6, y1], [a + s, y1]], cls); }, rim = (s, y0, y1, cls) => P.line([[a + s, y0], [a + s, y1], [a + s + 1.6, y1], [a + s + 1.6, y0]], cls);
          const say = (s, v, word, cls) => { P.text(a + s + 0.8, v, word, { dy: -21, anchor: "middle", cls: "soft" }); P.text(a + s + 0.8, v, mw(v), { dy: -5, anchor: "middle", cls }); };
          box(0, 0, home, "cx solid"); box(0, home, home + out, "s1 solid"); rim(0, 0, x[i], "ink thin"); say(0, x[i], "built", "ink");
          box(1.9, 0, home, "cx solid"); box(1.9, home, home + inn, "s1 solid"); rim(1.9, 0, home + inn, "ink thin"); say(1.9, d[i], "needs", high ? "ink b" : "ink");
          if (o.miss[i] > 0.05) { box(1.9, home + inn, d[i], "bad"); rim(1.9, home + inn, d[i], "bad dash"); P.text(a + 1.75, 0, mw(o.miss[i]) + " MW missing", { dy: 37, anchor: "middle", cls: "bad" }); }
          P.text(a + 1.75, 0, "Region " + (i + 1) + (high ? " high" : ""), { dy: 18, anchor: "middle", cls: high ? "ink b" : "ink" });
        });
        if (o.f) { P.arrow([o.f > 0 ? 5.85 : 4.05, 12], [o.f > 0 ? -1.8 : 1.8, 0], "s1"); P.text(4.95, 12, mw(Math.abs(o.f)) + " MW", { dy: -10, anchor: "middle" }); }
      }
    });

    const line = CX.Plane(L.stage, {
      x: [0, 4000], y: [0, 1], ticks: false, margin: { l: 16, r: 24, t: 28, b: 24 }, get ratio() { return 76 / L.stage.clientWidth; },
      draw(P) {
        const a = low(), b = up(), met = same(a, b), far = b > 3200, above = (v, t, o) => P.text(v, 1, t, Object.assign({ dy: -9 }, o));
        P.line([[0, 0.5], [4000, 0.5]], "soft thin"); for (let v = 0; v <= 4000; v += 1000) P.text(v, 0, CX.fmt(v), { dy: 18, anchor: "middle", cls: "soft" });
        P.line([[a, 0.5], [b, 0.5]], "cx thick"); if (own() > b + 0.5) P.dot(own(), 0.5, { cls: "ring soft", r: 5 });
        P.dot(a, 0.5, { cls: "cx", r: 7 }); P.dot(b, 0.5, { cls: "bad", r: met ? 4 : 7 });
        if (met) return above(a, "both bounds " + usd(a), { anchor: "middle" });
        above(a, (P.small ? "" : "lower bound ") + usd(a), a < 700 ? { anchor: "start", dx: -6 } : { anchor: "end", dx: 4 }); above(b, usd(b) + (P.small ? "" : " upper bound"), far ? { anchor: "end", dx: 10 } : { anchor: "start", dx: -4 });
      }
    });
    line.el.style.gridColumn = "1 / -1";
    const table = L.table(); table.el.style.gridColumn = "1 / -1";

    L.reads({ cap: "Capacity, $", harm: ["Missing load in this case, $", "bad"], sum: "Cost in this case, $" });
    const ctl = L.side.querySelector(".cxl-ctl"), form = H("div", { class: "cx-try", style: "margin:0" }, ctl); H("span", { text: "Plan, MW" }, form);
    const field = [0, 1].map(i => {
      const f = H("input", { type: "number", min: 0, max: TOP, step: "any", inputmode: "decimal", autocomplete: "off", "aria-label": "Capacity in region " + (i + 1) + ", MW", style: "width:5.6em;min-height:38px" }, form);
      f.addEventListener("input", () => { const v = parseFloat(f.value); if (isFinite(v) && v >= 0) { x[i] = Math.min(TOP, Math.round(10 * v) / 10); paint(true); } });
      f.addEventListener("change", () => paint()); f.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); f.blur(); } }); return f;
    });
    const who = L.choice("Case that is played", [[-1, "the worst for this plan"]].concat(CASES.map((c, i) => [i, c.name])), v => { played = v; paint(); }, -1);
    const tie = L.slider({ label: "Limit of the tie-line", min: 0, max: 30, step: 1, value: T, unit: "MW", onChange: v => { T = v; log = []; paint(); } });
    const free = () => { played = -1; who.set(-1, true); };
    L.button("Put this case on the list", () => { if (!list.includes(now())) list = list.concat(now()).sort(); paint(); }, true);
    L.button("Cheapest plan for the list", () => { x = plan(list, T); free(); keep(names(list)); }, true);
    L.button("Record this plan", () => keep("own plan")); L.button("Start again", () => { list = []; log = []; x = [90, 40]; free(); paint(); });
    const tint = L.check("Color every plan by its worst case", v => { zones = v; paint(); }, false);

    const names = l => l.length ? l.map(c => CASES[c].name).join(", ") : "no case", row = by => ({ x: x.slice(), by, low: low(), c: worst(x, T), up: own() });
    function keep(by) { log = log.concat(row(by)).slice(-5); paint(); }
    function words() {
      const c = now(), w = worst(x, T), m = missing(x, c, T), most = missing(x, w, T), o = operate(x, c, T), i = o.miss[0] > o.miss[1] ? 0 : 1;
      const spare = Math.max(0, x[1 - i] - needs(c)[1 - i]), idle = spare > T + 0.05 ? ", although region " + (2 - i) + " has " + mw(spare) + " MW to spare" : "";
      if (same(low(), own())) return ["The bounds meet: this plan costs " + usd(own()) + " in every case, and no plan can promise less.", "ok"];
      if (most < 0.05) return ["No case does harm to this plan. It costs its capacity, " + usd(build(x)) + ". The cheapest plan for the list costs " + usd(low()) + "."];
      if (m < 0.05) return ["This case does no harm to the plan. Another case does."];
      if (m < most - 0.05) return ["In this case " + mw(m) + " MW " + are(m) + " missing. Another case does more harm."];
      return ["The worst case of this plan is " + CASES[c].name + ": " + mw(m) + " MW " + are(m) + " missing" + idle + "." + (list.includes(c) ? " It is on the list, so the cheapest plan for the list serves it." : ""), "no"];
    }
    function paint(typing) {
      const c = now(), m = missing(x, c, T);
      if (!typing) field.forEach((f, i) => { f.value = mw(x[i]); });
      L.read("cap", Math.round(build(x))); L.read("harm", Math.round(MISS * m), m > 0.05 ? "no" : "ok"); L.read("sum", Math.round(cost(c))); L.say(...words());
      table.set({ caption: list.length ? "Cases on the list: " + names(list) : "No case is on the list yet.", head: ["Plan, MW", "Planned for", "Lower bound, $", "Its worst case", "Cost then, $"],
        rows: (log.length ? log : [row("own plan")]).map(r => [mw(r.x[0]) + ",\u00a0" + mw(r.x[1]), r.by, Math.round(r.low), same(r.up, build(r.x)) ? "none does harm" : CASES[r.c].name, { t: Math.round(r.up), cls: same(r.low, r.up) ? "on" : "" }]) }); table.el.querySelector("caption").style.textAlign = "left";
      plans.aria("Plan of " + mw(x[0]) + " and " + mw(x[1]) + " megawatts. On the list: " + names(list) + ". Arrow keys change the plan.");
      map.aria("Operation with " + CASES[c].name + ": " + mw(m) + (mw(m) === "1" ? " megawatt is" : " megawatts are") + " missing, " + mw(Math.abs(operate(x, c, T).f)) + " cross the tie-line."); line.aria("Lower bound " + usd(low()) + ", upper bound " + usd(up()) + ".");
      plans.render(); map.render(); line.render();
      if (T === 10 && !list.length && own() < 1500.5) L.win("own");
      if (T === 10 && list.join() === "1" && same(x[0], 80) && same(x[1], 50) && c === 2) L.win("one");
      if (T === 10 && list.length && same(low(), own())) L.win("meet");
      if (T === 15 && list.length === 1 && same(low(), own())) L.win("line");
    }
    L.goals([["own", "Find a plan of your own that costs at most $1,500 in its worst case."],
      ["one", "Which single case makes the planner spend most? Put it on the list, plan for it, and find the case that hurts this plan."],
      ["meet", "Make the two bounds meet. How many cases does the list need?"],
      ["line", "Find the smallest limit of the tie-line for which one case on the list is enough."]]);
    paint();
    L.demo(st => {
      const put = (p, l, c, t, z, steps) => { T = t; tie.set(t); log = (steps || []).map(s => { list = s; x = plan(s, t); return row(names(s)); }); x = p.slice(); list = l; played = c; zones = z; tint.set(z, true); who.set(c, true); paint(); return true; };
      if (st === "start") return put([90, 40], [], -1, 10, false);
      if (st === "mid") return put([80, 50], [1], -1, 10, true, [[], [1]]);
      if (st === "one") return put([80, 50], [1], -1, 10, false, [[], [1]]);
      if (st === "met") return put([80, 60], [1, 2], 1, 10, false, [[], [1], [1, 2]]);
      if (st === "zero") return put([0, 0], [], -1, 10, false, [[]]);
      if (st === "long") return put([75, 55], [1], 2, 15, false, [[], [1]]);
      if (st === "safe") return put([110, 110], [1, 2], 0, 30, true);
      if (st === "none") return put([0, 110], [0], 1, 0, true, [[0]]);
    });
  });
})();
