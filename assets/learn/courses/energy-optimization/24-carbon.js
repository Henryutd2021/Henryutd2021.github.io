/* 24-carbon.js — the lab of the session on caps and taxes: every dispatch of a small system as a point, emissions to the right and
   cost upward. The frontier is the lower left edge of these points. A cap is a vertical line, and the plan slides along the frontier.
   A tax is a slope: the lowest line with this slope that touches the dispatches gives the plan, which stays at a corner, ties
   with a whole edge at one tax, and jumps. Under a cap the line with the slope of its shadow price is drawn too: it is the line of
   the tax. Below the plane: what a megawatt-hour of each plant costs with the price of its tonnes, in the color of that line.
   System: a load of 100 MW for one hour; coal 20 $/MWh, 1.0 t/MWh, 80 MW; gas 50 $/MWh (the reader changes it), 0.4 t/MWh, 80 MW;
   on request a clean plant with 100 $/MWh, no emissions, 40 MW. All numbers come from the corners of the set of dispatches.
   Pure model (Node: _tests/courses/test_c1-24-carbon.js): plants, corners, frontier, underCap, underTax. */
(function () {
  "use strict";
  const LOAD = 100, EPS = 1e-9, near = (a, b) => Math.abs(a - b) < EPS;
  const plants = (gas, clean) => [["coal", 20, 1, 80], ["gas", gas, 0.4, 80]].concat(clean ? [["clean", 100, 0, 40]] : []).map(([name, c, e, max]) => ({ name, c, e, max }));
  const point = (S, p) => ({ p, e: p.reduce((s, x, i) => s + x * S[i].e, 0), c: p.reduce((s, x, i) => s + x * S[i].c, 0) });
  // every corner of the set of dispatches that meet the load exactly: all plants but one are off or full
  function corners(S) {
    const out = [];
    S.forEach((m, k) => {
      for (let bits = 0; bits < 1 << S.length; bits++) {
        const p = S.map((q, i) => i !== k && bits >> i & 1 ? q.max : 0), rest = LOAD - p.reduce((a, b) => a + b, 0);
        if (rest < 0 || rest > m.max) continue;
        p[k] = rest; if (!out.some(q => q.p.every((x, i) => near(x, p[i])))) out.push(point(S, p));
      }
    });
    return out;
  }
  // the corners of the frontier, from the cheapest dispatch on always the edge that saves a tonne at the least cost.
  // slope: what one tonne less costs on the edge from this corner to the next one
  function frontier(S) {
    const V = corners(S), best = (L, f, g) => L.reduce((a, b) => !a || f(b) < f(a) - EPS || (near(f(a), f(b)) && g(b) < g(a)) ? b : a, null);
    const out = [Object.assign({}, best(V, q => q.c, q => q.e))];
    for (;;) {
      const now = out[out.length - 1], price = q => (q.c - now.c) / (now.e - q.e), next = best(V.filter(q => q.e < now.e - EPS), price, q => q.e);
      if (!next) return out;
      now.slope = price(next); out.push(Object.assign({}, next));
    }
  }
  // the cheapest dispatch with at most `cap` tonnes, and the least and the greatest shadow price of the cap. null: no dispatch
  function underCap(F, cap) {
    const n = F.length - 1, after = k => k < 0 ? 0 : k < n ? F[k].slope : Infinity;
    if (cap > F[0].e + EPS) return { at: F[0], k: 0, lo: 0, hi: 0 };
    for (let k = 0; k <= n; k++) {
      if (near(cap, F[k].e)) return { at: F[k], k, lo: after(k - 1), hi: after(k) };
      if (k < n && cap > F[k + 1].e) {
        const s = (F[k].e - cap) / (F[k].e - F[k + 1].e), mix = (a, b) => a + s * (b - a);
        return { at: { p: F[k].p.map((x, i) => mix(x, F[k + 1].p[i])), e: cap, c: mix(F[k].c, F[k + 1].c) }, k, lo: F[k].slope, hi: F[k].slope, inside: true };
      }
    }
    return null;
  }
  // the optimal dispatches under a tax: from the corner i with the most emissions to the corner j with the fewest; i < j at a tie
  function underTax(F, tax) {
    const v = F.map(q => q.c + tax * q.e), least = Math.min(...v), on = F.map((_, k) => k).filter(k => v[k] < least + 1e-7);
    return { i: on[0], j: on[on.length - 1], least };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { LOAD, plants, corners, frontier, underCap, underTax };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, fmt = CX.fmt, r2 = v => Math.round(v * 100) / 100, usd = v => "$" + (near(r2(v), Math.round(v)) ? fmt(Math.round(v)) : r2(v).toFixed(2));
  CX.lab("c1-24-carbon", function (L) {
    let rule = "cap", cap = 70, tax = 30, gas = 50, clean = false, S, F, V, now; const seen = {}, isCap = () => rule === "cap";
    const mw = v => String(Math.round(v * 10) / 10), t = v => fmt(Math.round(v * 10) / 10) + " t";
    // what a step along edge k does: which plant gives way to which
    const swap = k => { const d = S.map((_, i) => F[k + 1].p[i] - F[k].p[i]), nm = f => S.filter((_, i) => f(d[i])).map(q => q.name === "clean" ? "the clean plant" : q.name).join(" and "); return [nm(x => x < -EPS), nm(x => x > EPS)]; };

    // ---------------------------------------------------------------- the plane of emissions and cost
    const hull = Q => { const P = Q.slice().sort((a, b) => a.e - b.e || a.c - b.c), side = A => { const o = []; A.forEach(q => { while (o.length > 1 && (o[o.length - 1].e - o[o.length - 2].e) * (q.c - o[o.length - 2].c) - (o[o.length - 1].c - o[o.length - 2].c) * (q.e - o[o.length - 2].e) <= EPS) o.pop(); o.push(q); }); return o; }; return side(P).slice(0, -1).concat(side(P.reverse()).slice(0, -1)); };
    const plane = CX.Plane(L.stage, { x: [44, 100], y: [2000, 6400], xlabel: "Emissions, t", ylabel: "Cost, $", get ratio() { return L.stage.clientWidth > 480 ? 0.62 : 0.86; }, max: 340, margin: { r: 16, t: 12, b: 44 }, draw(P) {
      const [x0, x1] = P.x, [y0, y1] = P.y, line = (at, s) => P.wall(s, 1, at.c + s * at.e, "s4" + (isCap() ? " dash" : " thick"));
      if (V.length > 2) P.poly(hull(V).map(q => [q.e, q.c]), "soft");
      if (isCap()) P.poly([[cap, y0], [x1, y0], [x1, y1], [cap, y1]], "bad faint");
      P.line(F.map(q => [q.e, q.c]), "cx thick");
      if (isCap()) {
        P.line([[cap, y0], [cap, y1]], "s1 thick");
        if (now.lo > 0) line(now.at, now.lo);
        if (now.hi !== now.lo && now.hi < Infinity) line(now.at, now.hi);
      } else {
        line(F[now.i], tax);
        if (now.j > now.i) P.line([[F[now.i].e, F[now.i].c], [F[now.j].e, F[now.j].c]], "good thick");
      }
      F.forEach(q => P.dot(q.e, q.c, { r: 4 })); (isCap() ? [now.at] : [F[now.i], F[now.j]]).forEach(q => P.dot(q.e, q.c, { r: 8, cls: "cx" }));
      // the labels: the dispatch of the plan, the cap, then the other corners. Each takes the first of its places that lies inside the frame and
      // covers no other label, not the plan, not the cap and no part of the frontier. A corner without such a place has no label
      const L0 = F.map(q => [P.px(q.e), P.py(q.c)]), taken = (isCap() ? [now.at] : [F[now.i], F[now.j]]).map(q => ({ x: P.px(q.e) - 5, y: P.py(q.c) - 5, width: 10, height: 10 })).concat(isCap() ? [{ x: P.px(cap) - 1, y: 0, width: 2, height: P.h }] : []);
      const inside = b => b.x > P.px(x0) && b.x + b.width < P.w && b.y > 0 && b.y + b.height < P.py(y0) + 2;
      const crossed = b => L0.some((p, k) => { for (let s = 0; k && s <= 1; s += 0.02) { const X = p[0] + s * (L0[k - 1][0] - p[0]), Y = p[1] + s * (L0[k - 1][1] - p[1]); if (X > b.x && X < b.x + b.width && Y > b.y + 2 && Y < b.y + b.height - 2) return true; } return false; });
      const free = b => inside(b) && !crossed(b) && !taken.some(q => b.x < q.x + q.width + 3 && q.x < b.x + b.width + 3 && b.y < q.y + q.height && q.y < b.y + b.height);
      const label = (x, y, s, cls, places, must) => {
        const T = places.map(([dx, dy, anchor]) => P.text(x, y, s, { dx, dy, anchor, cls })), B = T.map(e => e.getBBox()); let k = B.findIndex(free);
        if (k < 0 && must) k = Math.max(0, B.findIndex(inside)); T.forEach((e, i) => { if (i !== k) e.remove(); }); if (k >= 0) taken.push(B[k]);
      };
      const name = q => "(" + q.p.map(mw).join(", ") + ")", over = [[0, -26, "middle"], [-10, -26, "end"]];
      if (isCap()) {
        label(now.at.e, now.at.c, name(now.at), "ink", [[13, -9, "start"], [-14, 20, "end"], ...over], true);
        label(cap, y1, "cap " + cap + " t", "ink", [[8, 18, "start"], [-8, 18, "end"], [8, P.py(y0) - P.py(y1) - 10, "start"], [-8, P.py(y0) - P.py(y1) - 10, "end"]], true);
      }
      F.forEach(q => { if (!isCap() || !near(q.e, now.at.e)) label(q.e, q.c, name(q), "soft", [[9, -8, "start"], [-2, 21, "end"], ...over]); });
    } });
    plane.drag({ at: () => isCap() ? [cap, (plane.y[0] + plane.y[1]) / 2] : [(plane.x[0] + plane.x[1]) / 2, (plane.y[0] + plane.y[1]) / 2], step: [1, 100], set(x, y, key) {
      if (isCap()) { if (!key || Math.round(x) !== cap) setCap(Math.round(x)); return; }
      if (key) { const at = [(plane.x[0] + plane.x[1]) / 2, (plane.y[0] + plane.y[1]) / 2]; return setTax(tax + (y - at[1] > 1 || x - at[0] > 0.1 ? 1 : -1)); }
      const a = F[now.i], b = F[now.j], e = (a.e + b.e) / 2, c = (a.c + b.c) / 2; if (Math.abs(x - e) > 2) setTax(Math.round((y - c) / (e - x)));   // the line turns about the plan
    } });

    // ---------------------------------------------------------------- what a megawatt-hour costs with its tonnes
    const bars = CX.Plane(L.stage, { x: [0, 250], y: [0, 2], xlabel: "Cost of 1 MWh and its tonnes, $", ratio: 0.4, get max() { return 42 + 27 * S.length; }, margin: { l: 58, r: 16, t: 6, b: 32 }, ticks: false, draw(P) {
      const lo = isCap() ? now.lo : tax, hi = isCap() ? now.hi : tax, n = S.length;
      S.forEach((q, i) => {
        const y = n - 1 - i, box = (a, b, c) => b > a && P.poly([[a, y + 0.2], [b, y + 0.2], [b, y + 0.8], [a, y + 0.8]], c), end = q.c + lo * q.e, open = q.e > 0 && hi > lo + EPS, top = hi < Infinity ? q.c + hi * q.e : P.x[1];
        box(0, q.c, "soft solid"); box(q.c, end, "s4 solid"); if (open) box(end, top, "s4 faint");
        P.text(0, y + 0.5, q.name, { dx: -8, dy: 5, anchor: "end" }); P.text(end, y + 0.5, usd(end) + (open ? hi < Infinity ? " to " + usd(q.c + hi * q.e) : P.small ? "+" : " or more" : ""), { dx: 7, dy: 5 });
      });
    } });

    // ---------------------------------------------------------------- what it means
    L.reads({ e: ["Emissions", "cx"], c: "Cost of the plan", t: ["Price of a tonne", "s4"], p: "Dispatch" });
    function sentence() {
      const n = F.length - 1;
      if (isCap()) {
        const { k, lo, hi } = now;
        if (now.inside) { const w = swap(k); return ["The cap picks one point of the edge. One tonne less costs " + usd(lo) + ", with " + w[1] + " replacing " + w[0] + ". The dashed line has this slope: it is the line of a tax of " + usd(lo) + ".", "ok"]; }
        if (cap > F[0].e + EPS) return ["The cheapest dispatch emits " + t(F[0].e) + ". The cap lies above it and does not bind, so a tonne has no price.", ""];
        if (!k) return ["The cap equals the emissions of the cheapest dispatch. One tonne more saves nothing; one tonne less costs " + usd(hi) + ".", ""];
        if (k === n) return ["No dispatch emits less than " + t(F[n].e) + ". The last tonne cost " + usd(lo) + ", and a further one cannot be saved at any price.", "no"];
        return ["A corner of the frontier. The last tonne cost " + usd(lo) + ", the next one costs " + usd(hi) + ", and every price between the two is a shadow price of this cap.", ""];
      }
      const { i, j } = now;
      if (j > i) { const w = swap(i), q = S.find(x => w[0].includes(x.name)); return ["With the tax, " + w[0] + " and " + w[1] + " both cost " + usd(q.c + tax * q.e) + " per MWh. Every dispatch on the marked edge is optimal, from " + t(F[j].e) + " to " + t(F[i].e) + ". The tax fixes the line, and only a cap fixes the point.", "no"]; }
      if (i === n) return ["Every tax above " + usd(F[n - 1].slope) + " gives this dispatch. No dispatch emits less, so a higher tax saves no tonne.", ""];
      const w = swap(i);
      if (!i) return ["The tax is too low to move the plan. At " + usd(F[0].slope) + " per tonne " + w[1] + " becomes as cheap as " + w[0] + ", and the plan jumps to " + t(F[1].e) + ".", ""];
      return ["Every tax between " + usd(F[i - 1].slope) + " and " + usd(F[i].slope) + " gives this dispatch. Within this range a higher tax saves no tonne.", ""];
    }
    function paint() {
      S = plants(gas, clean); V = corners(S); F = frontier(S); cap = LX.clamp(cap, Math.round(F[F.length - 1].e), 100);
      now = isCap() ? underCap(F, cap) : underTax(F, tax); const a = isCap() ? now.at : F[now.i], b = isCap() ? now.at : F[now.j], tie = a !== b;
      const price = isCap() ? now.lo === now.hi ? usd(now.lo) : now.hi < Infinity ? usd(now.lo) + " to " + usd(now.hi) : usd(now.lo) + " or more" : usd(tax);
      L.read("e", tie ? t(b.e).replace(" t", "") + " to " + t(a.e) : t(a.e), tie ? "no" : ""); L.read("c", tie ? usd(a.c) + " to " + usd(b.c) : usd(a.c)); L.read("t", price);
      L.read("p", tie ? "any mix of the two ends" : S.map((q, i) => q.name + " " + mw(a.p[i])).join(", ") + " MW"); const s = sentence(); L.say(s[0], s[1]);
      if (isCap() && cap === 60 && gas === 50) L.win("a");
      if (tie && b.e <= 60 && a.e >= 60) L.win("b");
      if (!clean && (gas === 35 || gas === 65) && (isCap() ? cap === 70 : tax === 50)) { seen[rule + gas] = 1; if (seen.cap35 && seen.cap65 && seen.tax35 && seen.tax65) L.win("c"); }
      if (clean && !isCap() && gas === 50) { if (tax > 50 && tax < 56) seen.low = 1; if (tax > 74 && tax < 80) seen.high = 1; if (seen.low && seen.high) L.win("d"); }
      plane.x = clean ? [16, 100] : [44, 100]; plane.y = clean ? [2000, 8400] : [2000, 6400]; bars.y = [0, S.length];
      plane.aria((isCap() ? "Cap of " + cap + " tonnes" : "Tax of " + tax + " dollars per tonne") + ": " + (tie ? "every dispatch from " + t(b.e) + " to " + t(a.e) + " is optimal" : "the plan emits " + t(a.e) + " and costs " + usd(a.c)) + ". Arrow keys change the " + rule + ".");
      bars.aria(S.map(q => q.name + ": " + q.c + " dollars to run").join(", ") + ". Price of a tonne: " + price + ".");
      plane.render(); bars.render();
    }

    // ---------------------------------------------------------------- controls
    const which = L.choice("Rule", [["cap", "Cap"], ["tax", "Tax"]], v => { rule = v; show(); paint(); });
    const caps = L.slider({ label: "Cap", min: 24, max: 100, step: 1, value: cap, unit: "t", onChange: setCap }), taxes = L.slider({ label: "Tax", min: 0, max: 140, step: 1, value: tax, fmt: v => "$" + v + " per tonne", onChange: setTax });
    const cost = L.slider({ label: "Running cost of gas", min: 30, max: 70, step: 5, value: gas, fmt: v => "$" + v + "/MWh", onChange: v => { gas = v; paint(); } });
    const third = L.check("Clean plant: 40 MW, $100/MWh, no emissions", v => { clean = v; paint(); caps.set(cap); });
    function setCap(v) { cap = v; paint(); caps.set(cap); }
    function setTax(v) { tax = LX.clamp(v, 0, 140); paint(); taxes.set(tax); }
    function show() { caps.el.hidden = !isCap(); taxes.el.hidden = isCap(); }
    L.goals([["a", "Cap: allow 60 t. What does one tonne less cost?"], ["b", "Tax: bring the emissions to 60 t. What is the best you can do?"],
      ["c", "Cap of 70 t, then tax of $50: let gas cost $35 and $65 under each. What stays fixed, and what moves?"], ["d", "Add the clean plant, gas at $50. Raise the tax from $51 to $79. How many tonnes does this save?"]]);
    show(); paint();
    L.demo(st => {
      const put = (r, v, g, k) => { rule = r; which.set(r, true); gas = g; cost.set(g); clean = !!k; third.set(!!k, true); show(); if (r === "cap") setCap(v); else setTax(v); return true; };
      return st === "mid" ? put("tax", 50, 50) : st === "start" ? put("cap", 70, 50) : st === "low" ? put("tax", 30, 50) : st === "cheap" ? put("cap", 70, 35) : st === "dear" ? put("tax", 50, 65) : st === "clean" ? put("tax", 79, 50, 1)
        : st === "corner" ? put("cap", 52, 50, 1) : st === "end" ? put("cap", 52, 50) : st === "loose" ? put("cap", 95, 50) : st === "tie" ? put("tax", 80, 50, 1) : null;
    });
  });
})();
