/* 03-certificates.js — the two labs of the certificates session. Region A must supply 100 MWh from coal (20 $/MWh, 1.0 t/MWh) and
   gas (50 $/MWh, 0.4 t/MWh) under a cap of E tonnes: the rows x1 + x2 >= 100 and -x1 - 0.4 x2 >= -E with x >= 0.
   Lab 1, two searches. Left: a dispatch, the set in which both rows hold, and the half-plane of the sum of the rows. Right: the two
   multipliers that make the sum. With a certificate the half-plane of the sum misses every x >= 0, so its line separates them from
   the set in which both rows hold.
   Lab 2, prices as bounds. Left: the dual set with its corners and rays; the reader moves a pair of prices, and the pairs with a better
   bound lie to the right of the dashed line. Right: the bound of this pair for every cap, a line below the least cost. The table writes the pair as a sum of
   corners and rays.
   Pure model (Node: _tests/courses/test_c2-03-certificates.js): total, proves, fits, cost, floor, weights, bound. */
(function () {
  "use strict";
  const D = 100, RATE = [1, 0.4], COST = [20, 50], POINTS = [[0, 0], [20, 0], [70, 50]], RAYS = [[0, 1], [0.4, 1]];
  const tidy = v => Math.round(v * 1e9) / 1e9 + 0;                         // no dust of decimals, no minus zero
  // the sum of the two rows with the multipliers y: the coefficients of coal and gas, and the constant
  const total = (y, E) => [tidy(y[0] - RATE[0] * y[1]), tidy(y[0] - RATE[1] * y[1]), tidy(D * y[0] - E * y[1])];
  const proves = (y, E) => { const t = total(y, E); return t[0] <= 0 && t[1] <= 0 && t[2] > 0; };
  const served = x => x[0] + x[1], emitted = x => RATE[0] * x[0] + RATE[1] * x[1];
  const fits = (x, E) => Math.min(x[0], x[1]) >= 0 && served(x) >= D - 1e-9 && emitted(x) <= E + 1e-9;
  // the least cost of a dispatch: as much coal as the cap allows
  const cost = E => { if (E < RATE[1] * D) return Infinity; const coal = Math.min(D, (E - RATE[1] * D) / (RATE[0] - RATE[1])); return COST[0] * coal + COST[1] * (D - coal); };
  // the least price of CO2 at which no fuel earns more than it costs, when energy has the price p
  const floor = p => Math.max(0, tidy((p - COST[0]) / RATE[0]), tidy((p - COST[1]) / RATE[1]));
  // a pair of the dual set as a mean of the three corners plus multiples of the two rays: down along (0, 1), then along the edge
  function weights(y) {
    const p = y[0], down = tidy(y[1] - floor(p));
    return (p <= 20 ? [1 - p / 20, p / 20, 0, down, 0] : p <= 70 ? [0, (70 - p) / 50, (p - 20) / 50, down, 0] : [0, 0, 1, down, (p - 70) / 0.4]).map(tidy);
  }
  const bound = (y, E) => tidy(D * y[0] - E * y[1]);
  if (typeof module !== "undefined" && module.exports) module.exports = { D, RATE, COST, POINTS, RAYS, total, proves, fits, cost, floor, weights, bound };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, num = v => CX.fmt(Math.round(v * 100) / 100);
  // two pictures side by side; under them a table on the left and the controls on the right (on a phone all in one column)
  const planes = L => { L.wide(); L.side.children[0].style.minHeight = "2.8em"; L.side.style.gridTemplateColumns = "repeat(auto-fit,minmax(min(100%,370px),1fr))"; return LX.H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:14px 24px" }, L.stage); };
  const sheet = L => { const T = L.table(L.side); T.el.style.gridRow = "span 2"; L.side.insertBefore(T.el, L.side.children[1]); return T; };
  const slim = (table, L) => { if (L.stage.clientWidth < 480) table.el.querySelectorAll("th, td").forEach(e => { e.style.paddingRight = "7px"; }); };

  // ---------------------------------------------------------------- a dispatch or a certificate
  CX.lab("c2-03-certificates", function (L) {
    const o = { E: 20, x: [30, 30], y: [0.5, 0.5] }, X = [-80, 140], Y = [-12, 200]; let found = [];
    const two = planes(L), ratio = L.stage.clientWidth < 620 ? 0.86 : 0.68;
    const left = CX.Plane(two, {
      x: X, y: Y, xlabel: "Coal, MWh", ylabel: "Gas, MWh", ratio,
      draw(P) {
        const [a, b, c] = total(o.y, o.E), ok = fits(o.x, o.E), both = [[-1, -1, -D], [RATE[0], RATE[1], o.E]];
        P.poly([[0, 0], [X[1], 0], [X[1], Y[1]], [0, Y[1]]], "soft");                          // every x >= 0
        if (a || b) P.half([[-a, -b, -c]], "cx");                                              // where the sum holds
        P.half(both, "good"); P.half(both, "good"); if (cost(o.E) < Infinity) P.half(both.concat([[-1, 0, 0], [0, -1, 0]]), "good");
        P.wall(1, 1, D, "s1"); P.wall(RATE[0], RATE[1], o.E, "s2");
        const line = a || b ? P.wall(a, b, c, "cx thick") : [];
        if (line.length === 2) {                                                                // its name at the upper end, or at the right end of a flat line
          const flat = Math.abs(a) < 0.3 * b, q = line.reduce((s, r) => (flat ? r[0] > s[0] : r[1] > s[1]) ? r : s);
          P.text(q[0], q[1], "sum", flat ? { dx: -8, dy: -8, anchor: "end" } : q[0] > 115 ? { dx: -9, dy: 40, anchor: "end" } : { dx: 9, dy: 17 });
        }
        if (P.small) P.text(55, 45, "demand", { dx: 8, dy: 4, cls: "s1" }); else P.text(D, 0, "demand", { dx: 5, dy: -7, cls: "s1" });
        P.text(o.E, 0, "cap", { dx: o.E < 30 ? 7 : 5, dy: -7, cls: "s2" });
        P.text(X[1], Y[1], "all x \u2265 0", { dx: -7, dy: 18, anchor: "end", cls: "soft" });
        P.dot(o.x[0], o.x[1], { r: P.small ? 6.5 : 7.5, cls: ok ? "good" : "ink" });
      }
    });
    const right = CX.Plane(two, {
      x: [0, 1], y: [0, 2], xlabel: "Multiplier of demand", ylabel: "Multiplier of the cap", ratio,
      draw(P) {
        if (found.length && o.E < 40) {                                                        // every certificate, shown after the first one
          P.half([[1, -RATE[1], 0], [-D, o.E, 0]], "cx"); P.wall(1, -RATE[1], 0, "cx thin"); P.wall(D, -o.E, 0, "cx thin");
          P.text(0.5, 1.25, "gas cancels", { dx: 10, dy: 5 }); P.text(1.85 * o.E / D, 1.85, "constant 0", { dx: -9, dy: 5, anchor: "end" });
        }
        P.dot(o.y[0], o.y[1], { r: P.small ? 6.5 : 7.5, cls: proves(o.y, o.E) ? "cx" : "cx ring" });
      }
    });
    const book = sheet(L), twice = () => found.some(p => Math.abs(2 * p[0] - o.y[0]) + Math.abs(2 * p[1] - o.y[1]) < 1e-9);   // double a certificate seen before

    function say() {
      const [a, b, c] = total(o.y, o.E), rate = o.y[0] / o.y[1];
      if (fits(o.x, o.E)) return ["This dispatch satisfies both rows, so it satisfies every sum of them. No certificate can exist.", "ok"];
      if (!o.y[0] && !o.y[1]) return ["With both multipliers at zero the sum reads 0\u00a0\u2265\u00a00 and says nothing."];
      if (b > 0) return [(a > 0 ? "Coal and gas keep positive coefficients, so a large output" : "Gas keeps a positive coefficient, so a large output of gas") + " satisfies the sum. It proves nothing."];
      if (c <= 0) return ["With both plants off the sum reads 0\u00a0\u2265\u00a0" + num(c) + ", which is true. It proves nothing."];
      if (twice()) return ["The same line and the same proof: only the scale of the sum has changed.", "ok"];
      return ["No dispatch exists: every megawatt-hour emits at least " + num(rate) + " t, so " + D + " MWh emit at least " + num(D * rate) +
        " t. In the picture the sum separates the green points, where both rows hold, from all x\u00a0\u2265\u00a00.", "ok"];
    }
    function paint() {
      const t = total(o.y, o.E), ok = proves(o.y, o.E), low = (v, w) => ({ t: tidy(v), cls: v < w - 1e-9 ? "bad" : "good" });
      const at = "At (" + num(o.x[0]) + ",\u00a0" + num(o.x[1]) + ")", sum = t[0] * o.x[0] + t[1] * o.x[1];
      book.set({ head: ["Row", "Multiplier", "Coal", "Gas", at, "At least"], rows: [
        ["Demand", o.y[0], 1, 1, low(served(o.x), D), D],
        ["Cap", o.y[1], -RATE[0], -RATE[1], low(-emitted(o.x), -o.E), -o.E],
        ["Sum", { t: "", nr: true }, { t: t[0], cls: "on" }, { t: t[1], cls: "on" }, low(sum, t[2]), { t: t[2], cls: "on" }]] });
      slim(book, L); const [text, tone] = say(); L.say(text, tone);
      if (ok) {
        if (o.E === 20) L.win("sum");
        if (twice()) L.win("twice");
        if (o.E === 35 && !t[1]) L.win("all");
        if (!found.some(p => p[0] === o.y[0] && p[1] === o.y[1])) found.push(o.y.slice());
      }
      if (fits(o.x, o.E)) L.win("plan");
      left.aria("Dispatch of coal and gas. It serves " + num(served(o.x)) + " megawatt-hours and emits " + num(emitted(o.x)) + " tonnes under a cap of " + o.E + ". The arrow keys move it.");
      right.aria("Multipliers of demand and cap, " + num(o.y[0]) + " and " + num(o.y[1]) + ". The sum of the rows is " + (ok ? "a contradiction" : "no contradiction") + ". The arrow keys move them.");
      left.render(); right.render();
    }
    const grid = (v, h) => tidy(Math.round(v / h) * h);
    left.drag({ at: () => o.x, set: (x, y, key) => { o.x = [x, y].map(v => Math.max(0, grid(v, key ? 1 : 5))); paint(); }, step: 5 });
    right.drag({ at: () => o.y, set: (x, y) => { o.y = [grid(x, 0.02), grid(y, 0.05)]; paint(); }, step: [0.1, 0.25] });
    const cap = L.slider({ label: "Cap on CO\u2082", min: 10, max: 60, step: 5, value: o.E, fmt: v => v + " t", onChange: v => { o.E = v; paint(); } });
    L.goals([["sum", "Cap of 20 t: move the multipliers until the sum of the rows is a contradiction."],
      ["twice", "Double both multipliers. Is the proof stronger?"],
      ["all", "Raise the cap to 35 t and repair the proof. Which pairs work for every cap below 40 t?"],
      ["plan", "Raise the cap until a dispatch exists, and move the dispatch there."]]);
    paint();
    L.demo(st => {
      const put = (E, x, y, was) => { Object.assign(o, { E, x, y }); cap.set(E); found = was; paint(); return true; };
      if (st === "mid") return put(20, [30, 30], [0.4, 1], [[0.4, 1]]);
      if (st === "start") return put(20, [30, 30], [0.5, 0.5], []);
      if (st === "late") return put(35, [20, 60], [0.3, 1], [[0.3, 1]]);
      if (st === "plan") return put(60, [20, 80], [0.4, 1], [[0.4, 1]]);
    });
  });

  // ---------------------------------------------------------------- one pair of prices, a bound for every cap
  CX.lab("c2-03-certificates-prices", function (L) {
    const o = { E: 60, y: [30, 40] }, CAP = [10, 135], TOP = 8000, box = { x: [-8, 120], y: [-17, 160] }, seen = {};
    const set = CX.polygon([[-1, 0, 0], [0, -1, 0], [1, -RATE[0], COST[0]], [1, -RATE[1], COST[1]]], box), usd = v => (v < -0.5 ? "\u2212$" : "$") + CX.fmt(Math.abs(Math.round(v)));
    const two = planes(L), ratio = L.stage.clientWidth < 620 ? 0.86 : 0.62, name = p => "(" + p.join(", ") + ")";
    const left = CX.Plane(two, {
      x: box.x, y: box.y, xlabel: "Price of energy, $/MWh", ylabel: "Price of CO\u2082, $/t", ratio,
      draw(P) {
        const [p, q] = o.y, B = bound(o.y, o.E), low = floor(p), more = CX.clipHalf(set, -D, o.E, -B - 1e-6);
        P.poly(set, "cx faint"); if (more.length > 2) P.poly(more, "cx");
        P.wall(D, -o.E, B, "s2 dash"); const end = (B + 146 * o.E) / D;                            // the pairs with the same bound
        if (end > 97) P.text((B + 25 * o.E) / D, 25, "same bound", { dx: 14, dy: 13 }); else P.text(Math.max(end, 5), 146, "same bound", end < 82 ? { dx: 8 } : { dx: -10, anchor: "end" });
        P.line([[0, box.y[1]], ...POINTS, [114, box.y[1]]], "cx");
        P.line([[p, q], [p, low], p < 20 ? POINTS[1] : POINTS[2]], "ink thin"); P.line([[p, low], p < 20 ? POINTS[0] : p < 70 ? POINTS[1] : POINTS[2]], "ink thin");
        P.arrow([0, 118], [0, 38], "cx"); P.arrow([98, 120], [14.8, 37], "cx");
        POINTS.forEach((c, i) => P.dot(c[0], c[1], { r: 5, label: name(c), dx: [P.small ? 9 : 13, P.small ? 18 : 13, 8][i], dy: 17 }));
        P.dot(p, q, { r: P.small ? 6.5 : 7.5, cls: "cx" });
      }
    });
    const right = CX.Plane(two, {
      x: CAP, y: [0, TOP], xlabel: "Cap on CO\u2082, t", ylabel: "Cost and bound, $", ratio,
      draw(P) {
        const B = bound(o.y, o.E), F = cost(o.E), tag = usd(B);
        P.poly([[CAP[0], 0], [40, 0], [40, TOP], [CAP[0], TOP]], "bad"); P.wall(1, 0, 40, "bad");
        ["no", "dispatch"].forEach((t, i) => P.text(25, TOP, t, { dy: 18 + 16 * i, anchor: "middle", cls: "bad" }));
        P.wall(1, 0, o.E, "soft thin dash");
        POINTS.forEach(c => { if (seen[name(c)]) P.wall(c[1], 1, D * c[0], "cx thin"); });
        P.line([[40, cost(40)], [100, cost(100)], [CAP[1], cost(100)]], "ink thick");
        P.text(CAP[1], cost(100), "least cost", { dx: -6, dy: -9, anchor: "end" });
        P.wall(o.y[1], 1, D * o.y[0], "cx");
        if (F < Infinity && F - B > 1) P.line([[o.E, Math.max(0, B)], [o.E, F]], "warn thick");
        if (B < 0) P.text(o.E, 0, tag, { dy: -8, dx: o.E > 90 ? -7 : 6, anchor: o.E > 90 ? "end" : "start", cls: "cx" }); else if (B > TOP) P.text(o.E, TOP, tag, { dy: 52, anchor: "middle", cls: "cx" });
        else P.dot(o.E, B, { r: P.small ? 6.5 : 7.5, cls: "cx", label: tag, lcls: "cx", ...(o.E < 45 ? { dx: 10, dy: -8 } : { dx: -10, dy: B > 700 ? 18 : -10, anchor: "end" }) });
      }
    });
    const book = sheet(L);
    L.reads({ bound: ["Bound of this pair", "cx"], cost: ["Least cost at this cap", "ink"], gap: ["Difference", "warn"] }); L.side.append(L.side.querySelector(".cxl-readbox"));

    function say(B, F) {
      const corner = POINTS.some(c => c[0] === o.y[0] && c[1] === o.y[1]);
      if (F === Infinity) return B > 6000 ? ["There is no limit: each step along the ray (0.4, 1) adds " + usd(40 - o.E) + ", and no dispatch stands in the way.", "ok"]
        : ["Below 40 t no dispatch exists. The pairs to the right of the dashed line give a better bound, and the set of them has no end."];
      if (F - B < 0.5) return [corner ? "No pair gives a better bound, and the bound equals the least cost. The best pair is a corner of the set."
        : "At this cap every pair on this edge gives the same bound, and the bound equals the least cost.", "ok"];
      if (B <= 0) return ["This pair proves only that the cost is at least " + usd(B) + ". The pairs to the right of the dashed line give a better bound."];
      return ["No dispatch costs less than " + usd(B) + " at this cap, and the line gives a bound for every other cap. The pairs to the right of the dashed line give a better bound here."];
    }
    function paint() {
      const B = bound(o.y, o.E), F = cost(o.E), w = weights(o.y), gens = POINTS.concat(RAYS);
      POINTS.forEach(c => { if (c[0] === o.y[0] && c[1] === o.y[1]) seen[name(c)] = 1; });
      book.set({ head: ["Corner or ray", "Weight", "Value at " + o.E + " t", "Product"], rows: gens.map((g, i) => {
        const v = bound(g, o.E), cls = w[i] ? "" : "dim";
        return [{ t: (i > 2 ? "ray " : "") + name(g), cls }, { t: num(w[i]), nr: true, cls: w[i] ? "on" : "dim" }, { t: usd(v), nr: true, cls: i > 2 && v > 0 ? "bad" : cls }, { t: usd(w[i] * v), nr: true, cls }];
      }).concat([["This pair", { t: "", nr: true }, { t: "", nr: true }, { t: usd(B), nr: true, cls: "new" }]]) });
      slim(book, L); const [text, tone] = say(B, F); L.say(text, tone);
      L.read("bound", usd(B)); L.read("cost", F < Infinity ? usd(F) : "no dispatch", F < Infinity ? "" : "no"); L.read("gap", F < Infinity ? usd(F - B) : "none", F - B < 0.5 ? "ok" : "");
      if (o.E === 60 && F - B < 0.5) L.win("best");
      if (o.E === 100 && F - B < 0.5 && o.y[0] > 20 && o.y[0] < 70) L.win("edge");
      if (o.E === 30 && B > 6000) L.win("wall");
      left.aria("Prices of energy and carbon dioxide, " + num(o.y[0]) + " and " + num(o.y[1]) + " dollars. The bound at a cap of " + o.E + " tonnes is " + Math.round(B) + " dollars. The arrow keys move the pair.");
      right.aria("Least cost against the cap, and the bound of this pair for every cap. At " + o.E + " tonnes the bound is " + Math.round(B) + " dollars. Left and right arrow keys move the cap.");
      left.render(); right.render();
    }
    // a pair outside the set moves up to its lower edge; near a corner or the edge the pointer catches it
    function pair(p, q, key) {
      p = LX.clamp(Math.round(p), 0, 114); q = Math.max(Math.round(q), floor(p));
      if (!key) { const c = POINTS.find(c => Math.abs(c[0] - p) < 4 && Math.abs(c[1] - q) < 5); if (c) [p, q] = c; else if (q - floor(p) < 4) q = floor(p); }
      o.y = [p, q]; paint();
    }
    const setCap = E => { o.E = LX.clamp(Math.round(E / 5) * 5, 20, 130); cap.set(o.E); paint(); };
    left.drag({ at: () => o.y, set: pair, step: 5 });
    right.drag({ at: () => [o.E, bound(o.y, o.E)], set: setCap, step: 5 });
    const cap = L.slider({ label: "Cap on CO\u2082", min: 20, max: 130, step: 5, value: o.E, fmt: v => v + " t", onChange: setCap });
    L.goals([["best", "Cap of 60 t: find the pair of prices with the best bound."],
      ["edge", "Find the cap at which all pairs on the edge from (20, 0) to (70, 50) give the same bound."],
      ["wall", "Set the cap to 30 t and push the bound above $6,000. Is there a limit?"]]);
    paint();
    L.demo(st => {
      const put = (E, y, was) => { o.E = E; o.y = y; cap.set(E); was.forEach(c => { seen[name(c)] = 1; }); paint(); return true; };
      if (st === "mid") return put(60, [56, 40], [POINTS[1], POINTS[2]]);
      if (st === "start") return put(60, [30, 40], []);
      if (st === "edge") return put(100, [45, 25], [POINTS[1], POINTS[2]]);
      if (st === "wall") return put(30, [94, 110], [POINTS[2]]);
    });
  });
})();
