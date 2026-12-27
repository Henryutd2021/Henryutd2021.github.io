/* 04-warm-starts.js — the lab of the session on warm starts: change the model, keep the basis.
   Maximize v x1 + 40 x2 subject to x1 + x2 + s1 = 120 (connection, MW), 2 x1 + x2 + s2 = 200 (land, ha), x1 + s3 = b (limit on solar, MW).
   The reader moves the limit b and the value v. The basis stays, and its dictionary is computed anew from the model: the limit
   moves constants, the value moves the row of z. In the picture the dot is the basic solution, the shaded wedge holds the points that
   the two nonbasic variables allow, and the dashed line the points worth as much as the dot. Primal feasible: the dot lies in the
   feasible set. Dual feasible: the wedge lies below the dashed line. One press makes one pivot of the dual or of the primal
   simplex method, or says why this method cannot start. Ties occur at the limits 80 and 100 and at the values 40 and 80; the first variable wins them, and
   a pivot may then have the ratio zero.
   Pure model (Node: _tests/courses/test_c2-04-warm-starts.js): OLD, KEPT, FRESH, dictionary, primalOk, dualOk, primal, dual, run, point, allows. */
(function () {
  "use strict";
  const VARS = ["x1", "x2", "s1", "s2", "s3"], COL = { x1: [1, 2, 1], x2: [1, 1, 0], s1: [1, 0, 0], s2: [0, 1, 0], s3: [0, 0, 1] };
  const OLD = { limit: 120, value: 50 }, KEPT = ["x1", "x2", "s3"], FRESH = ["s1", "s2", "s3"];        // the old model, its optimal basis, the basis of (0, 0)
  const rhs = m => [120, 200, m.limit], worth = (m, n) => n === "x1" ? m.value : n === "x2" ? 40 : 0, tidy = v => Math.abs(v) < 1e-9 ? 0 : v;
  const det = (a, b, c) => a[0] * (b[1] * c[2] - b[2] * c[1]) - b[0] * (a[1] * c[2] - a[2] * c[1]) + c[0] * (a[1] * b[2] - a[2] * b[1]);
  const solve = (B, r) => { const q = det(B[0], B[1], B[2]); return Math.abs(q) < 1e-12 ? null : [0, 1, 2].map(i => tidy(det.apply(null, B.map((c, j) => j === i ? r : c)) / q)); };
  // every basic variable, and z, as a constant plus coefficients of the two nonbasic variables: x_B = B^-1 b - B^-1 N x_N
  function dictionary(m, basis) {
    const left = VARS.filter(n => basis.includes(n)), right = VARS.filter(n => !basis.includes(n)), B = left.map(n => COL[n]), constant = solve(B, rhs(m));
    if (!constant) return null;
    const cols = right.map(n => solve(B, COL[n]).map(v => tidy(-v))), value = (c, q) => q.reduce((s, v, i) => s + v * worth(m, left[i]), c);
    return { left, right, constant, coef: left.map((n, i) => cols.map(c => c[i])), z: value(0, constant), reduced: right.map((n, j) => tidy(value(worth(m, n), cols[j]))) };
  }
  const primalOk = d => d.constant.every(v => v >= 0), dualOk = d => d.reduced.every(v => v <= 0);
  const least = q => q.reduce((k, v, i) => v != null && (k < 0 || v < q[k]) ? i : k, -1);
  // primal pivot: the largest reduced cost enters, the smallest ratio leaves. Dual pivot: the most negative constant leaves, the smallest ratio enters
  function primal(d) {
    const j = least(d.reduced.map(v => v > 0 ? -v : null)); if (j < 0 || !primalOk(d)) return null;
    const ratio = d.coef.map((r, i) => r[j] < 0 ? d.constant[i] / -r[j] : null), i = least(ratio);
    return i < 0 ? null : { how: "primal", enter: d.right[j], leave: d.left[i], ratio: ratio[i], change: d.reduced[j] * ratio[i], by: d.reduced[j] };
  }
  function dual(d) {
    const i = least(d.constant.map(v => v < 0 ? v : null)); if (i < 0 || !dualOk(d)) return null;
    const ratio = d.coef[i].map((v, j) => v > 0 ? tidy(-d.reduced[j] / v) : null), j = least(ratio);
    return j < 0 ? null : { how: "dual", enter: d.right[j], leave: d.left[i], ratio: ratio[j], change: ratio[j] * d.constant[i], by: -d.constant[i] };
  }
  const swap = (basis, p) => basis.filter(n => n !== p.leave).concat(p.enter);
  // all bases from a given one to the optimum, with the method that can start; null when neither can
  function run(m, basis) {
    const way = [basis];
    for (let k = 0; k < 50; k++) {
      const d = dictionary(m, way[way.length - 1]); if (primalOk(d) && dualOk(d)) return way;
      const p = primal(d) || dual(d); if (!p) return null; way.push(swap(way[way.length - 1], p));
    }
    return null;
  }
  const point = d => ["x1", "x2"].map(n => d.left.includes(n) ? d.constant[d.left.indexOf(n)] : 0);
  const allows = (m, n) => ({ x1: [-1, 0, 0], x2: [0, -1, 0], s1: [1, 1, 120], s2: [2, 1, 200], s3: [1, 0, m.limit] })[n];      // the half-plane n >= 0
  if (typeof module !== "undefined" && module.exports) module.exports = { VARS, OLD, KEPT, FRESH, dictionary, primalOk, dualOk, primal, dual, swap, run, point, allows, worth };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, fmt = CX.fmt, nm = n => n[0] + "\u2081\u2082\u2083"[n[1] - 1], sub = n => n[0] + "<sub>" + n[1] + "</sub>";
  const sign = v => (v < 0 ? "\u2212" : v > 0 ? "+" : "") + fmt(Math.abs(v)), pt = p => "(" + fmt(p[0]) + ",\u00a0" + fmt(p[1]) + ")", is = (n, v) => sub(n) + "\u00a0=\u00a0" + fmt(v).replace("-", "\u2212");
  const CLS = { s1: "s2", s2: "s3", s3: "s4", x1: "soft", x2: "soft" }, NAME = { s1: "connection", s2: "land", s3: "limit" };
  CX.lab("c2-04-warm-starts", function (L) {
    let m, basis, d, trail, count, last, note = "", rest = 0; const seen = {};

    const plane = CX.Plane(L.stage, {
      x: [-5, 132], y: [-5, 126], xlabel: "Solar power x\u2081, MW", ylabel: "Wind power x\u2082, MW", equal: true, max: 552,
      draw(P) {
        const p = point(d), all = VARS.map(n => allows(m, n)), wedge = d.right.map(n => allows(m, n)), level = [m.value, 40, d.z], ok = primalOk(d), best = dualOk(d);
        P.half(wedge, "cx"); P.half(all, "paper");
        if (!best) P.half(wedge.concat([level.map(v => -v)]), "bad");                                    // what the wedge holds above the dashed line
        VARS.forEach(n => { const w = allows(m, n); P.wall(w[0], w[1], w[2], CLS[n] + (n === "s3" ? " thick" : n[0] === "x" ? " thin" : "")); });
        const cold = run(m, FRESH).map(q => point(dictionary(m, q))); P.line(cold, "soft dash"); cold.slice(0, -1).forEach(q => P.dot(q[0], q[1], { r: 4, cls: "soft" }));
        const way = trail.map(q => point(dictionary(m, q))); P.wall(level[0], level[1], level[2], "ink dash"); if (way.length > 1) P.line(way, "cx thick");
        // a label takes the first of its places that no line and no other label crosses; without a free place it takes the first one, or stays out
        const X = P.px, Y = P.py, k = X(1) - X(0), taken = [[X(m.limit) - 9, Y(121) - 9, X(m.limit) + 9, Y(121) + 9], [X(p[0]) - 9, Y(p[1]) - 9, X(p[0]) + 9, Y(p[1]) + 9]], frame = [X(P.x[0]), Y(P.y[1]), X(P.x[1]), Y(P.y[0])];
        const cut = (h, b) => { const v = [[0, 1], [0, 3], [2, 1], [2, 3]].map(q => h[0] * (b[q[0]] - X(0)) / k + h[1] * (Y(0) - b[q[1]]) / k - h[2]); return Math.min(...v) < 0 && Math.max(...v) > 0; };
        const free = b => b[0] >= frame[0] && b[1] >= frame[1] && b[2] <= frame[2] && b[3] <= frame[3] && !all.concat([level]).some(h => cut(h, b)) && !taken.some(t => t[0] < b[2] && b[0] < t[2] && t[1] < b[3] && b[1] < t[3]);
        const label = (text, spots, must) => {                                                           // a spot: x and baseline in pixels, and true if the label ends there
          const e = P.text(0, 0, text), w = e.getComputedTextLength(), box = q => [q[2] ? q[0] - w : q[0], q[1] - 13, q[2] ? q[0] : q[0] + w, q[1] + 5], q = spots.find(s => free(box(s))) || (must && spots[0]);
          if (!q) return e.remove(); e.setAttribute("x", box(q)[0]); e.setAttribute("y", q[1]); taken.push(box(q));
        };
        const along = (h, from, to, left) => { const q = [], n = 24; for (let i = 0; i <= n; i++) { const y = from + (to - from) * i / n, gap = 7 + 8 * h[1] / h[0]; q.push([X((h[2] - h[1] * y) / h[0]) + (left ? -gap : gap), Y(y) + 4, left]); } return q; };
        const at = [X(p[0]), Y(p[1])], tag = n => (P.small ? "" : NAME[n] + ", ") + nm(n) + " = 0", W = n => allows(m, n);
        label(pt(p), [[at[0] + 12, at[1] - 6], [at[0] - 12, at[1] + 20, true], [at[0] - 12, at[1] - 8, true], [at[0] + 12, at[1] + 20]], true);
        label(tag("s3"), along(W("s3"), 5, 100, m.limit > 60).concat(along(W("s3"), 5, 100, m.limit <= 60)), true);
        label(tag("s2"), along(W("s2"), 118, 50).concat(along(W("s2"), 118, 90, true), along(W("s2"), 5, 40, true)), true);
        label(tag("s1"), along(W("s1"), 84, 30, true).concat(along(W("s1"), 112, 5)), true);
        label("z = " + fmt(d.z), along(level, 118, 5).concat(along(level, 118, 5, true)));
        P.dot(m.limit, 121, { r: 6, cls: "ring s4" });
        way.slice(0, -1).forEach(q => P.dot(q[0], q[1], { r: 5, cls: "ring bad" }));
        P.dot(p[0], p[1], { r: 8, cls: !ok ? "bad" : best ? "good" : "ink" });
      }
    });

    L.say(" "); const said = L.side.firstChild; said.style.minHeight = "7em";                              // five lines, so that the controls stay where they are
    const T = L.table(L.side);
    L.reads({ primal: "Constants \u2265 0: primal feasible", dual: "Coefficients of z \u2264 0: dual feasible", warm: ["Pivots from the old basis", "cx"], cold: ["Pivots from (0, 0)", "soft"] });

    const low = () => d.left.filter((n, i) => d.constant[i] < 0), up = () => d.right.filter((n, j) => d.reduced[j] > 0);
    const at = n => d.constant[d.left.indexOf(n)], cost = n => d.reduced[d.right.indexOf(n)];
    const breaks = () => low().map(n => is(n, at(n))).join(", "), gains = () => up().map(n => sub(n) + " has the coefficient " + sign(cost(n))).join(" and ");
    function tell() {
      const ok = primalOk(d), best = dualOk(d), p = pt(point(d)), z = fmt(d.z);
      if (note) return [note, "no"];
      if (last) {
        const done = sub(last.leave) + " left and " + sub(last.enter) + " entered at the ratio " + fmt(last.ratio) + ". The value " + (last.how === "dual" ? "fell by " : "rose by ") + fmt(last.by) + "\u00a0\u00b7\u00a0" + fmt(last.ratio) + " = " + fmt(Math.abs(last.change)) + ". ";
        return ok && best ? [done + "Now both conditions hold: " + p + " is optimal and worth " + z + ".", "ok"] : [done + (ok ? "The plan is feasible, but " + gains() + "." : "Another constant is negative: " + breaks() + "."), ""];
      }
      if (ok && best) return [(m.limit === OLD.limit && m.value === OLD.value && !count ? "The old model: " + p + " is optimal and worth " + z + ". Move the limit or the value and watch which numbers change." : "Both conditions hold: this basis is optimal for the changed model without a pivot. The plan " + p + " is worth " + z + "."), "ok"];
      if (best) return ["The plan " + p + " breaks a constraint: " + breaks() + ". No coefficient of z is positive, so no plan is worth more than " + z + ". The dual simplex method can start."];
      if (ok) return ["The plan " + p + " is feasible, but " + gains() + ", so a better plan may exist. The primal simplex method can start."];
      return ["The plan " + p + " breaks a constraint, " + breaks() + ", and " + gains() + ". Neither method can start. Take one change back, repair the basis, then make the change again.", "no"];
    }
    function paint() {
      d = dictionary(m, basis); const s = tell(), ok = primalOk(d), best = dualOk(d);
      L.say(s[0], s[1]);
      const num = (v, bad) => ({ t: v, nr: 1, cls: bad ? "bad" : "" });
      T.set({ head: ["", { t: "Constant", nr: 1 }].concat(d.right.map(n => ({ t: nm(n), nr: 1 }))), rows: [["z", num(fmt(d.z))].concat(d.reduced.map(v => num(sign(v), v > 0)))].concat(d.left.map((n, i) => [nm(n), num(fmt(d.constant[i]).replace("-", "\u2212"), d.constant[i] < 0)].concat(d.coef[i].map(v => num(sign(v)))))) });
      L.read("primal", ok ? "yes" : "no", ok ? "ok" : "no"); L.read("dual", best ? "yes" : "no", best ? "ok" : "no");
      L.read("warm", count); L.read("cold", run(m, FRESH).length - 1);
      clearTimeout(rest); if (!ok && !best && m.limit === 60 && m.value === 90) seen.neither = 1;
      if (ok && best) {
        if (m.limit === 60 && m.value === 50 && count === 1) L.win("a");
        if (m.limit === 80 && m.value === 50 && !count) rest = setTimeout(() => L.win("b"), 700);        // the reader stays there; a slider on its way through does not count
        if (m.limit === 120 && count === 1 && last && last.how === "primal") L.win("c");
        if (seen.neither && m.limit === 60 && m.value === 90 && count === 1) L.win("d");
      }
      plane.aria("The plane of the two capacities. The basic solution is " + pt(point(d)) + ", the limit on solar " + m.limit + " MW. The left and right arrow keys move the limit."); plane.render();
    }
    const change = (k, v) => { const w = Math.max(20, Math.min(k === "limit" ? 120 : 100, Math.round(v / 5) * 5)); if (w !== m[k]) { m[k] = w; trail = [basis]; last = null; note = ""; } ctl[k].set(m[k]); paint(); };
    const ctl = {
      limit: L.slider({ label: "Limit on solar", min: 20, max: 120, step: 5, value: 120, unit: "MW", color: "var(--cx-s4)", onChange: v => change("limit", v) }),
      value: L.slider({ label: "Value of solar", min: 20, max: 100, step: 5, value: 50, fmt: v => v + " k$/MW", onChange: v => change("value", v) })
    };
    function press(how) {
      const p = how === "dual" ? dual(d) : primal(d);
      if (p) { note = ""; last = p; basis = swap(basis, p); trail.push(basis); count++; return paint(); }
      last = null;
      note = how === "dual" ? (primalOk(d) ? "No constant is negative. The dual simplex method has no row to repair." : "The dual simplex method needs a formula for z without a positive coefficient. Here " + gains() + ".")
        : (!primalOk(d) ? "The primal simplex method needs a feasible plan. Here " + breaks() + "." : "No coefficient of z is positive. No variable can enter and raise the value.");
      paint();
    }
    function reset() { m = Object.assign({}, OLD); basis = KEPT.slice(); trail = [basis]; count = 0; last = null; note = ""; ctl.limit.set(m.limit); ctl.value.set(m.value); paint(); }
    L.button("Dual pivot", () => press("dual"), true); L.button("Primal pivot", () => press("primal")); L.button("Old model", reset);
    plane.drag({ at: () => [m.limit, 60], set: x => change("limit", x), step: 5 });
    L.goals([["a", "Set the limit to 60 MW and restore the optimum with one pivot."],
      ["b", "Old model again: find the smallest limit that needs no pivot."],
      ["c", "Old model again: change the value until a primal pivot is needed. Make it."],
      ["d", "Old model again: limit 60 and value 90. Which method can start? Find the order of the two changes that needs one pivot in all."]]);
    reset();
    L.demo(st => {
      const set = (a, v) => { reset(); m = { limit: a, value: v }; ctl.limit.set(a); ctl.value.set(v); paint(); return true; };
      if (st === "mid") return set(60, 50);
      if (st === "done") { set(60, 50); press("dual"); return true; }
      if (st === "value") return set(120, 90);
      if (st === "both") return set(60, 90);
    });
  });
})();
