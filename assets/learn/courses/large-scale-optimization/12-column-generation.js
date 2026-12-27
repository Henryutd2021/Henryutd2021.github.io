/* 12-column-generation.js — the lab of the column generation session: two regions propose whole plans, a coordinator mixes them under a cap.
   Both sides of the exchange are drawn as functions of the cap. The plans received give the cost of the best mix, an upper bound; every
   price that was sent gives one straight line, a lower bound. The least cost lies between them, and a round of the method closes the gap.
   Pure model (Node: _tests/courses/test_c2-12-column-generation.js): plan, ALL, START, master, answer, bound, ask, least. */
(function () {
  "use strict";
  const LOAD = 100, EMITS = { coal: 1, gas: 0.4 }, COST = { A: { coal: 20, gas: 50 }, B: { coal: 25, gas: 43 } };
  const CAP = [83, 191, 9], TOP = 60;                                         // the caps skip 80, 140 and 200 t, where the price is not unique
  const plan = (r, fuel) => ({ key: r + "-" + fuel, r, fuel, c: LOAD * COST[r][fuel], t: LOAD * EMITS[fuel] });
  const ALL = ["A", "B"].flatMap(r => ["coal", "gas"].map(f => plan(r, f))), START = [plan("A", "coal"), plan("B", "gas")];
  const of = (plans, r) => plans.filter(p => p.r === r), charged = (p, price) => p.c + price * p.t, low = (plans, price) => Math.min(...plans.map(p => charged(p, price)));

  // the restricted master: one plan of each region, or the average of two such pairs, one on either side of the cap
  function master(plans, cap) {
    const pairs = of(plans, "A").flatMap(a => of(plans, "B").map(b => ({ both: [a, b], c: a.c + b.c, t: a.t + b.t })));
    let best = null; const take = (value, price, parts) => { if (!best || value < best.value - 1e-9) best = { value, price, parts }; };
    pairs.forEach(p => { if (p.t <= cap + 1e-9) take(p.c, 0, [[p, 1]]); });
    pairs.forEach(p => pairs.forEach(q => { if (p.t < cap && q.t > cap) { const s = (cap - p.t) / (q.t - p.t); take((1 - s) * p.c + s * q.c, (p.c - q.c) / (q.t - p.t), [[p, 1 - s], [q, s]]); } }));
    if (!best) return { ok: false, least: Math.min(...pairs.map(p => p.t)) };
    const weight = {}; plans.forEach(p => { weight[p.key] = 0; }); best.parts.forEach(([p, s]) => p.both.forEach(x => { weight[x.key] += s; }));
    return { ok: true, value: best.value, price: best.price, weight, t: best.parts.reduce((s, [p, w]) => s + w * p.t, 0), beat: { A: low(of(plans, "A"), best.price), B: low(of(plans, "B"), best.price) } };
  }
  // the best answer of a region, over every plan it could make
  const answer = (r, price, all) => of(all || ALL, r).reduce((a, b) => charged(b, price) < charged(a, price) - 1e-9 ? b : a);
  // the Lagrangian bound that a price proves at a cap
  const bound = (price, cap, all) => ["A", "B"].reduce((s, r) => s + charged(answer(r, price, all), price), 0) - price * cap;
  // a message to the regions: the plans that beat their numbers, with what they save; without a price each region sends its cleanest plan
  function ask(plans, price) {
    return ["A", "B"].map(r => {
      const mine = of(plans, r);
      if (price == null) { const p = of(ALL, r).reduce((a, b) => b.t < a.t ? b : a); return { p, gain: Math.min(...mine.map(q => q.t)) - p.t }; }
      const p = answer(r, price); return { p, gain: low(mine, price) - charged(p, price) };
    }).filter(x => x.gain > 1e-6);
  }
  const least = cap => master(ALL, cap).value;
  if (typeof module !== "undefined" && module.exports) module.exports = { ALL, START, CAP, TOP, plan, master, answer, bound, ask, least };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX;
  CX.lab("c2-12-column-generation", function (L) {
    let cap = 164, mine = 20, plans = START.slice(), sent = [], last = null, moved = false, truth = false;
    const usd = v => "$" + CX.fmt(Math.round(v)), best = c => sent.length ? Math.max(...sent.map(p => bound(p, c))) : -Infinity;

    const view = CX.Plane(L.stage, {
      x: [70, 212], y: [4000, 9800], xlabel: "Cap on emissions, t", ylabel: "Cost, $", margin: { l: 66 }, get ratio() { return L.stage.clientWidth < 480 ? 0.95 : 0.74; },
      draw(P) {
        const m = master(plans, cap), floor = best(cap), curve = set => [80, 140, 200, 212].map(c => [c, master(set, c)]).filter(q => q[1].ok).map(q => [q[0], q[1].value]);
        if (truth) { P.line(curve(ALL), "soft thick"); P.text(110, 7800, "least cost", { dx: 10, dy: -2, cls: "soft" }); }
        sent.forEach(p => { const top = bound(p, cap) > floor - 1e-6; P.line([[P.x[0], bound(p, P.x[0])], [P.x[1], bound(p, P.x[1])]], top ? "good" : "good thin faint"); });
        if (sent.length) {                                    // the price of the best bound, above the left end of its line; below the line where "best mix" stands in the way on a phone
          const p = sent.find(p => bound(p, cap) > floor - 1e-6), name = (P.small ? "at $" : "bound at $") + CX.fmt(p) + "/t", left = bound(p, P.x[0]);
          const top = P.y[1] - 22 / (P.py(0) - P.py(1)), c = P.x[0] + 60 / (P.px(1) - P.px(0));
          if (P.small && p > 5 && p < 18) P.text(c, bound(p, c), name, { dx: -4, dy: 16, anchor: "end", cls: "good" });
          else P.text(left > top ? P.x[0] + (left - top) / p : P.x[0], Math.min(left, top), name, { dx: 5, dy: -6, cls: "good" });
        }
        const up = curve(plans); P.line(up, "cx thick"); up.slice(0, -1).forEach(q => { if (q[0] < 200 || q[1] < master(plans, 140).value - 1e-6) P.dot(q[0], q[1], { r: 4, cls: "cx" }); });
        if (up[0][0] < 110) P.text(95, master(plans, 95).value, "best mix", { dx: 10, dy: -2, cls: "cx" });
        else P.text(up[0][0], up[0][1], "best mix", cap > up[0][0] ? { dx: -8, dy: 5, anchor: "end", cls: "cx" } : { dx: 8, dy: -8, cls: "cx" });
        P.line([[cap, P.y[0]], [cap, P.y[1]]], "ink dash thin"); P.text(cap, P.y[1], "cap", { dx: 6, dy: 16 });
        if (m.ok && floor > -Infinity && m.value - floor > 0.5) P.line([[cap, floor], [cap, m.value]], "bad thick");
        if (floor > -Infinity) P.dot(cap, floor, { r: 7, cls: "good" });
        if (m.ok) P.dot(cap, m.value, { r: m.value - floor < 0.5 ? 4.5 : 7, cls: "cx" });
      }
    });
    view.drag({ at: () => [cap, 0], set: x => shift(x), step: [CAP[2], 1] });

    L.reads({ mix: ["Cost of the mix, $", "cx"], low: ["Best bound, $", "good"], gap: ["Gap, $", "bad"], price: "Price from the master, $/t" });
    const caps = L.slider({ label: "Cap", min: CAP[0], max: CAP[1], step: CAP[2], value: cap, fmt: v => v + " t", onChange: v => shift(v) });
    L.button("Next round", () => { const m = master(plans, cap); send(m.ok ? m.price : null, false); }, true);
    L.button("Start again", () => { plans = START.slice(); sent = []; last = null; moved = false; paint(); });
    L.slider({ label: "A price of your own", min: 0, max: TOP, step: 1, value: mine, fmt: v => "$" + v + "/t", onChange: v => { mine = v; } });
    L.button("Send this price", () => send(mine, true));
    const book = L.table(L.side); book.el.style.marginBottom = "0";
    L.check("Show the least cost at every cap", v => { truth = v; view.render(); }, truth);
    L.goals([["a", "Close the gap at a cap of 164 t. Which plan is used and was never sent?"],
      ["b", "Start again. With one price of your own, prove the least cost while the mix still costs more."],
      ["c", "Close the gap, then move the cap. Where does it stay closed without another message?"],
      ["d", "Make region A do the mixing."]]);

    function shift(x) { const v = Math.max(CAP[0], Math.min(CAP[1], CAP[0] + CAP[2] * Math.round((x - CAP[0]) / CAP[2]))); if (v === cap) return; cap = v; moved = true; caps.set(v); paint(); }
    function send(price, own) {
      const fresh = ask(plans, price); last = { price, own, fresh }; moved = false;
      if (price != null) sent.push(price);
      plans = plans.concat(fresh.map(x => x.p)).sort((a, b) => a.key < b.key ? -1 : 1); paint();
    }

    // what the state means
    function says(m, floor) {
      if (!m.ok) return ["Every mix of these plans emits at least " + m.least + " t, more than the cap. The master has no solution and no price. The next round asks each region for its cleanest plan.", "no"];
      const names = last ? last.fresh.map(x => "region " + x.p.r) : [], split = plans.find(p => m.weight[p.key] > 1e-6 && m.weight[p.key] < 1 - 1e-6);
      const at = last && last.price != null ? "At " + (last.own ? "your price of " : "") + "$" + CX.fmt(last.price) + " " : "", proves = last && last.price != null ? bound(last.price, cap) : 0;
      if (m.value - floor < 0.5) {
        const coal = split && 100 * m.weight[split.r + "-coal"];
        return [(moved ? "The plans and prices in hand settle this cap without another message. " : last.fresh.length ? "" : at + "no region beats its number. ") + "Cost and bound are both " + usd(m.value) + ", so the mix is optimal." +
          (split ? " Region " + split.r + " makes " + CX.fmt(coal) + " MWh from coal and " + CX.fmt(100 - coal) + " MWh from gas, a plan it never sent." : ""), "ok"];
      }
      if (!last) return ["The mix takes one plan from each region. It costs " + usd(m.value) + " and emits " + m.t + " t, so the cap leaves room and the master's price is $0. No price has been sent, so there is no bound."];
      if (moved) return ["At this cap the best mix costs " + usd(m.value) + (floor > 0 ? ", and the prices sent so far prove " + usd(floor) : "") + ". The master's price is $" + CX.fmt(m.price) + "."];
      if (last.price == null) return ["Region " + last.fresh.map(x => x.p.r).join(" and region ") + " sent its cleanest plan. A mix now fits under the cap, for " + usd(m.value) + "."];
      if (last.fresh.length) return [at + last.fresh.map(x => "region " + x.p.r + " beats its number by " + usd(x.gain)).join(" and ") + ". No plan costs less than " + usd(proves) + ". With " + (names.length > 1 ? "the new plans" : "the new plan") + " the best mix costs " + usd(m.value) + "."];
      return [at + "no region beats its number, and no plan costs less than " + usd(proves) + ". The mix in hand still costs " + usd(m.value) + ": " + (proves > least(cap) - 0.5 ? "the best price proves the least cost and does not bring the missing plan." : "a price proves a bound and need not bring a plan.")];
    }
    function paint() {
      const m = master(plans, cap), floor = best(cap), gap = m.ok ? m.value - floor : Infinity, closed = gap < 0.5, wA = m.ok ? m.weight["A-coal"] : 0;
      if (closed && cap === 164) L.win("a");
      if (m.ok && !closed && floor > least(cap) - 0.5) L.win("b");
      if (closed && moved && sent.length) L.win("c");
      if (closed && wA > 1e-6 && wA < 1 - 1e-6) L.win("d");
      L.read("mix", m.ok ? CX.fmt(Math.round(m.value)) : "none"); L.read("low", floor > -Infinity ? CX.fmt(Math.round(floor)) : "none");
      L.read("gap", isFinite(gap) ? CX.fmt(Math.round(gap)) : "unknown", closed ? "ok" : ""); L.read("price", m.ok ? CX.fmt(m.price) : "none");
      book.set({ caption: m.ok ? "Plans received, charged at the master's price" : "Plans received", head: ["", "$", "t", "Charged, $", "Weight"], rows: plans.map(p => [p.r + ", " + p.fuel, { t: CX.fmt(p.c), nr: true }, { t: CX.fmt(p.t), nr: true },
        { t: m.ok ? CX.fmt(charged(p, m.price)) : "", nr: true }, { t: m.ok ? m.weight[p.key].toFixed(2) : "", nr: true, cls: m.ok && m.weight[p.key] > 1e-6 ? "on" : "" }]) });
      const s = says(m, floor); L.say(s[0], s[1] || "");
      view.aria("Cost against the cap. At " + cap + " tonnes " + (m.ok ? "the best mix costs " + CX.fmt(Math.round(m.value)) + " dollars" : "no mix of the plans is feasible") + (floor > -Infinity ? ", the best bound is " + CX.fmt(Math.round(floor)) + " dollars" : ", there is no bound yet") + ". The arrow keys move the cap by " + CAP[2] + " tonnes.");
      view.render();
    }
    paint();
    L.demo(st => {
      const put = (c, prices) => { plans = START.slice(); sent = []; last = null; cap = c; caps.set(c); moved = false; paint(); prices.forEach(p => { const m = master(plans, cap); if (p === "next") send(m.ok ? m.price : null, false); else send(p, true); }); return true; };
      if (st === "start") return put(164, []);
      if (st === "mid") return put(164, ["next"]);
      if (st === "closed") return put(164, ["next", "next"]);
      if (st === "own") return put(164, [30]);
      if (st === "none") return put(128, []);
      if (st === "A") return put(128, ["next", "next", "next", "next"]);
    });
  });
})();
