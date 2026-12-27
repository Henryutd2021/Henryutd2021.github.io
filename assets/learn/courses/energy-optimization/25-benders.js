/* 25-benders.js — the lab of the Benders session: the planner's graph of the exchange. The operator knows the winter (100 MW
   for one hour, 60 MW for three, a shortfall bought at 30 $/MWh) and answers a plan of x MW with two numbers: the operating
   cost Q(x) and what one more megawatt saves. The planner knows the cost of building, draws each reply as a line and reads
   two bounds from the graph: the lowest point of building + highest line, and the least total cost of a plan already sent.
   Pure model (Node: _tests/courses/test_c1-25-benders.js): cost, saves, note, at, floor, master, bounds, COSTS. */
(function () {
  "use strict";
  const LOAD = [[100, 1], [60, 3]], BUY = 30, XMAX = 110, YMAX = 9600;                          // [MW, hours]; $/MWh
  const COSTS = [10, 20, 40, 50, 60, 70, 80, 90, 100, 110, 130];   // $ to build a MW; at 30 and 120 several plans tie, so they are left out
  const cost = x => BUY * LOAD.reduce((s, r) => s + r[1] * Math.max(r[0] - x, 0), 0);            // Q(x)
  const saves = x => BUY * LOAD.reduce((s, r) => s + (r[0] > x ? r[1] : 0), 0);                  // what one more megawatt saves
  const note = x => ({ x, q: cost(x), b: saves(x) });
  const at = (n, x) => n.q - n.b * (x - n.x);                                                    // the line of a reply
  const floor = (notes, x) => notes.reduce((m, n) => Math.max(m, at(n, x)), 0);                  // operation costs at least this much
  // the master problem: F x + floor(x) is lowest at 0 or where two of its lines cross
  function master(F, notes) {
    const L = [[0, 0]].concat(notes.map(n => [n.q + n.b * n.x, -n.b])), xs = [0];
    L.forEach((p, i) => L.slice(i + 1).forEach(r => { const x = (r[0] - p[0]) / (p[1] - r[1]); if (isFinite(x) && x > 0) xs.push(x); }));
    return xs.map(x => ({ x, v: F * x + floor(notes, x) })).reduce((a, b) => (b.v < a.v - 1e-9 || (b.v < a.v + 1e-9 && b.x < a.x) ? b : a));
  }
  // both bounds; mute: the replies hold a cost and no slope, so they give no line
  function bounds(F, notes, mute) {
    const m = master(F, mute ? [] : notes), t = notes.map(n => ({ x: n.x, v: F * n.x + n.q })).sort((a, b) => a.v - b.v)[0];
    return { next: m.x, lb: m.v, best: t ? t.x : null, ub: t ? t.v : Infinity };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { cost, saves, note, at, floor, master, bounds, COSTS, XMAX };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, usd = v => "$" + CX.fmt(Math.round(v));
  CX.lab("c1-25-benders", function (L) {
    const o = { F: 50, view: "total", mute: false, open: false };
    let notes = [], x = 0, own = true, met = new Set(), again = false;
    const add = v => o.view === "total" ? o.F * v : 0, lines = () => o.mute ? [] : notes, B = () => bounds(o.F, notes, o.mute);

    const plane = CX.Plane(L.stage, {
      x: [0, XMAX], y: [0, YMAX], xlabel: "Capacity, MW", ylabel: "Cost, $", ratio: window.innerWidth < 640 ? 0.96 : 0.71,
      draw(P) {
        const b = B(), low = v => add(v) + floor(lines(), v), row = v => q => v - o.F * q + add(q), shut = b.ub - b.lb < 0.5;
        const ends = v => [0, XMAX].map(q => [q, row(v)(q)]);
        if (notes.length && !shut) P.poly(ends(b.lb).concat(ends(b.ub).reverse()), "warn faint");
        P.fn(add, "soft thin dash");
        lines().forEach(n => P.fn(q => add(q) + at(n, q), "cx thin", 220));
        if (o.open) P.fn(q => add(q) + cost(q), "ink", 220);
        P.fn(low, "cx thick", 220);
        P.line(ends(b.lb), "cx dash"); if (notes.length) P.line(ends(b.ub), "ink dash");
        // a label stands at the left end of its line, or at the right end when the graph passes there; along a sloping line it is tilted
        const w = P.small ? 46 : 28, clear = v => [2, w].every(q => Math.abs(low(q) - v) > 900) && (low(2) - v) * (low(w) - v) > 0;
        const tilt = Math.atan2(P.py(0) - P.py(40 * o.F), P.px(40) - P.px(0)) * 180 / Math.PI;
        const tag = (v, t, up) => { if (o.view !== "total") return P.text(0, v, t, { dx: 8, dy: up ? -7 : 21, rot: tilt }); const l = clear(v); P.text(l ? 0 : XMAX, v, t, { anchor: l ? "start" : "end", dx: l ? 8 : -6, dy: up ? -7 : 18 }); };
        if (notes.length) tag(b.ub, (shut ? (P.small ? "bounds " : "both bounds ") : P.small ? "best sent " : "best plan sent ") + usd(b.ub), true);
        if (!shut && (o.view === "total" || b.lb > 0)) tag(b.lb, (P.small ? "bound " : "lower bound ") + usd(b.lb), b.lb < 700);
        notes.forEach(n => P.dot(n.x, add(n.x) + n.q, { r: 6 }));
        P.line([[x, 0], [x, low(x)]], "cx thin"); P.dot(x, low(x), { r: P.small ? 7.5 : 9, cls: "cx" });
      }
    });

    L.reads({ x: ["Trial plan costs, by the graph", "cx"], lb: "Lower bound", ub: "Best plan sent", gap: ["Gap", "warn"] });
    const log = L.table(L.stage);
    function paint() {
      const b = B(), n = notes.length, gap = b.ub - b.lb, shut = n > 0 && gap < 0.5, many = n === 1 ? "one reply proves it" : n + " replies prove it";
      L.read("x", usd(o.F * x + floor(lines(), x))); L.read("lb", usd(b.lb)); L.read("ub", n ? usd(b.ub) + " at " + b.best + " MW" : "none yet"); L.read("gap", n ? usd(gap) : "", shut ? "ok" : "");
      if (!n) L.say("No reply yet. The planner knows only the cost of building, so 0 MW looks cheapest on its graph. The large dot is the trial plan.");
      else if (shut) L.say("The bounds meet at " + usd(b.lb) + ". The best plan is " + b.best + " MW, and " + many + ". The planner still does not know the load of any hour.", "ok");
      else if (o.mute) L.say("A cost without a slope gives no line. The planner knows what " + (n === 1 ? "one plan costs" : n + " plans cost") + ", and its lower bound is still " + usd(b.lb) + ".", "no");
      else if (again) L.say("The operator has answered this plan before. The reply would be the same, and nothing on the graph changes.");
      else L.say("If operation cost no more than the highest line, " + b.next + " MW would be cheapest, at " + usd(b.lb) + ". The best plan sent costs " + usd(b.ub) + ". The least cost lies between the two." + (x === b.next ? " Send this plan to test the graph." : ""));
      if (o.mute && n > 2) L.win("a");
      if (shut && !o.mute && own && n > 1) L.win("b");
      if (shut && !o.mute && n === 2) L.win("c");
      if (shut && !o.mute) met.add(b.best); if (met.has(100) && met.has(0) && met.has(60)) L.win("d");
      log.set({ head: ["Plan sent, MW", "Operation, $", "One more MW saves, $", "Total cost, $"], rows: n ? notes.map((r, i) => [{ t: r.x, cls: i === n - 1 ? "new" : "" }, r.q, o.mute ? { t: "not sent", nr: true, cls: "dim" } : r.b, { t: o.F * r.x + r.q, cls: r.x === b.best ? "on" : "" }]) : [[{ t: "none", cls: "dim" }, "", "", ""]] });
      plane.aria("The planner's graph. Trial plan " + x + " MW, lower bound " + usd(b.lb) + ", best plan sent " + (n ? usd(b.ub) : "none") + ". Left and right arrow keys move the trial plan.");
      plane.render();
    }
    const go = v => { x = Math.round(v / 5) * 5; again = false; plan.set(x, true); paint(); };
    function send() {
      again = notes.some(n => n.x === x);
      if (!again) { if (x !== B().next) own = false; notes.push(note(x)); }
      paint();
    }
    function clear() { notes = []; own = true; met = new Set(); go(0); }
    plane.drag({ at: () => [x, 0], set: go, step: [5, 500] });
    const plan = L.slider({ label: "Trial plan", min: 0, max: XMAX, step: 5, value: 0, unit: "MW", onChange: go });
    L.button("Send this plan", send, true); L.button("Take the lowest point", () => go(B().next)); L.button("Start again", clear);
    const build = L.slider({ label: "Cost of building", min: 0, max: COSTS.length - 1, step: 1, value: COSTS.indexOf(50), fmt: i => "$" + COSTS[i] + " per MW", onChange: i => { o.F = COSTS[i]; again = false; paint(); } });
    const view = L.choice("Show", [["total", "Total cost"], ["operation", "Operation only"]], v => { o.view = v; paint(); });
    const mute = L.check("The operator sends costs only, no savings", v => { o.mute = v; again = false; paint(); });
    const curtain = L.check("Lift the curtain: the true cost", v => { o.open = v; paint(); });
    L.goals([["a", "Let the operator send costs only, and send three plans. Where does the lower bound stay?"],
      ["b", "Start again, with savings. Send the lowest point each time until the bounds meet."],
      ["c", "Start again. Prove the optimum with two replies. Which two plans do you need?"],
      ["d", "Keep these notes. Change the cost of building until 100 MW is best, then 0 MW. How many new replies did that take?"]]);
    paint();
    L.demo(st => {
      const put = (sent, at, v) => { o.F = 50; build.set(COSTS.indexOf(50), true); o.mute = o.open = false; mute.set(false, true); curtain.set(false, true); o.view = v || "total"; view.set(o.view, true); met = new Set(); own = true; notes = sent.map(note); go(at); return true; };
      if (st === "mid") return put([0], 70);
      if (st === "met") return put([0, 70, 60], 60);
      if (st === "operation") return put([0, 70], 60, "operation");
      if (st === "costs") { put([0, 40, 80], 80); o.mute = true; mute.set(true, true); paint(); return true; }
    });
  });
})();
