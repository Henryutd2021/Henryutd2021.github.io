/* 09-tight-formulations.js — the lab of the session on tight formulations: four small models, each drawn in its own plane.
   Thick lines: the solutions that the model must keep. Shaded: the relaxation that the chosen M (or range of x) leaves. A dot on
   each marks its best point. A fractional point is split by its binary into two parts; if both lie on the thick lines, the point is
   an average of solutions, and no constraint can remove it without removing one of them.
     store    one hour, 1 MW, 90% each way, must end as full as it began; x charging, y discharging
     site     load 4 MW, sun up to 6 MW, connection 10 MW, buys at 30 and sells at 50 $/MWh; x buying, y selling
     unit     1,000 $ when on, 20 $/MWh, 40 to 100 MW; load 70 MW, the rest is bought at 50 $/MWh; x = u, y = output
     product  revenue w = x y with y = 3 - 1.5 x (100 MW, 10 $/MWh, 1,000 $ an hour); x output, y revenue
   Pure model (Node: _tests/courses/test_c2-09-tight-formulations.js): best, store, site, unit, product, split, covered, curve. */
(function () {
  "use strict";
  const LOSS = 0.81;                                             // 0.9 in, 0.9 out: what comes back of one MWh
  const MS = [0.6, 0.8, 1, 1.2, 1.4, 1.6, 1.8, 2, 5, 10], MU = [50, 60, 70, 80, 90, 100, 150, 200, 500, 1000];   // the values of M on offer
  // the corner of {p: a p[0] + b p[1] <= c for all rows} with the largest value of obj; null if there is none
  function best(rows, obj) {
    let top = null;
    rows.forEach((r, i) => rows.slice(i + 1).forEach(s => {
      const d = r[0] * s[1] - r[1] * s[0]; if (Math.abs(d) < 1e-12) return;
      const p = [(r[2] * s[1] - r[1] * s[2]) / d, (r[0] * s[2] - r[2] * s[0]) / d];
      if (rows.some(q => q[0] * p[0] + q[1] * p[1] > q[2] + 1e-9)) return;
      const v = obj[0] * p[0] + obj[1] * p[1]; if (!top || v > top.v + 1e-10) top = { p: p.map(x => Math.abs(x) < 1e-12 ? 0 : x), v };
    }));
    return top;
  }
  const PLUS = [[-1, 0, 0], [0, -1, 0]];                         // both variables are nonnegative
  // each model: rows (the relaxation), extra (rows that hold with it but are drawn as a line), its best point, the best plan
  function store(price, M) {
    const rows = PLUS.concat([[1, 0, 1], [0, 1, 1], [1 / M, 1 / M, 1]]), extra = [[LOSS, -1, 0], [-LOSS, 1, 0]];
    const t = best(rows.concat(extra), [-price, price]);
    return { rows, p: price ? t.p : [0, 0], value: price ? Math.max(0, t.v) : 0, plan: 0, at: [0, 0], M: [M, M] };
  }
  function site(Mb, Ms) {
    const rows = PLUS.concat([[1 / Mb, 1 / Ms, 1], [-1, 1, 2], [1, -1, 4], [1, 0, 10], [0, 1, 10]]), t = best(rows, [-30, 50]);
    return { rows, p: t.p, value: t.v, plan: 100, at: [0, 2], M: [Mb, Ms] };
  }
  function unit(M) {
    const rows = PLUS.concat([[1, 0, 1], [40, -1, 0], [-M, 1, 0], [0, 1, 70]]), t = best(rows, [-1000, 30]);
    return { rows, p: t.p, value: 3500 - t.v, plan: 2400, at: [1, 70], M: [M] };
  }
  const curve = x => x * (3 - 1.5 * x);
  function product(a, b) {                                       // the four McCormick inequalities with y = 3 - 1.5 x put in
    const lo = 3 - 1.5 * b, hi = 3 - 1.5 * a, low = (u, v) => [v - 1.5 * u, -1, u * v - 3 * u], up = (u, v) => [1.5 * u - v, 1, 3 * u - u * v];
    const rows = [[-1, 0, -a], [1, 0, b], low(a, lo), low(b, hi), up(b, lo), up(a, hi)], t = best(rows, [1e-7 * (2 - a - b), 1]);
    return { rows, p: t.p, value: t.p[1], plan: 1.5, at: [1, 1.5] };
  }
  // the two parts of a point between the axes, for limits M: the point is an average of (r[0], 0) and (0, r[1])
  function split(p, M) { const s = p[0] / M[0] + p[1] / M[1]; return p[0] > 1e-9 && p[1] > 1e-9 ? [M[0] * s, M[1] * s] : null; }
  // do the ranges cover 0 to 2 without a hole?
  function covered(list) { let end = 0; list.slice().sort((a, b) => a[0] - b[0]).forEach(r => { if (r[0] <= end + 1e-9) end = Math.max(end, r[1]); }); return end; }
  if (typeof module !== "undefined" && module.exports) module.exports = { MS, MU, best, store, site, unit, product, split, covered, curve };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX;
  CX.lab("c2-09-tight-formulations", function (L) {
    const o = { who: "store", price: -20, M: 10, Mb: 10, Ms: 10, Mu: 1000, a: 0, b: 2 }, proved = [];
    const usd = (v, d) => (v < -0.004 ? "\u2212" : "") + "$" + Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
    const f1 = v => String(+v.toFixed(1)), f2 = v => (Math.abs(v) < 0.005 ? 0 : v).toFixed(2), round = v => Math.round(v).toLocaleString("en-US");
    const AXES = {
      store: { x: [-0.04, 2], y: [-0.04, 2], xlabel: "Charging, MW", ylabel: "Discharging, MW", equal: true },
      site: { x: [-0.2, 10.5], y: [-0.2, 10.5], xlabel: "Buying, MW", ylabel: "Selling, MW", equal: true },
      unit: { x: [-0.02, 1.08], y: [-3, 120], xlabel: "Commitment u", ylabel: "Output, MW", equal: false },
      product: { x: [-0.03, 2.03], y: [-0.06, 3.3], xlabel: "Output, 100 MW", ylabel: "Revenue, $1,000 an hour", equal: false }
    };
    const now = () => o.who === "store" ? store(o.price, o.M) : o.who === "site" ? site(o.Mb, o.Ms) : o.who === "unit" ? unit(o.Mu) : product(o.a, o.b);
    const spec = Object.assign({ ratio: 0.9, max: 520 }, AXES.store, { draw });
    function draw(P) {
      const r = now(), good = { cls: "good", r: 7 }, dot = { cls: "cx", r: 7 };
      P.half(r.rows, "cx");
      if (o.who === "product") {
        P.line([[o.a, 0], [o.a, 3.3]], "soft thin dash"); P.line([[o.b, 0], [o.b, 3.3]], "soft thin dash");
        proved.forEach(q => P.line([[q[0], 0], [q[1], 0]], "good thick"));
        P.fn(x => curve(x), "ink thick"); P.text(1.4, curve(1.4), "w = xy", { dx: 9, dy: -5 });
      } else if (o.who === "unit") {
        P.line([[0, 70], [1.08, 70]], "soft thin dash"); P.text(0.02, 70, "load 70 MW", { dy: -8, cls: "soft" });
        const u = r.p[0]; if (u < 0.999) {
          P.line([[0, 0], [1, r.p[1] / u]], "warn dash"); const end = r.p[1] / u;
          if (end <= 120) P.dot(1, end, { cls: "bad", r: 6, label: round(end) + " MW", anchor: "end", dx: -11, dy: 2 });
          else P.text(120 / end, 120, "to " + round(end) + " MW", { dx: 10, dy: 16 });
        }
        P.line([[1, 40], [1, 70]], "ink thick"); P.dot(0, 0, { cls: "ink", r: 6 }); P.text(1, 40, "on", { dx: -10, dy: 4, anchor: "end" }); P.text(0, 0, "off", { dx: 13, dy: 4 });
      } else {
        const top = o.who === "store" ? [1, 1] : [4, 2], q = split(r.p, r.M);
        if (o.who === "store") { P.line([[0, 0], [2, 2 * LOSS]], "soft thin dash"); P.text(1.55, 1.55 * LOSS, "same energy", { anchor: "end", dx: -6, dy: -8, cls: "soft" }); if (!o.price) P.line([[0, 0], [Math.min(1, o.M / 1.81), Math.min(1, o.M / 1.81) * LOSS]], "cx thick"); }
        if (q) { P.line([[q[0], 0], [0, q[1]]], "warn dash"); [[q[0], 0], [0, q[1]]].forEach((e, i) => P.dot(e[0], e[1], { cls: q[i] <= top[i] + 1e-6 ? "ink" : "bad", r: 6 })); }
        P.line([[0, 0], [top[0], 0]], "ink thick"); P.line([[0, 0], [0, top[1]]], "ink thick");
      }
      if (Math.hypot(P.px(r.p[0]) - P.px(r.at[0]), P.py(r.p[1]) - P.py(r.at[1])) > 3) P.dot(r.p[0], r.p[1], dot);
      P.dot(r.at[0], r.at[1], good);
    }
    const plane = CX.Plane(L.stage, spec);

    L.reads({ bound: ["Relaxation", "cx"], plan: ["Best plan", "good"], gap: "Gap", at: "Relaxed solution" });
    const pick = L.choice("Model", [["store", "Store"], ["site", "Site"], ["unit", "Unit"], ["product", "Product"]], v => { o.who = v; paint(); });
    const list = (l, unit) => i => (l[i] < 1000 ? l[i] : "1,000") + " " + unit, slide = (who, s) => Object.assign(L.slider(s), { who });
    const all = [
      slide("store", { label: "Price", min: -40, max: 40, step: 5, value: -20, unit: "$/MWh", fmt: v => String(v).replace("-", "\u2212") + " $/MWh", onChange: v => { o.price = v; paint(); } }),
      slide("store", { label: "M for both limits", min: 0, max: MS.length - 1, step: 1, value: 9, fmt: list(MS, "MW"), onChange: i => { o.M = MS[i]; paint(); } }),
      slide("site", { label: "M for buying", min: 1, max: 10, step: 1, value: 10, unit: "MW", onChange: v => { o.Mb = v; paint(); } }),
      slide("site", { label: "M for selling", min: 1, max: 10, step: 1, value: 10, unit: "MW", onChange: v => { o.Ms = v; paint(); } }),
      slide("unit", { label: "M for the output", min: 0, max: MU.length - 1, step: 1, value: 9, fmt: list(MU, "MW"), onChange: i => { o.Mu = MU[i]; paint(); } }),
      slide("product", { label: "Output from", min: 0, max: 1.8, step: 0.2, value: 0, fmt: v => round(100 * v) + " MW", onChange: v => { o.a = v; if (o.b < v + 0.2) { o.b = +(v + 0.2).toFixed(1); all[6].set(o.b); } paint(); } }),
      slide("product", { label: "Output to", min: 0.2, max: 2, step: 0.2, value: 2, fmt: v => round(100 * v) + " MW", onChange: v => { o.b = v; if (o.a > v - 0.2) { o.a = +(v - 0.2).toFixed(1); all[5].set(o.a); } paint(); } })
    ];

    const SAY = {
      store(r) {
        if (o.price > 0) return ["At a positive price the relaxation does nothing, and so does the best plan. The rule holds by itself.", "ok"];
        if (!o.price) return ["At a price of zero all schedules tie: every point of the marked line earns nothing."];
        if (o.M < 1) return ["This M is below the power limit of 1 MW. The model would forbid full power in every hour.", "no"];
        if (o.M === 1) { L.win("store"); return ["Both parts stay within the power of the store, so the rule cannot be written more tightly. The rest of the gap comes from the balance, which neither part meets."]; }
        if (o.M < 1.81) return ["The two limits together allow " + o.M + " MW in all. The parts of the point need a store of that power, and this one has 1 MW."];
        return ["The relaxation charges 1 MW and discharges 0.81 MW, as if the rule were not there. Its parts need a store of 1.81 MW."];
      },
      site(r) {
        if (o.Ms < 2) return ["The best plan sells 2 MW, and this model forbids it. A valid bound can never be below the income of a plan.", "no"];
        if (o.Mb < 4) return ["This M removes feasible plans, for example buying the whole load of 4 MW. The best plan of this hour survives by luck.", "no"];
        if (o.Mb === 4 && o.Ms === 2) { L.win("site"); return ["Both limits come from the data: the load, and the surplus of the sun. The relaxation gives the income of the best plan.", "ok"]; }
        const q = split(r.p, r.M);
        if (!q) return ["The relaxation already gives the income of the best plan. The M for buying is still larger than the load, which would show at other prices."];
        return ["The relaxation buys and sells at once. Its parts are a site that buys " + f1(q[0]) + " MW and one that sells " + f1(q[1]) + " MW. The load is 4 MW and the surplus 2 MW."];
      },
      unit(r) {
        if (o.Mu < 70) { L.win("unit"); return ["The reported cost is above " + usd(2400, 0) + ", the cost of a plan that exists. A bound cannot do that: this M has removed the best plan.", "no"]; }
        if (o.Mu === 70) return ["The relaxation switches the unit on completely and costs as much as the best plan. The plan is proved optimal.", "ok"];
        return ["The relaxation switches on " + round(100 * r.p[0]) + "% of the unit. Scaled up, this part delivers " + round(o.Mu) + " MW to a load of 70 MW."];
      },
      product(r) {
        const ok = r.value <= 1.5 + 1e-6;
        if (ok && !proved.some(q => q[0] <= o.a + 1e-9 && q[1] >= o.b - 1e-9)) proved.push([o.a, o.b]);
        const end = covered(proved); if (end >= 2 - 1e-9) L.win("product");
        if (ok) return ["No output in this range earns more than " + usd(1000 * r.value, 0) + " an hour." + (end >= 2 - 1e-9 ? " The green ranges cover all outputs: " + usd(1500, 0) + " is proved optimal." : r.value < 1.4999 ? " The plan that earns " + usd(1500, 0) + " is better, so the range can be dropped." : " The green line marks the outputs that are proved."), "ok"];
        return ["The relaxation reports " + usd(1000 * r.value, 0) + " at " + round(100 * r.p[0]) + " MW, an output that earns " + usd(1000 * curve(r.p[0]), 0) + "."];
      }
    };
    const POINT = { store: p => "in " + f2(p[0]) + " MW, out " + f2(p[1]) + " MW", site: p => "buys " + f1(p[0]) + " MW, sells " + f1(p[1]) + " MW", unit: p => "u = " + f2(p[0]) + ", output " + round(p[1]) + " MW", product: p => { const y = +(30 - 15 * p[0]).toFixed(2); return round(100 * p[0]) + " MW at " + usd(y, y % 1 ? 2 : 0) + "/MWh"; } };
    function paint() {
      const r = now(), d = o.who === "store" ? 2 : 0, k = o.who === "product" ? 1000 : 1, bad = o.who === "unit" ? r.value > r.plan + 1e-6 : r.value < r.plan - 1e-6 && o.who === "site";
      all.forEach(s => { s.el.hidden = s.who !== o.who; });
      const same = Math.abs(r.value - r.plan) < 1e-6, t = SAY[o.who](r);
      L.read("bound", usd(k * r.value, d), bad ? "no" : same ? "ok" : ""); L.read("plan", usd(k * r.plan, d)); L.read("gap", bad ? "none: not a bound" : o.who === "product" && r.value < 1.4999 ? "none: below the plan" : usd(k * Math.abs(r.value - r.plan), d), bad ? "no" : same || r.value < r.plan && o.who === "product" ? "ok" : ""); L.read("at", POINT[o.who](r.p));
      L.say(t[0], t[1]); Object.assign(spec, AXES[o.who]); plane.x = spec.x; plane.y = spec.y;
      plane.aria("Model: " + o.who + ". The relaxation has the value " + usd(k * r.value, d) + ", the best plan " + usd(k * r.plan, d) + ". Its solution: " + POINT[o.who](r.p) + "."); plane.render();
    }
    L.goals([["store", "Store: find the smallest M that keeps full power. What gap is left?"],
      ["site", "Site: compute both limits from the data until the gap is closed."],
      ["unit", "Unit: lower M until the best plan is lost. Which number tells you?"],
      ["product", "Product: prove that no output earns more than $1,500. Where must you cut?"]]);
    paint();
    L.demo(st => {
      const put = (who, set) => { Object.assign(o, { price: -20, M: 10, Mb: 10, Ms: 10, Mu: 1000, a: 0, b: 2 }, set, { who }); proved.length = 0; pick.set(who, true); [o.price, MS.indexOf(o.M), o.Mb, o.Ms, MU.indexOf(o.Mu), o.a, o.b].forEach((v, i) => all[i].set(v)); paint(); return true; };
      const states = { mid: ["store", { M: 1 }], start: ["store", {}], site: ["site", {}], unit: ["unit", { Mu: 100 }], lost: ["unit", { Mu: 60 }], product: ["product", {}] };
      return states[st] ? put(states[st][0], states[st][1]) : false;
    });
  });
})();
