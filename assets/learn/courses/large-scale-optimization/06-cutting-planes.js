/* 06-cutting-planes.js — the lab of the cutting-plane session: the least value of a function that nobody shows.
   An oracle returns the value and one slope of a convex function at the point it is asked about. Each answer is a line that
   the function cannot cross, a cut. The highest of the cuts is the model. Its lowest value bounds the least value from below,
   the best value returned bounds it from above. The next query goes where the model is lowest, or where the reader wants it.
   Two oracles: the yearly cost of a cable (smooth), and a solar plant with the operation of a noon and an evening hour (kinks).
   Pure model (Node: _tests/courses/test_c2-06-cutting-planes.js): ORACLES, operate, cut, model, lowest, book, reach. */
(function () {
  "use strict";
  const HOURS = [{ load: 100, share: 0.8 }, { load: 120, share: 0.2 }], A = { cap: 60, cost: 20 }, B = { cap: 80, cost: 50 }, BUILD = 30;
  // the least-cost operation with x MW of solar; price: the running cost of the plant that one more megawatt-hour replaces
  function operate(x) {
    let cost = 0, slope = 0;
    const price = HOURS.map(h => {
      const rest = Math.max(0, h.load - h.share * x), a = Math.min(rest, A.cap), p = rest < 1e-9 ? 0 : rest < A.cap + 1e-9 ? A.cost : B.cost;
      cost += A.cost * a + B.cost * (rest - a); slope -= h.share * p; return p;
    });
    return { cost, slope, price };
  }
  const ORACLES = {
    cable: { lo: 1, hi: 12, ask: t => ({ value: 3 * t + 48 / t, slope: 3 - 48 / (t * t) }) },
    solar: { lo: 0, hi: 200, ask: x => { const q = operate(x); return { value: BUILD * x + q.cost, slope: BUILD + q.slope }; } }
  };
  // an answer as a line a t + b
  const cut = (o, t) => { const r = o.ask(t); return { t, value: r.value, a: r.slope, b: r.value - r.slope * t }; };
  const model = (cuts, t) => Math.max(...cuts.map(c => c.a * t + c.b));
  // the lowest point of the model: at an end of the interval, or where two cuts cross
  function lowest(cuts, o) {
    const at = [o.lo, o.hi];
    cuts.forEach((c, i) => cuts.slice(i + 1).forEach(d => { const t = (d.b - c.b) / (c.a - d.a); if (c.a !== d.a && t > o.lo && t < o.hi) at.push(t); }));
    return at.map(t => ({ t, low: model(cuts, t) })).reduce((p, q) => q.low < p.low - 1e-9 ? q : p);
  }
  // the points at which the model is not above the best value: the minimizer is one of them
  function reach(cuts, best, o) {
    return [Math.max(o.lo, ...cuts.filter(c => c.a < 0).map(c => (best - c.b) / c.a)), Math.min(o.hi, ...cuts.filter(c => c.a > 0).map(c => (best - c.b) / c.a))];
  }
  // the log of a list of queries: what the model said before the answer, and both bounds before and after it
  function book(o, asked) {
    const cuts = []; let best = Infinity, low = -Infinity;
    return asked.map(t => {
      const c = cut(o, t), r = { t, value: c.value, slope: c.a, was: cuts.length ? model(cuts, t) : -Infinity, best0: best, low0: low };
      cuts.push(c); const m = lowest(cuts, o); best = Math.min(best, c.value); low = Math.min(m.low, best);
      return Object.assign(r, { best, low, next: m.t });
    });
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { ORACLES, HOURS, A, B, BUILD, operate, cut, model, lowest, book, reach };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  // how each oracle is drawn and named; grid and step: how finely the reader's own query moves, in the whole picture and enlarged
  const LOOK = {
    cable: { y: [0, 56], xlabel: "Cross-section t, 100 mm²", ylabel: "Yearly cost, 1,000 $", unit: "", grid: [0.1, 0.01], step: [0.5, 0.05], own: 6, d: 2, t: v => v.toFixed(2) },
    solar: { y: [5000, 8600], xlabel: "Solar plant x, MW", ylabel: "Total cost, $", unit: " MW", grid: [5, 1], step: [10, 2], own: 120, d: 0, t: v => String(Math.round(v)) }
  };
  CX.lab("c2-06-cutting-planes", function (L) {
    let name = "cable", asked = [], mine = [], own = 0, curve = false, near = false, over = false;
    const o = () => ORACLES[name], look = () => LOOK[name], rows = () => book(o(), asked), cuts = () => asked.map(t => cut(o(), t));
    const val = (v, d) => v.toLocaleString("en-US", { minimumFractionDigits: d == null ? look().d : d, maximumFractionDigits: d == null ? look().d : d }).replace("-", "−");
    const at = t => look().t(t) + look().unit, fine = () => rows()[asked.length - 1].best - rows()[asked.length - 1].low < 0.1 && name === "cable" ? 3 : undefined;

    // the picture: cuts, model, both bounds, and the region in which the lowest point of the function can still lie
    const plane = CX.Plane(L.stage, {
      x: [1, 12], y: LOOK.cable.y, get xlabel() { return look().xlabel; }, get ylabel() { return look().ylabel; }, get ratio() { return L.stage.clientWidth < 480 ? 0.95 : 0.52; },
      draw(P) {
        const list = rows(), last = list[list.length - 1], all = cuts(), [l, r] = reach(all, last.best, o()), [lo, hi] = P.x, gap = last.best - last.low;
        const bends = all.flatMap((c, i) => all.slice(i + 1).map(d => (d.b - c.b) / (c.a - d.a))).filter(t => t > l && t < r).sort((a, b) => a - b);
        P.poly([[l, last.best], ...[l, ...bends, r].map(t => [t, Math.min(last.best, model(all, t))]), [r, last.best]], "s1 faint");
        all.forEach(c => P.line([[lo, c.a * lo + c.b], [hi, c.a * hi + c.b]], "cx thin"));
        const seen = t => t >= lo - 1e-9 && t <= hi + 1e-9;
        if (curve) P.fn(t => o().ask(t).value, "ink", 330);
        P.fn(t => model(all, t), "cx thick", 660);
        P.line([[lo, last.best], [hi, last.best]], "s1 dash"); P.line([[lo, last.low], [hi, last.low]], "cx dash");
        P.line([[own, P.y[0]], [own, P.y[1]]], "soft dash thin");
        const right = own < lo + 0.7 * (hi - lo);
        if (seen(own)) P.text(own, P.y[0], (P.small ? "" : "your query ") + at(own), { dy: -8, dx: right ? 7 : -7, anchor: right ? "start" : "end", cls: "soft" });
        if (gap > 1e-6) P.dot(last.next, last.low, { r: 8, cls: "cx" });
        const taken = [];   // the number of a query is left out where a later one stands
        list.map((q, i) => [q, i]).filter(([q]) => seen(q.t) && q.value <= P.y[1]).reverse().forEach(([q, i]) => {
          const x = P.px(q.t), y = P.py(q.value), free = !taken.some(p => Math.abs(p[0] - x) < 15 && Math.abs(p[1] - y) < 15), edge = q.t > hi - 0.04 * (hi - lo);
          P.dot(q.t, q.value, { r: 5, cls: "ink", label: free ? String(i + 1) : null, dx: edge ? -7 : 7, dy: -8, anchor: edge ? "end" : "start" }); if (free) taken.push([x, y]);
        });
      }
    });
    const round = t => { const g = look().grid[+near]; return Math.round(t / g) * g; };
    plane.drag({ at: () => [own, 0], set: t => { own = round(t); plane.render(); describe(); }, get step() { return look().step[+near]; } });
    // the order of the trial points: the swing from side to side
    const path = CX.Plane(L.stage, {
      x: [1, 12], y: [0, 1], ticks: false, ylabel: "Query", get margin() { return { l: plane.px(plane.x[0]) || 58, t: 4, b: 6 }; }, get ratio() { return L.stage.clientWidth < 480 ? 0.4 : 0.2; },
      draw(P) {
        const n = asked.length, last = asked[n - 1], [lo, hi] = P.x, from = asked[Math.max(0, n - 2)];
        // the last label stands on the side away from the line; at an end of the interval there is room only on the other side, and it goes below the line
        const left = last > hi - 0.2 * (hi - lo) || from > last && last > lo + 0.15 * (hi - lo), under = left ? from < last : from > last;
        P.y = [Math.max(9, n) + 0.7, 0.3]; P.line(asked.map((t, i) => [t, i + 1]), "soft");
        asked.forEach((t, i) => { if (t >= lo - 1e-9 && t <= hi + 1e-9) P.dot(t, i + 1, { r: 3.5, cls: "ink", label: i === n - 1 && i > 1 ? at(t) : null, dx: left ? -9 : 9, dy: under ? 15 : 4, anchor: left ? "end" : "start" }); });
      }
    });
    // the frame of both pictures: the whole interval, or the region that is left with some room around it
    const room = s => name === "solar" ? s : s < 0.04 ? 0.04 : s > 0.12 && s < 0.155 ? 0.155 : s;   // the axes show two decimals: no frame whose steps need a third
    function frame() {
      const list = rows(), last = list[list.length - 1], [l, r] = reach(cuts(), last.best, o()), gap = last.best - last.low;
      if (!near) { plane.x = [o().lo, o().hi]; plane.y = look().y; }
      else if (gap > 1e-6) {
        const w = room(1.7 * (r - l)) / 2, h = room(2.7 * gap), foot = last.low - 0.3 * (h - gap);
        plane.x = [Math.max(o().lo, (l + r) / 2 - w), Math.min(o().hi, (l + r) / 2 + w)]; plane.y = [foot, foot + h];
      }
      path.x = plane.x.slice(); own = round(LX.clamp(own, plane.x[0], plane.x[1]));
    }

    L.reads({ low: ["Lower bound", "cx"], best: ["Best value", "s1"], gap: "Gap" });
    const pick = L.choice("Oracle", [["cable", "Cable"], ["solar", "Solar plant"]], v => { name = v; steps.reset(); }, "cable");
    function ask(t, self) {
      asked.push(t); if (self) mine.push(asked.length); const list = rows(), last = list[list.length - 1], gap = last.best - last.low;
      over = gap < (name === "cable" ? 0.01 : 1e-6);
      if (name === "cable" && over && !mine.length) L.win("run");
      if (self && last.value > last.best0 && last.low > last.low0 + 1e-6) L.win("poor");
      if (name === "cable" && asked.length === 3 && self && gap < 1e-9) L.win("one");
      if (name === "solar" && gap < 1e-6) L.win("kink");
      paint();
    }
    const steps = L.steps({ next: "Ask where it is lowest", every: 1100, step: () => { ask(rows()[asked.length - 1].next); return !over; },
      reset: () => {
        asked = [o().lo, o().hi]; mine = []; over = false; own = look().own; paint();
      } });
    const button = L.button("", () => { ask(own, true); if (over) steps.finish(); });
    const show = L.check("Show the function", v => { curve = v; plane.render(); });
    const enlarge = L.check("Enlarge the gap", v => { near = v; paint(); });
    const pair = L.root.querySelectorAll(".cxl-check"); LX.H("div", { class: "cxl-row", style: "column-gap:22px" }, pair[0].parentNode).append(...pair);   // side by side
    const log = L.table(L.side);
    L.goals([["run", "Let the method ask until the gap is below 0.01. Which queries bring no better value?"],
      ["poor", "Find a query of your own that returns a poor value and still raises the lower bound."],
      ["one", "Start again. Close the gap for the cable with one query of your own."],
      ["kink", "Close the gap for the solar plant. Which slope comes back from the best plan?"]]);

    // what the last answer means
    function meaning(list) {
      const r = list[list.length - 1], n = list.length, d = fine(), gap = r.best - r.low, up = r.low > r.low0 + 1e-6;
      if (n === 2) return "Two answers. The function lies on or above both lines, so its least value lies between " + val(r.low) + " and " + val(r.best) + ", in the shaded region.";
      const met = r.value - r.was < 1e-6, said = "At " + at(r.t) + " the model was at " + val(r.was, d) + ", and the oracle returns " + val(r.value, d) + (met ? ", exactly the same. " : ". ");
      const value = r.value < r.best0 - 1e-9 ? "This is the best value so far" : "The best value stays at " + val(r.best, d);
      const bound = up ? (r.value < r.best0 - 1e-9 ? ", and the" : ", but the") + " lower bound rises to " + val(r.low, d) + "." : ", and the lower bound stays at " + val(r.low, d) + ".";
      if (gap < 1e-6) return said + (Math.abs(r.slope) < 1e-9 ? "The slope is zero, so no value is lower. One horizontal cut closes the gap."
        : "The bounds are equal, so " + val(r.best) + " is the least value. The slope here is " + val(r.slope) + ", not zero: the function has a kink, and the cuts from both sides meet in it.");
      return said + value + bound + (over ? " The gap is below 0.01, from values and slopes alone." : "");
    }
    function describe() {
      const last = rows()[asked.length - 1]; button.textContent = "Ask at " + at(own);
      plane.aria("Model of the function after " + asked.length + " queries. Lower bound " + val(last.low, fine()) + ", best value " + val(last.best, fine()) + ". Your query: " + at(own) + "; the left and right arrow keys move it.");
    }
    function paint() {
      const list = rows(), last = list[list.length - 1], d = fine(), gap = last.best - last.low, small = L.stage.clientWidth < 480;
      L.read("low", val(last.low, d)); L.read("best", val(last.best, d)); L.read("gap", val(gap, d), gap < (name === "cable" ? 0.01 : 1e-6) ? "ok" : "");
      const num = (v, k) => ({ t: val(v, k), nr: true });
      log.set({ caption: "The log", head: [small ? "No." : "Query", "At", "Value", "Slope", "Lower", "Best"], rows: list.map((r, i) => {
        const k = name === "cable" && r.best - r.low < 0.1 ? 3 : undefined;
        return [i + 1, { t: look().t(r.t), nr: true, cls: mine.includes(i + 1) ? "on" : "" }, num(r.value, small ? undefined : k), num(r.slope), num(r.low, k), num(r.best, k)];
      }), last: true });
      log.el.style.cssText = "max-height:" + (small ? "none" : "400px") + ";overflow:auto"; log.el.querySelector("caption").style.textAlign = "left";
      log.el.querySelectorAll("th, td").forEach(e => { e.style.paddingRight = e.nextSibling ? small ? "6px" : "8px" : 0; });
      L.say(meaning(list), over ? "ok" : ""); frame(); describe();
      path.aria("Trial points in order: " + asked.map(t => look().t(t)).join(", ") + ".");
      plane.render(); path.render();
    }
    steps.reset();
    L.demo(st => {
      enlarge.set(st === "near"); pick.set(st.startsWith("solar") ? "solar" : "cable"); const go = k => { for (let i = 0; i < k; i++) steps.step(); return true; };
      if (st === "start" || st === "solar") return true;
      if (st === "mid" || st === "near") return go(3);
      if (st === "end") { show.set(true); return go(7); }
      if (st === "one") { own = 4; ask(4, true); return true; }
      if (st === "solarend") { show.set(true); return go(2); }
    });
  });
})();
