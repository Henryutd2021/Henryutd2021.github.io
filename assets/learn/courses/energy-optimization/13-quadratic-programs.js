/* 13-quadratic-programs.js — the lab of the session on equal incremental cost: one price, two plants.
   The marginal costs are 10 + 0.1 P and 16 + 0.05 P in $/MWh, and each plant can make 400 MW; plant 2 can be held to 120 MW.
   A plant runs until its marginal cost reaches the price, or to a limit. The load is 300 MW, or it answers the price with
   600 - 10 price. The reader moves the price, or halves an interval of prices until the plants make the load to within 1 MW.
   Pure model (Node: _tests/courses/test_c1-13-quadratic-programs.js): at, call, search, byHand. */
(function () {
  "use strict";
  const C = [10, 16], Q = [0.1, 0.05], TOP = 400, HELD = 120, FIRST = [0, 60], WITHIN = 1;
  const top = (i, o) => i && o.held ? HELD : TOP;
  // the answer of both plants, and of the load, to one price; `mult` is the multiplier of the limit at which a plant stands
  function at(price, o) {
    const p = C.map((c, i) => Math.max(0, Math.min(top(i, o), (price - c) / Q[i]))), mc = p.map((v, i) => C[i] + Q[i] * v);
    const total = p[0] + p[1], load = o.answers ? Math.max(0, 600 - 10 * price) : 300;
    return { price, p, mc, total, load, gap: total - load, cost: p.reduce((s, v, i) => s + C[i] * v + Q[i] * v * v / 2, 0),
      mult: p.map((v, i) => v <= 0 ? mc[i] - price : v >= top(i, o) ? price - mc[i] : 0) };
  }
  // one call of the lambda search: the midpoint of the interval, the answer to it, and the half that is left
  function call(ends, o) { const s = at((ends[0] + ends[1]) / 2, o); return { s, ends: s.gap < 0 ? [s.price, ends[1]] : [ends[0], s.price] }; }
  function search(o, within) {
    const list = []; let ends = FIRST, c;
    do { c = call(ends, o); list.push(c); ends = c.ends; } while (Math.abs(c.s.gap) > within && list.length < 60);
    return list;
  }
  // the sentence for a price that the reader has set, s = at(price); served: the sum meets the load as far as the plot can show
  function byHand(s, served) {
    const n = Math.round(s.total);
    if (served) return ["The plants serve the load, and no other split of it costs less. " + (s.mult[1] > 0.05 ? "Plant 2 is at its limit, so plant 1 sets the price." : "Both marginal costs equal the price."), "ok"];
    if (!s.total) return ["Both plants are idle. Their first megawatt-hours cost 10 and 16, and the price is not above either."];
    if (!s.p[1]) return ["Plant 2 is idle: its first megawatt-hour costs 16. Plant 1 produces " + n + " MW."];
    return ["No other split of these " + n + " MW costs less. " + (s.gap < 0 ? "But the load is larger, so the price has to rise." : "But the load is smaller, so the price has to fall.")];
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { at, call, search, byHand };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  CX.lab("c1-13-quadratic-programs", function (L) {
    const o = { held: false, answers: false }, X = 500, Y = 36, met = {};
    let price = 12, s, ends = null, log = [], rest = 0;
    const served = () => Math.abs(s.gap) <= (ends ? WITHIN : 0.49);
    const one = v => (Math.abs(v) < 0.05 ? 0 : v).toFixed(1), mw = v => CX.fmt(Math.round(v)), two = v => +v.toFixed(2) + "";
    const keep = t => t.replace(/(\d) MW/g, "$1\u00a0MW");   // a number and its unit stay on one line

    const plane = CX.Plane(L.stage, {
      x: [0, X], y: [0, Y], xlabel: "Output or load, MW", ylabel: "Price and marginal cost, $/MWh", get ratio() { return L.stage.clientWidth < 480 ? 1.05 : 0.8; },
      draw(P) {
        const line = (i, x) => C[i] + Q[i] * x, sum = held => [[0, C[0]], [60, 16]].concat(held ? [[240, 22], [380, Y]] : [[660, Y]]);
        if (ends) P.poly([[0, ends[0]], [X, ends[0]], [X, Math.min(Y, ends[1])], [0, Math.min(Y, ends[1])]], "cx");
        P.line([[0, C[0]], [260, line(0, 260)]], "s1"); P.line(o.held ? [[0, C[1]], [HELD, line(1, HELD)], [HELD, Y]] : [[0, C[1]], [400, line(1, 400)]], "s4");
        if (o.held) P.line(sum(false), "soft thin dash");
        P.line(sum(o.held), "ink thick"); P.line(o.answers ? [[240, Y], [X, 10]] : [[300, 0], [300, Y]], "soft thick");
        P.line([[0, price], [X, price]], "cx"); if (Math.abs(s.gap) >= 0.5) P.line([[s.total, price], [s.load, price]], "bad thick");
        s.p.forEach((v, i) => { if (v > 0) P.line([[v, 0], [v, Math.min(price, s.mc[i])]], (i ? "s4" : "s1") + " thin dash"); });
        if (s.total > 0) P.line([[s.total, 0], [s.total, price]], "ink thin dash");
        // names on the lines; on a phone they are short, and the table below the plot gives the colors
        const plant = P.small ? "" : "plant ", both = P.small ? "both" : "both plants";
        P.text(230, 33, plant + "1", { dx: P.small ? -8 : -13, dy: 5, anchor: "end" });
        if (o.held) P.text(HELD, Y, plant + "2", { dx: -7, dy: 16, anchor: "end" }); else P.text(370, 34.5, plant + "2", { dx: 8, dy: 12 });
        if (o.held) P.text(330, 31, both, { dx: 12, dy: 10 }); else P.text(430, 28.33, both, { dx: P.small ? -8 : 0, dy: -8, anchor: "end" });
        P.text(X, price, "price", { dx: -6, dy: price < 3 ? -7 : 17, anchor: "end", cls: "cx" });
        if (o.answers) P.text(400, 20, "load", { dx: -8, dy: 8, anchor: "end", cls: "soft" }); else P.text(300, 0, "load", { dx: 8, dy: -9, cls: "soft" });
        s.mult.forEach((m, i) => { if (m > 0.05) P.arrow([s.p[i], s.mc[i]], [0, price - s.mc[i]], "warn"); });
        s.p.forEach((v, i) => P.dot(v, s.mc[i], { r: 6, cls: i ? "s4" : "s1" }));
        P.dot(s.total, price, { r: 8, cls: served() ? "good" : "ink" });
      }
    });
    const calls = L.table(); calls.el.hidden = true;
    const plants = CX.table(L.side), mark = "display:inline-block;width:14px;height:4px;border-radius:2px;margin-right:8px;vertical-align:4px;background:currentColor", still = "white-space:nowrap";
    L.side.insertBefore(plants.el, L.side.querySelector(".cxl-readbox")); plants.el.style.margin = "0";
    L.reads({ sum: ["Both plants, MW", "ink"], load: ["Load, MW", "soft"], gap: ["Missing, MW", "bad"], cost: "Cost of this dispatch, $ per hour" });
    const gapName = L.side.querySelectorAll(".cxl-read dt")[2].lastChild;

    function words() {
      if (!ends) return byHand(s, served());
      const c = log[log.length - 1]; if (!c) return ["The price lies between 0 and 60. The first call is the midpoint."];
      const head = "Call " + log.length + ": the plants produce " + mw(s.total) + " MW, ";
      return served() ? [head + "within 1 MW of the load.", "ok"] : [head + (s.gap < 0 ? "too little" : "too much") + ". The price lies between " + two(ends[0]) + " and " + two(ends[1]) + "."];
    }
    function paint() {
      s = at(price, o); plane.render(); const say = words(); L.say(keep(say[0]), say[1]);
      plants.set({ head: ["", "Output, MW", "Marginal cost, $/MWh", "Multiplier, $/MWh"], rows: [0, 1].map(i => ["Plant " + (i + 1), { t: mw(s.p[i]), nr: true }, { t: one(s.mc[i]), nr: true }, { t: one(s.mult[i]), nr: true }]) });
      plants.el.querySelectorAll("tbody th").forEach((h, i) => { h.style.cssText = still; h.prepend(LX.H("i", { class: i ? "s4" : "s1", style: mark })); });
      const ok = served(); gapName.textContent = s.gap > 0.5 ? "Too much, MW" : "Missing, MW";
      L.read("sum", mw(s.total)); L.read("load", mw(s.load)); L.read("gap", mw(Math.abs(s.gap)), ok ? "ok" : "no"); L.read("cost", mw(s.cost));
      plane.aria("Marginal cost of plant 1, of plant 2 and of both together. At a price of " + two(price) + " dollars plant 1 produces " + mw(s.p[0]) + " MW and plant 2 " + mw(s.p[1]) + " MW; the load is " + mw(s.load) + " MW. The arrow keys up and down move the price.");
      calls.el.hidden = !log.length;
      if (log.length) calls.set({ head: ["Call", "Price, $/MWh", "Both plants, MW", "Load, MW", "Answer"], rows: log.map((c, i) => [String(i + 1), { t: two(c.price), nr: true }, { t: mw(c.total), nr: true }, { t: mw(c.load), nr: true }, Math.abs(c.gap) <= WITHIN ? keep("within 1 MW") : c.gap < 0 ? "too little" : "too much"]).slice(-4) });
      // a task counts when the reader stays at the price, not on the way past it
      clearTimeout(rest); rest = setTimeout(() => {
        if (ends || !served()) return;
        if (!o.answers) return L.win(o.held ? "held" : "free");
        met[o.held] = true; if (met[true] && met[false]) L.win("answers");
      }, 600);
    }
    const show = v => two(Math.abs(v - price) < 0.051 ? price : v) + " $/MWh";
    const knob = L.slider({ label: "Price", min: 0, max: 30, step: 0.1, value: price, unit: "$/MWh", fmt: show, onChange: v => { price = v; stop(); } });
    const held = L.check("Limit plant 2 to 120 MW", v => { o.held = v; stop(); });
    const kind = L.choice("Load", [["fixed", "300 MW"], ["answers", "responds to price"]], v => { o.answers = v === "answers"; stop(); });
    const steps = L.steps({
      next: "Call the midpoint", run: "Search to the end", again: "New search", every: 900,
      step() {
        const c = call(ends || FIRST, o); ends = c.ends; log.push(c.s); price = c.s.price; knob.set(+price.toFixed(1)); paint();
        if (Math.abs(c.s.gap) > WITHIN) return true; L.win("search"); return false;
      },
      reset() { ends = FIRST; log = []; paint(); }
    });
    // a price set by hand ends the search
    function stop() { if (ends || log.length) { steps.reset(); ends = null; log = []; } paint(); }
    plane.drag({ at: () => [s.total, price], step: [X, 0.5], set: (x, y) => { price = +LX.clamp(y, 0, 30).toFixed(1); knob.set(price); stop(); } });
    L.goals([["free", "Round 1. No limit: find the price at which the two plants produce 300 MW."],
      ["held", "Round 1. Limit plant 2 to 120 MW. Will the price rise or fall? Find it."],
      ["search", "Round 2. Search from 0 to 60. How many calls until the sum is within 1 MW?"],
      ["answers", "Round 3. Let the load respond. By how much does the limit raise the price now?"]].map(g => [g[0], keep(g[1])]));
    paint();
    L.demo(st => {
      const put = (v, h, a) => { held.set(h, true); o.held = h; kind.set(a ? "answers" : "fixed", true); o.answers = a; price = v; knob.set(v); stop(); return true; };
      if (st === "start") return put(12, false, false);
      if (st === "mid") return put(20, false, false);
      if (st === "found") return put(24, false, false);
      if (st === "limit") return put(28, true, false);
      if (st === "answers") return put(29, true, true);
      if (st === "search") { put(12, false, false); steps.reset(); for (let i = 0; i < 4; i++) steps.step(); return true; }
    });
  });
})();
