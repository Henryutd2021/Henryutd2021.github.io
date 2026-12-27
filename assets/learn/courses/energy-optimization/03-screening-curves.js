/* 03-screening-curves.js — the lab of the third session: the annual cost of one megawatt against its hours (above) and the load of a
   year, sorted (below), over the same axis. The reader moves the ends of the cost lines: the left end is the fixed cost, the right end
   the running cost. The lowest line wins; where it changes, the load below is cut into the blocks of the plants. "Not served" is the
   fourth line, without a fixed cost. The first 120 hours can be enlarged, because this line is decided there.
   A slice that runs exactly the breakeven hours goes to the option with the lower fixed cost, as in the Python cell of the page.
   Pure model (Node: _tests/courses/test_c1-03-screening-curves.js): T, ISLAND, spans, loadAt, plan. */
(function () {
  "use strict";
  const T = 8760, PEAK = 1000, FALL = 0.05, LOW = PEAK - FALL * T, NAMES = ["Base", "Mid", "Peaker", "Not served"];
  const ISLAND = { F: [339, 159, 99], c: [10, 40, 100], V: 10000 };                  // $1,000 per MW per year; $ per MWh; $ per MWh
  const options = s => [0, 1, 2].map(i => ({ F: s.F[i], c: s.c[i] })).concat([{ F: 0, c: s.V }]);
  // the hours between which each option is the cheapest, [from, to], or null
  function spans(opt) {
    return opt.map((a, i) => {
      let lo = 0, hi = T;
      opt.forEach((b, j) => {
        const dF = 1000 * (a.F - b.F), dc = b.c - a.c;                               // a is cheaper than b where dF < dc h
        if (j === i) return;
        if (dc > 0) lo = Math.max(lo, dF / dc); else if (dc < 0) hi = Math.min(hi, dF / dc);
        else if (dF > 0 || (dF === 0 && j < i)) hi = -1;
      });
      return hi - lo > 1e-6 ? [lo, hi] : null;
    });
  }
  // the lowest load that is exceeded in at most h hours: a straight line from 1,000 to 562 MW, or the hours of a real year, sorted
  const loadAt = (h, sorted) => h >= T ? 0 : sorted ? sorted[Math.floor(h + 1e-9)] : PEAK - FALL * h;
  // energy of the load below the height y, MWh a year, for the straight line
  const below = y => y <= LOW ? T * y : T * LOW + ((PEAK - LOW) * (PEAK - LOW) - (PEAK - y) * (PEAK - y)) / (2 * FALL);
  // the least-cost plan: blocks of the load [bottom, top], MW; energy, MWh; cost of the year, million $
  function plan(s, sorted) {
    const opt = options(s), span = spans(opt), block = span.map(p => p ? [loadAt(p[1], sorted), loadAt(p[0], sorted)] : [0, 0]);
    const E = block.map(b => sorted ? sorted.reduce((e, d) => e + Math.max(0, Math.min(d, b[1]) - b[0]), 0) : below(b[1]) - below(b[0]));
    const K = block.map(b => b[1] - b[0]), cost = opt.reduce((v, o, i) => v + 1000 * o.F * K[i] + o.c * E[i], 0) / 1e6;
    return { span, block, K, E, cost, dark: span[3] ? span[3][1] : 0 };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { T, ISLAND, options, spans, loadAt, plan };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  CX.lab("c1-03-screening-curves", function (L, data) {
    const year = data.island_2025.columns.load.slice().sort((a, b) => b - a), CLS = ["base", "mid", "peak", "bad"];
    const fresh = () => ({ F: ISLAND.F.slice(), c: ISLAND.c.slice(), V: ISLAND.V });
    let s = fresh(), sorted = null, zoom = false, plant = 1, end = 1, pick = false, moved = false;    // end 0: fixed cost, 1: running cost
    const top = 600, fmt = CX.fmt, one = v => fmt(Math.round(v * 10) / 10), hrs = h => h < 10 && h % 1 ? h.toFixed(2) : fmt(Math.round(h));
    const cost = (i, h) => (i < 3 ? s.F[i] + s.c[i] * h / 1000 : s.V * h / 1000);
    let r = plan(s, sorted);
    // the two ends of a line that can be moved; the right one stands where the line leaves the picture
    const tip = (i, e) => { const h = e ? Math.min(0.96 * T, (0.94 * top - s.F[i]) / Math.max(s.c[i], 0.01) * 1000) : 0; return [h, cost(i, h)]; };
    const ends = () => zoom ? [[0, 0], [1, 0], [2, 0]] : [[0, 0], [0, 1], [1, 0], [1, 1], [2, 0], [2, 1]];
    const cuts = () => r.span.filter(p => p && p[1] < T).map(p => p[1]).sort((a, b) => a - b);

    const M = { l: 70, r: 12, t: 12, b: 26 };
    const lines = CX.Plane(L.stage, {
      x: [0, T], y: [0, top], ylabel: "$1,000 per MW per year", ratio: 0.66, max: 300, margin: M,
      draw(P) {
        const X = P.x[1];
        cuts().forEach(h => P.line([[h, 0], [h, top]], "soft thin dash"));
        [3, 2, 1, 0].forEach(i => {
          const a = r.span[i];
          P.line([[0, cost(i, 0)], [X, cost(i, X)]], CLS[i] + " thin" + (a ? "" : " dash"));
          if (a && a[0] < X) P.line([[a[0], cost(i, a[0])], [Math.min(a[1], X), cost(i, Math.min(a[1], X))]], CLS[i] + " thick");
        });
        // the running cost stands at the right end of a line: below the lowest line, above the others, below and to the right of a neighbor's end
        if (zoom) {
          [0, 1, 2].forEach(i => P.text(X, cost(i, X), NAMES[i], { dx: -6, dy: -7, anchor: "end" }));
          const h = 500 / s.V * 1000, left = h > 0.7 * X; if (h < X) P.text(h, 500, NAMES[3], { dx: left ? -8 : 8, dy: 4, anchor: left ? "end" : "start" });
        }
        else [0, 1, 2].map(i => [i, tip(i, 1), NAMES[i] + ", $" + s.c[i] + (P.small ? "" : "/MWh")]).sort((a, b) => b[1][0] - a[1][0]).forEach(([i, p, t], k, all) => {
          const low = [0, 1, 2].every(j => cost(j, p[0]) >= p[1]), q = all[k + 1], x = P.px(p[0]), w = 7.2 * t.length;
          const right = q && Math.abs(P.py(q[1][1]) - P.py(p[1])) < 18 && x - P.px(q[1][0]) < w + 16;
          P.text(p[0], p[1], t, right ? { dx: Math.min(13 + w, P.px(X) - 3 - x), dy: 23, anchor: "end" } : { dx: low ? 6 : -10, dy: low ? 22 : -8, anchor: "end" });
        });
        const at = ends().sort((a, b) => (a[0] === plant && a[1] === end) - (b[0] === plant && b[1] === end));      // the selected end on top
        at.forEach(([i, e], k) => {
          const p = tip(i, e), on = k === at.length - 1;
          P.dot(p[0], p[1], { r: on ? 9 : 5.5, cls: on ? "ink" : CLS[i] }); if (on) P.dot(p[0], p[1], { r: 5, cls: CLS[i] });
          if (on && !e) P.text(p[0], p[1], "$" + fmt(1000 * s.F[i]), { dx: zoom && P.small ? 62 : 11, dy: s.F.every(f => f >= s.F[i]) ? 21 : -10 });      // 62: past the hours at the axis
        });
        // the breakeven hours, to the right of their lines; to the left where the next line or the border is close, one line of type higher where that has no room
        const c = cuts().filter(h => h <= X && P.px(h) - P.px(0) > (zoom ? 14 : 24));
        c.forEach((h, k) => {
          const near = (c[k + 1] === undefined ? P.px(X) + 8 : P.px(c[k + 1])) - P.px(h) < 60, left = near && P.px(h) - P.px(0) > 60;
          P.text(h, 0, hrs(h) + " h", { dx: left ? -5 : 5, dy: near && !left ? -25 : -7, anchor: left ? "end" : "start", cls: "ink b" });
        });
      }
    });
    const load = CX.Plane(L.stage, {
      x: [0, T], y: [0, 1040], xlabel: "Hours of the year, the highest load first", ylabel: "Load, MW", ratio: 0.5, max: 210, margin: Object.assign({}, M, { b: 46 }),
      draw(P) {
        const X = P.x[1], at = []; for (let k = 0; k <= 160; k++) at.push(X * k / 160);
        const curve = at.concat(cuts().filter(h => h < X)).sort((a, b) => a - b).map(h => [h, loadAt(Math.min(h, T - 1), sorted)]);
        r.block.forEach((b, i) => { if (r.span[i] && b[1] > P.y[0]) P.poly(curve.map(p => [p[0], LX.clamp(p[1], b[0], b[1])]).concat([[X, b[0]], [0, b[0]]]), CLS[i] + " solid"); });
        cuts().forEach(h => P.line([[h, 0], [h, P.y[1]]], "soft thin dash")); P.line(curve, "ink");
        // names at the right, never closer than a line of type
        let last = -99;
        [2, 1, 0].filter(i => r.span[i] && r.block[i][1] > P.y[0]).forEach(i => {
          const y = (Math.max(P.y[0], r.block[i][0]) + Math.min(P.y[1], r.block[i][1])) / 2, py = Math.max(P.py(y) + 5, last + 17); last = py;
          P.text(X, y, NAMES[i] + " " + one(r.K[i]) + " MW", { dx: -6, dy: py - P.py(y), anchor: "end" });
        });
      }
    });

    L.reads({ b: ["Base", "base"], m: ["Mid", "mid"], p: ["Peaker", "peak"], u: ["Not served", "bad"], v: "Cost of the year, million $" });
    const list = a => a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1];
    function sentence() {
      const built = [0, 1, 2].filter(i => r.span[i]).sort((i, j) => r.span[j][0] - r.span[i][0]), out = [0, 1, 2].filter(i => !r.span[i]);
      const name = i => NAMES[i];
      if (built.length === 1) return name(built[0]) + " alone is built. No other plant is the cheapest for any number of hours.";
      if (out.length) {
        const h = r.span[built[0]][0], j = out[0];
        if (Math.abs(cost(j, h) - cost(built[0], h)) < 1e-6) return "All three lines meet at " + hrs(h) + " hours. " + name(j) + " is nowhere cheaper than both others, so it is not built.";
        return name(j) + " is not the cheapest for any number of hours. No load, whatever its shape, would bring it into the mix. " + name(built[1]) + " gives way to " + name(built[0]) + " at " + hrs(h) + " hours.";
      }
      return "Slices that last more than " + hrs(r.span[built[0]][0]) + " hours go to " + name(built[0]) + ", those above " + hrs(r.span[built[1]][0]) + " hours to " + name(built[1]) + ", and those above " + hrs(r.dark) + " hours to " + name(built[2]) + ". Shorter ones are not served.";
    }
    function paint() {
      r = plan(s, sorted); const X = zoom ? 120 : T;
      ["b", "m", "p"].forEach((k, i) => L.read(k, r.span[i] ? one(r.K[i]) + " MW" : "not built"));
      L.read("u", (r.E[3] < 1 ? r.E[3].toFixed(2) : one(r.E[3])) + " MWh, up to " + hrs(r.dark) + " h"); L.read("v", r.cost.toFixed(1));
      L.say((moved ? "" : "Drag an end of a line: the left end is the fixed cost, the right end the running cost. ") + sentence());
      const changed = [0, 1, 2].flatMap(i => ["F", "c"].filter(k => s[k][i] !== ISLAND[k][i]).map(k => k + i)).join();
      if (!r.span[1] && changed === "c1") L.win("mid");
      if (!changed && r.dark <= 2.4) L.win("day");
      if (r.span[0] && !r.span[1] && !r.span[2] && changed === "F0") L.win("base");
      run.set(s.c[1]); lost.set(s.V);
      lines.x = load.x = [0, X]; load.y = zoom ? [Math.floor(loadAt(X, sorted) / 2) * 2 - 1, PEAK + 1] : [0, 1040];
      lines.aria("Annual cost of one megawatt of Base, Mid and Peaker against the hours. Selected: the " + (end ? "running cost of " : "fixed cost of ") + NAMES[plant] + ", " + (end ? s.c[plant] + " dollars per megawatt-hour" : 1000 * s.F[plant] + " dollars a year") + ". Up and down arrow keys change it, the right arrow key selects the next end of a line.");
      load.aria("Load of the year from the highest hour to the lowest, cut into " + [0, 1, 2].map(i => NAMES[i] + " " + one(r.K[i]) + " MW").join(", ") + ".");
      lines.render(); load.render();
    }
    const F = (i, v) => { s.F[i] = LX.clamp(Math.round(v), 20, 400); }, C = (i, v) => { s.c[i] = LX.clamp(Math.round(2 * v) / 2, 0, 150); };
    const change = fn => { moved = true; fn(); paint(); };
    lines.svg.addEventListener("pointerdown", () => { pick = true; }, true);          // the first point of a drag takes the nearest end
    lines.drag({
      at: () => tip(plant, end), step: [T / 40, 5],
      set: (x, y, key) => change(() => {
        if (key) {
          const here = tip(plant, end), all = ends(), k = all.findIndex(q => q[0] === plant && q[1] === end);
          if (Math.abs(x - here[0]) > 1e-6) { const q = all[(k + (x > here[0] ? 1 : all.length - 1)) % all.length]; plant = q[0]; end = q[1]; }
          else if (end) C(plant, s.c[plant] + Math.sign(y - here[1])); else F(plant, y);
          return;
        }
        if (pick) { pick = false; const d = q => { const p = tip(q[0], q[1]); return Math.hypot(lines.px(p[0]) - lines.px(x), lines.py(p[1]) - lines.py(y)); }, q = ends().reduce((a, b) => d(b) < d(a) ? b : a); plant = q[0]; end = q[1]; return; }
        if (end) C(plant, 1000 * (y - s.F[plant]) / Math.max(x, 600)); else F(plant, y);
      })
    });
    const run = L.slider({ label: "Running cost of Mid", min: 0, max: 150, step: 0.5, value: s.c[1], fmt: v => "$" + v + "/MWh", onChange: v => change(() => { plant = 1; end = zoom ? 0 : 1; C(1, v); }) });
    const lost = L.slider({ label: "Value of lost load", min: 1000, max: 50000, step: 1000, value: s.V, fmt: v => "$" + fmt(v) + "/MWh", onChange: v => change(() => { s.V = v; }) });
    const which = L.choice("Load", [["toy", "Toy year"], ["island", "The island, 2025"]], v => change(() => { sorted = v === "island" ? year : null; }));
    const view = L.choice("Hours shown", [["year", "Whole year"], ["top", "First 120 hours"]], v => change(() => { zoom = v === "top"; if (zoom) end = 0; }));
    L.button("Back to the island's costs", () => change(() => { s = fresh(); }));
    L.goals([["mid", "Raise the running cost of Mid until the plant leaves the mix. At how many hours do the three lines meet?"],
      ["day", "Go back to the island's costs. A common planning rule is one day without enough power in ten years, read here as 2.4 hours a year. From what value of lost load on is that the cheapest choice?"],
      ["base", "When would the island build only Base plants? Go back again and lower only the fixed cost of Base."]]);
    paint();
    L.demo(st => {
      const put = (t, v, y, z, i, e) => { s = Object.assign(fresh(), t); if (v) s.V = v; sorted = y ? year : null; zoom = !!z; plant = i; end = e; moved = true; which.set(y ? "island" : "toy", true); view.set(z ? "top" : "year", true); paint(); return true; };
      if (st === "mid") return put({ c: [10, 60, 100] }, 0, 0, 0, 1, 1);
      if (st === "start") return put({}, 0, 0, 0, 1, 1);
      if (st === "out") return put({ c: [10, 85, 100] }, 0, 0, 0, 1, 1);
      if (st === "meet") return put({ c: [10, 77.5, 100] }, 0, 0, 0, 1, 1);
      if (st === "top") return put({}, 0, 0, 1, 2, 0);
      if (st === "day") return put({}, 42000, 0, 1, 2, 0);
      if (st === "only") return put({ F: [99, 159, 99] }, 0, 0, 0, 0, 0);
      if (st === "island") return put({}, 0, 1, 0, 1, 1);
    });
  });
})();
