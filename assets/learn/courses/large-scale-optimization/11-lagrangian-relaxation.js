/* 11-lagrangian-relaxation.js — the lab of the Lagrangian relaxation session: one price, two units that schedule themselves, one load.
   At a price each unit answers with its most profitable output. The answers give the lower bound g(price) = price x load - profits.
   The cheapest schedule that serves the load is known to the lab; what a unit loses by following it, compared with its own best
   answer, is its bill: a make-whole payment for a loss, and the rest a lost opportunity. The bills add up to the cost minus g.
   Pure model (Node: _tests/courses/test_c2-11-lagrangian-relaxation.js): answer, supply, dual, highest, cheapest, bills, stepSize, next. */
(function () {
  "use strict";
  const UNITS = [{ name: "G1", run: 30, fixed: 0, cap: 100 }, { name: "G2", run: 10, fixed: 1200, cap: 100 }], LOADS = [40, 80, 150], TOP = 40, ROUNDS = 30;
  const full = (u, price) => u.cap * (price - u.run) - u.fixed, even = u => u.run + u.fixed / u.cap;   // even: the price at which full output just pays
  // a unit's best outputs: [0] or [cap], both when it is indifferent; any: every output in between is as good (no fixed cost)
  function answer(u, price) {
    const v = full(u, price), tie = Math.abs(v) < 1e-7;
    return { best: tie ? [0, u.cap] : v > 0 ? [u.cap] : [0], any: tie && !u.fixed, profit: Math.max(0, v) };
  }
  // what the answers add up to: least and most; only: the values between them are out of reach
  function supply(price) {
    const a = UNITS.map(u => answer(u, price)), sum = k => a.reduce((s, x) => s + x.best[k ? x.best.length - 1 : 0], 0);
    return { lo: sum(0), hi: sum(1), jump: a.some(x => x.best.length > 1 && !x.any) };
  }
  const clears = (price, load) => { const s = supply(price); return s.jump ? load === s.lo || load === s.hi : load >= s.lo && load <= s.hi; };
  const dual = (price, load) => price * load - UNITS.reduce((s, u) => s + answer(u, price).profit, 0);
  // g is concave and linear between the break-even prices, so its highest value is at one of them (or at a price of zero)
  const highest = load => [0].concat(UNITS.map(even)).map(p => ({ price: p, value: dual(p, load) })).reduce((a, b) => b.value > a.value + 1e-9 ? b : a);
  // the cheapest schedule: every set of units that is on, dispatched in order of running cost
  function cheapest(load) {
    let best = { cost: Infinity };
    [[0], [1], [0, 1]].forEach(on => {
      const P = [0, 0]; let left = load, cost = 0;
      on.slice().sort((a, b) => UNITS[a].run - UNITS[b].run).forEach(i => { P[i] = Math.min(left, UNITS[i].cap); left -= P[i]; cost += UNITS[i].fixed + UNITS[i].run * P[i]; });
      if (left < 1e-9 && cost < best.cost - 1e-9) best = { P, cost };
    });
    return best;
  }
  function bills(price, load) {
    const s = cheapest(load);
    return UNITS.map((u, i) => {
      const P = s.P[i], earns = P > 0 ? P * (price - u.run) - u.fixed : 0, most = answer(u, price).profit;
      return { P, earns, most, whole: Math.max(0, -earns), lost: most - Math.max(0, earns), total: most - earns };
    });
  }
  const stepSize = (rule, k) => rule === "shrink" ? 0.1 / k : 0.1;
  // the subgradient step after round k: an indifferent unit stays off
  const next = (price, k, rule, load) => Math.max(0, price + stepSize(rule, k) * (load - supply(price).lo));
  if (typeof module !== "undefined" && module.exports) module.exports = { UNITS, LOADS, ROUNDS, even, answer, supply, clears, dual, highest, cheapest, bills, stepSize, next };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX;
  CX.lab("c2-11-lagrangian-relaxation", function (L) {
    let load = 80, rule = "shrink", price = 16, past = [], keep = false;      // past: the prices of the earlier rounds
    // whole numbers as they are, others with one decimal, so that a bound just below its highest value does not look like it
    const n0 = v => { const w = Math.abs(v - Math.round(v)) < 0.05; return (w ? Math.round(v) || 0 : v).toLocaleString("en-US", w ? {} : { minimumFractionDigits: 1, maximumFractionDigits: 1 }).replace("-", "\u2212"); }, usd = v => (v < -0.05 ? "\u2212$" : "$") + n0(Math.abs(v));
    const p2 = v => "$" + (Math.abs(v - Math.round(v)) < 0.005 ? String(Math.round(v)) : v.toFixed(2)), margin = { l: 66 };

    // the bound against the price, and the bill between the bound and the cheapest schedule
    const upper = CX.Plane(L.stage, {
      x: [0, TOP], y: [0, 2500], ylabel: "Dollars", margin, get ratio() { return L.stage.clientWidth < 480 ? 0.72 : 0.42; },
      draw(P) {
        const g = v => dual(v, load), z = cheapest(load).cost, at = g(price);
        P.line([[0, z], [TOP, z]], "ink dash"); P.text(0.6, z, "cheapest schedule " + usd(z), { dy: -8 });
        P.line([0].concat(UNITS.map(even).sort((x, y) => x - y), TOP).map(v => [v, g(v)]), "cx thick");
        const v = P.small ? 15 : 12; P.text(v, g(v), "bound g", { dx: -8, dy: -6, anchor: "end" });
        past.forEach(v => P.dot(v, g(v), { r: 3.5, cls: "soft" }));
        P.line([[price, 0], [price, P.y[1]]], "soft dash thin");
        if (z - at > 0.5) P.line([[price, Math.max(0, at)], [price, z]], "bad thick");
        P.dot(price, at, { r: 7, cls: "cx" });
      }
    });
    // what the units supply at every price, against the load
    const lower = CX.Plane(L.stage, {
      x: [0, TOP], y: [0, 230], xlabel: "Price, $/MWh", ylabel: "Supply, MW", margin, get ratio() { return L.stage.clientWidth < 480 ? 0.62 : 0.34; },
      draw(P) {
        const s = supply(price), e = UNITS.map(even).sort((x, y) => x - y);
        P.line([[0, load], [TOP, load]], "ink dash"); P.text(0.6, load, "load " + load + " MW", { dy: -8 });
        P.line([[0, 0], [e[0], 0]], "cx thick"); P.line([[e[0], 100], [e[1], 100], [e[1], 200], [TOP, 200]], "cx thick"); P.line([[e[0], 0], [e[0], 100]], "cx dash thin");
        P.line([[price, 0], [price, 230]], "soft dash thin");
        if (!clears(price, load) && s.lo === s.hi) P.arrow([price, s.lo], [0, load - s.lo], "warn");
        if (clears(price, load)) P.dot(price, load, { r: 8, cls: "good" });
        else [s.lo, s.hi].forEach(v => P.dot(price, v, { r: 7, cls: "cx" }));
      }
    });
    const drag = { at: () => [price, 0], set: (x, y, key) => hand(key ? x : Math.round(x * 2) / 2), step: [1, 0] };
    upper.drag(drag); lower.drag(drag);

    L.reads({ miss: ["Missing, MW", "warn"], bound: ["Bound, $", "cx"], best: "Best bound so far, $", bill: ["Total bill, $", "bad"] });
    // the thumb stands at the nearest half dollar, the number beside it is the exact price
    const slider = L.slider({ label: "Price", min: 0, max: TOP, step: 0.5, value: price, fmt: () => p2(price) + "/MWh", onChange: hand });
    const steps = L.steps({ step, next: "Next price", run: ROUNDS + " rounds", every: 420, reset: restart });
    const rules = L.choice("Step size, $/MWh per missing MW", [["shrink", "0.1/k"], ["constant", "0.1"]], v => { rule = v; restart(price); }, rule);
    const loads = L.choice("Load", LOADS.map(v => [v, v + " MW"]), v => { load = v; upper.y[1] = Math.ceil(cheapest(v).cost * 1.2 / 500) * 500; restart(price); }, load);
    const book = L.table(L.side); book.el.style.marginBottom = "0";
    L.goals([["a", "Raise the bound for 80 MW to its highest value. Is the load served there?"],
      ["b", "Start from $17 with the constant step and run. Does the price settle?"],
      ["c", "For 80 MW, find a price at which nobody makes a loss. Who still sends a bill?"],
      ["d", "Choose a load and a price for which nobody sends a bill."]]);

    // the price set by hand starts a new row of rounds
    function hand(v) { price = v; past = []; awake(); paint(); }
    function awake() { keep = true; steps.reset(); keep = false; }
    function restart(at) { if (keep) return; price = typeof at === "number" ? at : 16; past = []; if (typeof at === "number") awake(); paint(); }
    function step() {
      const from = past.length ? past[0] : price; past.push(price); price = next(price, past.length, rule, load);
      if (rule === "constant" && load === 80 && Math.abs(from - 17) < 1e-9 && past.length >= 8) L.win("b");
      paint(); return past.length < ROUNDS;
    }

    // what the state means
    function says() {
      const s = supply(price), miss = load - s.lo, h = highest(load), round = past.length ? "Round " + (past.length + 1) + ": at " : "At ", at = round + p2(price) + " ";
      const total = cheapest(load).cost - dual(price, load);
      if (clears(price, load)) return s.lo === s.hi ? at + "the answers serve the load exactly." : at + "every output of G1 earns the same. If it is told to make " + (load - 100) + " MW, the load is served and nobody sends a bill. This price clears.";
      if (s.jump) return at + "G2 breaks even at 0 and at 100 MW and makes a loss in between. " + (load < 100 ? "The bound is at its highest value, and still no price clears." : "Neither answer serves the load.");
      if (s.hi > s.lo) return at + "every output of G1 earns the same, but G2 alone already makes more than the load.";
      const who = s.lo === 0 ? "neither unit covers its costs" : s.lo === 100 ? "G2 runs at 100 MW and G1 stays off" : "both units run at 100 MW";
      const loop = rule === "constant" && past.length >= 8 && past.slice(-6).some(v => Math.abs(v - price) < 1e-6);
      if (loop) return at + who + ". The prices repeat, because the step does not shrink. The best bound stays at " + usd(Math.max(...past.concat(price).map(v => dual(v, load)))) + ".";
      if (total > 0.5 && !past.length && load === 80 && price >= 25 && price < 30) return at + who + ". In the schedule it would make 80 MW without a loss, but it gives up " + usd(total) + ": a lost opportunity.";
      return at + who + ": " + n0(Math.abs(miss)) + " MW " + (miss > 0 ? "are missing" : "too many") + ". A " + (miss > 0 ? "higher" : "lower") + " price raises the bound by $" + n0(Math.abs(miss)) + " for every dollar" +
        (h.value - dual(price, load) < 2 ? ", but only a little: it is almost at its highest value." : ".");
    }
    function paint() {
      const s = supply(price), b = bills(price, load), g = dual(price, load), z = cheapest(load), total = z.cost - g, whole = b[0].whole + b[1].whole, ok = clears(price, load);
      slider.set(Math.round(price * 2) / 2);
      if (load === 80 && Math.abs(price - 22) < 1e-9) L.win("a");
      if (load === 80 && whole < 0.5 && total > 0.5 && price >= 25) L.win("c");
      if (ok && total < 0.5) L.win("d");
      L.read("miss", ok ? 0 : s.lo === s.hi ? n0(load - s.lo) : n0(load - s.lo) + " or " + n0(load - s.hi));
      L.read("bound", n0(g)); L.read("best", n0(Math.max(...past.concat(price).map(v => dual(v, load))))); L.read("bill", n0(total), total < 0.5 ? "ok" : "");
      const out = u => { const a = answer(u, price); return { t: a.any ? "0 to 100" : a.best.join(" or "), nr: true }; };
      const row = (name, f, mark) => [name].concat(b.map((x, i) => { const v = f(x, i); return typeof v === "object" ? v : { t: n0(v), nr: true, cls: mark && v > 0.5 ? "on" : "" }; }));
      book.set({ caption: "What each unit gives up in the cheapest schedule", head: ["", "G1", "G2"], rows: [row("Own best answer, MW", (x, i) => out(UNITS[i])), row("Its profit, $", x => x.most),
        row("In the schedule, MW", x => x.P), row("Its profit, $", x => x.earns), row("Make-whole payment, $", x => x.whole, true), row("Lost opportunity cost, $", x => x.lost, true)] });
      L.say(says(), ok ? "ok" : "");
      const t = "Price " + p2(price) + " per megawatt-hour. The arrow keys change it by one dollar.";
      upper.aria("The bound against the price. Bound " + n0(g) + " dollars, cheapest schedule " + n0(z.cost) + " dollars. " + t);
      lower.aria("The supply of both units against the price, and the load of " + load + " megawatts. " + t);
      upper.render(); lower.render();
    }
    paint();
    L.demo(st => {
      const put = (l, r, p, k) => { loads.set(l, true); load = l; upper.y[1] = Math.ceil(cheapest(l).cost * 1.2 / 500) * 500; rules.set(r, true); rule = r; restart(p); for (let i = 0; i < (k || 0); i++) steps.step(); return true; };
      if (st === "start") return put(80, "shrink", 16);
      if (st === "mid") return put(80, "shrink", 16, 5);
      if (st === "best") return put(80, "shrink", 22);
      if (st === "lost") return put(80, "shrink", 25);
      if (st === "loop") return put(80, "constant", 17, 12);
      if (st === "clear") return put(150, "shrink", 30);
      if (st === "light") return put(40, "shrink", 22);
    });
  });
})();
