/* 13-admm.js — the lab of the ADMM session: two areas answer a coordinator who sends the price alone (dual ascent), or the price and a
   penalty on what is still missing (ADMM). One picture follows the price from round to round. The other shows the two outputs: on one
   line the load is met, on the other the marginal costs are equal, and the optimum is where the lines cross. A small penalty keeps the
   outputs near the second line, a large one near the first.
   Pure model (Node: _tests/courses/test_c2-13-admm.js): LOAD, SLOPE, STEPS, MOST, TOL, cost, bound, repair, start, round, run, gap, left. */
(function () {
  "use strict";
  const LOAD = 400, SLOPE = [0.2, 0.05], MOST = 40, TOL = 1e-3;               // the marginal cost of area i is SLOPE[i] times its output, $/MWh
  const STEPS = [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.1, 0.125, 0.2, 0.25, 0.5, 1], ANSWER = 1 / SLOPE[0] + 1 / SLOPE[1];   // MW per $/MWh
  const cost = p => (SLOPE[0] * p[0] * p[0] + SLOPE[1] * p[1] * p[1]) / 2;
  const bound = price => LOAD * price - Math.max(0, price) * price * ANSWER / 2;                       // the dual function, outputs at least zero
  const repair = p => { const s = p[0] + p[1]; return s > 1e-9 ? p.map(q => q * LOAD / s) : null; };  // both outputs scaled to the load
  const start = { k: 0, p: [0, 0], price: 0, miss: LOAD, off: 0, plan: null, low: 0, high: Infinity, best: 0, top: Infinity };
  // one round: the answers to the last price, what is missing, the new price; the bound belongs to the new price
  function round(s, mode, step) {
    const p = s.p.slice();
    SLOPE.forEach((m, i) => { p[i] = Math.max(0, mode === "price" ? s.price / m : (s.price + step * (LOAD - p[1 - i])) / (m + step)); });   // area 2 hears the new output of area 1
    const miss = LOAD - p[0] - p[1], price = s.price + step * miss, plan = repair(p), low = bound(price), high = plan ? cost(plan) : Infinity;
    return { k: s.k + 1, p, heard: s.price, miss, price, plan, low, high, off: SLOPE[0] * p[0] - SLOPE[1] * p[1], best: Math.max(s.best, low), top: Math.min(s.top, high) };
  }
  const run = (mode, step, k) => { const out = [start]; while (out.length <= k) out.push(round(out[out.length - 1], mode, step)); return out; };
  const gap = s => isFinite(s.top) ? (s.top - s.best) / s.top : Infinity;
  // what one round leaves of an error in the price while both areas run; a negative number changes sides
  const left = (mode, step) => mode === "price" ? 1 - step * ANSWER : (SLOPE[0] * SLOPE[1] + step * step) / ((SLOPE[0] + step) * (SLOPE[1] + step));
  if (typeof module !== "undefined" && module.exports) module.exports = { LOAD, SLOPE, STEPS, MOST, TOL, cost, bound, repair, start, round, run, gap, left };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, H = window.LX.H;
  CX.lab("c2-13-admm", function (L) {
    let mode = "price", at = STEPS.indexOf(0.1), k = 6, path = [], settled = false;
    const seen = {}, SAME = ["price 0.02", "penalty 0.05", "penalty 0.2"], step = () => STEPS[at], now = () => path[path.length - 1];
    const num = (v, d) => CX.fmt(+v.toFixed(d == null ? (Math.abs(v) < 100 ? 1 : 0) : d)), usd = (v, d) => (v < 0 ? "−" : "") + "$" + (d == null && Math.abs(v) < 100 && Math.abs(v - Math.round(v)) > 0.005 ? Math.abs(v).toFixed(2) : num(Math.abs(v), d == null ? 0 : d));

    const pair = H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:10px 18px" }, L.stage);
    const prices = CX.Plane(H("div", null, pair), {
      x: [0, 8], y: [-30, 60], xlabel: "Round", ylabel: "Price, $/MWh", ratio: 0.98, max: 350,
      draw(P) {
        P.line([[0, 16], [P.x[1], 16]], "good dash"); P.text(P.x[1], P.far ? P.y[0] : P.y[1], "dashed: optimal price, $16", { dx: -6, dy: P.far ? -8 : 15, anchor: "end", cls: "good" });
        P.line(path.map(s => [s.k, s.price]), "cx"); path.forEach(s => { if (path.length < 18 || s.k === k) P.dot(s.k, s.price, { r: s.k === k ? 6.5 : 4, cls: "cx" }); });
      }
    });
    const plans = CX.Plane(H("div", null, pair), {
      x: [0, 400], y: [0, 400], xlabel: "Area 1, MW", ylabel: "Area 2, MW", ratio: 0.98, max: 350,
      draw(P) {
        const s = now(), wide = P.y[1] > 400, far = P.y[1] > 1000;
        P.line([[0, LOAD], [LOAD, 0]], "good"); P.line([[0, 0], [P.y[1] * SLOPE[1] / SLOPE[0], P.y[1]]], "soft dash");
        if (wide) { if (!far) P.text(250, 150, "load met", { dx: -4, dy: 17, anchor: "end", cls: "good" }); P.text(0.85 * P.x[1], 0.85 * P.y[1], "equal marginal costs", { dx: -10, anchor: "end", cls: "soft" }); }
        else { P.text(250, 150, "load met", { dx: 10, dy: 0, cls: "good" }); P.text(100, 400, "equal marginal costs", { dx: 8, dy: 15, cls: "soft" }); }
        const walk = [[0, 0]]; path.slice(1).forEach(q => { if (mode === "penalty") walk.push([q.p[0], walk[walk.length - 1][1]]); walk.push(q.p.slice()); });
        P.line(walk, "ink thin"); path.slice(1, -1).forEach(q => { if (path.length < 18) P.dot(q.p[0], q.p[1], { r: 3, cls: "ink" }); });
        if (k > 0 && s.plan) {
          if (Math.abs(s.miss) > 1) P.line([s.p, [s.p[0], LOAD - s.p[0]]], "bad thick");
          if (Math.abs(s.off) > 0.05) P.line([s.p, [s.p[1] * SLOPE[1] / SLOPE[0], s.p[1]]], "warn thick");
          P.dot(s.plan[0], s.plan[1], { r: 7, cls: "cx" });
        }
        if (k > 0) P.dot(s.p[0], s.p[1], { r: 5, cls: "ink" });
        P.dot(80, 320, { r: 3.5, cls: "good" }); P.text(80, 320, "optimum", far ? { dx: 12, dy: -1, cls: "good" } : wide ? { dx: 10, dy: 30, cls: "good" } : { dx: 12, dy: 4, cls: "good" });
      }
    });
    const log = L.table(L.stage); log.el.style.marginBottom = "0";

    L.reads({ miss: ["Missing, MW", "bad"], off: ["Marginal costs differ, $/MWh", "warn"], low: "Best bound, $", top: ["Best repaired plan, $", "cx"], gap: "Gap", k: "Rounds" });
    const again = () => { const was = k; T.reset(); show(was); };                                        // another setting, after the same number of rounds
    const kind = L.choice("The coordinator sends", [["price", "the price alone"], ["penalty", "price and penalty"]], v => { mode = v; again(); }, mode);
    const dial = L.slider({ label: "Step or penalty, $/MWh per MW", min: 0, max: STEPS.length - 1, step: 1, value: at, fmt: i => STEPS[i], onChange: v => { at = v; again(); } });
    const T = L.steps({ next: "Next round", run: "Run", again: "Start again", every: 300, reset: () => show(0), step: () => { if (!(gap(now()) <= TOL || k >= MOST)) show(k + 1); return !(gap(now()) <= TOL || k >= MOST); } });
    L.goals([["a", "With the price alone, find the largest step on the slider that settles. Show what the next one does."],
      ["b", "With price and penalty, bring the gap below 0.1% in five rounds."],
      ["c", "Three settings send the prices $8, $12, $14 and $15. Find all three."],
      ["d", "Leave less than 5 MW missing with a repaired plan that costs more than three times the optimum."]]);

    // what the state means
    function says(s) {
      const f = left(mode, step()), closed = gap(s) <= TOL, twin = k >= 4 && SAME.indexOf(mode + " " + step()) >= 0 ? " This is one of the settings with the prices $8, $12, $14, $15; " + SAME.filter(x => seen[x]).length + " of 3 found." : "";
      if (k === 0) return [mode === "price" ? "At a price of $0 nobody produces and all 400 MW are missing. The first step moves the price to " + usd(step() * LOAD) + "." :
        "The price is $0 and both outputs are 0. Area 1 will hear that 400 MW are open, and area 2 what area 1 leaves of them."];
      if (closed) return [(usd(s.best, 1) === usd(s.top, 1) ? "Bound and repaired plan meet at $3,200" : "The optimum lies between " + usd(s.best, 1) + " and " + usd(s.top, 1) + ", less than 0.1% apart") + ". It took " + settledAt() + " rounds. " + (mode === "price" ?
        "The repaired plan was the best one as soon as the areas produced, because scaling keeps equal marginal costs equal. Only its proof was missing." : "") + twin, "ok"];
      if (mode === "price") {
        const made = s.p[0] + s.p[1], move = "At " + usd(s.heard) + " the areas produce " + num(made) + " MW, " + num(Math.abs(s.miss)) + (s.miss > 0 ? " too little" : " too much") + ". The next price is " + usd(s.price) + ". ";
        if (Math.abs(f) > 1 + 1e-9) return [move + (s.heard >= 0 ? "The error changes sides and grows by " + num(100 * (Math.abs(f) - 1), 0) + "%, so this step never settles." : "Both areas produce nothing at a negative price, so it climbs back, and the swing starts again."), "no"];
        if (Math.abs(f) > 1 - 1e-9) return [move + "The error changes sides and stays as large as it was. The price swings between $0 and $32 without end.", "no"];
        return [move + (Math.abs(f) < 1e-9 ? "One round removes the whole error." : "Each round leaves " + num(100 * Math.abs(f), 0) + "% of the error" + (f < 0 ? " and changes its side." : ".")) + twin];
      }
      const text = "Area 1 produces " + num(s.p[0]) + " MW and area 2 " + num(s.p[1]) + " MW. ", dear = s.high / 3200, apart = usd(Math.abs(s.off)) + " per megawatt-hour";
      if (s.miss < 5 && dear > 1.5) return [text + "Only " + num(s.miss) + " MW are missing, yet the repaired plan costs " + num(dear, 1) + " times the optimum. Area 1 answered first and took most of the load. From there the split between the areas changes slowly.", "no"];
      if (s.miss / LOAD > 4 * Math.abs(s.off) / 16) return [text + "Their proportion is nearly right: the marginal costs differ by " + apart + ". But " + num(s.miss) + " MW are missing, and the price rises by only " + usd(s.price - s.heard) + "." + twin];
      return [text + "With " + num(s.miss) + " MW missing the price rises to " + usd(s.price) + ". The marginal cost of area " + (s.off > 0 ? "1 is " : "2 is ") + apart + " higher than that of area " + (s.off > 0 ? "2." : "1.") + twin];
    }
    const settledAt = () => path.findIndex(s => gap(s) <= TOL);
    function show(n) {
      k = n; path = run(mode, step(), k); const s = now(), id = mode + " " + step(), most = Math.max(...path.map(q => q.p[1])), lo = Math.min(...path.map(q => q.price)), hi = Math.max(...path.map(q => q.price)), wild = lo < 0 || hi > 20;
      settled = gap(s) <= TOL; if (k >= 4) seen[id] = true; if (settled) seen[id + " settled"] = true;
      if (seen["price 0.07 settled"] && seen["price 0.08"]) L.win("a");
      if (mode === "penalty" && settled && settledAt() <= 5) L.win("b");
      if (SAME.every(x => seen[x])) L.win("c");
      if (k > 0 && Math.abs(s.miss) < 5 && s.high > 9600 && isFinite(s.high)) L.win("d");
      L.read("miss", num(s.miss)); L.read("off", num(Math.abs(s.off))); L.read("low", num(s.best, 1)); L.read("top", isFinite(s.top) ? num(s.top, 1) : "none");
      L.read("gap", isFinite(gap(s)) ? num(100 * gap(s), gap(s) < 0.01 ? 2 : 1) + "%" : "unknown", settled ? "ok" : ""); L.read("k", String(k));
      log.set({ caption: "The log, in MW, $/MWh and $", head: ["Round", "Area 1", "Area 2", "Missing", "New price", "Lower bound", "Repaired plan"], rows: path.slice(1).slice(-5).map(q => [{ t: String(q.k) }].concat([num(q.p[0]), num(q.p[1]), num(q.miss),
        num(q.price, 2), num(q.low, 1), isFinite(q.high) ? num(q.high, 1) : "none"].map(t => ({ t, nr: true })))) });
      const t = says(s); L.say(t[0], t[1] || "");
      prices.x = [0, k <= 8 ? 8 : k <= 16 ? 16 : 40]; prices.far = lo < -30 || hi > 50;
      prices.y = prices.far ? [lo - 0.16 * (hi - lo), hi + 0.06 * (hi - lo)] : wild ? [-30, 60] : [0, 24]; plans.y = [0, most > 1000 ? 1.06 * most : most > 400 ? 1000 : 400]; plans.x = [0, plans.y[1] / (most > 400 ? 4 : 1)];
      prices.aria("Price after every round, up to round " + k + ": " + path.slice(-4).map(q => num(q.price, 2)).join(", ") + " dollars per megawatt-hour. The optimal price is 16.");
      plans.aria("Outputs of the two areas after round " + k + ": " + num(s.p[0]) + " and " + num(s.p[1]) + " megawatts. " + num(s.miss) + " megawatts are missing. The optimum is 80 and 320 megawatts.");
      prices.render(); plans.render();
    }
    show(6);
    L.demo(st => {
      const put = (m, v, n) => { mode = m; at = STEPS.indexOf(v); kind.set(m, true); dial.set(at); T.reset(); show(n); return true; };
      if (st === "start") return put("price", 0.1, 6);
      if (st === "mid") return put("penalty", 0.05, 4);
      if (st === "zero") return put("price", 0.1, 0);
      if (st === "swing") return put("price", 0.08, 8);
      if (st === "good") return put("price", 0.07, 13);
      if (st === "small") return put("penalty", 0.01, 6);
      if (st === "large") return put("penalty", 1, 1);
      if (st === "best") return put("penalty", 0.1, 5);
    });
  });
})();
