/* 06-simplex.js — the lab of the simplex session: the method by hand, with the arithmetic done by the page.
   The reader chooses the entering variable (a column of the dictionary) and the leaving row; one press of "Pivot" solves that row
   for the variable and substitutes it in all others. The smallest ratio leads along an edge to the next corner. Any other row
   leads out of the region, and the lab names the limit that breaks. A test plan that the reader drags is valued twice, by
   30 x1 + 40 x2 and by the row of z: the two agree everywhere and in every dictionary, because the row is an identity.
   Pure model (Node: _tests/courses/test_c1-06-simplex.js): limits, start, pivot, ratios, point, along, at, earns, rowz, broken, rising. */
(function () {
  "use strict";
  const C = [30, 40];
  // the limits a x <= b with their slacks; a model changes the turbine or keeps some of the limits only
  const LIMITS = [{ id: "s1", a: [1, 1], b: 100, name: "turbine limit", cls: "s2" }, { id: "s2", a: [1, 0], b: 70, name: "export limit", cls: "s3" }, { id: "s3", a: [1, 2], b: 160, name: "cooling limit", cls: "s4" }];
  const MODELS = { plant: {}, tie: { turbine: 80 }, open: { only: ["s2"] } };
  function limits(m) {
    const o = MODELS[m]; return LIMITS.filter(l => !o.only || o.only.includes(l.id)).map(l => l.id === "s1" && o.turbine ? Object.assign({}, l, { b: o.turbine }) : l);
  }
  const clean = v => Math.abs(v) < 1e-9 ? 0 : v;
  // a dictionary: D[0] is the row of z, D[i] the row of the basic variable left[i - 1]; column 0 holds the constants, column k the
  // coefficients of the nonbasic variable right[k - 1]
  const start = lim => ({ left: lim.map(l => l.id), right: ["x1", "x2"], D: [[0].concat(C)].concat(lim.map(l => [l.b, clean(-l.a[0]), clean(-l.a[1])])) });
  function pivot(d, r, k) {
    const p = d.D[r][k]; if (!p) return null;
    const row = d.D[r].map(v => -v / p); row[k] = 1 / p;
    const D = d.D.map((R, i) => (i === r ? row : R.map((v, j) => j === k ? R[k] * row[k] : v + R[k] * row[j])).map(clean));
    const left = d.left.slice(), right = d.right.slice(); left[r - 1] = d.right[k - 1]; right[k - 1] = d.left[r - 1];
    return { left, right, D };
  }
  // how far the variable of column k can rise until the variable of each row is zero; null: that row sets no limit
  const ratios = (d, k) => d.D.slice(1).map(R => R[k] < 0 ? R[0] / -R[k] : null);
  const X = ["x1", "x2"], row = (d, n) => { const i = d.left.indexOf(n); return i < 0 ? null : d.D[i + 1]; };
  const point = d => X.map(n => row(d, n) ? row(d, n)[0] : 0);                                           // the basic solution
  const along = (d, k) => X.map(n => d.right[k - 1] === n ? 1 : row(d, n) ? row(d, n)[k] : 0);           // its move per unit of column k
  const at = (lim, n, p) => { const i = X.indexOf(n), l = lim.find(q => q.id === n); return i >= 0 ? p[i] : l.b - l.a[0] * p[0] - l.a[1] * p[1]; };
  const earns = p => C[0] * p[0] + C[1] * p[1];
  const rowz = (d, lim, p) => [d.D[0][0]].concat(d.right.map((n, j) => clean(d.D[0][j + 1] * at(lim, n, p))));   // the row of z at a plan: three terms
  const broken = d => d.left.filter((n, i) => d.D[i + 1][0] < 0), rising = d => d.right.filter((n, j) => d.D[0][j + 1] > 0);
  if (typeof module !== "undefined" && module.exports) module.exports = { MODELS, limits, start, pivot, ratios, point, along, at, earns, rowz, broken, rising };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, H = LX.H, fmt = CX.fmt;
  const nm = n => n[0] + "\u2081\u2082\u2083"[n[1] - 1], sub = n => n[0] + "<sub>" + n[1] + "</sub>", sign = v => (v < 0 ? "\u2212" : v > 0 ? "+" : "") + fmt(Math.abs(v)), pt = p => "(" + fmt(p[0]) + ",\u00a0" + fmt(p[1]) + ")", is = (n, v) => n + "\u00a0=\u00a0" + v;
  const and = a => a.length > 1 ? a.slice(0, -1).join(", ") + " and " + a[a.length - 1] : a[0];
  CX.lab("c1-06-simplex", function (L) {
    let model = "plant", lim, d, past, k, r, last, plan = [20, 30], about = "walk", pos = [0, 0], raf = 0; const seen = {};
    const limit = n => lim.find(l => l.id === n), cls = n => limit(n) ? limit(n).cls : "ink";

    // ---- the plane: the region, one line per variable (where it is zero), the walk, the ratios on the chosen edge
    const plane = CX.Plane(L.stage, {
      x: [-8, 172], y: [-8, 112], xlabel: "Sold to the grid, x\u2081, MW", ylabel: "Sold to the factory, x\u2082, MW", equal: true,
      draw(P) {
        const z = d.D[0][0], tag = (n, x, y, dx, dy, anchor) => { const l = limit(n); if (l) P.text(x, y, P.small ? nm(n) + " = 0" : l.name.replace(" limit", "") + ", " + nm(n) + " = 0", { dx, dy, anchor }); };
        P.half([[-1, 0, 0], [0, -1, 0]].concat(lim.map(l => [l.a[0], l.a[1], l.b])), "paper");
        [["x1", 1, 0, 0], ["x2", 0, 1, 0]].concat(lim.map(l => [l.id, l.a[0], l.a[1], l.b])).forEach(q => P.wall(q[1], q[2], q[3], cls(q[0]) + (d.right.includes(q[0]) ? " thick" : "")));
        if (z > 0) { P.wall(C[0], C[1], z, "soft dash"); P.text(172, P.small ? 94 : 107, (P.small ? "dashed" : "dashed line") + ": z = " + fmt(z), { dx: -8, dy: 4, anchor: "end", cls: "soft" }); }
        // with 80 MW the upper end lies on the cooling line; on a phone the ratios 80 and 100 need the room at the axis
        if (model === "tie") tag("s1", limit("s1").b - 12, 12, -9, 4, "end"); else if (P.small) tag("s1", 30, 80, 0, 0); else tag("s1", 12, 92, 4, -2);
        tag("s2", 70, 107, 7, 4); tag("s3", 126, 17, 6, -8);
        const walk = past.map(q => point(q.d)).concat([pos]); if (walk.length > 1) P.line(walk, "cx thick");
        if (k && !raf && !broken(d).length) {
          const v = along(d, k), u = 24 / Math.hypot(v[0], v[1]); P.arrow(pos, [v[0] * u, v[1] * u], "cx");
          ratios(d, k).forEach((q, i) => {
            if (q == null) return; const x = pos[0] + v[0] * q, edge = x > 140;                        // near the right edge the number stands above its ring
            P.dot(x, pos[1] + v[1] * q, { r: 6, cls: (r === i + 1 ? "" : "ring ") + cls(d.left[i]), label: fmt(q), dx: edge ? 8 : 10, dy: edge ? -12 : -7, anchor: edge ? "end" : "start" });
          });
        }
        const east = plan[0] > 130; P.dot(plan[0], plan[1], { r: 7, cls: "ink ring", label: P.small ? "plan" : "test plan", dx: east ? -11 : 11, anchor: east ? "end" : "start" });
        P.dot(pos[0], pos[1], { r: 8, cls: broken(d).length ? "bad" : rising(d).length ? "ink" : "good" });
      }
    });

    // ---- the dictionary: its buttons stay in place, so that the keyboard keeps its position; only their text changes
    const box = H("div", { class: "cx-scroll cxl-opts" }), said = L.side.firstChild; said.after(box); said.style.minHeight = "5.6em";   // four lines: the buttons below stay where they are
    const T = H("table", { class: "cxl-table" }, box), cap = H("caption", null, T), hd = H("tr", null, H("thead", null, T)), body = H("tbody", null, T);
    const button = (host, fn) => H("button", { type: "button", onclick: fn }, host);
    const show = (b, n, does, on) => { b.textContent = nm(n); b.setAttribute("aria-label", "Let " + nm(n) + does); b.setAttribute("aria-pressed", String(on)); };
    H("th", { scope: "col", text: "Row" }, hd); H("th", { scope: "col", class: "nr", text: "Constant" }, hd);
    const cols = [1, 2].map(j => button(H("th", { scope: "col", class: "nr" }, hd), () => choose(k === j ? 0 : j, 0))); H("th", { scope: "col", class: "nr", text: "Ratio" }, hd);
    const rows = [0, 1, 2, 3].map(i => {
      const tr = H("tr", null, body), th = H("th", { scope: "row", text: i ? null : "z" }, tr), b = i ? button(th, () => choose(k, r === i ? 0 : i)) : null;
      return { tr, b, c: [0, 1, 2, 3].map(() => H("td", { class: "nr" }, tr)) };
    });
    function table() {
      const R = k && !broken(d).length ? ratios(d, k) : null; cap.textContent = "Dictionary " + (past.length + 1);
      cols.forEach((c, j) => show(c, d.right[j], " enter", k === j + 1));
      rows.forEach((q, i) => {
        q.tr.hidden = i > d.left.length; if (q.tr.hidden) return; const n = d.left[i - 1], v = d.D[i];
        if (i) { show(q.b, n, " leave", r === i); q.b.disabled = !k; }
        q.c[0].textContent = fmt(v[0]); q.c[0].className = "nr" + (v[0] < 0 && i ? " bad" : "");
        [1, 2].forEach(j => { q.c[j].textContent = sign(v[j]); q.c[j].className = "nr" + (k === j ? " on" : ""); });
        q.c[3].textContent = !i || !R ? "" : R[i - 1] == null ? "none" : fmt(R[i - 1]);
      });
    }

    // ---- one or two sentences for every state
    const breaks = p => and(lim.filter(l => at(lim, l.id, p) < -1e-9).map(l => "the " + l.name).concat(X.filter((n, i) => p[i] < 0).map(n => sub(n) + " \u2265 0")));
    function tell() {
      const z = fmt(d.D[0][0]), out = broken(d), up = rising(d), here = pt(point(d)), n = k && sub(d.right[k - 1]), c = k && d.D[0][k];
      if (about === "plan") {
        const bad = breaks(plan), v = fmt(earns(plan));
        if (!bad) return ["This plan is feasible and earns " + v + ". The row of z gives the same number, here and at every other plan."];
        return ["The row of z gives " + v + (!up.length && !out.length && earns(plan) > d.D[0][0] ? ", more than " + z + "." : " here too.") + " The plan is not feasible: it breaks " + bad + ".", "no"];
      }
      if (k && out.length) return ["This corner is not feasible, so the ratio test does not apply. Take the last pivot back.", "no"];
      if (k && r) return d.D[r][k] ? ["Pivot solves the row of " + sub(d.left[r - 1]) + " for " + n + " and substitutes it in all other rows."] : ["The row of " + sub(d.left[r - 1]) + " does not contain " + n + " and cannot be solved for it. Choose another row.", "no"];
      if (k && ratios(d, k).every(q => q == null)) return ["No row stops " + n + ". It can rise without end, and each unit adds " + fmt(c) + " to z: the program is unbounded.", "no"];
      if (k) return ["Each unit of " + n + (c > 0 ? " adds " + fmt(c) + " to z" : " lowers z by " + fmt(-c)) + ". The ratios say where the variable of each row reaches zero. Choose the row that leaves."];
      if (out.length) {
        const from = past.length && broken(past[past.length - 1].d).length ? "" : "the pivot went " + (last == null ? "backward" : "too far") + ", and ";
        return [out.map(q => is(sub(q), fmt(row(d, q)[0]))).join(", ") + ": " + from + here + " breaks " + breaks(point(d)) + ". The row of z still holds, but " + (up.length ? "a reduced cost is positive, so it gives no bound." : "it proves only that no feasible plan earns more than " + z + "."), "no"];
      }
      const zero = and(d.right.map(sub)), still = last === 0 ? "The ratio was 0: the same corner, another dictionary. " : "";
      if (!up.length) return [still + "No reduced cost is positive, and " + zero + " are at least 0 at every feasible plan. So none of them earns more than " + z + ": " + here + " is optimal.", "ok"];
      return [(still || "At the corner " + here + ", " + zero + " are zero" + (past.length ? "" : " (the thick lines)") + " and " + is("z", z) + ". ") + (up.length > 1 ? "Both have positive reduced costs." : sub(up[0]) + " has a positive reduced cost.") + " Choose the variable that enters."];
    }
    L.reads({ corner: "Corner, MW", plan: "Test plan, MW", earns: "It earns 30x\u2081 + 40x\u2082", row: "Row of z" });
    function paint() {
      const t = rowz(d, lim, plan), s = tell(); table(); L.say(s[0], s[1]);
      L.read("corner", pt(point(d)), broken(d).length ? "no" : ""); L.read("plan", pt(plan)); L.read("earns", fmt(earns(plan)));
      L.read("row", fmt(t[0]) + t.slice(1).map(v => (v < 0 ? " \u2212 " : " + ") + fmt(Math.abs(v))).join("") + " = " + fmt(t[0] + t[1] + t[2]));
      go.disabled = !(k && r && d.D[r][k]); back.disabled = !past.length;
      if (model === "plant" && !broken(d).length && !rising(d).length) { if (past.length === 2 && !past.some(q => broken(q.d).length)) L.win("a"); if (earns(plan) > d.D[0][0] + 1e-9 && about === "plan") L.win("d"); }
      if (model === "plant" && broken(d).length && past.length && !broken(past[past.length - 1].d).length) L.win("b");
      if (model === "tie" && last === 0) seen.zero = 1; if (model === "open" && k && d.D[0][k] > 0 && ratios(d, k).every(q => q == null)) seen.none = 1; if (seen.zero && seen.none) L.win("c");
      plane.aria("The plane of the two sales. The walk is at the corner " + pt(point(d)) + ", the test plan at " + pt(plan) + ". Arrow keys move the test plan."); plane.render();
    }
    const choose = (c, w) => { about = "walk"; k = c; r = c ? w : 0; paint(); };
    // the point runs along its edge; it jumps for readers who asked for less motion
    function move(to) {
      const from = pos.slice(), t0 = performance.now(); cancelAnimationFrame(raf); raf = 0;
      if (LX.reduced() || Math.hypot(to[0] - from[0], to[1] - from[1]) < 0.5) { pos = to; return; }
      const step = () => { const u = Math.min(1, (performance.now() - t0) / 350); pos = [0, 1].map(i => from[i] + (to[i] - from[i]) * u); raf = u < 1 ? requestAnimationFrame(step) : 0; plane.render(); };
      raf = requestAnimationFrame(step);
    }
    // a button that switches itself off hands the keyboard on to the next choice, the variable that enters
    const handOn = (b, act) => { const keys = b.matches(":focus-visible"); act(); if (keys && b.disabled) cols[0].focus(); };
    function press() { const q = ratios(d, k)[r - 1]; past.push({ d, last }); d = pivot(d, r, k); last = q; k = r = 0; about = "walk"; move(point(d)); paint(); }
    function undo() { const q = past.pop(); d = q.d; last = q.last; k = r = 0; about = "walk"; move(point(d)); paint(); }
    function reset(m) { model = m || model; lim = limits(model); d = start(lim); past = []; k = r = 0; last = 1; about = "walk"; cancelAnimationFrame(raf); raf = 0; pos = point(d); paint(); }

    const go = L.button("Pivot", () => handOn(go, press), true), back = L.button("Take it back", () => handOn(back, undo)); L.button("Start again", () => reset());
    const which = L.choice("Model", [["plant", "as given"], ["tie", "turbine " + MODELS.tie.turbine], ["open", "export only"]], m => reset(m));
    plane.drag({ at: () => plan, set: (x, y, key) => { plan = key ? [x, y] : [Math.round(x), Math.round(y)]; about = "plan"; paint(); }, step: 5 });
    L.goals([["a", "Model as given: reach a corner where no reduced cost is positive, in two pivots."],
      ["b", "Let the wrong row leave once. Which limit breaks, and what does the row of z still prove?"],
      ["c", "Turbine of " + MODELS.tie.turbine + " MW: find a pivot that does not move the corner. Export limit only: find a variable that no row stops."],
      ["d", "At the best corner, drag the test plan to a place where the row of z gives more than the corner earns. What is wrong with every such plan?"]]);
    reset();
    L.demo(st => {
      const play = (m, moves, c, w) => { which.set(m, true); reset(m); moves.forEach(q => { choose(q[0], q[1]); press(); }); cancelAnimationFrame(raf); raf = 0; pos = point(d); plan = [20, 30]; choose(c || 0, w || 0); return true; };
      if (st === "mid") return play("plant", [[2, 3]], 1);
      if (st === "last") return play("plant", [[2, 3], [1, 1]]);
      if (st === "wrong") return play("plant", [[2, 1]]);
      if (st === "zero") return play("tie", [[2, 3], [1, 1]]);
      if (st === "open") return play("open", [], 2);
      if (st === "outside") { play("plant", [[2, 3], [1, 1]]); plan = [60, 60]; about = "plan"; paint(); return true; }
    });
  });
})();
