/* 12-kkt.js — the lab of the KKT session: a dispatch problem as a balance of forces.
   Two units share a load D: minimize 10 x + 0.05 x² + 12 y + 0.1 y²  subject to  x + y ≥ D, x ≤ limit, y ≤ 150, x, y ≥ 0.
   The cost pulls the point toward less output; a wall the point touches can push back. The lab finds the pushes that cancel
   as much of the pull as possible; what is left over is the direction that still saves money. No leftover, nothing to gain.
   Pure model (Node: _tests/courses/test_c1-12-kkt.js): cost, grad, walls, touched, broken, balance, solve, verdict. */
(function () {
  "use strict";
  const A = [10, 12], B = [0.05, 0.1], CAP2 = 150;
  const NAMES = { load: "load", cap1: "limit of unit 1", cap2: "limit of unit 2", lo1: "unit 1 at zero", lo2: "unit 2 at zero" };
  const cost = p => A[0] * p[0] + B[0] * p[0] * p[0] + A[1] * p[1] + B[1] * p[1] * p[1];
  const grad = p => [A[0] + 2 * B[0] * p[0], A[1] + 2 * B[1] * p[1]];
  // the constraints as g(p) ≤ 0: value and gradient
  function walls(o) {
    return [{ id: "load", g: p => o.load - p[0] - p[1], n: [-1, -1] }, { id: "cap1", g: p => p[0] - o.cap1, n: [1, 0] }, { id: "cap2", g: p => p[1] - CAP2, n: [0, 1] },
      { id: "lo1", g: p => -p[0], n: [-1, 0] }, { id: "lo2", g: p => -p[1], n: [0, -1] }];
  }
  const touched = (p, o, tol) => walls(o).filter(w => Math.abs(w.g(p)) <= (tol || 1e-6));
  const broken = (p, o, tol) => walls(o).filter(w => w.g(p) > (tol || 1e-6));
  // multipliers m of the touched walls that leave the shortest rest r = -grad f - Σ m n; free: a wall may also pull (m < 0)
  function balance(p, ws, free) {
    const pull = grad(p).map(v => -v), len = r => Math.hypot(r[0], r[1]);
    let best = { m: ws.map(() => 0), rest: pull };
    const rest = m => pull.map((v, k) => v - ws.reduce((s, w, i) => s + m[i] * w.n[k], 0));
    const ok = m => free || m.every(v => v >= -1e-9);
    // a shorter rest wins; among equal ones, the one that uses fewer walls (tried first)
    const take = m => { const r = rest(m); if (ok(m) && len(r) < len(best.rest) - 1e-9) best = { m, rest: r }; };
    ws.forEach((w, i) => { const m = ws.map(() => 0); m[i] = (pull[0] * w.n[0] + pull[1] * w.n[1]) / (w.n[0] ** 2 + w.n[1] ** 2); take(m); });
    ws.forEach((w, i) => ws.slice(i + 1).forEach((v, k) => {
      const j = i + 1 + k, d = w.n[0] * v.n[1] - w.n[1] * v.n[0]; if (Math.abs(d) < 1e-9) return;
      const m = ws.map(() => 0); m[i] = (pull[0] * v.n[1] - pull[1] * v.n[0]) / d; m[j] = (w.n[0] * pull[1] - w.n[1] * pull[0]) / d; take(m);
    }));
    return { m: best.m, rest: best.rest, left: len(best.rest) };
  }
  // the optimum, by the hand method of the session: equal incremental cost, then clamp at a limit
  function solve(o) {
    const inv = [1 / (2 * B[0]), 1 / (2 * B[1])], up = [o.cap1, CAP2];
    const at = l => [0, 1].map(k => Math.max(0, Math.min(up[k], (l - A[k]) * inv[k])));
    if (o.load > up[0] + up[1] + 1e-9) return null;
    let lo = 0, hi = 500; for (let i = 0; i < 80; i++) { const mid = (lo + hi) / 2, p = at(mid); if (p[0] + p[1] < o.load) lo = mid; else hi = mid; }
    const p = at(hi), mc = grad(p);
    return { p, price: hi, cost: cost(p), rent: [Math.max(0, hi - mc[0]) * (p[0] > up[0] - 1e-6), Math.max(0, hi - mc[1]) * (p[1] > up[1] - 1e-6)] };
  }
  // the state of a point and the sentence for it. A load above both limits comes first: no point serves it.
  // A wall that pulls holds the point back, so the cost falls faster away from it than along it.
  function verdict(p, o, free) {
    const out = broken(p, o, 0.05), ws = touched(p, o, 0.05), b = balance(p, ws, free), most = o.cap1 + CAP2;
    const pulls = b.m.some(v => v < -0.05), done = !out.length && b.left < 0.3;
    const say = o.load > most ? ["No dispatch serves this load: both units at their limits produce " + most + " MW.", "no"]
      : out.length ? [out[0].id === "load" ? Math.round(out[0].g(p)) + " MW of the load is not served." : "A unit runs beyond its limit.", "no"]
      : done && pulls ? ["The forces cancel, but only because a wall pulls. Step away from that wall and the cost falls.", "no"]
      : done ? ["The forces cancel. No feasible move lowers the cost: this is the optimum.", "ok"]
      : pulls ? ["The forces do not cancel, and a wall pulls. Step away from that wall and the cost falls faster.", "no"]
      : ["The forces do not cancel. The orange arrow shows the feasible direction in which the cost falls fastest."];
    return { out, ws, b, pulls, done, say };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { cost, grad, walls, touched, broken, balance, solve, verdict };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  CX.lab("c1-12-kkt", function (L) {
    const o = { load: 300, cap1: 200 }, M = [290, 230], K = 1.7;   // K: MW on the plane per $/MWh of force
    let p = [150, 150], free = false;
    const num = v => (Math.abs(v) < 0.05 ? 0 : v).toFixed(1).replace("-", "\u2212");

    const plane = CX.Plane(L.stage, {
      x: [0, M[0]], y: [0, M[1]], xlabel: "Output of unit 1, MW", ylabel: "Output of unit 2, MW", equal: true,
      draw(P) {
        const ws = touched(p, o, 0.05).map(w => w.id), D = o.load, on = id => ws.includes(id) ? "cx thick" : "ink";
        P.half([[-1, -1, -D], [1, 0, o.cap1], [0, 1, CAP2]], "paper");
        P.contour((x, y) => cost([x, y]), [1000, 2000, 3000, 4000, 5000, 6200, 7500, 9000, 11000], "soft thin");
        P.wall(1, 1, D, on("load")); P.wall(1, 0, o.cap1, on("cap1")); P.wall(0, 1, CAP2, on("cap2"));
        P.text(o.cap1, 0, P.small ? "limit 1" : "limit of unit 1", { dx: 15, dy: -8, rot: 90, anchor: "end" });
        P.text(M[0], CAP2, P.small ? "limit 2" : "limit of unit 2", { dx: -8, dy: -8, anchor: "end" });
        const y = Math.min(M[1] - 12, D - 6); P.text(D - y, y, "load " + D + " MW", { dx: 11, dy: 6 });
        if (!P.small) P.text(4, 4, "curves: equal cost", { cls: "soft", dy: -4 });
        const out = broken(p, o, 0.05), touch = touched(p, o, 0.05), b = balance(p, touch, free), g = grad(p);
        if (!out.length) {
          P.arrow(p, [-g[0] * K, -g[1] * K], "ink");
          touch.forEach((w, i) => { if (Math.abs(b.m[i]) > 0.05) P.arrow(p, [-b.m[i] * w.n[0] * K, -b.m[i] * w.n[1] * K], b.m[i] < 0 ? "bad" : "cx"); });
          if (b.left > 0.3) P.arrow(p, [b.rest[0] * K, b.rest[1] * K], "warn");
        }
        P.dot(p[0], p[1], { r: 8, cls: out.length ? "bad" : b.left < 0.3 && b.m.every(v => v > -0.05) ? "good" : "ink" });
      }
    });

    L.reads({ out: "Outputs, MW", pull: ["Pull of the cost, $/MWh", "ink"], push: ["Push of the walls, $/MWh", "cx"], rest: ["Left over, $/MWh", "warn"], cost: "Cost, $ per hour" });
    function paint() {
      const { out, ws, b, pulls, done, say } = verdict(p, o, free), g = grad(p), push = ws.map((w, i) => [NAMES[w.id], b.m[i]]).filter(x => Math.abs(x[1]) > 0.05);
      L.read("out", num(p[0]) + " and " + num(p[1]), out.length ? "no" : "");
      L.read("pull", num(g[0]) + " and " + num(g[1]));
      L.read("push", out.length ? "none here" : push.length ? push.map(x => x[0] + " " + num(x[1])).join("<br>") : "none", pulls ? "no" : "");
      L.read("rest", out.length ? "" : done ? "0" : num(b.left), done && !pulls ? "ok" : "");
      L.read("cost", Math.round(cost(p)));
      L.say(say[0], say[1]);
      const k = ws.findIndex(w => w.id === "cap1");
      if (done && !pulls && o.load === 300 && o.cap1 === 200) L.win("a");
      if (done && pulls && o.load === 240) L.win("b");
      if (done && !pulls && o.cap1 === 200 && o.load === 290 && k >= 0 && Math.abs(b.m[k]) < 0.05) L.win("c");
      plane.aria("Plane of the two outputs. Unit 1 " + num(p[0]) + " MW, unit 2 " + num(p[1]) + " MW. Arrow keys move the point.");
      plane.render();
    }
    // walls hold a point that comes near, and so does the best point
    function move(x, y, tight) {
      const near = tight ? 0 : 5; p = [x, y];
      if (Math.abs(p[0] - o.cap1) < near) p[0] = o.cap1; if (Math.abs(p[1] - CAP2) < near) p[1] = CAP2;
      const gap = o.load - p[0] - p[1];
      if (Math.abs(gap) < near * 1.4) { if (p[0] === o.cap1) p[1] += gap; else if (p[1] === CAP2) p[0] += gap; else { p[0] += gap / 2; p[1] += gap / 2; } }
      const s = solve(o); if (s && Math.hypot(p[0] - s.p[0], p[1] - s.p[1]) < (tight ? 2.6 : 5)) p = s.p.slice();
      paint();
    }
    plane.drag({ at: () => p, set: move, step: 5 });
    const load = L.slider({ label: "Load", min: 200, max: 340, step: 5, value: o.load, unit: "MW", onChange: v => { o.load = v; move(p[0], p[1]); } });
    const cap = L.slider({ label: "Limit of unit 1", min: 160, max: 230, step: 5, value: o.cap1, unit: "MW", onChange: v => { o.cap1 = v; move(p[0], p[1]); } });
    const pull = L.check("Let a wall pull as well as push", v => { free = v; paint(); });
    L.goals([["a", "Load 300 MW, limit 200 MW: drag the point until nothing is left over."],
      ["b", "Load 240 MW: go to the corner where unit 1 is at its limit and let the walls pull. What does the negative push tell you to do?"],
      ["c", "Limit 200 MW: find the load at which the limit of unit 1 just starts to push."]]);
    paint();
    L.demo(st => {
      const put = (l, q, f) => { load.set(l, true); cap.set(200, true); o.load = l; o.cap1 = 200; pull.set(f, true); free = f; p = q || solve(o).p.slice(); paint(); return true; };
      if (st === "mid") return put(300, [170, 150], false);
      if (st === "optimum") return put(300, null, false);
      if (st === "pulls") return put(240, [200, 40], true);
    });
  });
})();
