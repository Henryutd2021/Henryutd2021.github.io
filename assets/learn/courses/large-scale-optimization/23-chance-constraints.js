/* 23-chance-constraints.js — the lab of the session on chance constraints: one reserve for the forecast errors of two wind farms.
   The errors have standard deviations of 30 and 40 MW and a correlation that the reader sets; an error is positive when wind is missing.
   First drawing: hours as points (error of farm 1, error of farm 2). The reserve R is the line error 1 + error 2 = R, and beyond it the
   reserve is too small. Second: the distribution of the total error. With Gaussian errors the risk is the area beyond R. When only the mean
   and the variance are known, the worst distribution has two values: R (just beyond) with probability 1 / (1 + (R/s)^2), and -s^2 / R.
   Pure model (Node: _tests/courses/test_c2-23-chance-constraints.js): tail, factor, sigma, need, risk, worst, hours, RISKS. */
(function () {
  "use strict";
  const S1 = 30, S2 = 40, MOST = 360, POINTS = 600;
  // Pr(Z > x) for a standard normal Z: a power series near 0, a continued fraction in the tail
  function tail(x) {
    if (x < 0) return 1 - tail(-x);
    const d = Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI);
    if (x > 3) { let f = x; for (let k = 60; k > 0; k--) f = x + k / f; return d / f; }
    let s = x, t = x; for (let k = 3; k < 90; k += 2) { t *= x * x / k; s += t; }
    return 0.5 - d * s;
  }
  // the safety factor for the risk e: the Gaussian quantile (e up to 1/2), or the factor that holds for every distribution
  function factor(e, any) {
    if (any) return Math.sqrt((1 - e) / e);
    let a = 0, b = 12; for (let i = 0; i < 80; i++) { const m = (a + b) / 2; if (tail(m) > e) a = m; else b = m; }
    return e >= 0.5 ? 0 : (a + b) / 2;
  }
  const RISKS = [0.005, 0.01, tail(2), 0.05, 0.1, 0.2, 0.3, 0.4, 0.5];
  const sigma = r => Math.sqrt(S1 * S1 + S2 * S2 + 2 * r * S1 * S2), need = (r, e, any) => factor(e, any) * sigma(r);
  const risk = (R, r, any) => any ? 1 / (1 + (R / sigma(r)) ** 2) : tail(R / sigma(r));
  const worst = (R, r) => ({ p: risk(R, r, true), up: R, down: R > 0 ? -(sigma(r) ** 2) / R : 0 });
  // standard normal numbers, the same in every session, with mean 0, variance 1 and correlation 0 exactly
  const Z = (function () {
    let seed = 20; const u = () => (seed = seed * 16807 % 2147483647) / 2147483647, a = [], b = [];
    for (let i = 0; i < POINTS; i++) { const m = Math.sqrt(-2 * Math.log(u())), w = 2 * Math.PI * u(); a.push(m * Math.cos(w)); b.push(m * Math.sin(w)); }
    const dot = (v, w) => v.reduce((s, x, i) => s + x * w[i], 0) / POINTS, flat = v => { const m = v.reduce((s, x) => s + x, 0) / POINTS; return v.map(x => x - m); }, unit = v => { const s = Math.sqrt(dot(v, v)); return v.map(x => x / s); };
    const p = unit(flat(a)), q = flat(b), k = dot(p, q); return [p, unit(q.map((x, i) => x - k * p[i]))];
  })();
  // the hours of the first drawing: Gaussian, or the worst distribution for the reserve R with the same means, variances and correlation
  function hours(r, R, any) {
    if (!any) return Z[0].map((a, i) => [S1 * a, S2 * (r * a + Math.sqrt(1 - r * r) * Z[1][i])]);
    const s2 = sigma(r) ** 2, w = worst(R, r), k = Math.round(w.p * POINTS), to = [(S1 * S1 + r * S1 * S2) / s2, (S2 * S2 + r * S1 * S2) / s2], side = S1 * S2 * Math.sqrt(1 - r * r) / Math.sqrt(s2);
    return Z[0].map((a, i) => { const x = i < k ? w.up : w.down; return [to[0] * x + side * a, to[1] * x - side * a]; });
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { S1, S2, MOST, RISKS, tail, factor, sigma, need, risk, worst, hours };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, BOX = { x: [-170, 230], y: [-160, 240] };
  const round = (v, k) => String(+v.toFixed(k)).replace("-", "\u2212"), mw = v => round(v, 1), pc = v => +(100 * v).toFixed(v < 0.0999 ? 3 : 1) + "%";
  CX.lab("c2-23-chance-constraints", function (L) {
    let R = 140, rho = 0, at = 2, any = false, show = false;
    const eps = () => RISKS[at], low = () => need(rho, eps(), any), kept = () => risk(R, rho, any) <= eps() * (1 + 1e-6), least = () => R === Math.ceil(low() - 1e-6);
    L.stage.style.gridTemplateColumns = "repeat(auto-fit, minmax(min(100%, 300px), 1fr))";
    const move = v => { R = Math.min(MOST, Math.max(0, Math.round(v))); reserve.set(R); paint(); };

    const cloud = CX.Plane(L.stage, {
      x: BOX.x, y: BOX.y, equal: true, xlabel: "Error of farm 1, MW", ylabel: "Error of farm 2, MW", max: 420,
      draw(P) {
        const own = [S1, S2].map(s => s * factor(eps(), any)), pts = hours(rho, R, any), spots = (list, cls) => { const e = P.line([[0, 0], [0, 0]], cls); e.setAttribute("d", list.map(p => "M" + P.px(p[0]).toFixed(1) + " " + P.py(p[1]).toFixed(1) + "h.01").join("")); e.setAttribute("style", "stroke-width:3.4;stroke-linecap:round"); };
        P.half([[-1, -1, -R]], "bad");
        const far = any ? (p, i) => i < Math.round(worst(R, rho).p * POINTS) : p => p[0] + p[1] > R;
        if (any) spots(pts.filter((p, i) => far(p, i)).map(p => [p[0] + 2.5, p[1] + 2.5]), "bad"); else spots(pts.filter(far), "bad");
        spots(pts.filter((p, i) => !far(p, i)), "soft");
        if (!any) { P.line([[own[0], BOX.y[0]], own, [BOX.x[0], own[1]]], "ink thin dash"); P.dot(own[0], own[1], { r: 4 }); }
        if (show && !any && at < 8) { const z = factor(eps(), false), e = []; for (let k = 0; k <= 90; k++) { const t = k * Math.PI / 45; e.push([S1 * z * Math.cos(t), S2 * z * (rho * Math.cos(t) + Math.sqrt(1 - rho * rho) * Math.sin(t))]); } P.line(e, "cx dash"); }
        P.wall(1, 1, R, "cx thick"); P.dot(R / 2, R / 2, { r: 8, cls: "cx" });
        if (R <= 270) P.text(BOX.x[1], BOX.y[1], "reserve too small", { dx: -8, dy: 18, anchor: "end", cls: "bad" });
      }
    });
    cloud.drag({ at: () => [R / 2, R / 2], step: [1, 1], set: (u, v, key) => move(key ? R + Math.sign(u + v - R) : u + v) });

    const curve = CX.Plane(L.stage, {
      x: [-200, 380], y: [0, 1], ticks: false, xlabel: "Total error, MW", max: 420, margin: { l: 14, r: 14, b: 46 }, get ratio() { return cloud.h ? cloud.h / L.stage.children[1].clientWidth : 0.95; },
      draw(P) {
        const s = sigma(rho), top = 0.8 / Math.max(1 / S1, 1 / s), bell = (d, x) => top / d * Math.exp(-x * x / d / d / 2), z = factor(eps(), any), sum = z * (S1 + S2), end = P.x[1];
        for (let v = -100; v <= 300; v += 100) P.text(v, 0, mw(v), { dy: 18, anchor: "middle", cls: "soft" });
        P.line([[P.x[0], 0], [end, 0]], "soft thin");
        if (any) {
          const w = worst(R, rho), bar = (x, p, cls, dx) => { P.poly([[x - 5, 0], [x + 5, 0], [x + 5, 0.8 * p], [x - 5, 0.8 * p]], cls + " solid"); P.text(x, 0.4 * p, pc(p), { dy: p < 0.05 ? -4 : 5, dx: dx, anchor: dx > 0 ? "start" : "end", cls: cls === "bad" ? "bad" : "ink" }); };
          if (R > 0) bar(Math.max(P.x[0] + 14, w.down), 1 - w.p, "soft", w.down < -120 ? 8 : -8); bar(R + 5, w.p, "bad", R > 280 ? -10 : 8);
        } else {
          const t = []; for (let k = 0; k <= 60; k++) { const x = R + (end - R) * k / 60; t.push([x, bell(s, x)]); }
          P.poly([[R, 0]].concat(t, [[end, 0]]), "bad solid");
          P.fn(x => bell(S1, x), "s1"); P.fn(x => bell(S2, x), "s3"); P.fn(x => bell(s, x), "cx thick");
        }
        const beside = (x, y, name, right, cls) => { P.line([[x, 0], [x, y]], cls + " dash"); P.text(x, y, name, { dy: 10, dx: right ? 6 : -6, anchor: right ? "start" : "end", cls: cls === "cx" ? "cx" : "ink" }); };
        if (sum <= end) beside(sum, 0.6, "added up", sum < 250, "ink thin");
        if (show && low() <= end) beside(low(), 0.72, "smallest", low() > R && low() < 250, "cx");
        P.line([[R, 0], [R, 0.86]], "cx thick"); P.dot(R, 0.86, { r: 8, cls: "cx" });
        P.text(R, 0.86, "reserve " + R + " MW", { dy: -15, dx: R > 260 ? 10 : R < 20 ? -8 : 0, anchor: R > 260 ? "end" : R < 20 ? "start" : "middle", cls: "ink b" });
      }
    });
    curve.drag({ at: () => [R, 0.86], step: [1, 1], set: (u, v, key) => move(key ? R + (Math.sign(u - R) || Math.sign(v - 0.86)) : u) });
    const table = L.table(); table.el.style.gridColumn = "1 / -1";

    L.reads({ risk: ["Reserve too small in", "bad"], hours: "Hours a year", ok: "Allowed" });
    const reserve = L.slider({ label: "Reserve R", min: 0, max: MOST, step: 1, value: R, unit: "MW", onChange: v => { R = v; paint(); } });
    const corr = L.slider({ label: "Correlation of the two errors", min: -1, max: 1, step: 0.05, value: 0, unit: "", fmt: v => (Math.abs(v) < 0.001 ? 0 : v).toFixed(2).replace("-", "\u2212"), onChange: v => { rho = Math.round(20 * v) / 20; paint(); } });
    const allow = L.slider({ label: "Allowed risk \u03b5", min: 0, max: 8, step: 1, value: at, unit: "", fmt: v => pc(RISKS[v]), onChange: v => { at = v; paint(); } });
    const know = L.choice("Known about the errors", [[0, "they are Gaussian"], [1, "mean and variance only"]], v => { any = !!v; paint(); }, 0);
    const mark = L.check("Show the smallest reserve", v => { show = v; paint(); }, false);

    function words() {
      const p = risk(R, rho, any), s = sigma(rho), z = factor(eps(), any), w = worst(R, rho);
      if (any && !kept()) return p > 0.9995 ? ["No promise is possible. An error that lies a little above " + R + " MW in nearly all hours and far below it in a few has the same mean and the same variance.", "no"]
        : ["The total error may lie just above " + R + " MW in " + pc(p) + " of the hours and at " + mw(w.down) + " MW in the others. Its mean and its variance are the same as before.", "no"];
      if (any) return ["No distribution with this mean and this variance exceeds the reserve in more than " + pc(p) + " of the hours. The factor for the allowed risk is " + round(z, 3) + " here and " + round(factor(eps(), false), 3) + " for a Gaussian error.", "ok"];
      if (at === 8 && R === 0) return ["A Gaussian error is negative in half of the hours, so a risk of 50% needs no reserve. If the shape is unknown, one standard deviation is needed.", "ok"];
      if (!kept()) return ["The total error exceeds " + R + " MW in " + pc(p) + " of the hours. Allowed are " + pc(eps()) + ".", "no"];
      if (!least()) return ["The risk is below the allowed " + pc(eps()) + ". A smaller reserve would do.", "ok"];
      const why = rho > 0.99 ? " Both errors are always large together, so the needs add up." : low() < S2 * z - 0.05 ? " One error takes away from the other, and the pair needs less than farm 2 alone." : " The two errors are not always large together, so the pair needs less than the sum.";
      return ["One megawatt less would be too little: " + round(z, 3) + " standard deviations of " + round(s, 2) + " MW are " + mw(z * s) + " MW." + why, "ok"];
    }
    function paint() {
      const p = risk(R, rho, any), row = (name, a) => { const z = factor(eps(), a), on = a === any; return [name, mw(z * S1), mw(z * S2), mw(z * (S1 + S2)), { t: show || (on && least()) ? mw(z * sigma(rho)) : "?", nr: true, cls: on ? "on" : "" }].map((c, i) => i && typeof c === "string" ? { t: c, nr: true } : c); };
      L.read("risk", (any ? "up to " : "") + pc(p), kept() ? "ok" : "no"); L.read("hours", CX.fmt(Math.round(8760 * p))); L.read("ok", pc(eps())); L.say(...words());
      table.set({ caption: "Smallest reserve for a risk of " + pc(eps()) + ", MW", head: ["Errors", "Farm 1", "Farm 2", "Added up", "The pair"], rows: [row("Gaussian", false), row("Any distribution", true)] }); table.el.querySelector("caption").style.textAlign = "left";
      // the heads of the table are the legend of the second drawing, which has these curves for Gaussian errors only
      if (!any) [[1, "s1"], [2, "s3"], [4, "cx"]].forEach(([k, c]) => { const i = document.createElement("i"); i.className = c; i.style.cssText = "display:block;width:22px;height:4px;border-radius:2px;margin:0 0 5px auto;background:currentColor"; table.el.querySelectorAll("thead th")[k].prepend(i); });
      cloud.aria("Hours as points with the errors of farm 1 and farm 2, correlation " + rho.toFixed(2) + ". The reserve of " + R + " megawatts is a falling line, and " + pc(p) + " of the hours lie beyond it. Arrow keys change the reserve.");
      curve.aria("Distribution of the total error with a standard deviation of " + mw(sigma(rho)) + " megawatts. The part beyond the reserve of " + R + " megawatts has a probability of " + pc(p) + ". Arrow keys change the reserve.");
      cloud.render(); curve.render();
      if (!any && rho === 0 && at === 2 && !show && least()) L.win("least");
      if (!any && rho === 1 && least()) L.win("sum");
      if (!any && least() && at < 8 && low() < S2 * factor(eps(), false) - 0.05) L.win("less");
      if (any && kept()) L.win("any");
    }
    L.goals([["least", "Independent errors: find by hand the smallest reserve that keeps the risk at 2.275%."],
      ["sum", "Find the correlation at which the pair needs as much as both farms added up, and set this reserve."],
      ["less", "Find a correlation at which the pair needs less than farm 2 alone, and set this reserve."],
      ["any", "Only the mean and the variance are known: set a reserve that keeps the allowed risk for every distribution."]]);
    paint();
    L.demo(st => {
      const put = (r, c, k, a, s) => { R = r; rho = c; at = k; show = s; reserve.set(r); corr.set(c); allow.set(k); mark.set(s, true); any = !!a; know.set(a, true); paint(); return true; };
      if (st === "start") return put(140, 0, 2, 0, false);
      if (st === "mid") return put(100, 0, 2, 0, true);
      if (st === "sum") return put(140, 1, 2, 0, true);
      if (st === "less") return put(73, -0.5, 2, 0, true);
      if (st === "worst") return put(100, 0, 2, 1, false);
      if (st === "any") return put(328, 0, 2, 1, true);
      if (st === "half") return put(0, 0, 8, 0, true);
      if (st === "zero") return put(0, 0, 0, 1, true);
      if (st === "flat") return put(20, -1, 2, 0, true);
    });
  });
})();
