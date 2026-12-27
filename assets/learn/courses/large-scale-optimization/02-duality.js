/* 02-duality.js — the lab of the duality session: the Lagrangian of a two-area dispatch, tilted by the price of the balance.
   Areas with costs 0.1 p1² and 0.025 p2² must serve 400 MW. Area 2 runs at any output, or in one block of 350 or 400 MW, or not at all.
   Left: for s MW served at the least cost v(s), the value of the Lagrangian v(s) + λ (400 − s). Every price tilts this curve about the
   optimal plan at s = 400, so its lowest point can never lie above the optimal cost. Right, on the same dollar axis: the lowest points
   as a function of the price, which is the dual function. The reader moves the plan (left) and the price (right, or the slider).
   Pure model (Node: _tests/courses/test_c2-02-duality.js): split, cost, value, answers, dual, optimum, best. */
(function () {
  "use strict";
  const A = [0.1, 0.025], D = 400;                                        // cost a p² of each area, $; load, MW
  const cost = p => A[0] * p[0] * p[0] + A[1] * p[1] * p[1];
  // the cheapest outputs that serve s MW together; block: area 2 makes this much or nothing (0: any output)
  const split = (s, block) => block ? (s < block ? [s, 0] : [s - block, block]) : [s * A[1] / (A[0] + A[1]), s * A[0] / (A[0] + A[1])];
  const value = (price, s, block) => cost(split(s, block)) + price * (D - s);
  // the loads at which the Lagrangian is least: one, or two when the block is worth exactly its cost
  function answers(price, block) {
    const p1 = price / (2 * A[0]); if (!block) return [p1 + price / (2 * A[1])];
    const gain = price * block - A[1] * block * block;
    return Math.abs(gain) < 1e-6 ? [p1, p1 + block] : [gain > 0 ? p1 + block : p1];
  }
  const dual = (price, block) => value(price, answers(price, block)[0], block);
  const optimum = block => block ? Math.min(cost([D, 0]), cost([Math.max(0, D - block), block])) : cost(split(D, 0));
  // the highest point of the dual function: it is concave, so an interval that holds the top can be cut by thirds
  function best(block) {
    let lo = 0, hi = 80;
    for (let i = 0; i < 90; i++) { const a = lo + (hi - lo) / 3, b = hi - (hi - lo) / 3; if (dual(a, block) < dual(b, block)) lo = a; else hi = b; }
    return { price: (lo + hi) / 2, value: dual((lo + hi) / 2, block) };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { D, split, cost, value, answers, dual, optimum, best };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, S = [0, 540], Y = [1600, 4900], PRICE = [5, 20];       // MW, $, $/MWh
  CX.lab("c2-02-duality", function (L) {
    const o = { block: 0, price: 12, s: 150, auto: false }, seen = { 0: {}, 350: {}, 400: {} }, done = {};
    const usd = v => { const r = Math.round(Math.abs(v) * 100) / 100; return (v < 0 && r ? "\u2212$" : "$") + r.toLocaleString("en-US", { minimumFractionDigits: r % 1 ? 2 : 0 }); }, mw = v => CX.fmt(Math.round(v * 10) / 10);
    const lowest = () => value(o.price, o.s, o.block) - dual(o.price, o.block) < 1e-3;
    const top = b => Math.abs(o.price - best(b).price) < 1e-3;

    L.wide(); const ratio = L.stage.clientWidth < 620 ? 0.8 : 0.64;       // taller planes on a phone, where they stand one below the other
    const two = LX.H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:14px 24px" }, L.stage);
    const left = CX.Plane(two, {
      x: S, y: Y, xlabel: "Load served, MW", ylabel: "Lagrangian, $", ratio,
      draw(P) {
        const F = optimum(o.block), v = value(o.price, o.s, o.block), low = lowest(), f = s => value(o.price, s, o.block);
        const run = (a, b) => { const q = []; for (let s = a; s < b - 1e-9; s += 2) q.push([s, f(s)]); q.push([b - 1e-6, f(b - 1e-6)]); return q; };
        const parts = o.block ? [run(0, o.block), run(o.block, S[1])] : [run(0, S[1])];
        P.wall(1, 0, D, "soft thin"); P.text(D, Y[1], P.small ? "load" : "load " + D + " MW", { dx: 6, dy: 16, cls: "soft" });
        P.wall(0, 1, F, "ink thin dash");
        parts.forEach(q => P.line(q, "ink"));
        if (!low) parts.forEach(q => { const under = q.filter(p => p[1] < v - 1); if (under.length > 1) P.line(under, "cx thick"); });
        // the name of the dashed line stands where the curve is not
        if (o.block || o.price < 11) P.text(o.block || D, F, "optimal cost", { dx: -10, dy: -7, anchor: "end" }); else P.text(0, F, "optimal cost", { dx: 6, dy: 17 });
        P.line([[o.s, v], [S[1], v]], "cx thin dash");
        if (low && F - v > 1) P.line([[D, v], [D, F]], "warn thick");
        P.dot(D, F, { r: P.small ? 4.5 : 5.5 });
        if (low) answers(o.price, o.block).forEach(s => P.dot(s, v, { r: P.small ? 6 : 7.5, cls: "cx" })); else P.dot(o.s, v, { r: 7.5, cls: "cx ring" });
      }
    });
    const right = CX.Plane(two, {
      x: [PRICE[0] - 1, PRICE[1] + 1], y: Y, xlabel: "Price \u03bb, $/MWh", ylabel: "Dual function, $", ratio,
      draw(P) {
        const F = optimum(o.block), v = value(o.price, o.s, o.block), low = lowest();
        P.wall(0, 1, F, "ink thin dash"); P.text(P.x[1], F, "optimal cost" + (P.small ? "" : " " + usd(F)), { dx: -6, dy: -7, anchor: "end" });
        if (done[o.block]) P.fn(l => l < PRICE[0] || l > PRICE[1] ? null : dual(l, o.block), "cx thin", 340);
        Object.keys(seen[o.block]).forEach(l => P.dot(+l, dual(+l, o.block), { r: 3.6, cls: "cx" }));
        P.line([[P.x[0], v], [o.price, v]], "cx thin dash");
        if (low && F - v > 1) P.line([[o.price, v], [o.price, F]], "warn thick");
        P.dot(o.price, v, { r: P.small ? 6 : 7.5, cls: low ? "cx" : "cx ring" });
      }
    });

    L.reads({ out: "Outputs of areas 1 and 2, MW", cost: "Their cost", miss: "Price times missing energy", sum: ["Value of the Lagrangian", "cx"], gap: ["Below the optimal cost by", "warn"] });
    function say(v, F, low, ans) {
      if (!low) return ["This plan is not the best answer to the price: the marked part of the curve is lower. So " + usd(v) + " proves nothing" + (v > F + 0.5 ? "; it even exceeds the optimal cost." : ".")];
      const s = ans[0], off = Math.round(Math.abs(D - s) * 10) / 10, plant = !o.block ? "" : s < o.block ? " The plant is off." : " The plant runs.";
      if (ans.length > 1) return ["Two lowest points, at " + mw(ans[0]) + " and " + mw(ans[1]) + " MW, and none at " + D + ". This is the best bound, " + usd(F - v) + " below the optimal cost. No price supports the optimal plan."];
      if (off < 0.05) return ["The lowest point is the optimal plan itself. The bound equals the optimal cost: no gap." + plant, "ok"];
      return ["No plan that serves " + D + " MW costs less than " + usd(v) + "." + plant + " The answers serve " + mw(off) + " MW too " + (s < D ? "little." : "much.")];
    }
    function paint() {
      const p = split(o.s, o.block), F = optimum(o.block), v = value(o.price, o.s, o.block), low = lowest(), ans = answers(o.price, o.block), two = low && ans.length > 1;
      if (low) { seen[o.block][o.price] = 1; if (top(o.block)) done[o.block] = true; }
      L.read("out", two ? ans.map(s => split(s, o.block).map(mw).join(" and ")).join("<br>or ") : mw(p[0]) + " and " + mw(p[1]));
      L.read("cost", two ? ans.map(s => usd(cost(split(s, o.block)))).join(" or ") : usd(cost(p)));
      L.read("miss", two ? ans.map(s => usd(o.price * (D - s))).join(" or ") : usd(o.price * (D - o.s)));
      L.read("sum", usd(v)); L.read("gap", low ? usd(F - v) : "no bound yet", low && F - v < 0.5 ? "ok" : "");
      const [t, tone] = say(v, F, low, ans); L.say(t, tone);
      if (low && !o.block && o.price === 12 && !o.auto) L.win("hand");
      if (low && top(o.block)) L.win("b" + o.block);
      left.aria("Value of the Lagrangian against the load served. The plan serves " + mw(o.s) + " megawatts and the value is " + usd(v) + ". Left and right arrow keys move the plan.");
      right.aria("Dual function against the price. At a price of " + o.price + " dollars the value is " + usd(v) + ". Left and right arrow keys change the price.");
      left.render(); right.render();
    }
    // the plan nearest to s whose value lies in the picture
    const visible = s => { for (let d = 0; d < S[1]; d++) for (const x of [s - d, s + d]) if (x >= S[0] && x <= S[1] && value(o.price, x, o.block) <= Y[1]) return x; return s; };
    function plan(s, key) {      // the best answer holds a plan that comes near
      o.auto = false; auto.set(false, true); o.s = visible(key ? s : Math.round(s));
      answers(o.price, o.block).forEach(a => { if (Math.abs(a - o.s) < (key ? 1.1 : 7)) o.s = a; });
      paint();
    }
    const settle = () => { o.s = o.auto ? answers(o.price, o.block)[0] : visible(o.s); };
    const setPrice = v => { o.price = LX.clamp(Math.round(v * 2) / 2, PRICE[0], PRICE[1]); price.set(o.price); settle(); paint(); };
    left.drag({ at: () => [o.s, value(o.price, o.s, o.block)], set: (x, y, key) => plan(x, key), step: 10 });
    right.drag({ at: () => [o.price, value(o.price, o.s, o.block)], set: x => setPrice(x), step: 0.5 });
    const price = L.slider({ label: "Price of the balance", min: PRICE[0], max: PRICE[1], step: 0.5, value: o.price, fmt: v => usd(v) + "/MWh", onChange: setPrice });
    const auto = L.check("Let the areas answer the price", v => { o.auto = v; settle(); paint(); }, o.auto);
    const kind = L.choice("Output of area 2, MW", [[0, "any"], [350, "0 or 350"], [400, "0 or 400"]], v => { o.block = v; settle(); paint(); }, o.block);
    L.goals([["hand", "Price $12: drag the plan along the curve to its lowest point. Only this value is a proven bound."],
      ["b0", "Let the areas answer. Find the price with the best bound."],
      ["b400", "Area 2 at 0 or 400 MW: find the best bound. Which loads do the areas serve at that price?"],
      ["b350", "Area 2 at 0 or 350 MW: does every on-off decision leave a gap?"]]);
    paint();
    L.demo(st => {
      const put = (block, p, s, traced) => {
        o.block = block; o.price = p; o.auto = s == null; o.s = s == null ? answers(p, block)[0] : s;
        kind.set(block, true); price.set(p); auto.set(o.auto, true);
        seen[block] = {}; if (traced) for (let l = PRICE[0]; l <= PRICE[1]; l++) seen[block][l] = 1;
        paint(); return true;
      };
      if (st === "mid") return put(400, 10, null, true);
      if (st === "hand") return put(0, 12, 150, false);
      if (st === "best") return put(0, 16, null, true);
      if (st === "closed") return put(350, 10, null, true);
      if (st === "high") return put(400, 15, null, true);
    });
  });
})();
