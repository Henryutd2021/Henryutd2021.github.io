/* 24-conic-relaxation.js — the lab of session 24: one line between a substation and a far bus, in the plane of the power that the
   far bus exports (left of zero: the load it takes) and the squared current. The AC equations are a curve; the cone relaxation is
   everything on or above it. Both voltage limits lean to the right, so more current makes room for export and takes room from
   load. The reader moves the operating point, turns the objective with a charge on the current, and compares the two optima.
   r = 0.02, x = 0.04, voltage 1 at the substation, squared current at most 20, unity power factor at the far bus.
   Pure model (Node: _tests/courses/test_c2-24-conic-relaxation.js): needed, curve, volt, span, value, best, onCurve. */
(function () {
  "use strict";
  const R = 0.02, X = 0.04, Z = R * R + X * X, LMAX = 20, LOW = 0.95, HIGH = 1.05;
  // P² + Q² at the substation, for an export g and a squared current l: P = -g + R l and Q = X l
  const needed = (g, l) => (R * l - g) ** 2 + (X * l) ** 2;
  // the squared current of the AC equations for an export g: the smaller root of Z l² - (1 + 2 R g) l + g² = 0
  const curve = g => { const b = 1 + 2 * R * g, d = b * b - 4 * Z * g * g; return d < 0 ? NaN : 2 * g * g / (b + Math.sqrt(d)); };
  const volt = (g, l) => Math.sqrt(1 + 2 * R * g - Z * l);
  const wall = (v, l) => (v * v - 1 + Z * l) / (2 * R);          // the export at which the far bus has the voltage v
  // smallest and largest export with squared current l, in the relaxation; limits: with the voltage limits
  function span(l, limits) {
    const h = Math.sqrt(Math.max(0, l - X * X * l * l)), a = R * l - h, b = R * l + h;
    return limits ? [Math.max(a, wall(LOW, l)), Math.min(b, wall(HIGH, l))] : [a, b];
  }
  const sign = o => o.goal === "load" ? -1 : 1, value = (p, o) => sign(o) * p[0] - o.charge * p[1];
  // a concave function on [a, b]: ternary search, then the ends
  function peak(f, a, b) {
    let lo = a, hi = b;
    for (let i = 0; i < 90; i++) { const m = lo + (hi - lo) / 3, n = hi - (hi - lo) / 3; if (f(m) < f(n)) lo = m; else hi = n; }
    return [(lo + hi) / 2, a, b].reduce((s, t) => f(t) > f(s) + 1e-12 ? t : s);
  }
  // the optimum of the relaxation: for each current the best export is an end of the span
  function best(o) {
    const at = l => { const s = span(l, o.limits); return [o.goal === "load" ? s[0] : s[1], l]; };
    const l = peak(t => { const s = span(t, o.limits); return s[0] > s[1] + 1e-12 ? -1e9 : value(at(t), o); }, 0, LMAX);
    return at(l);
  }
  // the optimum of the AC equations: the best point of the curve within the limits
  function onCurve(o) {
    let a = span(LMAX, false)[0], b = span(LMAX, false)[1];
    if (o.limits) [[LOW, -1], [HIGH, 1]].forEach(([v, s]) => {     // where the curve crosses a voltage limit, by bisection
      let lo = 0, hi = s < 0 ? a : b; if ((volt(hi, curve(hi)) - v) * s <= 0) return;
      for (let i = 0; i < 80; i++) { const m = (lo + hi) / 2; if ((volt(m, curve(m)) - v) * s > 0) hi = m; else lo = m; }
      if (s < 0) a = lo; else b = lo;
    });
    const g = peak(t => value([t, curve(t)], o), a, b);
    return [g, curve(g)];
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { R, X, Z, LMAX, LOW, HIGH, needed, curve, volt, wall, span, value, best, onCurve };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX;
  CX.lab("c2-24-conic-relaxation", function (L) {
    const o = { goal: "export", charge: 0, limits: true }, END = span(LMAX, false);
    let p = [1.5, curve(1.5)], ac = true;
    const num = (v, n) => (Math.abs(v) < 0.005 ? 0 : v).toFixed(n == null ? 2 : n).replace("-", "\u2212");
    const rest = () => { const d = p[1] - needed(p[0], p[1]); return Math.abs(d) < 0.005 ? 0 : d; };
    const broken = () => { const v = volt(p[0], p[1]); return !o.limits ? 0 : v > HIGH + 1e-4 ? HIGH : v < LOW - 1e-4 ? LOW : 0; };
    const top = () => ac ? onCurve(o) : best(o), atTop = () => !broken() && value(top(), o) - value(p, o) < 1e-4;

    const plane = CX.Plane(L.stage, {
      x: [-4.6, 5.4], y: [0, 23], xlabel: "Export of the far bus (left of 0: load)", ylabel: "Squared current \u2113", ratio: 0.8, max: 470,
      draw(P) {
        const up = [], down = [];
        for (let i = 0; i <= 90; i++) { const l = LMAX * (i / 90) ** 2, s = span(l, o.limits); if (s[0] <= s[1]) { up.push([s[1], l]); down.unshift([s[0], l]); } }
        if (!ac) P.poly(up.concat(down), "cx");
        P.wall(0, 1, LMAX, "soft dash");
        if (o.limits) [LOW, HIGH].forEach(v => {
          P.wall(1, -Z / (2 * R), (v * v - 1) / (2 * R), "soft dash");
          const a = Math.atan2(P.py(5) - P.py(0), P.px(wall(v, 5)) - P.px(wall(v, 0))) * 180 / Math.PI;
          P.text(wall(v, 0.5), 0.5, (P.small ? "" : "voltage ") + v, { dx: v < 1 ? -6 : 16, rot: a });
        });
        const pts = []; for (let i = 0; i <= 160; i++) { const g = END[0] + (END[1] - END[0]) * i / 160; pts.push([g, curve(g)]); }
        P.line(pts, "cx thick");
        P.text(-4.5, LMAX, "current limit", { dy: -7 });
        P.text(ac ? 0 : 0.2, !ac ? 11 : P.small ? 8 : 1.4, ac ? "AC equations" : "relaxation", { anchor: "middle" });
        // points with the same objective as the operating point: s g - w l = c
        P.wall(sign(o), -o.charge, value(p, o), "warn");
        P.dot(p[0], p[1], { r: 8, cls: broken() || rest() ? "bad" : atTop() ? "good" : "ink" });
      }
    });

    L.reads({ far: "Far bus", ell: "Squared current \u2113", need: "P\u00b2 + Q\u00b2", rest: "Residual", volt: "Voltage at the far bus", value: ["Objective", "warn"] });
    function paint() {
      const v = volt(p[0], p[1]), out = broken(), d = rest(), done = atTop(), side = o.goal === "load" ? "left" : "right";
      L.read("far", Math.abs(p[0]) < 0.005 ? "0" : (p[0] < 0 ? "takes " : "exports ") + num(Math.abs(p[0])));
      L.read("ell", num(p[1])); L.read("need", num(needed(p[0], p[1])));
      L.read("rest", num(d), d ? "no" : "ok"); L.read("volt", num(v, 4), out ? "no" : "");
      L.read("value", num(value(p, o)), done && !d ? "ok" : "");
      if (out) L.say("Not feasible: the voltage at the far bus is " + (out === HIGH ? "above " : "below ") + out + ".", "no");
      else if (ac) L.say(done ? "The optimum of the AC equations: the best point of the curve within the limits." : "On the curve, the squared current is the one that the flow needs. The objective is better to the " + side + " of the orange line.", done ? "ok" : "");
      else if (done && d) L.say("The optimum of the relaxation. The flow needs a squared current of " + num(needed(p[0], p[1])) + ", but the solution has " + num(p[1]) + ". It violates the AC equations, and its value is only a bound.", "no");
      else if (done) L.say("The optimum of the relaxation has no residual: it satisfies the AC equations. The relaxation is exact here.", "ok");
      else if (d) L.say("Feasible for the relaxation, not for the AC equations: the line reports more current than its flow needs. The objective is better to the " + side + " of the orange line.");
      else L.say("On the curve: this point satisfies the AC equations. The relaxation also admits the points above it.");
      if (!out && o.limits && o.goal === "export") {
        const g = onCurve({ goal: "export", charge: 0, limits: true })[0];
        if (ac && o.charge === 0 && p[0] > g - 0.005) L.win("a");
        if (!ac && o.charge === 0 && p[0] > g + 0.02) L.win("b");
        if (!ac && o.charge > 0 && done && !d) L.win("c");
      }
      if (!ac && o.charge === 0 && done && !d) L.win("d");
      plane.aria("Plane of export and squared current. The far bus " + (p[0] < 0 ? "takes " : "exports ") + num(Math.abs(p[0])) + ", squared current " + num(p[1]) + ", residual " + num(d) + ". Arrow keys move the point.");
      plane.render();
    }
    // the point stays on the curve, or on and above it; it snaps to the curve, to a voltage limit and to the optimum
    function move(x, y, key) {
      const near = key ? 0.5 : 1, b = top();
      let g = Math.max(END[0], Math.min(END[1], x)), l = Math.min(LMAX, y);
      if (ac || l < curve(g) + 0.4 * near) l = curve(g);
      if (o.limits && !ac) [LOW, HIGH].forEach(v => { const w = wall(v, l); if (Math.abs(g - w) < 0.08 * near) { g = w; l = Math.max(l, curve(g)); } });
      if (Math.abs(g - b[0]) < 0.1 * near && (ac || Math.abs(l - b[1]) < 0.7 * near)) { g = b[0]; l = b[1]; }
      p = [g, l]; paint();
    }
    plane.drag({ at: () => p, set: move, step: [0.1, 0.5] });
    const set = L.choice("The point obeys", [["ac", "AC equations"], ["cone", "Relaxation"]], v => { ac = v === "ac"; move(p[0], p[1]); }, "ac");
    const goal = L.choice("Maximize", [["export", "Export"], ["load", "Load served"]], v => { o.goal = v; paint(); }, "export");
    const charge = L.slider({ label: "Charge on \u2113", min: 0, max: 0.2, step: 0.02, value: 0, fmt: v => v.toFixed(2), onChange: v => { o.charge = +v.toFixed(2); paint(); } });
    const limits = L.check("Voltage between 0.95 and 1.05", v => { o.limits = v; paint(); }, true);
    L.button("Go to the optimum", () => { p = top(); paint(); }, true);
    L.goals([["a", "AC equations, charge 0: move the point to the largest export within the voltage limits."],
      ["b", "Relaxation, charge 0: export more than that. What does the residual say?"],
      ["c", "Relaxation: find a charge at which the optimum has no residual."],
      ["d", "Charge 0 again: change something else so that the relaxation is exact."]]);
    paint();
    L.demo(st => {
      const put = (mode, to, w, lim) => { set.set(mode, true); goal.set(to, true); charge.set(w, true); limits.set(lim, true); ac = mode === "ac"; o.goal = to; o.charge = w; o.limits = lim; p = top(); paint(); return true; };
      if (st === "mid") return put("cone", "export", 0, true);
      if (st === "charged") return put("cone", "export", 0.06, true);
      if (st === "load") return put("cone", "load", 0, true);
      if (st === "ac") return put("ac", "export", 0, true);
      if (st === "free") return put("cone", "export", 0, false);
    });
  });
})();
