/* 07-benders.js — the lab of the Benders session: a planner and an operator exchange plans and replies, one message at a time.
   The planner minimizes c x + θ under the replies received so far, with x ≥ 0 and θ ≥ 0; its lowest value is the lower bound.
   The operator runs a new plant of x MW and an existing one for a fixed demand. The reply to a plan is its operating cost and
   the saving from one more megawatt, or a proof that no dispatch exists. The best plan priced so far is the upper bound.
   Rows of the operating problem: demand, capacity of the new plant, capacity of the existing plant, with multipliers pi.
   Pure model (Node: _tests/courses/test_c2-07-benders.js): operate, cut, same, kinds, master, auditor. */
(function () {
  "use strict";
  const TOY = { demand: 90, old: 60, run: 10, oldRun: 40 }, BUILD = 25, MAX = 150, TOP = 5500;   // MAX and TOP: the ends of the picture, in MW and $
  // the least-cost dispatch for a plan x, with an extreme point of the dual (or an extreme ray where no dispatch exists)
  function operate(x, s) {
    s = s || TOY; const most = x + s.old;
    if (most < s.demand - 1e-9) return { ok: false, P: [x, s.old], short: s.demand - most, cost: Infinity, pi: [1, 1, 1] };
    const P = [Math.min(x, s.demand), Math.max(0, s.demand - x)], full = x < s.demand - 1e-9;
    return { ok: true, P, short: 0, cost: s.run * P[0] + s.oldRun * P[1], pi: full ? [s.oldRun, s.oldRun - s.run, 0] : [s.run, 0, 0] };
  }
  // a reply as a cut: θ ≥ b - a x, or 0 ≥ b - a x for a proof that no dispatch exists
  function cut(r, s) { s = s || TOY; return { opt: r.ok, b: s.demand * r.pi[0] - s.old * r.pi[2], a: r.pi[1] }; }
  const same = (p, q) => p.opt === q.opt && Math.abs(p.a - q.a) < 1e-9 && Math.abs(p.b - q.b) < 1e-6;
  // the planner's problem: a piecewise linear function of x, lowest at its left end or where two lines meet
  function master(c, cuts) {
    const lo = Math.max(0, ...cuts.filter(k => !k.opt).map(k => k.b / k.a)), lines = [{ a: 0, b: 0 }, ...cuts.filter(k => k.opt)];
    const theta = x => Math.max(...lines.map(l => l.b - l.a * x)), xs = [lo];
    lines.forEach((l, i) => lines.slice(i + 1).forEach(k => {
      const x = (l.b - k.b) / (l.a - k.a); if (l.a !== k.a && x > lo) xs.push(x);
    }));
    const best = xs.map(x => ({ x, theta: theta(x), low: c * x + theta(x) })).reduce((p, q) => q.low < p.low - 1e-9 ? q : p);
    return Object.assign(best, { lo, model: x => x < lo - 1e-9 ? Infinity : c * x + theta(x) });
  }
  // the different replies among those to a list of plans
  const kinds = (plans, s) => plans.map(x => cut(operate(x, s), s)).filter((k, i, all) => all.findIndex(q => same(q, k)) === i);
  // the log of a list of plans: the lower bound and the cost expected before each reply, the true cost, the upper bound after it
  function auditor(c, plans, s) {
    const cuts = []; let best = Infinity;
    return plans.map(x => {
      const m = master(c, cuts), reply = operate(x, s), k = cut(reply, s), cost = c * x + reply.cost, before = best;
      const known = cuts.some(q => same(q, k)); cuts.push(k); best = Math.min(best, cost);
      return { x, low: m.low, expected: m.model(x), reply, cut: k, known, cost, before, best };
    });
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { TOY, BUILD, MAX, TOP, operate, cut, same, kinds, master, auditor };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  CX.lab("c2-07-benders", function (L) {
    // plans: those the operator has answered; sent: the planner's plan on its way; own: the reader's plan
    let c = BUILD, plans = [], sent = null, own = 60, over = false, changed = false, curve = false, keep = false;
    const n0 = v => Math.round(v).toLocaleString("en-US"), usd = v => "$" + n0(v);
    const cuts = () => plans.map(p => cut(operate(p.x))), log = () => auditor(c, plans.map(p => p.x));
    const words = k => k.opt ? "\u03b8\u00a0\u2265\u00a0" + n0(k.b) + (k.a ? " \u2212\u00a0" + n0(k.a) + "x" : "") : "x\u00a0\u2265\u00a0" + n0(k.b / k.a);

    // the planner's sheet: total cost against capacity
    const plane = CX.Plane(L.stage, {
      x: [0, MAX], y: [0, TOP], xlabel: "New capacity x, MW", ylabel: "Total cost, $",
      get ratio() { return L.stage.clientWidth < 480 ? 1 : 0.5; },
      draw(P) {
        const rows = log(), last = rows[rows.length - 1], m = master(c, cuts()), up = last ? last.best : Infinity;
        const low = sent ? sent.low : last ? last.low : null, ux = MAX / (P.px(MAX) - P.px(0)), uy = TOP / (P.py(0) - P.py(TOP));   // ux, uy: one pixel
        // a cost above the picture: a mark at the upper edge, and beside it the number
        const beyond = (x, row, t, right) => {
          x = Math.min(x, MAX - 7 * ux); P.poly([[x, TOP - 2 * uy], [x - 6 * ux, TOP - 13 * uy], [x + 6 * ux, TOP - 13 * uy]], "ink solid");
          P.text(x, TOP, t, { dx: right ? 10 : -10, dy: 14 + 17 * row, anchor: right ? "start" : "end" });
        };
        if (m.lo > 0) { P.half([[1, 0, m.lo]], "soft"); P.text(m.lo / 2, TOP * (P.small ? 0.15 : 0.06), "no dispatch", { rot: -90, dx: 5 }); }
        if (low != null && isFinite(up) && up > low) P.poly([[0, low], [MAX, low], [MAX, up], [0, up]], "s1 faint");
        P.line([[0, 0], [MAX, c * MAX]], "soft thin");
        if (curve) P.fn(x => x < TOY.demand - TOY.old ? null : c * x + operate(x).cost, "ink", 300);
        cuts().forEach(k => { if (k.opt) P.line([[0, k.b], [MAX, k.b + (c - k.a) * MAX]], "cx thin"); });
        P.fn(x => isFinite(m.model(x)) ? m.model(x) : null, "cx thick", 300);
        let end = MAX; while (end > 40 && m.model(end) > TOP * 0.8) end--;
        P.text(end, m.model(end), "planner's model", { anchor: "end", dx: -4, dy: -16 });
        const meet = low != null && Math.abs(up - low) < 0.5, bound = P.small ? "" : " bound";
        const level = (v, cls, t, dy) => { P.line([[0, v], [MAX, v]], cls); P.text(TOY.demand - TOY.old, v, t + " " + n0(v), { dx: 6, dy }); };
        if (isFinite(up) && !meet) { if (up > TOP) beyond(9 * ux, 0, "upper" + bound + " " + n0(up), true); else level(up, "s1 dash", "upper" + bound, -7); }
        if (low != null) level(low, "cx dash", meet ? "both bounds" : "lower" + bound, low < TOP * 0.2 ? -7 : 18);
        P.line([[own, 0], [own, TOP]], "soft dash thin");
        const high = rows.filter(r => r.reply.ok && r.cost > TOP).sort((p, q) => p.x - q.x);   // from the left, so that no number covers a mark
        rows.forEach((r, i) => {
          if (high.includes(r)) return beyond(r.x, high.indexOf(r), i + 1 + ": " + usd(r.cost));
          const spot = r.x < 10 ? { dx: 9 } : { dx: -8, anchor: "end" };
          P.dot(r.x, r.reply.ok ? r.cost : 0, Object.assign({ cls: r.reply.ok ? "ink" : "bad", label: String(i + 1), dy: -7 }, spot));
        });
        const tip = last ? last.cost > TOP ? TOP - 14 * uy : last.cost : 0;
        if (!sent && last && last.reply.ok && tip > last.expected + 1) P.arrow([last.x, last.expected], [0, tip - last.expected], "warn");
        if (sent) P.dot(sent.x, sent.low, { r: 8, cls: "cx" });
        // the reader's plan: its label moves up along the line until it meets no other label
        const mine = P.text(own, 0, "your plan " + own + " MW", Object.assign({ dy: -8, cls: "soft" }, own < MAX * (P.small ? 0.5 : 0.6) ? { dx: 7 } : { dx: -7, anchor: "end" }));
        const others = Array.from(P.svg.querySelectorAll(".tx")).filter(e => e !== mine).map(e => e.getBoundingClientRect());
        const meets = () => { const a = mine.getBoundingClientRect(); return others.some(b => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom); };
        for (let k = 0; k < 12 && meets(); k++) mine.setAttribute("y", mine.getAttribute("y") - 17);
      }
    });
    plane.drag({ at: () => [own, 0], set: (x, y, key) => { own = key ? Math.round(x) : Math.round(x / 5) * 5; paint(); }, step: [10, 1] });

    // one message: first the planner's plan, then the operator's reply
    function step() {
      if (!sent) {
        const rows = log(), best = rows.length ? rows[rows.length - 1].best : Infinity;
        sent = master(c, cuts()); over = best - sent.low < 0.5;
        if (over && changed && c > 30) L.win("c");
        if (over && plans.length === 2 && plans.every(p => p.own) && c === BUILD) L.win("d");
      } else reply({ x: sent.x });
      paint(); return !over;
    }
    function reply(plan) {
      sent = null; plans.push(plan); const r = log()[plans.length - 1];
      over = !plan.own && r.best - r.low < 0.5;
      if (r.reply.ok && r.cost > r.before) L.win("a");
    }
    function ask() {
      reply({ x: own, own: true }); awake();
      if (kinds(plans.filter(p => p.own).map(p => p.x)).length === 3) L.win("b");
      paint();
    }
    const awake = () => { over = false; keep = true; steps.reset(); keep = false; };   // the exchange goes on: its buttons work again
    const restart = () => { if (keep) return; plans = []; sent = null; over = changed = false; c = BUILD; build.set(c); paint(); };
    const steps = L.steps({ step, next: "Next message", every: 1500, reset: restart });
    const button = L.button("", ask), controls = steps.next.parentNode.parentNode;

    // the operator's sheet: who serves the demand
    const sheet = CX.Plane(controls, {
      x: [0, MAX], y: [0, 3], ticks: false, ratio: 0.44, margin: { l: 10, r: 10, t: 4, b: 4 },
      draw(P) {
        const last = plans[plans.length - 1], x = sent ? sent.x : last ? last.x : 0, r = sent || !last ? null : operate(x), D = TOY.demand;
        const bar = (y, a, b, cls) => { if (b > a) P.poly([[a, y + 0.1], [b, y + 0.1], [b, y + 0.42], [a, y + 0.42]], cls); };
        const row = (y, text, cap) => { P.text(0, y + 0.56, text); bar(y, 0, cap, "soft"); }, part = k => r ? n0(r.P[k]) + " of " : "";
        row(2, "New plant, $" + TOY.run + "/MWh: " + part(0) + n0(x) + " MW", x);
        row(1, "Existing plant, $" + TOY.oldRun + "/MWh: " + part(1) + TOY.old + " MW", TOY.old);
        row(0, "Demand " + D + " MW" + (!r ? "" : r.ok ? ": all served" : ": " + n0(r.short) + " MW not served"), D);
        if (!r) return;
        bar(2, 0, r.P[0], "s3 solid"); bar(1, 0, r.P[1], "s5 solid");
        bar(0, 0, r.P[0], "s3 solid"); bar(0, r.P[0], r.P[0] + r.P[1], "s5 solid"); bar(0, r.P[0] + r.P[1], D, "bad solid");
      }
    });
    const build = L.slider({ label: "Building cost", min: 5, max: 45, step: 10, value: c, fmt: v => "$" + v + "/MW",
      onChange: v => { changed = changed || over; c = v; sent = null; awake(); paint(true); } });
    L.check("Show the true cost of every plan", v => { curve = v; plane.render(); });

    // the auditors' log, under the picture (on a phone: below the controls)
    const tasks = L.root.querySelector(".cxl-tasks"); LX.H("h4", { text: "The auditors' log" }, tasks);
    const book = L.table(tasks); book.el.style.cssText = "overflow:auto;margin-bottom:14px";
    L.goals([["a", "Find a round in which a plan costs more than the best one before it."],
      ["b", "Start again. With plans of your own, collect every reply the operator can give."],
      ["c", "After the last round, raise the building cost to $35. Is a new question needed?"],
      ["d", "Start again. Prove that 90 MW is best with two questions of your own."]]);

    // what the state means
    function plannerSays() {
      const m = sent, seems = (cuts().find(k => k.opt && k.a) || {}).a, none = " No plan costs less than " + usd(m.low) + ".";
      const why = !plans.length ? ". The model has no cut yet, so its lowest value is " + usd(0) + ", the first lower bound."
        : m.x <= m.lo + 1e-9 && c > seems ? ". In the model a megawatt costs more than it saves." + none
        : m.x < 1e-9 ? ". No reply so far gives a reason to build." + none
        : m.x <= m.lo + 1e-9 ? ", the smallest plan that the replies allow." + none
        : m.theta < 1e-6 ? ". Each megawatt costs " + usd(c) + " and seems to save " + usd(seems) + ", so the model falls until operation seems to be free." + none
        : ", where two cuts meet." + none;
      const end = !over ? "" : " This plan has been priced already, and the bounds meet: " +
        (changed ? "no new question is needed." : kinds(plans.map(p => p.x)).length + " replies prove that it is the best.");
      return "The planner proposes " + n0(m.x) + " MW" + why + end;
    }
    function operatorSays() {
      const r = log()[plans.length - 1], q = r.reply, have = r.known ? " The planner has this reply already." : "";
      if (!q.ok) return "No dispatch exists: " + n0(r.x) + " MW and the existing " + TOY.old + " MW cannot serve " + TOY.demand + " MW. The proof rules out every plan below " +
        n0(r.cut.b) + " MW." + have + (isFinite(r.best) ? "" : " There is no upper bound yet.");
      const expected = Math.abs(r.cost - r.expected) < 1 ? ", as the model expected." : "; the model expected " + usd(r.expected) + ".";
      const verdict = over ? " The bounds meet: it is the cheapest plan."
        : !isFinite(r.before) ? " This is the first upper bound." : r.cost < r.before - 1e-6 ? " This is the new upper bound."
        : r.cost > r.before + 1e-6 ? " The best plan so far is cheaper, so the upper bound stays at " + usd(r.best) + "." : " The best plan so far costs the same.";
      return "Operation costs " + usd(q.cost) + ", and one more megawatt saves " + (r.cut.a ? usd(r.cut.a) : "nothing") + "." + have +
        " With the building cost the plan costs " + usd(r.cost) + expected + verdict;
    }
    function paint(cost) {
      const rows = log(), last = rows[rows.length - 1], small = L.stage.clientWidth < 480;
      const num = v => v == null ? { t: "", nr: true } : isFinite(v) ? Math.round(v) : { t: "none", nr: true };
      const mark = r => r.reply.ok && r.cost > r.before ? { t: Math.round(r.cost), cls: "on" } : num(r.cost);   // dearer than the best plan before it
      const shown = rows.map((r, i) => [i + 1, num(r.x), num(r.low), words(r.cut), mark(r), num(r.best)]);
      if (sent) shown.push([rows.length + 1, num(sent.x), num(sent.low), "", num(), over ? num(last.best) : num()]);
      while (shown.length < 4) shown.push([shown.length + 1, num(), num(), "", num(), num()]);   // the empty lines of the form
      const head = small ? ["Round", "Plan, MW", "Lower, $", "Reply", "Cost, $", "Upper, $"] : ["Round", "Plan, MW", "Lower bound, $", "Reply", "Cost of plan, $", "Upper bound, $"];
      book.el.style.maxHeight = small ? "none" : "165px"; book.set({ head, rows: shown, last: rows.length > 3 });   // room for four rounds; more of them scroll under the head
      if (small) book.el.querySelectorAll("th, td").forEach(e => { e.style.paddingRight = "7px"; });
      book.el.querySelectorAll("thead th").forEach(e => { e.style.cssText += "position:sticky;top:0;background:var(--lx-bg)"; });
      book.el.querySelector("table").style.background = "none";
      button.textContent = "Ask about " + own + " MW";
      if (cost && plans.length) L.say("The building cost changes only the planner's model. Every reply still holds, because the operator never used the building cost." +
        " The next message is the planner's.");
      else if (sent) L.say(plannerSays(), over ? "ok" : "");
      else if (last) L.say(operatorSays(), over ? "ok" : last.reply.ok ? "" : "no");
      else L.say("The planner knows the building cost, " + usd(c) + " per megawatt, and nothing about the operation. The first message is a plan.");
      plane.aria("Total cost against new capacity. " + (last ? rows.length + " plans priced, lower bound " + n0(sent ? sent.low : last.low) + ", upper bound " +
        (isFinite(last.best) ? n0(last.best) : "none") + "." : "No plan priced yet.") + " Your plan: " + own + " MW; the left and right arrow keys move it.");
      sheet.aria("Dispatch of the operator for the plan of " + n0(sent ? sent.x : last ? last.x : 0) + " MW.");
      plane.render(); sheet.render();
    }
    paint();
    L.demo(st => {
      steps.reset(); const go = k => { for (let i = 0; i < k; i++) steps.step(); return true; };
      if (st === "start") return true;
      if (st === "mid") return go(6);
      if (st === "end") return go(8);
      if (st === "two") { [90, 60].forEach(x => { own = x; ask(); }); return go(1); }
      if (st === "cost") { go(8); build.set(35, true); return go(1); }
    });
  });
})();
