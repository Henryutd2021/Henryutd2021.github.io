/* 19-unit-commitment.js — the lab of the unit commitment session: two units, three hours, and a price for each hour.
   The reader switches the units on and off and finds the least-cost schedule. Then the hours get prices: the multipliers with this
   commitment fixed, or prices of the reader's own. Beside every scheduled output stands what the unit would choose by itself at these
   prices; the two never agree for both units, and the payments that remain have a smallest value above zero.
   Unit A: $50/MWh, 0 to 100 MW. Unit B: $20/MWh, 60 to 200 MW, $1,000 for an hour on, $500 for a start. Off before hour 1.
   Pure model (Node: _tests/courses/test_c1-19-unit-commitment.js): dispatch, cost, own, settle, all, LEAST, SMALLEST. */
(function () {
  "use strict";
  const UNITS = { A: { c: 50, lo: 0, hi: 100, on: 0, st: 0 }, B: { c: 20, lo: 60, hi: 200, on: 1000, st: 500 } };
  const IDS = ["A", "B"], LOAD = [30, 70, 150], T = LOAD.length, HOURS = LOAD.map((_, t) => t), sum = (a, f) => a.reduce((s, x, i) => s + f(x, i), 0);
  const starts = u => sum(u, (x, t) => x && !(t && u[t - 1]) ? 1 : 0), PATTERNS = Array.from({ length: 2 ** T }, (_, k) => HOURS.map(t => k >> t & 1));
  // the cheapest outputs of the units that are on; gap: load not served (> 0) or output that nobody uses (< 0)
  function dispatch(on) {
    const out = { A: [], B: [] }, price = [], gap = [];
    LOAD.forEach((D, t) => {
      const run = IDS.filter(i => on[i][t]).sort((a, b) => UNITS[a].c - UNITS[b].c); let left = D - sum(run, i => UNITS[i].lo);
      IDS.forEach(i => { out[i][t] = on[i][t] ? UNITS[i].lo : 0; });
      run.forEach(i => { const more = Math.max(0, Math.min(left, UNITS[i].hi - UNITS[i].lo)); out[i][t] += more; left -= more; });
      const next = run.find(i => out[i][t] < UNITS[i].hi);         // this unit would make one more megawatt-hour
      gap[t] = left; price[t] = left || !next ? null : UNITS[next].c;
    });
    return { out, price, gap, ok: gap.every(g => g === 0) };
  }
  const costOf = (i, u, p) => { const x = UNITS[i]; return x.st * starts(u) + sum(u, (on, t) => on ? x.on + x.c * p[t] : 0); };
  function cost(on) { const d = dispatch(on); return d.ok ? sum(IDS, i => costOf(i, on[i], d.out[i])) : null; }
  // the schedule that earns this unit the most at these prices; among equal ones the one with the fewest hours on
  function own(i, prices) {
    const x = UNITS[i], runs = PATTERNS.map(u => {
      const p = u.map((on, t) => on ? (prices[t] > x.c ? x.hi : x.lo) : 0);
      return { u, p, profit: sum(p, (v, t) => v * prices[t]) - costOf(i, u, p), hours: sum(u, v => v) };
    });
    return runs.reduce((a, b) => b.profit > a.profit + 1e-9 || (b.profit > a.profit - 1e-9 && b.hours < a.hours) ? b : a);
  }
  function settle(on, prices) {
    const d = dispatch(on), r = { energy: sum(LOAD, (D, t) => D * prices[t]), whole: 0, lost: 0, unit: {} };
    IDS.forEach(i => {
      const paid = sum(d.out[i], (p, t) => p * prices[t]), c = costOf(i, on[i], d.out[i]), profit = paid - c, best = own(i, prices), top = Math.max(best.profit, profit);
      const whole = Math.max(0, -profit), lost = top - Math.max(0, profit), content = top - profit < 1e-9;
      r.unit[i] = { paid, cost: c, profit, best: top, whole, lost, content, wants: content ? d.out[i] : best.p }; r.whole += whole; r.lost += lost;
    });
    return r;
  }
  const all = PATTERNS.flatMap(A => PATTERNS.map(B => ({ A, B }))), LEAST = Math.min(...all.map(cost).filter(c => c != null));
  // the smallest payments that any prices reach: the least cost minus the best bound (sum of price times load, minus the best profits)
  const grid = [20, 22.5, 25, 27.5, 30, 32.5, 50], SMALLEST = LEAST - Math.max(...grid.flatMap(a => grid.flatMap(b => grid.map(c => sum(LOAD, (D, t) => D * [a, b, c][t]) - sum(IDS, i => own(i, [a, b, c]).profit)))));
  if (typeof module !== "undefined" && module.exports) module.exports = { UNITS, LOAD, dispatch, cost, own, settle, all, LEAST, SMALLEST };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, H = LX.H, CLS = { A: "s1", B: "s2" }, TOP = 335;
  const usd = v => "$" + CX.fmt(Math.abs(v)), rate = v => "$" + (v % 1 ? v.toFixed(2) : v);
  const hours = a => a.length === T ? "all three hours" : (a.length > 1 ? "hours " : "hour ") + a.map(t => t + 1).join(" and ");
  const box = (x0, x1, y0, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];

  CX.lab("c1-19-unit-commitment", function (L) {
    let on = { A: [1, 1, 1], B: [0, 0, 0] }, mode = "none", mine = [50, 20, 20], d, prices, s;

    const plane = CX.Plane(L.stage, {
      x: [0, T], y: [0, TOP], ticks: false, get ratio() { return L.stage.clientWidth < 480 ? 0.9 : 0.48; }, get margin() { return { l: 58, r: 4, t: 8, b: L.stage.clientWidth < 480 ? 46 : 27 }; },
      draw(P) {
        [0, 100, 200].forEach(v => P.text(0, v, v, { dx: -8, dy: 5, anchor: "end", cls: "soft" })); P.text(0, TOP, "MW", { dx: -8, dy: 16, anchor: "end", cls: "soft" }); P.line([[0, 0], [T, 0]], "soft thin");
        const bar = (x0, x1, y0, p, i, D, dash) => {
          P.poly(box(x0, x1, y0, y0 + p), CLS[i] + (dash ? " faint" : "")); P.line(box(x0, x1, y0, y0 + p).concat([[x0, y0]]), CLS[i] + (dash ? " dash" : ""));
          const mid = y0 + p / 2, y = Math.abs(P.py(mid) - P.py(D)) < 12 ? (y0 + D) / 2 : mid;      // a label in the way of the load line stands below it
          P.text((x0 + x1) / 2, y, (P.small ? "" : i + "  ") + CX.fmt(p), { anchor: "middle", dy: 5 });
        };
        HOURS.forEach(t => {
          const x = t + 0.05, m = t + 0.5, z = t + 0.95; let y = 0;
          IDS.slice().reverse().forEach(i => { const p = d.out[i][t]; if (p) { bar(x, m - 0.02, y, p, i, LOAD[t]); y += p; } });
          if (d.gap[t]) { const lo = Math.min(y, LOAD[t]), hi = Math.max(y, LOAD[t]); P.poly(box(x, m - 0.02, lo, hi), "bad"); P.text((x + m) / 2, hi, (P.small ? "" : CX.fmt(Math.abs(d.gap[t])) + " MW ") + (d.gap[t] > 0 ? "short" : P.small ? "over" : "surplus"), { anchor: "middle", dy: -9, cls: "bad" }); }
          if (s) { let w = 0; IDS.slice().reverse().forEach(i => { const p = s.unit[i].wants[t]; if (p) { bar(m + 0.02, z, w, p, i, LOAD[t], true); w += p; } }); if (!w) P.text((m + z) / 2, 0, "0", { anchor: "middle", dy: -6, cls: "soft" }); }
          P.line([[t + 0.02, LOAD[t]], [t + 0.98, LOAD[t]]], "ink thick");
          P.text(m, 0, "Hour " + (t + 1) + (P.small ? "" : ", load " + LOAD[t] + " MW"), { anchor: "middle", dy: 19 }); if (P.small) P.text(m, 0, "load " + LOAD[t], { anchor: "middle", dy: 37, cls: "soft" });
          if (prices) P.text(m, TOP, rate(prices[t]) + (P.small ? "" : "/MWh"), { anchor: "middle", dy: 18, cls: "cx b" });
        });
      }
    });
    // the schedule itself: a button for every unit and hour, under the column of the hour
    const sw = H("div", { class: "cxl-opts", role: "group", "aria-label": "Commitment", style: "display:grid;grid-template-columns:52px repeat(3,minmax(0,1fr));gap:6px;padding-right:4px;align-items:center" }, L.stage), keys = [];
    IDS.forEach(i => { const name = H("span", { style: "font-size:14px;line-height:1.3" }, sw); H("i", { class: CLS[i], style: "display:block;width:16px;height:4px;border-radius:2px;background:currentColor" }, name); name.append("Unit " + i); HOURS.forEach(t => { const b = H("button", { type: "button", onclick: () => { on[i][t] = 1 - on[i][t]; paint(); } }, sw); keys.push(() => { const v = on[i][t]; b.textContent = v ? "On" : "Off"; b.setAttribute("aria-pressed", v ? "true" : "false"); b.setAttribute("aria-label", (v ? "On" : "Off") + ": unit " + i + " in hour " + (t + 1)); }); }); });
    const table = L.table(), key = H("p", { class: "lx-hint", style: "margin:0" }, L.stage);
    L.side.querySelector(".cxl-say").style.minHeight = "5.6em";
    L.reads({ cost: "Cost of the schedule", energy: "The load pays for energy", whole: "Make-whole payments", lost: "Lost opportunity costs", both: "Uplift, wide sense" });
    const pick = L.choice("Prices", [["none", "None yet"], ["fixed", "Commitment fixed"], ["own", "Your own"]], v => { mode = v; paint(); });
    const sl = HOURS.map(t => L.slider({ label: "Price in hour " + (t + 1), min: 0, max: 60, step: 0.5, value: mine[t], fmt: v => rate(v) + "/MWh", onChange: v => { mine[t] = v; paint(); } }));
    L.goals([["least", "Serve every hour at the least cost."],
      ["loss", "Fix this commitment and read the prices. Which costs stay unpaid?"],
      ["cover", "Set prices of your own at which unit B covers its cost. What would it rather do?"],
      ["small", "Bring the uplift in the wide sense below $2,000. Can it reach zero?"]]);

    function words() {
      const bad = HOURS.filter(t => d.gap[t]);
      if (bad.length) {
        const t = bad[0], run = IDS.filter(i => on[i][t]), g = Math.abs(d.gap[t]), more = bad.slice(1);
        const who = !run.length ? "No unit is on in hour " + (t + 1) + "." : d.gap[t] > 0 ? "Hour " + (t + 1) + " lacks " + g + " MW: unit A produces at most " + UNITS.A.hi + "." : "Hour " + (t + 1) + " has a surplus of " + g + " MW: unit B produces at least " + UNITS.B.lo + ".";
        return [who + (more.length ? " " + hours(more).replace("h", "H") + (more.length > 1 ? " fail too." : " fails too.") : " The schedule is not feasible."), "no"];
      }
      const c = cost(on);
      if (!s) return c === LEAST ? ["No other schedule serves the three hours for less than " + usd(c) + ". Now give each hour a price.", "ok"] : ["Every hour is served, for " + usd(c) + ". Another schedule costs less."];
      const said = IDS.filter(i => !s.unit[i].content).sort((a, b) => s.unit[b].best - s.unit[b].profit - s.unit[a].best + s.unit[a].profit).map(i => {
        const x = s.unit[i], at = HOURS.filter(t => x.wants[t]), plan = at.length ? Math.max(...x.wants) + " MW in " + hours(at) : "", who = "Unit " + i;
        if (x.profit < 0) return who + " loses " + usd(x.profit) + (x.best > 0 ? ". On its own it would produce " + plan + " and earn " + usd(x.best) + "." : " and would rather stay off.");
        return who + (x.profit > 0 ? " earns " + usd(x.profit) : " covers its cost") + ", but on its own it would produce " + plan + " and earn " + usd(x.best) + ".";
      });
      return [said.join(" ") + (c === LEAST && s.whole + s.lost < SMALLEST + 1e-6 ? " No prices reach a smaller uplift." : ""), s.whole > 0 ? "no" : ""];
    }
    function paint() {
      d = dispatch(on); prices = mode === "own" ? mine : mode === "fixed" && d.ok ? d.price : null; s = prices && d.ok ? settle(on, prices) : null;
      const c = cost(on), least = c === LEAST, none = "\u00a0"; keys.forEach(f => f()); sl.forEach((x, t) => { const was = x.el.hidden; x.el.hidden = mode !== "own"; if (was) x.set(mine[t]); });
      L.read("cost", c == null ? "not feasible" : usd(c), c == null ? "no" : least ? "ok" : ""); L.read("energy", s ? usd(s.energy) : none); L.read("whole", s ? usd(s.whole) : none, s && s.whole ? "no" : ""); L.read("lost", s ? usd(s.lost) : none); L.read("both", s ? usd(s.whole + s.lost) : none);
      table.set({ head: ["Unit", "Paid, $", "Cost, $", "Profit, $", "Best on its own, $"], rows: IDS.map(i => { const x = s && s.unit[i], n = (v, cls) => ({ t: v == null ? none : CX.fmt(v), nr: true, cls }); return [i, n(x && x.paid), n(costOf(i, on[i], d.out[i])), n(x && x.profit, x && x.profit < 0 ? "bad" : ""), n(x && x.best)]; }) });
      key.textContent = "Filled: the schedule. Thick line: the load." + (s ? " Dashed: what each unit would choose at these prices." : ""); L.say(...words()); plane.render();
      plane.aria("Outputs in three hours. " + HOURS.map(t => "Hour " + (t + 1) + ", load " + LOAD[t] + ": A " + d.out.A[t] + ", B " + d.out.B[t] + " MW" + (s ? ", at " + rate(prices[t]) + "; by choice A " + s.unit.A.wants[t] + ", B " + s.unit.B.wants[t] : "")).join(". ") + ".");
      if (!least) return;
      L.win("least"); if (mode === "fixed") L.win("loss");
      if (mode === "own" && s.unit.B.profit >= 0) L.win("cover");
      if (mode === "own" && s.whole + s.lost < 2000) L.win("small");
    }
    paint();
    L.demo(st => {
      const put = (A, B, m, p) => { on = { A, B }; mode = m; pick.set(m, true); if (p) { mine = p; sl.forEach((x, t) => x.set(p[t])); } paint(); return true; };
      if (st === "start") return put([1, 1, 1], [0, 0, 0], "none");
      if (st === "mid") return put([1, 0, 0], [0, 1, 1], "own", [50, 30, 32]);
      if (st === "least") return put([1, 0, 0], [0, 1, 1], "none");
      if (st === "fixed") return put([1, 0, 0], [0, 1, 1], "fixed");
      if (st === "small") return put([1, 0, 0], [0, 1, 1], "own", [25, 25, 27.5]);
      if (st === "late") return put([1, 1, 0], [0, 0, 1], "fixed");
      if (st === "wrong") return put([0, 0, 1], [1, 0, 0], "own", [60, 60, 60]);
    });
  });
})();
