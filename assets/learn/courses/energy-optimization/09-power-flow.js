/* 09-power-flow.js: the lab of the session on the DC power flow. Three buses, three equal lines, plant 1 at bus 1 (10 $/MWh),
   plant 2 at bus 2 (30 $/MWh), 400 MW each, a load at bus 3, a limit on line 1-3. The reader moves the outputs along the line
   P1 + P2 = load; the triangle shows the flows, the plane shows which outputs the limit allows, and the table shows the same
   flows as factors times injections for any reference bus.
   Pure model (Node: _tests/courses/test_c1-09-power-flow.js): flows, factors, apply, cost, range, best. */
(function () {
  "use strict";
  const LINES = [[0, 1], [0, 2], [1, 2]], COST = [10, 30], CAP = 400;
  // flows of balanced injections p: the angles of the page's derivation (in units of the reactance), then their differences
  const angles = p => [(2 * p[0] + p[1]) / 3, (p[0] + 2 * p[1]) / 3, 0];
  const flows = p => { const t = angles(p); return LINES.map(l => t[l[0]] - t[l[1]]); };
  // factors for the reference bus r: the flows of one megawatt from each bus to r
  function factors(r) {
    const H = LINES.map(() => [0, 0, 0]);
    for (let n = 0; n < 3; n++) if (n !== r) { const p = [0, 0, 0]; p[n] = 1; p[r] = -1; flows(p).forEach((f, l) => { H[l][n] = f; }); }
    return H;
  }
  const apply = (H, p) => H.map(row => row.reduce((s, h, n) => s + h * p[n], 0));
  const cost = (p1, load) => COST[0] * p1 + COST[1] * (load - p1);
  // the outputs of plant 1 that serve the load within the capacities and the limit; null if there are none
  function range(load, limit) {
    const lo = Math.max(0, load - CAP), hi = Math.min(CAP, load, 3 * limit - load);   // load/3 + p1/3 <= limit
    return hi < lo - 1e-9 ? null : [lo, hi];
  }
  // plant 1 is cheaper, so the least cost has it as high as possible
  function best(load, limit) {
    const r = range(load, limit); if (!r) return null;
    return { p1: r[1], cost: cost(r[1], load), full: Math.abs(3 * limit - load - r[1]) < 1e-9 };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { LINES, COST, CAP, flows, factors, apply, cost, range, best };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  CX.lab("c1-09-power-flow", function (L) {
    const o = { load: 300, limit: 150, ref: 2, p1: 300 }, seen = { 2: 1 };
    const num = v => { const r = Math.round(v * 10) / 10; return (Math.abs(r) < 0.05 ? "0" : r.toLocaleString("en-US")).replace("-", "\u2212"); };
    const third = v => { const k = Math.round(v * 3); return k === 0 ? "0" : (k < 0 ? "\u2212" : "") + (Math.abs(k) === 3 ? "1" : Math.abs(k) + "/3"); };
    const mw = v => num(v) + " MW", inj = () => [o.p1, o.load - o.p1, -o.load], free = () => cost(Math.min(CAP, o.load), o.load);

    // two pictures side by side with the table under the first; on a phone one below the other
    const box = LX.H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px 24px;align-items:start" }, L.stage);
    const part = more => LX.H("div", { style: "min-width:0;" + (more || "") }, box), one = part(), two = part("grid-row:span 2"), three = part();

    // ---------------------------------------------------------------- the triangle
    const AT = [[20, 23], [50, 53], [80, 23]];
    const net = CX.Plane(one, {
      x: [0, 100], y: [0, 69], equal: true, ticks: false, margin: { l: 4, r: 4, t: 4, b: 4 },
      draw(P) {
        const f = flows(inj()), u = 1 / (P.px(1) - P.px(0));   // u: data units per pixel
        LINES.forEach((l, k) => {
          const c = k !== 1 ? "cx" : f[1] > o.limit + 1e-6 ? "bad" : f[1] > o.limit - 1e-6 ? "warn" : "cx", none = Math.abs(f[k]) < 0.05, a = AT[l[0]], b = AT[l[1]];
          const e = P.line([a, b], none ? "soft" : c), w = 1.5 + Math.abs(f[k]) / 40; if (e) e.style.strokeWidth = w.toFixed(1);
          if (none) return;
          const s = f[k] > 0 ? 1 : -1, d = [s * (b[0] - a[0]), s * (b[1] - a[1])], n = Math.hypot(d[0], d[1]), h = (9 + w * 1.6) * u, v = [d[0] / n * h, d[1] / n * h];
          const m = [(a[0] + b[0]) / 2 + v[0] / 2, (a[1] + b[1]) / 2 + v[1] / 2];   // an arrowhead at the middle, in the direction of the power
          P.poly([m, [m[0] - v[0] - v[1] * 0.55, m[1] - v[1] + v[0] * 0.55], [m[0] - v[0] + v[1] * 0.55, m[1] - v[1] - v[0] * 0.55]], c + " solid");
        });
        P.text(35, 38, mw(f[0]), { dx: -12, anchor: "end" }); P.text(65, 38, mw(f[2]), { dx: 12 });
        P.text(50, 23, num(f[1]) + " of " + mw(o.limit), { dy: -14, anchor: "middle" });
        const bus = (n, v, cls, t) => { P.dot(AT[n][0], AT[n][1], { r: 6 + v / 50, cls }); const up = n === 1; P.text(AT[n][0], AT[n][1], t + (up ? ": " + mw(v) : ""), { dy: up ? -20 : 31, anchor: "middle" }); if (!up) P.text(AT[n][0], AT[n][1], mw(v), { dy: 49, anchor: "middle" }); };
        bus(0, o.p1, "s1", "Bus 1, plant 1"); bus(1, o.load - o.p1, "s4", "Bus 2, plant 2"); bus(2, o.load, "ink", "Bus 3, load");
      }
    });

    // ---------------------------------------------------------------- the plane of the two outputs
    const plane = CX.Plane(two, {
      x: [0, 400], y: [0, 400], xlabel: "Output of plant 1, MW", ylabel: "Output of plant 2, MW", equal: true,
      draw(P) {
        const D = o.load, r = range(D, o.limit), b = best(D, o.limit), T = 3 * o.limit, c = cost(o.p1, D), tag = "cost $" + c.toLocaleString("en-US");
        P.half([[2, 1, T]], "paper");
        P.wall(COST[0], COST[1], c, "soft");   // one line of equal cost, through the point; its name stands at the end that is farther away
        if (c >= 4000 && o.p1 < 200) P.text(400, (c - 4000) / 30, tag, { cls: "soft", dx: -6, dy: -34, anchor: "end" }); else P.text(0, c / 30, tag, { cls: "soft", dx: 6, dy: 38 });
        P.wall(2, 1, T, b && b.full ? "warn thick" : "warn"); P.wall(1, 1, D, "ink dash");
        if (r) P.line([[r[0], D - r[0]], [r[1], D - r[1]]], "cx thick");
        const y = Math.min(376, T - 12); P.text((T - y) / 2, y, "limit of line 1-3", { dx: 9, dy: 5 });
        if (D > 330) P.text(D - 60, 60, "load " + D, { dx: -16, dy: 8, anchor: "end" }); else P.text(D - 60, 60, "load " + D, { dx: 16, dy: 2 });
        P.dot(o.p1, D - o.p1, { r: 9, cls: flows(inj())[1] > o.limit + 1e-6 ? "bad" : b && Math.abs(b.p1 - o.p1) < 1e-6 ? "good" : "ink" });
      }
    });
    const table = L.table(three);

    L.reads({ line: ["Flow on line 1-3, MW", "cx"], cost: "Cost, $ an hour", free: "Least cost without the limit, $ an hour" });
    function paint() {
      const p = inj(), f = flows(p), b = best(o.load, o.limit), H = factors(o.ref), over = f[1] - o.limit, done = b && Math.abs(b.p1 - o.p1) < 1e-6, extra = b ? b.cost - free() : 0;
      L.read("line", num(f[1]), over > 1e-6 ? "no" : ""); L.read("cost", cost(o.p1, o.load), done ? "ok" : ""); L.read("free", free());
      if (!b) L.say("No dispatch serves this load within the limit. Even with plant 2 alone, line 1\u20113 carries " + mw(o.load / 3) + ".", "no");
      else if (over > 1e-6) L.say("Infeasible: line 1\u20113 carries " + mw(f[1]) + ", " + mw(over) + " above its limit.", "no");
      else if (done && extra > 0) L.say("Optimum. Line 1\u20113 is full and holds the cheaper plant at " + mw(o.p1) + ". The limit costs $" + extra.toLocaleString("en-US") + " an hour.", "ok");
      else if (done) L.say("Optimum. Plant 1 serves the whole load, and the limit costs nothing.", "ok");
      else L.say("Feasible, but not the cheapest. A megawatt moved from plant 2 to plant 1 saves $20 an hour and puts 1/3 MW more on line 1\u20113.");
      table.set({ caption: "Factors for reference bus " + (o.ref + 1) + ", flows in MW", head: ["", "Bus 1", "Bus 2", "Bus 3", "Flow"],
        rows: [["Injection"].concat(p.map(v => ({ t: num(v), nr: true })), [{ t: "", nr: true }])].concat(LINES.map((l, k) => ["Line " + (l[0] + 1) + "-" + (l[1] + 1)].concat(H[k].map((h, n) => ({ t: third(h), nr: true, cls: n === o.ref ? "dim" : "" })), [{ t: num(apply(H, p)[k]), nr: true, cls: "new" }]))) });
      if (done && o.load === 300 && o.limit === 150) L.win("a");
      if (o.load === 300 && o.limit === 150 && Math.abs(f[0] + 50) < 1e-6) L.win("b");
      if (done && o.load === 400 && o.limit === 150) L.win("c");
      if (seen[0] && seen[1] && seen[2]) L.win("d");
      net.aria("Triangle of three buses. Line 1-2 carries " + mw(f[0]) + ", line 1-3 " + mw(f[1]) + ", line 2-3 " + mw(f[2]) + ".");
      plane.aria("Plane of the two outputs. Plant 1 " + mw(o.p1) + ", plant 2 " + mw(o.load - o.p1) + ". Arrow keys move output from one plant to the other.");
      net.render(); plane.render();
    }
    // the point stays on the line P1 + P2 = load, on a grid of 5 MW
    function put(p1) { o.p1 = LX.clamp(Math.round(p1 / 5) * 5, Math.max(0, o.load - CAP), Math.min(CAP, o.load)); paint(); }
    plane.drag({ at: () => [o.p1, o.load - o.p1], step: 5, set: (x, y, key) => put(!key ? (x - y + o.load) / 2 : Math.abs(x - o.p1) > 1e-9 ? x : o.load - y) });
    const load = L.slider({ label: "Load at bus 3", min: 200, max: 400, step: 10, value: o.load, unit: "MW", onChange: v => { o.load = v; put(o.p1); } });
    const limit = L.slider({ label: "Limit of line 1-3", min: 100, max: 250, step: 10, value: o.limit, unit: "MW", onChange: v => { o.limit = v; paint(); } });
    const ref = L.choice("Reference bus of the table", [[0, "Bus 1"], [1, "Bus 2"], [2, "Bus 3"]], v => { o.ref = v; seen[v] = 1; paint(); }, 2);
    L.goals([["a", "Load 300 MW, limit 150 MW: move the point to the cheapest dispatch that respects the limit."],
      ["b", "Same load and limit: make line 1\u20112 carry \u221250 MW. Which way does this power run?"],
      ["c", "Raise the load to 400 MW and find the cheapest dispatch again. What happened to the output of the cheaper plant?"],
      ["d", "Take each bus once as the reference bus. Which numbers of the table change, and which do not?"]]);
    paint();
    L.demo(st => {
      const go = (d, p, m) => { load.set(d, true); limit.set(m, true); ref.set(2, true); o.load = d; o.limit = m; o.ref = 2; put(p); return true; };
      if (st === "mid") return go(300, 225, 150);
      if (st === "optimum") return go(300, 150, 150);
      if (st === "more") return go(400, 50, 150);
    });
  });
})();
