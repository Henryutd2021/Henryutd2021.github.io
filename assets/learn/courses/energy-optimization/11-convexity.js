/* 11-convexity.js — the lab of the session on convexity: Newton's method on the cost of a cable, one parabola at a time.
   An area A > 0 costs 5 + 2A + 18/A thousand dollars per year. A step goes to the lowest point of the parabola that has the value, the
   slope and the second derivative of the cost at A. This point is 1.5 A - A^3/18; from a start above the square root of 27 it is not a
   positive area. The reader drags the start and takes the steps. With the domain test a step is halved until the area is positive.
   Without it the program also uses the formula for negative areas, where it bends downward and has its highest point at -3.
   Pure model (Node: _tests/courses/test_c1-11-convexity.js): cost, slope, bend, vertex, step, done, run, EDGE. */
(function () {
  "use strict";
  const cost = A => 5 + 2 * A + 18 / A, slope = A => 2 - 18 / (A * A), bend = A => 36 / (A * A * A);
  const EDGE = Math.sqrt(27), WITHIN = 0.001, vertex = A => A - slope(A) / bend(A), done = A => Math.abs(slope(A)) <= WITHIN;
  // one step: the whole one, or with the domain test halved until the area is positive
  function step(A, test) { let s = vertex(A) - A, halved = 0; while (test && A + s <= 0) { s /= 2; halved++; } return { A: A + s, halved }; }
  function run(A, test) { const path = [A]; while (!done(A) && path.length < 60) path.push(A = step(A, test).A); return path; }
  if (typeof module !== "undefined" && module.exports) module.exports = { cost, slope, bend, vertex, step, done, run, EDGE };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  CX.lab("c1-11-convexity", function (L) {
    const X = [-6.4, 7.4], Y = [-16, 40], FIRST = 0.6, LAST = 6.6;
    let start = 1, test = false, path = [start], rest = 0;
    const now = () => path[path.length - 1], fix = (v, d) => (Math.abs(v) < 0.5 / 10 ** d ? 0 : v).toFixed(d).replace("-", "\u2212");
    const model = (A, x) => cost(A) + slope(A) * (x - A) + bend(A) / 2 * (x - A) * (x - A);

    const plane = CX.Plane(L.stage, {
      x: X, y: Y, xlabel: "Area, 100 mm²", ylabel: "Cost, k$ per year", ticks: false, get ratio() { return L.stage.clientWidth < 480 ? 1.05 : 0.78; },
      draw(P) {
        const A = now(), v = vertex(A), next = step(A, test).A, end = done(A), ax = LX.S("g", { class: "ax", "aria-hidden": "true" }, P.svg);
        // the numbers at the axes: 3 and -3, where the slope is zero, are among them
        [-6, -3, 0, 3, 6].forEach(x => { LX.S("text", { x: P.px(x), y: P.py(Y[0]) + 17, "text-anchor": "middle" }, ax).textContent = CX.fmt(x); });
        [-10, 0, 10, 20, 30, 40].forEach(y => { LX.S("text", { x: P.px(X[0]) - 8, y: P.py(y) + 4, "text-anchor": "end" }, ax).textContent = CX.fmt(y); });
        P.poly([[EDGE, Y[0]], [X[1], Y[0]], [X[1], Y[1]], [EDGE, Y[1]]], "warn");
        P.wall(1, 0, 0, "soft");
        P.fn(x => x < 0 ? cost(x) : null, "soft dash", 400); P.fn(x => x > 0 ? cost(x) : null, "ink thick", 400);
        if (!end) { P.fn(x => model(A, x), "cx", 900); P.line([[v, model(A, v)], [v, cost(v)]], "cx thin dash"); }
        P.text(X[0], Y[1], P.small ? "no cable" : "no cable has a negative area", { dx: 8, dy: 18, cls: "soft" });
        const zone = P.small ? [P.text(X[1], Y[0], "leaves the domain", { dx: -5, dy: -8, rot: -90 })]
          : ["first step", "leaves the", "domain"].map((s, i) => P.text((EDGE + X[1]) / 2, Y[0], s, { dy: 18 * i - 48, anchor: "middle" }));
        zone.forEach(e => { e.style.stroke = "none"; });
        P.text(0.66, 36, "cost", { dx: 6, dy: 0 });
        const dot = (x, y, o) => { if (y >= Y[0] && y <= Y[1]) P.dot(x, y, o); };   // none outside the drawing
        path.slice(0, -1).forEach(a => dot(a, cost(a), { r: 4, cls: "soft" }));
        if (!end) { dot(v, model(A, v), { r: 5, cls: "cx" }); dot(next, cost(next), { r: 5, cls: next > 0 ? "good" : "bad" }); }
        // an arrow at the edge if the cost lies outside
        if (cost(A) > Y[1]) P.arrow([A, Y[1] - 9], [0, 8], "ink"); else if (cost(A) < Y[0]) P.arrow([A, Y[0] + 9], [0, -8], "ink");
        dot(A, cost(A), { r: 8, cls: !end ? "ink" : A > 0 ? "good" : "bad" });
      }
    });
    L.reads({ A: ["Area", "ink"], low: ["Lowest point of the parabola", "cx"], slope: "Slope of the cost", next: ["Next area", "good"], cost: "Cost, k$ per year" });
    const lowName = L.side.querySelectorAll(".cxl-read dt")[1].lastChild;

    function words() {
      const A = now(), k = path.length - 1, v = fix(vertex(A), 3), n = step(A, test);
      if (done(A) && A > 0) return ["The slope is zero and the cost is convex: no area is cheaper than " + fix(A, 3) + "." + (k ? " The run took " + k + (k > 1 ? " steps." : " step.") : ""), "ok"];
      if (done(A)) return ["The slope is zero, so the program stops and reports a minimum. But the area is " + fix(A, 3) + ", and the cost of " + fix(cost(A), 2) + " is the highest that the formula gives for a negative area.", "no"];
      if (A < 0) return ["The program computes with a negative area. The formula bends downward here, and the step goes to the highest point of the parabola, " + v + ".", "no"];
      if (n.halved) return ["The parabola is lowest at " + v + ", outside the domain. Half of the step leads to " + fix(n.A, 3) + "."];
      if (n.A <= 0) return ["The parabola is lowest at " + v + ". No cable has this area, but the next step goes there.", "no"];
      if (A > 3) return ["The parabola is lowest at " + v + ". The step passes the cheapest area, and every later one comes from below."];
      return ["More area still lowers the cost. The parabola is lowest at " + v + ", and this is the next area."];
    }
    function paint() {
      const A = now(), end = done(A), v = vertex(A), n = step(A, test).A; plane.render(); const say = words(); L.say(say[0], say[1]);
      lowName.textContent = A > 0 ? "Lowest point of the parabola" : "Highest point of the parabola";
      L.read("A", fix(A, 3), A > 0 ? "" : "no"); L.read("slope", fix(slope(A), 3)); L.read("cost", fix(cost(A), 3), A > 0 ? "" : "no");
      L.read("low", end ? "at this area" : fix(v, 3), end || v > 0 ? "" : "no"); L.read("next", end ? "none" : fix(n, 3), end || n > 0 ? "" : "no");
      plane.aria("Cost of the cable against its area, with the parabola at the area " + fix(A, 2) + ". The parabola is " + (A > 0 ? "lowest" : "highest") + " at " + fix(v, 2) + ". The arrow keys left and right move the start.");
      list.el.hidden = path.length < 2;
      if (path.length > 1) list.set({ head: ["Step", "Area", "Slope", "Cost"], rows: path.map((a, k) => [String(k), { t: fix(a, 3), nr: true }, { t: fix(slope(a), 3), nr: true }, { t: fix(cost(a), 3), nr: true }]).slice(-5) });
      if (start === 1 && end) L.win("run");
      if (start === 6 && !test && path.length === 2) L.win("minus");
      if (test && start > EDGE && end) L.win("test");
      // the start counts when the reader stays at it, not on the way past it
      clearTimeout(rest); rest = setTimeout(() => { if (start === 5.19) L.win("edge"); }, 600);
    }
    const knob = L.slider({ label: "Start", min: FIRST, max: LAST, step: 0.01, value: start, fmt: v => v.toFixed(2), onChange: v => { start = +v.toFixed(2); steps.reset(); } });
    const steps = L.steps({
      next: "Next step", run: "Run to the end", again: "Back to the start", every: 700,
      step() { if (!done(now())) { path.push(step(now(), test).A); paint(); } return !done(now()); },
      reset() { path = [start]; paint(); }
    });
    const list = CX.table(L.side); list.el.hidden = true;   // the last areas, below the controls
    const guard = L.check("Domain test: halve a step that leaves the domain", v => { test = v; steps.reset(); });
    plane.drag({ at: () => [start, cost(start)], step: [0.05, 100], set: x => { start = +LX.clamp(x, FIRST, LAST).toFixed(2); knob.set(start); steps.reset(); } });
    L.goals([["run", "Start at 1 and run to the end. How many steps does the method take?"],
      ["edge", "Find the largest start whose first step still leads to a positive area."],
      ["minus", "Take one step from 6. Why does the program stop there?"],
      ["test", "Switch the domain test on. Start in the marked zone and run to the end."]]);
    paint();
    L.demo(st => {
      const put = (A, t, n) => { guard.set(t, true); test = t; start = A; knob.set(A); steps.reset(); for (let i = 0; i < n; i++) steps.step(); return true; };
      if (st === "start") return put(1, false, 0);
      if (st === "mid") return put(6, false, 0);
      if (st === "run") return put(1, false, 9);
      if (st === "minus") return put(6, false, 1);
      if (st === "back") return put(6.5, false, 1);
      if (st === "edge") return put(5.19, false, 1);
      if (st === "test") return put(6, true, 0);
      if (st === "tested") return put(6, true, 9);
    });
  });
})();
