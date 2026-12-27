/* 16-storage.js — the lab of the storage session: a schedule, a value of stored energy, and the proof they form together.
   A battery of 1 MW and 2 MWh trades in four hours. It stores eta times what it buys and sells what it takes out (eta_d = 1);
   it is empty at the start. For every value v >= 0 of stored energy no schedule earns more than the sum over the hours of
   max(eta v - price, 0) + max(price - v, 0). The lab compares this bound with the profit of the reader's schedule and names
   the hour that causes most of the difference. When the two agree, schedule and value prove each other.
   Pure model (Node: _tests/courses/test_c1-16-storage.js): run, bound, asks, regret, follow, best. */
(function () {
  "use strict";
  const POWER = 1, CAP = 2, EPS = 1e-9, tidy = x => Math.round(x * 1e9) / 1e9 + 0;
  // a schedule is one number per hour: MW sold (positive) or bought (negative) at the meter
  function run(p, eta, q) {
    let e = 0;
    const soc = q.map(x => (e = tidy(e - (x < 0 ? eta * x : x))));
    return { soc, profit: tidy(p.reduce((s, x, t) => s + x * q[t], 0)), bad: soc.findIndex(s => s < -EPS || s > CAP + EPS) };
  }
  const bound = (p, eta, v) => tidy(POWER * p.reduce((s, x) => s + Math.max(eta * v - x, 0) + Math.max(x - v, 0), 0));
  // what the thresholds ask for in each hour: 1 sell at the limit, -1 buy at the limit, 0 wait; at a threshold any amount
  // will do: "s" of sales, "b" of purchases, "e" of either (only without losses)
  const asks = (p, eta, v) => p.map(x => { const s = Math.abs(x - v) <= EPS, b = Math.abs(x - eta * v) <= EPS; return s && b ? "e" : s ? "s" : b ? "b" : x > v ? 1 : x < eta * v ? -1 : 0; });
  // the difference between bound and profit, hour by hour; the last entry is the energy left over, at the value v
  function regret(p, eta, v, q) {
    const out = p.map((x, t) => { const buy = Math.max(-q[t], 0), sell = Math.max(q[t], 0), b = eta * v - x, s = x - v; return tidy(POWER * Math.max(b, 0) - b * buy + POWER * Math.max(s, 0) - s * sell); });
    const r = run(p, eta, q); out.push(tidy(v * r.soc[r.soc.length - 1])); return out;
  }
  // the schedule the thresholds ask for; where any amount will do, the one that leaves the store empty at the end
  function follow(p, eta, v) {
    const a = asks(p, eta, v), q = a.map(x => typeof x === "number" ? x * POWER : 0), end = () => run(p, eta, q).soc[p.length - 1];
    a.forEach((x, t) => { if ((x === "b" || x === "e") && end() < -EPS) q[t] = -tidy(Math.min(POWER, -end() / eta)); });
    a.forEach((x, t) => { if ((x === "s" || x === "e") && end() > EPS) q[t] = tidy(Math.max(0, Math.min(POWER, run(p, eta, q).soc[t], end()))); });
    return q;
  }
  // the smallest bound, the values that reach it, and a schedule that earns it
  function best(p, eta) {
    const vs = [0].concat(p, p.map(x => tidy(x / eta))).sort((a, b) => a - b), f = vs.map(v => bound(p, eta, v)), m = Math.min.apply(null, f), at = vs.filter((_, i) => f[i] <= m + 1e-7);
    return { profit: m, lo: at[0], hi: at[at.length - 1], q: follow(p, eta, at[0]) };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { run, bound, asks, regret, follow, best, POWER, CAP };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, DAYS = { day: [20, 10, 60, 50], tight: [45, 50, 45, 50] }, WORD = { "1": "sell", "-1": "buy", "0": "wait", s: "any sale", b: "any purchase", e: "any amount" };
  CX.lab("c1-16-storage", function (L) {
    let day = "day", eta = 0.8, v = 30, q = [0, -1, 0.8, 0], cur = 0, lock = null, shown = false;
    const X = [0.5, 4.5], p = () => DAYS[day], mw = x => CX.fmt(+x.toFixed(2));
    const $ = x => { x = tidy(x); return Math.abs(x - Math.round(x)) < 1e-9 ? CX.fmt(Math.round(x)) : x.toFixed(2); };   // cents only where there are some
    const phone = () => L.stage.clientWidth < 480, shape = (wide, small) => (phone() ? small : wide), side = b => ({ b, r: phone() ? 50 : 78 });   // the labels stand to the right of the drawing
    const box = (t, y0, y1, w) => [[t - w, y0], [t + w, y0], [t + w, y1], [t - w, y1]];

    const price = CX.Plane(L.stage, {
      x: X, y: [0, 90], ylabel: "Price, $/MWh", get margin() { return side(4); }, get ratio() { return shape(0.25, 0.46); },
      draw(P) {
        p().forEach((x, i) => { P.poly(box(i + 1, 0, x, 0.46), "soft"); P.line([[i + 0.54, x], [i + 1.46, x]], "ink"); });
        P.line([[X[0], v], [X[1], v]], "cx thick"); P.line([[X[0], eta * v], [X[1], eta * v]], "cx dash");
        p().forEach((x, i) => P.text(i + 1, x < 18 ? x : 0, x, { dy: -6, anchor: "middle" }));   // the number stands above a low bar, inside a high one
        const low = Math.min(P.py(eta * v) + 14, P.h - 5), high = Math.min(P.py(v) - 3, low - 15);
        P.text(X[1], v, phone() ? "sell" : "sell above", { dx: 6, dy: high - P.py(v), cls: "cx" }); P.text(X[1], v, phone() ? "buy" : "buy below", { dx: 6, dy: low - P.py(v), cls: "cx" });
      }
    });
    const power = CX.Plane(L.stage, {
      x: X, y: [-1.2, 1.2], ylabel: "Power, MW", get margin() { return side(4); }, get ratio() { return shape(0.22, 0.44); },
      draw(P) {
        P.poly(box(cur + 1, -1.2, 1.2, 0.5), "soft faint"); P.wall(0, 1, 0, "ink thin");
        q.forEach((x, i) => { if (x) P.poly(box(i + 1, 0, x, 0.3), "bat solid"); });
        asks(p(), eta, v).forEach((a, i) => { if (typeof a === "number" && a) { const b = box(i + 1, 0, a, 0.36); P.line(b.concat([b[0]]), "cx dash"); } });
        P.text(X[1], 1, "sells", { dx: 6, dy: 5, cls: "soft" }); P.text(X[1], -1, "buys", { dx: 6, dy: 5, cls: "soft" });
      }
    });
    const store = CX.Plane(L.stage, {
      x: X, y: [-0.8, 2.4], xlabel: "Hour", ylabel: "In store, MWh", get margin() { return side(46); }, get ratio() { return shape(0.28, 0.56); },
      draw(P) {
        const r = run(p(), eta, q), y = r.soc.map(s => Math.max(-0.8, Math.min(2.4, s)));
        P.half([[0, 1, CAP], [0, -1, 0]], "paper"); P.wall(0, 1, 0, "ink thin"); P.wall(0, 1, CAP, "ink thin");
        P.text(X[1], CAP, "full", { dx: 6, dy: 5, cls: "soft" }); P.text(X[1], 0, "empty", { dx: 6, dy: 5, cls: "soft" });
        P.line([[X[0], 0]].concat(y.map((s, i) => [i + 1.5, s])), "bat thick");
        y.forEach((s, i) => P.dot(i + 1.5 - (i === 3 ? 0.03 : 0), s, { r: 5, cls: r.soc[i] < -EPS || r.soc[i] > CAP + EPS ? "bad" : "bat" }));
      }
    });

    L.reads({ plan: ["Your schedule, MW", "bat"], rule: ["Thresholds ask for", "cx"], profit: "Profit, $", bound: "No schedule earns more than, $" });
    function meaning(r, b, gap) {
      const n = r.bad + 1, best1 = best(p(), eta);
      if (n) return ["After hour " + n + " the store would hold " + mw(r.soc[n - 1]) + " MWh. " + (r.soc[n - 1] < 0 ? "The schedule sells energy that is not there." : "Its capacity is " + CAP + " MWh."), "no"];
      if (gap < 0.005) {
        const more = " A small gift of energy would earn $" + $(best1.lo) + " per megawatt-hour.";
        const why = !best1.profit && q.some(x => x) ? "This cycle breaks even: it sells for exactly what it paid, and no schedule earns more." : !best1.profit ? "Profit and bound are both zero. No schedule earns anything, so the store stays idle." : "Profit and bound are equal. No schedule earns more: this one is optimal.";
        return [why + (best1.hi - best1.lo > 0.005 ? " Every value from " + $(best1.lo) + " to " + $(best1.hi) + " proves it." : "") + more, "ok"];
      }
      const parts = regret(p(), eta, v, q), k = parts.indexOf(Math.max.apply(null, parts)), x = p()[k], left = r.soc[3];
      const all = parts[k] > gap - 0.005, share = all ? ", all of it " : ", and $" + $(parts[k]) + " of it ";
      const what = k === 4 ? ". At the end " + mw(left) + (left === 1 ? " MWh is" : " MWh are") + " left in the store, worth $" + $(parts[4]) + " at your value but never sold."
        : share + "in hour " + (k + 1) + ": at your value the store should " + (x > v ? "sell at its limit, because " + x + " is above " + $(v) : x < eta * v ? "buy at its limit, because " + x + " is below " + $(eta * v) : q[k] > 0 ? "not sell, because " + x + " is below " + $(v) : "not buy, because " + x + " is above " + $(eta * v)) + ".";
      return ["The gap is $" + $(gap) + what + " Change the schedule or the value.", ""];
    }
    function paint() {
      const r = run(p(), eta, q), b = bound(p(), eta, v), gap = b - r.profit, ok = r.bad < 0, solved = ok && gap < 0.005;
      L.read("plan", q.map(mw).join(", "), ok ? "" : "no"); L.read("rule", asks(p(), eta, v).map(a => WORD[a]).join(", "));
      L.read("profit", ok ? $(r.profit) : "not feasible", ok ? (solved ? "ok" : "") : "no"); L.read("bound", $(b), solved ? "ok" : "");
      L.say.apply(null, meaning(r, b, gap));
      if (!shown && ok) {
        if (day === "day" && eta === 0.8 && r.profit > 60 - 1e-6) L.win("a");
        if (day === "day" && eta === 0.8 && solved) L.win("b");
        if (day === "day" && eta === 0.3 && solved) L.win("c");
        if (day === "tight" && eta === 0.9 && Math.abs(r.profit) < 1e-6 && q.some(x => x < 0)) L.win("d");
      }
      price.aria("Prices of the four hours: " + p().join(", ") + " dollars. The value of stored energy is " + v + ". Arrow keys up and down move it.");
      power.aria("Power in hour " + (cur + 1) + ": " + (q[cur] > 0 ? "sells " + mw(q[cur]) : q[cur] < 0 ? "buys " + mw(-q[cur]) : "0") + " megawatts. Left and right choose the hour, up and down change the power.");
      store.aria("Energy in the store at the end of the four hours: " + r.soc.map(mw).join(", ") + " megawatt-hours.");
      price.render(); power.render(); store.render();
    }
    const act = f => x => { shown = false; f(x); paint(); };
    const setV = act(x => { v = Math.max(0, Math.min(80, Math.round(x))); value.set(v); });
    price.drag({ at: () => [2.5, v], set: (_, y) => setV(y), step: [1, 1] });
    power.svg.addEventListener("pointerdown", () => { lock = null; }, true);   // a drag stays with the hour in which it began
    power.drag({ at: () => [cur + 1, q[cur]], step: [1, 0.05], set(x, y, key) {
      const h = Math.max(0, Math.min(3, Math.round(x) - 1));
      if (key && h !== cur) { cur = h; paint(); return; }
      if (!key) { if (lock == null) lock = h; cur = lock; }
      const g = key ? 100 : 20; shown = false; q[cur] = Math.max(-POWER, Math.min(POWER, Math.round(y * g) / g)) + 0; paint();
    } });
    const value = L.slider({ label: "Value of stored energy", min: 0, max: 80, step: 1, value: v, unit: "$/MWh", onChange: act(x => { v = x; }) });
    const eff = L.slider({ label: "Charging efficiency", min: 0.1, max: 1, step: 0.05, value: eta, fmt: x => x.toFixed(2), onChange: act(x => { eta = x; }) });
    const prices = L.choice("Prices in the four hours, $/MWh", [["day", "20, 10, 60, 50"], ["tight", "45, 50, 45, 50"]], act(x => { day = x; q = [0, 0, 0, 0]; }), day);
    L.button("Follow the thresholds", act(() => { q = follow(p(), eta, v); }), true);
    L.button("Show the optimum", () => { const s = best(p(), eta); q = s.q; v = Math.ceil(s.lo - EPS); value.set(v); shown = true; paint(); });
    L.goals([["a", "At an efficiency of 0.80, drag the bars to the highest profit you can find."],
      ["b", "Keep this schedule and move the value until the bound equals the profit."],
      ["c", "Lower the efficiency to 0.30 and prove the best schedule again."],
      ["d", "With prices of 45, 50, 45, 50, find the efficiency at which a cycle earns nothing."]]);
    paint();
    L.demo(st => {
      const put = (d, e, w, s) => { day = d; prices.set(d, true); eta = e; eff.set(e); v = w; value.set(w); q = s || best(DAYS[d], e).q; shown = true; paint(); return true; };
      if (st === "mid") return put("day", 0.8, 44, [-1, -1, 0.6, 1]);
      if (st === "optimum") return put("day", 0.8, 50);
      if (st === "empty") return put("day", 0.8, 40, follow(DAYS.day, 0.8, 40));
      if (st === "tie") return put("day", 0.5, 55);
      if (st === "idle") return put("tight", 0.8, 53);
    });
  });
})();
