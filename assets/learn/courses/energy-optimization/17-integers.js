/* 17-integers.js — the two labs of the session on binary variables.
   "c1-17-integers": three units are on or off, so the eight combinations are the corners of a cube. A sentence forbids some corners;
   the reader builds one linear constraint, sees the plane that it draws through the cube and the corners that it cuts off.
   "c1-17-integers-region": one unit in the plane of its on-off variable u and its output. The reader moves the line P = M u and the
   load; the lab shows the relaxation, its bound, the least cost, the plan after rounding, and the plans that a small M cuts off.
   Pure model (Node: _tests/courses/test_c1-17-integers.js): CORNERS, SENTENCES, holds, compare, section; relax, least, solve, rounded, need, unfit. */
(function () {
  "use strict";
  const EPS = 1e-9, near = (a, b) => Math.abs(a - b) < 1e-7;
  // ---------------------------------------------------------------- sentences and constraints: a corner is [B, C, D], 1 is on
  const CORNERS = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1], [1, 1, 1]];
  const SENTENCES = [
    { id: "implies", short: "If B, then C", text: "If B runs, C must run.", ok: (b, c) => !b || c },
    { id: "never", short: "Not B and C", text: "B and C never run together.", ok: (b, c) => !(b && c) },
    { id: "some", short: "At least one", text: "At least one of the three units runs.", ok: (b, c, d) => b || c || d },
    { id: "two", short: "At most two", text: "At most two of the three units run.", ok: (b, c, d) => b + c + d <= 2 },
    { id: "either", short: "If B, then C or D", text: "If B runs, C or D must run.", ok: (b, c, d) => !b || c || d },
    { id: "only", short: "D only with B and C", text: "D runs only if B and C both run.", ok: (b, c, d) => !d || (b && c) },
    { id: "both", short: "If B and C, then D", text: "If B and C both run, D must run.", ok: (b, c, d) => !(b && c) || d }
  ];
  // a constraint is {a: [aB, aC, aD], rel: "≤" | "≥" | "=", b}
  const left = (r, u) => r.a[0] * u[0] + r.a[1] * u[1] + r.a[2] * u[2];
  const holds = (r, u) => { const s = left(r, u); return r.rel === "≤" ? s <= r.b + EPS : r.rel === "≥" ? s >= r.b - EPS : near(s, r.b); };
  // forbidden corners that the constraint still allows, and allowed corners that it cuts off
  function compare(s, r) {
    const ok = u => !!s.ok(u[0], u[1], u[2]);
    return { open: CORNERS.filter(u => !ok(u) && holds(r, u)), lost: CORNERS.filter(u => ok(u) && !holds(r, u)), cut: CORNERS.filter(u => !holds(r, u)), bad: CORNERS.filter(u => !ok(u)) };
  }
  // the polygon in which the plane a u = b meets the cube, its points in order around the center
  function section(r) {
    const pts = [], add = p => { if (!pts.some(q => near(p[0], q[0]) && near(p[1], q[1]) && near(p[2], q[2]))) pts.push(p); };
    if (!r.a.some(x => x)) return pts;
    CORNERS.forEach(p => [0, 1, 2].forEach(k => {
      if (p[k]) return; const q = p.slice(); q[k] = 1; const f = left(r, p) - r.b, g = left(r, q) - r.b;
      if (near(f, 0)) add(p); if (near(g, 0)) add(q); if (f * g < -EPS) { const x = p.slice(); x[k] = f / (f - g); add(x); }
    }));
    if (pts.length < 3) return pts;
    const c = [0, 1, 2].map(k => pts.reduce((s, p) => s + p[k], 0) / pts.length), sub = p => p.map((x, k) => x - c[k]), dot = (x, y) => x[0] * y[0] + x[1] * y[1] + x[2] * y[2];
    const e = sub(pts[0]), n = r.a, f = [n[1] * e[2] - n[2] * e[1], n[2] * e[0] - n[0] * e[2], n[0] * e[1] - n[1] * e[0]], at = p => Math.atan2(dot(sub(p), f), dot(sub(p), e));
    return pts.sort((p, q) => at(p) - at(q));
  }

  // ---------------------------------------------------------------- one unit: A costs 50, 0 to 100 MW; B costs 20 and 1,000 when on, 60 to 200 MW
  const A = { c: 50, hi: 100 }, B = { c: 20, on: 1000, lo: 60, hi: 200 };
  const cost = (D, u, p) => A.c * (D - p) + B.c * p + B.on * u;
  // rows a u + b P <= c of the relaxation (P is the output of B, A makes the rest)
  const rows = (D, M) => [[-1, 0, 0], [1, 0, 1], [B.lo, -1, 0], [-M, 1, 0], [0, 1, Math.min(B.hi, D)], [0, -1, A.hi - D]];
  // the relaxation: with u as small as P <= M u allows, a megawatt-hour of B costs 20 + 1,000 / M, less than 50 for every M >= 60
  function relax(D, M) {
    const p = M < B.lo ? 0 : Math.min(B.hi, D, M);
    return D - p > A.hi + EPS ? null : { u: p / M, p, z: cost(D, p / M, p) };
  }
  // the least cost with u = 0 or u = 1 given; null if there is no such plan
  function state(D, M, u) {
    const p = u ? Math.min(B.hi, D, M) : 0;
    return (u && p < B.lo) || D - p > A.hi + EPS ? null : { u, p, z: cost(D, u, p) };
  }
  const solve = (D, M) => [state(D, M, 0), state(D, M, 1)].filter(Boolean).sort((x, y) => x.z - y.z)[0] || null;
  const least = D => solve(D, 1000), rounded = (D, M) => { const r = relax(D, M); return r && state(D, M, r.u >= 0.5 ? 1 : 0); };
  const need = D => (D < B.lo ? null : Math.min(B.hi, D));       // the smallest valid M; null: B cannot run at this load, every M is valid
  // why the rounded value of u allows no plan: B would make more than the load, or A alone makes too little
  const unfit = (D, M) => (relax(D, M).u >= 0.5 ? "Rounded to 1, B would have to produce at least " + B.lo + " MW, more than the load." : "Rounded to 0, A alone cannot serve " + D + " MW.");
  if (typeof module !== "undefined" && module.exports) module.exports = { CORNERS, SENTENCES, holds, compare, section, rows, cost, relax, solve, least, rounded, need, unfit };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, LX = window.LX, phone = L => L.stage.clientWidth < 480, minus = s => String(s).replace("-", "−"), $ = v => "$" + CX.fmt(Math.round(v));
  const list = a => (a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1]);

  // ---------------------------------------------------------------- lab 1
  CX.lab("c1-17-integers", function (L) {
    let s = SENTENCES[0], r = { a: [1, -1, 0], rel: "=", b: 0 };
    const at = u => [u[0] + 0.5 * u[2], u[1] + 0.36 * u[2]], NAMES = ["B", "C", "D"];
    const words = u => { const on = NAMES.filter((_, k) => u[k]), off = NAMES.filter((_, k) => !u[k]); return !off.length ? "all three units on" : !on.length ? "all three units off" : list(on) + " on with " + list(off) + " off"; };
    const LABEL = [["all off", 0, 27, "middle"], ["B", 0, 27, "middle"], ["C", -17, 5, "end"], ["D", 12, 21, "start"], ["B, C", -13, -11, "end"], ["B, D", 17, 6, "start"], ["C, D", 0, -17, "middle"], ["all on", 0, -17, "middle"]];
    const plane = CX.Plane(L.stage, {
      x: [-0.42, 1.98], y: [-0.26, 1.78], ticks: false, get margin() { return { l: 4, r: 4, t: phone(L) ? 28 : 4, b: 4 }; }, get ratio() { return phone(L) ? 1 : 0.78; },
      draw(P) {
        const c = compare(s, r), has = (set, u) => set.includes(u), edge = (p, q, cls) => P.line([at(p), at(q)], cls), h = CORNERS[3];
        P.text(P.x[0], P.y[1], s.text, phone(L) ? { dy: -10, cls: "ink b" } : { dx: 12, dy: 24, cls: "ink b" });
        [[0, 0, 0], [1, 0, 1], [0, 1, 1]].forEach(q => edge(h, q, "soft thin dash"));
        const cut = section(r).map(at); if (cut.length > 2) { P.poly(cut, "cx"); P.line(cut.concat([cut[0]]), "cx"); } else if (cut.length === 2) P.line(cut, "cx thick");
        CORNERS.forEach(p => { if (p !== h) [0, 1, 2].forEach(k => { const q = p.slice(); if (!p[k]) { q[k] = 1; edge(p, q, "ink thin"); } }); });
        CORNERS.forEach((u, i) => {
          // filled: allowed, a ring: forbidden; a cross inside the mark: cut off; red and larger: sentence and constraint disagree
          const [x, y] = at(u), wrong = has(c.open, u) || has(c.lost, u), ring = has(c.bad, u), t = LABEL[i], tone = wrong ? "bad" : "ink", R = wrong ? 11 : 9;
          P.dot(x, y, { r: R, cls: tone + (ring ? " ring" : "") });
          P.text(x, y, t[0], { dx: t[1], dy: t[2], anchor: t[3] });
          if (!has(c.cut, u)) return; const w = R / 2, X = P.px(x), Y = P.py(y);
          LX.S("path", { d: "M" + (X - w) + " " + (Y - w) + "l" + 2 * w + " " + 2 * w + "m0 " + -2 * w + "l" + -2 * w + " " + 2 * w, class: "ln " + (ring ? tone : "paper") }, P.svg);
        });
      }
    });
    L.table().set({ rowhead: false, rows: [["●\u00a0allowed by the sentence", "○\u00a0forbidden", "×\u00a0cut off by the constraint"]] });
    L.reads({ row: ["Your constraint", "cx"], open: "Forbidden, but not cut off", lost: "Allowed, but cut off" });
    // the constraint as the reader would write it: no term with coefficient 0, no factor 1
    function written() {
      const t = r.a.map((k, i) => (k ? [k, (Math.abs(k) === 1 ? "" : Math.abs(k) + "\u2009") + "<i>u</i><sub>" + NAMES[i] + "</sub>"] : null)).filter(Boolean);
      return (t.map((x, i) => (x[0] < 0 ? (i ? " − " : "−") : i ? " + " : "") + x[1]).join("") || "0") + " " + r.rel + " " + minus(r.b);
    }
    function meaning(c) {
      if (!r.a.some(x => x)) return ["All coefficients are zero, so the constraint cuts off all combinations or none."];
      if (!c.open.length && !c.lost.length) return [["The constraint cuts off the forbidden combination", "The constraint cuts off both forbidden combinations", "One line cuts off all three forbidden combinations"][c.bad.length - 1] + " and no other.", "ok"];
      const parts = [];
      if (c.lost.length) parts.push("The sentence allows " + words(c.lost[0]) + ", and the constraint cuts it off.");
      if (c.open.length) parts.push("The sentence forbids " + words(c.open[0]) + ", and the constraint allows it.");
      return [parts.join(" "), "no"];
    }
    function paint() {
      const c = compare(s, r), done = !c.open.length && !c.lost.length;
      L.read("row", written(), done ? "ok" : ""); L.read("open", c.open.length + " of " + c.bad.length, c.open.length ? "no" : ""); L.read("lost", c.lost.length + " of " + (8 - c.bad.length), c.lost.length ? "no" : "");
      L.say(...meaning(c)); plane.render();
      plane.aria("Cube of the eight combinations of B, C and D. Forbidden by the sentence: " + list(c.bad.map(words)) + ". Cut off by the constraint: " + (list(c.cut.map(words)) || "none") + ".");
      if (done) L.win(s.id);
    }
    const pick = L.choice("Sentence", SENTENCES.map(x => [x.id, x.short]), v => { s = SENTENCES.find(x => x.id === v); paint(); }, s.id);
    const numbers = (a, b) => Array.from({ length: b - a + 1 }, (_, k) => [a + k, minus(a + k)]);
    const coef = NAMES.map((n, i) => L.choice("Coefficient of " + n, numbers(-2, 2), v => { r.a[i] = v; paint(); }, r.a[i]));
    const rel = L.choice("Relation", [["≤", "≤"], ["=", "="], ["≥", "≥"]], v => { r.rel = v; paint(); }, r.rel);
    const side = L.choice("Right side", numbers(-2, 3), v => { r.b = v; paint(); }, r.b);
    L.goals([["implies", "Repair the equation so that it says “If B runs, C must run”."],
      ["both", "Write “If B and C both run, D must run” with one inequality."],
      ["only", "“D runs only if B and C both run” forbids three combinations. Cut off all three with one inequality."]]);
    paint();
    L.demo(st => {
      const put = (id, a, x, b) => { s = SENTENCES.find(q => q.id === id); pick.set(id, true); r = { a, rel: x, b }; a.forEach((v, i) => coef[i].set(v, true)); rel.set(x, true); side.set(b, true); paint(); return true; };
      if (st === "start") return put("implies", [1, -1, 0], "=", 0);
      if (st === "mid") return put("only", [-1, 0, 1], "≤", 0);
      if (st === "right") return put("both", [1, 1, -1], "≤", 1);
      if (st === "one") return put("only", [-1, -1, 2], "≤", 0);
      if (st === "two") return put("two", [1, 1, 1], "≤", 1);
      if (st === "zero") return put("some", [0, 0, 0], "≥", 1);
    });
  });

  // ---------------------------------------------------------------- lab 2
  CX.lab("c1-17-integers-region", function (L) {
    let D = 70, M = 1000;
    const two = v => v.toFixed(2), handle = () => (M >= B.hi ? [B.hi / M, B.hi] : [1, M]);
    const plane = CX.Plane(L.stage, {
      x: [0, 1.06], y: [0, 222], xlabel: "On-off variable u", ylabel: "Output of B, MW", get ratio() { return phone(L) ? 0.95 : 0.8; },
      draw(P) {
        const z = relax(D, M), w = least(D), k = rounded(D, M), n = need(D), lo = Math.max(B.lo, D - A.hi), hi = Math.min(B.hi, D);
        P.half(rows(D, M), "cx"); P.wall(0, 1, B.hi, "ink thin"); P.line([[0, 0], [1, B.lo]], "ink thin"); P.line([[1, 0], [1, 222]], "soft thin");
        // each label stands on the side that the line P = M u leaves free
        if (D < B.hi) { P.line([[0, D], [1.06, D]], "soft dash"); P.text(D / M > 0.4 ? 0.04 : 0.6, D, "load", { dy: -7, cls: "soft" }); }
        if (D > A.hi) { const left = (D - A.hi) / M > 0.5; P.line([[0, D - A.hi], [1.06, D - A.hi]], "soft dash"); P.text(left ? 0.03 : 0.97, D - A.hi, "A at its limit", { dy: 17, cls: "soft", anchor: left ? "start" : "end" }); }
        P.line([[0, 0], handle()], "cx thick");
        if (n) { P.line([[1, lo], [1, hi]], "ink thick"); if (M < n) P.line([[1, Math.max(lo, M)], [1, hi]], "bad thick"); }
        if (D <= A.hi) P.dot(0, 0, { r: 6, cls: "ink" });
        if (w.u) P.dot(1, w.p, { r: 7, cls: "ink" });
        if (k && !near(k.z, w.z)) P.dot(k.u, k.p, { r: 9, cls: "bad ring" });
        const h = handle(); P.dot(h[0], h[1], { r: 8, cls: "cx ring" });
        const far = h[0] > 0.6; P.text(h[0], h[1], "M = " + CX.fmt(M), { dx: far ? -13 : 13, dy: M < B.hi && M > 180 ? -4 : -11, anchor: far ? "end" : "start", cls: "cx" });
        if (z) P.dot(z.u, z.p, { r: 7, cls: "cx" });
      }
    });
    const legend = ["●\u00a0plan of least cost", { t: "●\u00a0relaxation", cls: "new" }, { t: "○\u00a0after rounding", cls: "bad" }, "┃\u00a0plans with u\u00a0=\u00a01"];
    L.table().set({ rowhead: false, rows: phone(L) ? [legend.slice(0, 2), legend.slice(2)] : [legend] });
    L.reads({ u: "u in the relaxation", bound: ["Bound of the relaxation", "cx"], least: ["Least cost", "ink"], round: ["After rounding u", "bad"], says: "Optimum with this M" });
    function meaning(z, w, k, x, n) {
      if (!x) return [(M < B.lo ? "With M below 60, unit B can never run." : "With M = " + M + " the two units produce at most " + (A.hi + M) + " MW.") + " The program finds no plan, although one for " + $(w.z) + " exists.", "no"];
      if (n && M < n) return [(M < B.lo ? "With M below 60, unit B can never run." : "M = " + M + " cuts off the red part of the plans.") + " The program reports " + $(x.z) + " as its optimum, " + $(x.z - w.z) + " more than the least cost.", "no"];
      if (near(z.z, w.z)) return [(z.u < 0.5 ? "B cannot run at this load, and the relaxation finds u = 0." : "The relaxation has the solution u = 1.") + " An integer solution of the relaxation is optimal: the bound equals the least cost.", "ok"];
      const first = "The relaxation pays " + Math.round(z.u * 100) + "% of the fixed charge, so its bound is " + $(w.z - z.z) + " too low. ";
      return [first + (!k ? unfit(D, M) : near(k.z, w.z) ? "Rounded to " + k.u + ", the plan is the optimum." : "Rounded to 0, the plan costs " + $(k.z) + "."), ""];
    }
    function paint() {
      const z = relax(D, M), w = least(D), k = rounded(D, M), x = solve(D, M), n = need(D), valid = !n || M >= n;
      L.read("u", z ? two(z.u) : "none"); L.read("bound", z ? $(z.z) : "none", valid && near(z.z, w.z) ? "ok" : valid ? "" : "no"); L.read("least", $(w.z));
      L.read("round", k ? $(k.z) : "not feasible", k && near(k.z, w.z) ? "ok" : "no"); L.read("says", x ? $(x.z) : "infeasible", valid ? "" : "no");
      L.say(...meaning(z, w, k, x, n)); plane.render();
      plane.aria("Plane of the on-off variable and the output of unit B. Load " + D + " megawatts, M equal to " + CX.fmt(M) + ". " + (z ? "The relaxation has its optimum at u = " + two(z.u) + " and " + CX.fmt(z.p) + " megawatts." : "The relaxation is empty.") + " Arrow keys turn the line P = M u.");
      if (D === 70 && valid && near(z.z, w.z)) L.win("tight");
      if (D === 70 && !valid) L.win("small");
      if (valid && !k) L.win("fails");
      if (valid && k && near(k.z, w.z) && w.z - z.z > 1) L.win("luck");
    }
    const setM = v => { M = Math.max(20, Math.min(1000, Math.round(v / 10) * 10)); big.set(M); paint(); };
    // the reader turns the line P = M u by its end, which runs along the top (M >= 200) and down the right edge (M < 200)
    plane.drag({ at: handle, step: [0.02, 5], set(x, y, key) {
      if (key) { const h = handle(); setM(M + 10 * Math.sign(near(y, h[1]) ? h[0] - x : y - h[1])); return; }
      setM(y / Math.max(x, 0.02));
    } });
    const big = L.slider({ label: "M", min: 20, max: 1000, step: 10, value: M, fmt: v => CX.fmt(v) + " MW", onChange: v => { M = v; paint(); } });
    const load = L.slider({ label: "Load", color: "var(--lx-ink-3)", min: 10, max: 300, step: 10, value: D, unit: "MW", onChange: v => { D = v; paint(); } });
    L.goals([["tight", "At a load of 70 MW, find an M for which the bound equals the least cost."],
      ["small", "Make M one step smaller. What does the program report now, and does it warn you?"],
      ["fails", "Find a load and a valid M for which the rounded plan is not feasible."],
      ["luck", "Find a load at which rounding gives the optimum, although the bound is lower."]]);
    paint();
    L.demo(st => {
      const put = (d, m) => { D = d; M = m; load.set(d); big.set(m); paint(); return true; };
      if (st === "start") return put(70, 1000);
      if (st === "mid") return put(70, 200);
      if (st === "tight") return put(70, 70);
      if (st === "small") return put(70, 60);
      if (st === "fails") return put(110, 1000);
      if (st === "luck") return put(30, 200);
      if (st === "none") return put(250, 100);
      if (st === "high") return put(250, 400);
    });
  });
})();
