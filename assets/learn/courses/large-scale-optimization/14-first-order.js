/* 14-first-order.js — the lab of the first-order session: the primal-dual hybrid gradient method on a dispatch with two plants. One picture
   follows the total output and the price from iteration to iteration: along the supply, then in a spiral around the point where the supply
   meets the load. The other shows what the iterates prove: the best bound, the best repaired dispatch, and the cost of the iterate, which is
   neither. A table keeps the steps that were tried. The price answers the announced output (the method) or the new output (no announcement).
   Pure model (Node: _tests/courses/test_c2-14-first-order.js): COST, CAP, BEST, STEPS, MOST, TOL, bound, repair, start, round, run, gap, settles, proves. */
(function () {
  "use strict";
  const COST = [1, 3], CAP = 0.8, LOAD = 1, BEST = 1.4, MOST = 100, TOL = 1e-4;   // outputs in 100 MWh, prices in $10/MWh, costs in $1,000
  const STEPS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.1, 1.15, 1.16, 1.2, 1.3];
  const bound = y => LOAD * y + Math.min(0, COST[0] - y) * CAP + Math.min(0, COST[1] - y) * LOAD;   // plant 2 at most serves the whole load
  const repair = x => [Math.min(x[0], LOAD), LOAD - Math.min(x[0], LOAD)], cost = x => COST[0] * x[0] + COST[1] * x[1];
  const start = { k: 0, x: [0, 0], said: 0, miss: LOAD, y: 0, heard: 0, own: 0, low: 0, high: 3, best: 0, top: 3 };
  // one iteration: both plants step, announce their new output and its change (or the new output only), and the price steps
  function round(s, step, ahead) {
    const x = [Math.min(CAP, Math.max(0, s.x[0] - step * (COST[0] - s.y))), Math.max(0, s.x[1] - step * (COST[1] - s.y))];
    const made = x[0] + x[1], said = ahead ? 2 * made - s.x[0] - s.x[1] : made, y = s.y + step * (LOAD - said), low = bound(y), high = cost(repair(x));
    return { k: s.k + 1, x, said, miss: LOAD - made, y, heard: s.y, own: cost(x), low, high, best: Math.max(s.best, low), top: Math.min(s.top, high) };
  }
  const run = (step, ahead, k) => { const out = [start]; while (out.length <= k) out.push(round(out[out.length - 1], step, ahead)); return out; };
  const gap = s => (s.top - s.best) / s.top, off = s => Math.max(Math.abs(s.x[0] - CAP), Math.abs(s.x[1] - 0.2), Math.abs(s.y - 3));
  // the first iteration from which on outputs and price stay within TOL of the optimum, and the first that proves a gap below 1%; null: never
  const settles = (step, ahead) => { const o = run(step, ahead, 2000); let k = o.length; while (k > 0 && off(o[k - 1]) <= TOL) k--; return k > 1900 ? null : k; };
  const proves = (step, ahead, tol) => { const k = run(step, ahead, 2000).findIndex(s => gap(s) < tol); return k < 0 ? null : k; };
  if (typeof module !== "undefined" && module.exports) module.exports = { COST, CAP, BEST, STEPS, MOST, TOL, bound, repair, cost, start, round, run, gap, off, settles, proves };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, H = window.LX.H;
  CX.lab("c2-14-first-order", function (L) {
    let at = STEPS.indexOf(0.5), ahead = true, zoom = false, k = 6, path = [], rest = null;
    const tried = [], step = () => STEPS[at], now = () => path[path.length - 1], n = (v, d) => (v < 0 ? "−" : "") + Math.abs(v).toFixed(d), v4 = v => n(v, 4).replace(/\.?0+$/, ""), pct = v => (100 * v).toFixed(v < 0.0995 ? 2 : 1) + "%";
    const facts = {}, about = (t, a) => facts[t + " " + a] = facts[t + " " + a] || { t, a, settled: settles(t, a), proof: proves(t, a, 0.01) };   // each setting is run once

    const pair = H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:10px 18px" }, L.stage);
    const plane = CX.Plane(H("div", null, pair), {
      x: [0, 1.4], y: [0, 4], xlabel: "Total output", ylabel: "Price", ratio: 0.98, max: 350,
      draw(P) {
        const inside = s => s.x[0] + s.x[1] >= P.x[0] && s.x[0] + s.x[1] <= P.x[1] && s.y >= P.y[0] && s.y <= P.y[1];
        P.line([[0, 0], [0, 1], [CAP, 1], [CAP, 3], [P.x[1], 3]], "soft dash"); P.line([[LOAD, P.y[0]], [LOAD, P.y[1]]], "good");
        P.line(path.map(s => [s.x[0] + s.x[1], s.y]), "ink thin"); path.slice(0, -1).filter(inside).forEach(s => { P.dot(s.x[0] + s.x[1], s.y, { r: 2.4, cls: "ink" }).style.strokeWidth = 0; });
        P.text(LOAD, P.y[0], "load", { dx: 7, dy: -10, cls: "good" });
        if (zoom) P.text(CAP, P.y[0], "supply", { dx: 7, dy: -10, cls: "soft" }); else P.text(CAP, P.y[0] + 0.3 * (P.y[1] - P.y[0]), "supply", { dx: -7, dy: 0, anchor: "end", cls: "soft" });
        P.dot(LOAD, 3, { r: 4, cls: "good" }); const s = now(); if (inside(s)) P.dot(s.x[0] + s.x[1], s.y, { r: 6.5, cls: "cx" });
        else P.text(P.x[1], P.y[1], "price " + v4(s.y) + ", outside this view", { dx: -6, dy: 15, anchor: "end", cls: "cx" });
      }
    });
    const proof = CX.Plane(H("div", null, pair), {
      x: [0, 25], y: [0, 3.2], xlabel: "Iteration", ylabel: "Cost", ratio: 0.98, max: 350,
      draw(P) {
        P.line([[0, BEST], [P.x[1], BEST]], "good dash");
        P.line(path.map(s => [s.k, s.own]), "ink thin"); P.line(path.map(s => [s.k, s.best]), "s2 thick"); P.line(path.map(s => [s.k, s.top]), "cx thick");
        const s = now(), dot = (v, cls) => { if (v >= P.y[0] && v <= P.y[1]) P.dot(s.k, v, { r: 4.5, cls }); }; dot(s.own, "ink"); dot(s.best, "s2"); dot(s.top, "cx");
        if (!zoom) P.text(P.x[1], P.y[1], "dashed: optimal cost, 1.4", { dx: -6, dy: 15, anchor: "end", cls: "good" });   // zoomed in, the axis names it
      }
    });
    const log = L.table(L.stage); log.el.style.marginBottom = "0";

    L.reads({ k: "Iteration", miss: "Load missing", own: ["Cost of the iterate", "ink"], low: ["Best bound", "s2"], top: ["Best repaired dispatch", "cx"], gap: "Gap" });
    const again = () => { const was = k; T.reset(); show(was); if (was >= MOST) T.finish(); };           // another setting, after the same number of iterations
    const dial = L.slider({ label: "Both steps", min: 0, max: STEPS.length - 1, step: 1, value: at, fmt: i => STEPS[i] + (2 * STEPS[i] * STEPS[i] < 1 ? ", guaranteed" : ", not guaranteed"), onChange: v => { at = v; again(); } });
    const kind = L.choice("The price responds to", [["ahead", "the announced output"], ["new", "the new output"]], v => { ahead = v === "ahead"; again(); }, "ahead");
    const T = L.steps({ next: "Next iteration", run: "Run", again: "Start again", every: 90, reset: () => show(0), step: () => { if (k < MOST) show(k + 1); return k < MOST; } });
    const near = L.check("Zoom to the optimum", v => { zoom = v; show(k); }, zoom);
    L.goals([["a", "With steps of 0.5, stop where the gap is below 1% although a fifth of the load is missing."],
      ["b", "Find a step that settles in fewer than 20 iterations. Does the theorem cover it?"],
      ["c", "Find the largest step on the slider that settles, and look at 30 iterations of the next one."],
      ["d", "Let the price answer the new output, and try three steps. Do the iterates settle? Does the gap close?"]]);

    // what the state means
    function says(s) {
      const t = step(), f = about(t, ahead), closed = gap(s) < 0.01, moved = (v4(s.y) === v4(s.heard) ? "stays at " : s.y > s.heard ? "rises to " : "falls to ") + v4(s.y);
      const proven = closed ? " The best bound and the best repaired dispatch are " + (gap(s) < 5e-5 ? "less than 0.01%" : pct(gap(s))) + " apart." : "";
      if (s.k === 0) return ["Nothing is produced, and the price is 0. All of the load is missing, so the price will rise by " + t + "."];
      if (f.settled !== null && s.k >= f.settled) return ["Settled: from iteration " + f.settled + " on, the outputs and the price are within 0.0001 of the optimum." + (2 * t * t < 1 ? "" : " The theorem does not promise this for steps of " + t + ".") , "ok"];
      if (s.x[0] === 0) return ["At a price of " + v4(s.heard) + " no plant earns anything, so both stay at zero. The price " + moved + "."];
      if (s.x[0] < CAP) return ["Plant 1 earned " + v4(s.heard - 1) + " per unit and now produces " + v4(s.x[0]) + ". " + (ahead ? "The announced outputs" : "The outputs") + " add up to " + v4(s.said) + ", and the price " + moved + "." + proven];
      if (s.x[1] === 0 && s.y <= 3 && s.k < 12 / t) return ["Plant 1 is at its limit, and plant 2 waits for a price of 3. A fifth of the load is missing, and the price " + moved + "." + (closed ? proven + " The dispatch is proven before the iterate serves the load." : "")];
      if (f.settled === null) return [(ahead ? "The error changes sides in every iteration and no longer shrinks. Steps of " + t + " never settle." : "The price answers too late, and the iterates circle around the optimum. Without the announcement no step settles.") +
        (closed ? proven + " The proof does not need iterates that come to rest." : ""), "no"];
      return ["Plant 1 stays at its limit. Plant 2 produces " + n(s.x[1], 3) + ", the outputs " + (Math.abs(s.miss) < 5e-4 ? "meet the load to three digits" : s.miss > 0 ? "leave " + n(s.miss, 3) + " missing" : "exceed the load by " + n(-s.miss, 3)) + ", and the price " + moved + "." + proven + (f.settled > MOST ? " This step settles from iteration " + f.settled + " on." : "")];
    }
    function show(i) {
      k = i; path = run(step(), ahead, k); const s = now(), f = about(step(), ahead), closed = gap(s) < 0.01;
      if (k > 0 && !tried.includes(f)) tried.push(f);
      if (k >= 30 && (step() === 1.15 || step() === 1.16) && ahead) f.seen = true;
      clearTimeout(rest); if (ahead && step() === 0.5 && closed && s.miss > 0.19) rest = setTimeout(() => L.win("a"), 700);   // only if the reader stops here
      if (k >= f.settled && f.settled !== null && f.settled < 20) L.win("b");
      if (about(1.15, true).seen && about(1.16, true).seen) L.win("c");
      if (tried.filter(q => !q.a).length >= 3 && !ahead && k >= 20) L.win("d");
      L.read("k", String(k)); L.read("miss", s.miss < -5e-4 ? "none, " + n(-s.miss, 3) + " too much" : n(Math.max(0, s.miss), 3), Math.abs(s.miss) > 5e-4 ? "no" : "ok"); L.read("own", n(s.own, 3)); L.read("low", n(s.best, 4)); L.read("top", n(s.top, 4));
      L.read("gap", pct(gap(s)), closed ? "ok" : "");
      const rows = tried.slice(-6); if (k > 0 && !rows.includes(f)) rows[0] = f;
      log.set({ caption: "Steps tried, from zero", head: ["Both steps", "Output the price answers", "τσ‖A‖²", "Gap below 1% from", "Settled from"],
        rows: rows.map(q => [String(q.t), q.a ? "announced" : "new", n(2 * q.t * q.t, 3), q.proof === null ? "never" : String(q.proof), q.settled === null ? "never" : String(q.settled)].map((v, i) => ({ t: v, nr: i > 1, cls: q === f ? "on" : "" }))) });
      const w = says(s); L.say(w[0], w[1] || "");
      plane.x = zoom ? [0.7, 1.3] : [0, 1.4]; plane.y = zoom ? [2.6, 3.4] : [0, 4]; proof.x = [0, k <= 25 ? 25 : k <= 50 ? 50 : 100]; proof.y = zoom ? [1.3, 1.5] : [0, 3.2];
      plane.aria("Total output and price after iteration " + k + ": " + n(s.x[0] + s.x[1], 3) + " and " + v4(s.y) + ". The supply meets the load at output 1 and price 3.");
      proof.aria("After iteration " + k + " the best bound is " + n(s.best, 4) + ", the best repaired dispatch costs " + n(s.top, 4) + ", and the iterate costs " + n(s.own, 3) + ". The optimal cost is 1.4.");
      plane.render(); proof.render();
    }
    show(6);
    L.demo(st => {
      const put = (t, a, i, z) => { at = STEPS.indexOf(t); ahead = a; zoom = !!z; dial.set(at); kind.set(a ? "ahead" : "new", true); near.set(zoom, true); T.reset(); show(i); return true; };
      if (st === "start") return put(0.5, true, 6);
      if (st === "mid") return put(0.5, true, 40, true);
      if (st === "zero") return put(0.5, true, 0);
      if (st === "proof") return put(0.5, true, 18);
      if (st === "circle") return put(0.5, false, 40, true);
      if (st === "best") return put(1, true, 13);
      if (st === "slow") return put(1.15, true, 100, true);
      if (st === "never") return put(1.16, true, 40);
      return null;
    });
  });
})();
