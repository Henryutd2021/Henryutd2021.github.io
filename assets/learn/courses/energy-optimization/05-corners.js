/* 05-corners.js — the lab of the session on the geometry of linear programs: two plants, a load and an emissions cap.
   The reader moves a plan by hand. The constraints are walls: the plan stays in the feasible region, and a constraint is drawn
   thick while it is active. The feasible plans that cost less than the plan are shaded more strongly; when none is left, the
   plan is optimal. "Slide the plan" is one move of the proof of the theorem: against the cost while no constraint is active, along the
   active one otherwise, until a new constraint becomes active. The cap moves a line, so the cheapest vertex slides with it; the
   cost of coal turns the lines of equal cost, so the cheapest vertex stays, ties with a whole edge at 50 $/MWh, and then jumps.
   Pure model (Node: _tests/courses/test_c1-05-corners.js): limits, active, vertices, best, share, nearest, slide, dot. */
(function () {
  "use strict";
  const LOAD = 100, FULL = 80, RATE = [1, 0.4], GAS = 50, EPS = 1e-7;
  // the constraints a x <= b. The outputs are never negative here: the load needs at least 20 MW from each plant.
  const limits = cap => [{ id: "load", name: "load", a: [-1, -1], b: -LOAD }, { id: "cap", name: "cap", a: RATE, b: cap },
    { id: "gas", name: "gas limit", a: [0, 1], b: FULL }, { id: "coal", name: "coal limit", a: [1, 0], b: FULL }];
  const dot = (a, p) => a[0] * p[0] + a[1] * p[1], cross = (a, b) => a[0] * b[1] - a[1] * b[0], dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]);
  const room = (l, p) => l.b - dot(l.a, p), feasible = (R, p) => R.every(l => room(l, p) >= -EPS), active = (R, p) => R.filter(l => Math.abs(room(l, p)) < EPS);

  // every feasible crossing of two constraints, each once
  function vertices(R) {
    const out = [];
    R.forEach((l, i) => R.slice(i + 1).forEach(m => {
      const d = cross(l.a, m.a); if (!d) return;                      // parallel lines
      const p = [(l.b * m.a[1] - l.a[1] * m.b) / d, (l.a[0] * m.b - l.b * m.a[0]) / d];
      if (feasible(R, p) && !out.some(q => dist(p, q) < 1e-6)) out.push(p);
    }));
    return out;
  }
  // the least cost and the vertices that have it: one, or the two ends of an edge at a tie. null: no plan is feasible
  function best(R, c) {
    const V = vertices(R); if (!V.length) return null;
    const cost = Math.min(...V.map(v => dot(c, v)));
    return { cost, at: V.filter(v => dot(c, v) < cost + 1e-6).sort((p, q) => p[0] - q[0]) };
  }
  // the share of the feasible region, by area, that costs less than the plan p
  function share(R, c, p) {
    const V = vertices(R), top = dot(c, p), cut = [], mid = [0, 1].map(i => V.reduce((s, v) => s + v[i], 0) / V.length), turn = v => Math.atan2(v[1] - mid[1], v[0] - mid[0]);
    const area = Q => Math.abs(Q.reduce((s, u, i) => s + cross(u, Q[(i + 1) % Q.length]), 0)) / 2;
    if (V.length < 3) return 0;
    V.sort((u, v) => turn(u) - turn(v)).forEach((u, i) => {
      const v = V[(i + 1) % V.length], du = dot(c, u) - top, dv = dot(c, v) - top, t = du / (du - dv);
      if (du <= 0) cut.push(u); if (du * dv < 0) cut.push([u[0] + t * (v[0] - u[0]), u[1] + t * (v[1] - u[1])]);
    });
    return area(cut) / area(V);
  }
  // the feasible plan nearest to a point: the point itself, its foot on one of the lines, or a vertex
  function nearest(R, p) {
    if (feasible(R, p)) return p;
    const feet = R.map(l => { const t = room(l, p) / dot(l.a, l.a); return [p[0] + t * l.a[0], p[1] + t * l.a[1]]; }).filter(q => feasible(R, q));
    return feet.concat(vertices(R)).reduce((a, b) => !a || dist(b, p) < dist(a, p) ? b : a, null);
  }
  // one move of the proof; null at a vertex, where two active constraints cross
  function slide(R, c, p) {
    const on = active(R, p); if (on.some(l => on.some(m => cross(l.a, m.a)))) return null;
    let d = on.length ? [-on[0].a[1], on[0].a[0]] : [-c[0], -c[1]], t = Infinity, hit = null;
    if (dot(c, d) > 1e-9) d = [-d[0], -d[1]];                          // the direction in which the cost does not rise
    R.forEach(l => { const r = dot(l.a, d); if (r > 1e-9 && !on.includes(l) && room(l, p) / r < t) { t = room(l, p) / r; hit = l; } });
    return { to: [p[0] + t * d[0], p[1] + t * d[1]], hit };
  }
  const CLEAN = best(limits(1000), RATE);                              // the feasible plan with the least emissions, without a cap
  if (typeof module !== "undefined" && module.exports) module.exports = { limits, active, vertices, best, share, nearest, slide, dot, feasible, GAS, CLEAN };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, n = v => CX.fmt(Math.round(v * 10) / 10), usd = v => "$" + CX.fmt(Math.round(v)), pt = p => "(" + n(p[0]) + ",\u00a0" + n(p[1]) + ")";
  const and = a => a.length > 1 ? a.slice(0, -1).join(", ") + " and " + a[a.length - 1] : a[0];
  CX.lab("c1-05-corners", function (L) {
    let cap = 70, c = [20, GAS], p = [36, 78], at = p, raf = 0, walk = [p], about = "plan", shown = false, trail = [], last = [], seen = {};
    const R = () => limits(cap), names = q => active(R(), q).map(l => l.name);

    // A name stands beside its line, at the first place where it crosses no line and covers no point, no other name and no plan
    // of the region (over: it may cover the region). side: which side is tried first, 1 below or left of a falling line.
    function namer(P, lines, points) {
      const px = q => [P.px(q[0]), P.py(q[1])], o = px([0, 0]), k = px([1, 1]), lo = px([P.x[0], P.y[1]]), hi = px([P.x[1], P.y[0]]);
      const back = (X, Y) => [(X - o[0]) / (k[0] - o[0]), (Y - o[1]) / (k[1] - o[1])];
      const taken = points.map(([q, r]) => { const [X, Y] = px(q); return [X - r, Y - r, X + r, Y + r]; });
      const free = (b, over) => {
        const at = [[b[0], b[1]], [b[2], b[1]], [b[0], b[3]], [b[2], b[3]]].map(q => back(q[0], q[1]));
        return b[0] > lo[0] && b[1] > lo[1] && b[2] < hi[0] && b[3] < hi[1] && taken.every(t => b[0] > t[2] || b[2] < t[0] || b[1] > t[3] || b[3] < t[1])
          && lines.every(l => at.every(q => dot(l.a, q) > l.b) || at.every(q => dot(l.a, q) < l.b)) && (over || !at.some(q => feasible(R(), q)));
      };
      return (text, ends, places, side, over) => {
        if (ends.length < 2) return false;
        const [u, v] = ends.slice().sort((p, q) => p[0] - q[0] || p[1] - q[1]).map(px), n = Math.hypot(v[0] - u[0], v[1] - u[1]);
        const nx = (u[1] - v[1]) / n, ny = (v[0] - u[0]) / n, e = P.text(0, 0, text, { anchor: "middle" }), q = e.getBBox();
        const w = q.width / 2, h = q.height / 2, off = w * Math.abs(nx) + h * Math.abs(ny) + 4 * Math.abs(nx) + 1;
        for (const t of places) for (const m of [side * off, -side * off]) {
          const X = u[0] + t * (v[0] - u[0]) + m * nx, Y = u[1] + t * (v[1] - u[1]) + m * ny, b = [X - w, Y - h, X + w, Y + h];
          if (free(b, over)) { taken.push([b[0] - 5, b[1], b[2] + 5, b[3]]); e.setAttribute("x", X); e.setAttribute("y", Y - h + o[1] - q.y); return true; }
        }
        e.remove(); return false;
      };
    }
    const down = (from, to) => Array.from({ length: Math.round((from - to) / 0.04) + 1 }, (_, i) => from - 0.04 * i);
    const xs = L.stage.clientWidth < 480 ? [12, 100] : [8, 124];
    const plane = CX.Plane(L.stage, { x: xs, y: [15, 89], equal: true, max: 372, xlabel: "Coal output, MW", ylabel: "Gas output, MW", draw(P) {
      const rows = R(), on = active(rows, at).map(l => l.id), b = best(rows, c), half = rows.map(l => [l.a[0], l.a[1], l.b]), equal = { a: c, b: dot(c, at) };
      const wall = (l, cls) => P.wall(l.a[0], l.a[1], l.b, cls + (on.includes(l.id) ? " thick" : ""));
      const k = 11 / Math.hypot(c[0], c[1]), low = [at[0] - k * c[0], at[1] - k * c[1]];                // the head of the arrow toward lower cost
      P.half(half, "cx"); if (b) P.half(half.concat([[c[0], c[1], equal.b]]), "cx");
      const load = wall(rows[0], "s2"), limit = wall(rows[1], "s1"), gas = wall(rows[2], "s4"), coal = wall(rows[3], "s4");
      const same = P.wall(c[0], c[1], equal.b, "ink dash");
      vertices(rows).forEach(v => P.dot(v[0], v[1], { r: 4.5, cls: "ink" }));
      if (shown && b) {
        if (trail.of === "cap" && trail.length > 1) P.line(trail, "good");
        trail.forEach(v => P.dot(v[0], v[1], { r: 4.5, cls: "good" }));
        if (b.at.length > 1) P.line(b.at, "good thick"); b.at.forEach(v => P.dot(v[0], v[1], { r: 12, cls: "good ring" }));
      }
      if (walk.length > 1 || at !== p) P.line(walk.slice(0, at === p ? walk.length : -1).concat([at]), "cx thick");
      if (b) P.arrow(at, [low[0] - at[0], low[1] - at[1]], "ink");
      P.dot(at[0], at[1], { r: 8, cls: b ? "ink" : "bad ring" });
      const points = vertices(rows).map(v => [v, 6]).concat([[at, 10]]), long = !P.small;
      if (b) points.push([low, 7], [[(at[0] + low[0]) / 2, (at[1] + low[1]) / 2], 6], ...(shown ? b.at.map(v => [v, 14]) : []));
      const name = namer(P, rows.concat([equal]), points);
      name(long ? "gas plant full" : "gas full", gas, down(0.9, 0.5), -1);
      name(long ? "coal plant full" : "coal full", coal, down(long ? 0.72 : 0.56, 0.04), 1);
      name("cap", limit, down(0.9, 0.02), 1); name("load", load, down(0.8, 0.02), 1);
      name((long ? "cost " : "") + usd(equal.b), same, down(0.92, 0.02), 1);
      const near = long ? [0, 0.4, 0.8, -0.5, -1, -1.5] : [0, 0.4, 0.8, -0.5];
      if (b) name("cheaper", [low, at], near, 1) || name("cheaper", [low, at], near, 1, long);
    } });

    L.reads({ plan: "Plan: coal, gas", cost: "Its cost", less: ["Feasible and cheaper", "cx"], active: "Active constraints", best: ["Cheapest plan", "good"] });
    function state() {                                                 // what the plan is, in the terms of the page
      const rows = R(), b = best(rows, c), on = names(p), optimal = dot(c, p) - b.cost < 1e-6, m = slide(rows, c, p);
      if (!on.length) return ["No constraint is active. The plan can move in every direction, including straight toward lower cost. Every plan in the strongly shaded area is feasible and cheaper."];
      if (m && optimal) return ["One constraint is active, the " + on[0] + ", and no feasible plan is cheaper: the plan is optimal. So are both ends of this edge.", "ok"];
      if (m) return ["One constraint is active: " + on[0] + ". " + (dot(c, m.to) > dot(c, p) - 1e-6 ? "All plans on its line cost the same." : "Along its line the cost falls in one of the two directions.")];
      const vertex = "This is a vertex: " + and(on) + " are active. ";
      if (!optimal) return [vertex + "It is not the cheapest one: the strongly shaded area contains feasible plans that cost less.", "no"];
      return [vertex + "No feasible plan is cheaper, so it is optimal." + (b.at.length > 1 ? " The other end of the edge costs the same." : ""), "ok"];
    }
    function tell() {
      const b = best(R(), c), low = CLEAN.at[0];
      if (!b) return ["No plan is feasible. To cover the load, the plants emit at least " + n(CLEAN.cost) + " t, with " + n(low[0]) + " MW from coal and " + n(low[1]) + " MW from gas.", "no"];
      const where = pt(b.at[0]) + " for " + usd(b.cost), single = cap === CLEAN.cost;
      if (shown && about === "cap" && single) return ["Only one feasible plan is left: " + where + "."];
      if (shown && (about === "cap" || about === "coal") && !single) {   // what the last control did to the cheapest plan
        if (b.at.length > 1) return ["Coal costs as much as gas, and the lines of equal cost are parallel to the load line. Every plan from " + pt(b.at[0]) + " to " + pt(b.at[1]) + " is cheapest, at " + usd(b.cost) + ".", "ok"];
        if (about === "cap") return [room(R()[1], b.at[0]) > EPS ? "The cheapest plan is " + where + ". The cap is not active there, so a higher cap saves nothing."
          : "The cap line has moved, and the cheapest vertex with it. It lies where load and cap cross: " + where + "."];
        return [c[0] < GAS ? "The lines of equal cost have rotated. As long as coal costs less than gas, the cheapest plan stays at " + pt(b.at[0]) + ". It now costs " + usd(b.cost) + "."
          : "Coal costs more than gas. The cheapest plan is at the other end of the edge on the load line: " + where + "."];
      }
      const s = state(); return about === "slide" ? ["The plan slid until a new constraint became active. " + s[0], s[1]] : s;
    }
    function paint() {
      const b = best(R(), c), s = tell(), on = names(p), part = b ? share(R(), c, p) : 0, stop = !b || !slide(R(), c, p), bad = b ? "" : "no";
      L.say(s[0], s[1]); go.disabled = stop;
      L.read("plan", n(p[0]) + ", " + n(p[1]) + " MW"); L.read("cost", usd(dot(c, p)), bad);
      L.read("less", part < 1e-9 ? "none" : part < 0.01 ? "under 1% of the region" : Math.round(100 * part) + "% of the region");
      L.read("active", b ? on.length ? and(on) : "none" : "not feasible", bad);
      L.read("best", !b ? "none" : !shown ? "not shown" : b.at.map(pt).join(" to ") + ", " + usd(b.cost));
      if (b && about === "plan" && dot(c, p) - b.cost < 1e-6) L.win("hand");
      if (b && about === "slide" && stop && dot(c, p) - b.cost > 1e-6) L.win("worse");
      if (b && b.at.length > 1) L.win("edge");
      if (shown && about === "cap" && cap === CLEAN.cost) seen.cap = 1;
      if (shown && about === "coal" && c[0] >= 80 && cap >= 60 && cap <= 80) seen.coal = 1;
      if (seen.cap && seen.coal) L.win("moves");
      plane.aria("The plane of the two outputs. The plan has " + n(p[0]) + " megawatts of coal and " + n(p[1]) + " of gas. Arrow keys move it; the constraints stop it.");
      plane.render();
    }
    const put = q => { cancelAnimationFrame(raf); raf = 0; p = at = q; walk = [q]; };
    function follow(of) {                                              // the trail of the cheapest plan while one control moves
      const b = best(R(), c); if (trail.of !== of) { trail = last.slice(); trail.of = of; }
      if (b) { last = b.at; b.at.forEach(v => { if (!trail.some(q => dist(q, v) < 1e-6)) trail.push(v); }); }
    }
    function change(of) { about = of; put(nearest(R(), p) || p); follow(of); paint(); }
    function go1() {                                                   // one move of the proof, drawn in half a second
      const m = slide(R(), c, p), from = p, t0 = performance.now(); if (!m) return;
      const run = () => {
        const u = Math.min(1, (performance.now() - t0) / 450); at = u < 1 ? [0, 1].map(i => from[i] + u * (p[i] - from[i])) : p;
        raf = u < 1 ? requestAnimationFrame(run) : 0; plane.render();
      };
      cancelAnimationFrame(raf); p = m.to; walk.push(p); about = "slide";
      if (LX.reduced()) at = p; else { at = from; raf = requestAnimationFrame(run); }
      paint();
    }
    const go = L.button("Slide the plan", go1, true);
    const show = L.check("Show the cheapest plan", v => { shown = v; about = "plan"; trail = []; last = []; follow("cap"); paint(); });
    const capS = L.slider({ label: "Emissions cap", min: 46, max: 100, step: 1, value: cap, unit: "t", color: "var(--cx-s1)", onChange: v => { cap = v; change("cap"); } });
    const coalS = L.slider({ label: "Cost of coal", min: 0, max: 100, step: 1, value: c[0], color: "var(--lx-ink)", fmt: v => "$" + v + "/MWh", onChange: v => { c = [v, GAS]; change("coal"); } });
    plane.drag({ at: () => p, step: 1, set: (x, y, key) => { const q = key ? [x, y] : [x, y].map(v => Math.round(2 * v) / 2); about = "plan"; put(nearest(R(), q) || q); paint(); } });
    L.goals([["hand", "Drag the plan until no feasible plan is cheaper. How many constraints are active there?"],
      ["moves", "Show the cheapest plan. Lower the cap to 52 t, set it back to 70 t, then raise the cost of coal to $80. Which change makes it slide, and which makes it jump?"],
      ["edge", "Find a cost of coal at which a whole edge is cheapest."],
      ["worse", "Slide from several starts. Find one that ends at a vertex that is not the cheapest."]]);
    paint();
    L.demo(st => {
      const set = (q, k, coal, sh, of) => {
        cap = 70; c = [20, GAS]; shown = !!sh; show.set(shown, true); trail = []; last = []; follow("cap"); cap = k; c = [coal, GAS]; capS.set(k); coalS.set(coal);
        put(nearest(R(), q) || q); about = of || "plan"; if (sh) follow(of || "cap"); paint(); return true;
      };
      const slid = q => { set(q, 70, 20); walk = [p, slide(R(), c, p).to]; p = at = walk[1]; about = "slide"; paint(); return true; };
      if (st === "mid") return slid([36, 78]);
      if (st === "start") return set([36, 78], 70, 20);
      if (st === "best") return set([50, 50], 70, 20);
      if (st === "worse") return slid([28, 80]);
      if (st === "cap") return set([36, 78], 58, 20, true, "cap");
      if (st === "tie") return set([36, 78], 70, 50, true, "coal");
      if (st === "jump") return set([36, 78], 70, 80, true, "coal");
      if (st === "loose") return set([36, 78], 96, 20, true, "cap");
      if (st === "empty") return set([36, 78], 48, 20, true, "cap");
    });
  });
})();
