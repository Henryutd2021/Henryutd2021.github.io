/* 25-bilevel.js — the two labs of session 25, on one model: a market of one hour with three plants of 100 MW and a load of 150 MW.
   "c2-25-bilevel": the leader (cost 10) moves its offer against two rivals who offer their costs of 30 and 60. The merit order is
   stacked again, and the profit is drawn over all offers, with its two jumps. The reader decides who goes first at equal offers.
   "c2-25-bilevel-pair": the plants at 10 and 30 have two owners who both choose. Either one can give its best answer to the other.
   The lowest offer runs in full, the second lowest serves the other 50 MW and sets the price.
   Pure model (Node: _tests/courses/test_c2-25-bilevel.js): clear, pieces, answer, gain, COST, CAP. */
(function () {
  "use strict";
  const COST = [10, 30, 60], SIZE = 100, LOAD = 150, CAP = 80;
  const cents = v => Math.round(v * 100) / 100, sum = a => a.reduce((s, v) => s + v, 0);
  // offers of the three plants; at equal offers the plant with the lower cost goes first, or last
  function clear(offers, first) {
    const order = [0, 1, 2].sort((i, j) => offers[i] - offers[j] || (first ? i - j : j - i)), sold = [0, 0, 0];
    let left = LOAD, price = 0, setter = 0;
    order.forEach(i => { sold[i] = Math.min(left, SIZE); left -= sold[i]; if (sold[i] > 0) { price = offers[i]; setter = i; } });
    return { order, sold, price, setter, profit: sold.map((q, i) => cents((price - COST[i]) * q)), pays: cents(LOAD * price), cost: sum(sold.map((q, i) => q * COST[i])) };
  }
  // the leader's profit over its offer: straight pieces between the offers of the others, and the values at the jumps
  function pieces(other, first) {
    const f = (b, t) => clear([b, other, COST[2]], t).profit[0], at = [...new Set([0, other, COST[2], CAP])].sort((a, b) => a - b), e = 1e-4;
    return { lines: at.slice(1).map((x, k) => [[at[k], f(at[k] + e, first)], [x, f(x - e, first)]]),
      jumps: at.filter(x => x === other || x === COST[2]).map(x => ({ x, y: f(x, first), else: f(x, !first) })) };
  }
  // the best offer in whole cents of owner i (0 or 1) against the others; it stays where it is if nothing earns more
  function answer(i, offers, first) {
    const others = offers.filter((_, k) => k !== i), at = b => { const o = offers.slice(); o[i] = b; return clear(o, first).profit[i]; };
    const tries = [COST[i]].concat(...others.map(b => [cents(b - 0.01), b]), CAP).filter(b => b >= 0 && b <= CAP);
    return tries.reduce((s, b) => at(b) > at(s) + 0.005 ? b : s, offers[i]);
  }
  const gain = (i, offers, first) => { const o = offers.slice(); o[i] = answer(i, offers, first); return cents(clear(o, first).profit[i] - clear(offers, first).profit[i]); };
  if (typeof module !== "undefined" && module.exports) module.exports = { clear, pieces, answer, gain, COST, CAP };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, H = LX.H, HUE = ["cx", "s1", "soft"];
  const usd = v => (v < 0 ? "\u2212" : "") + Math.abs(cents(v)).toLocaleString("en-US", { minimumFractionDigits: cents(v) % 1 ? 2 : 0, maximumFractionDigits: 2 }), two = v => v.toFixed(2);
  const box = (x0, x1, y0, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  // a field for an offer; take(v) gets a number of whole cents between 0 and the cap
  function field(host, label, take, enter) {
    const coarse = matchMedia("(pointer: coarse)").matches, i = H("input", { type: "number", min: 0, max: CAP, step: "any", inputmode: "decimal", autocomplete: "off", "aria-label": label, style: "width:6.4em;min-height:" + (coarse ? 38 : 30) + "px" }, host);
    i.addEventListener("input", () => { const v = parseFloat(i.value); if (isFinite(v)) take(cents(LX.clamp(v, 0, CAP))); });
    i.addEventListener("change", () => i.show());
    i.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); i.show(); enter(); i.select(); } });
    i.put = v => { i.now = v; i.value = two(v); }; i.show = () => { i.value = two(i.now); };
    return i;
  }
  // the merit order: outlines are the offers; of what is accepted, the area above a plant's own cost is its profit
  function stack(P, offers, r, names) {
    r.order.forEach((i, k) => {
      const x = k * SIZE, q = r.sold[i], c = Math.min(COST[i], r.price);
      if (q) { P.poly(box(x, x + q, 0, c), HUE[i] + " faint"); if (r.price > c) [1, 2].forEach(() => P.poly(box(x, x + q, c, r.price), HUE[i])); }
      P.line([[x, 0], [x, offers[i]], [x + SIZE, offers[i]], [x + SIZE, 0]], (q ? "" : "thin dash ") + (i === 2 ? "ink" : HUE[i]));
      const edge = k === 1 && P.small;                                  // the load line cuts the second block: its name stands left of it
      const y = !k && r.price - offers[i] < 10 ? r.price : offers[i];     // a name that the price line would strike out stands above it
      P.text(edge ? LOAD : x + (k === 1 ? 25 : 50), y, names[i], { anchor: edge ? "end" : "middle", dx: edge ? -4 : 0, dy: -7 });
    });
    P.line([[LOAD, 0], [LOAD, 88]], "ink dash"); P.text(LOAD, 88, P.small ? "load" : "load 150 MW", { dx: 6, dy: 9 });
    P.line([[0, r.price], [LOAD, r.price]], "ink thick");
    P.text(LOAD, r.price, (P.small ? "" : "price ") + (r.price % 1 ? two(r.price) : r.price), { dx: P.small ? 4 : 6, dy: r.price > 14 ? 15 : -7 });
  }
  const AXES = { x: [0, 300], y: [0, 92], xlabel: "Quantity, MW", ylabel: "$/MWh" };

  // ---------------------------------------------------------------- one leader
  CX.lab("c2-25-bilevel", function (L) {
    let b = 45, first = false, list = [], r; const seen = new Set();
    const tall = (a, c) => L.stage.clientWidth < 480 ? c : a;
    const merit = CX.Plane(L.stage, Object.assign({ get ratio() { return tall(0.42, 0.62); }, draw(P) { stack(P, [b, 30, 60], r, ["leader", "rival 1", "rival 2"]); } }, AXES));
    const curve = CX.Plane(L.stage, {
      x: [0, CAP], y: [0, 2900], xlabel: "The leader's offer, $/MWh", ylabel: "Its profit, $", get ratio() { return tall(0.42, 0.62); },
      draw(P) {
        const c = pieces(30, first);
        P.line([[0, 2000], [CAP, 2000]], "soft thin dash"); if (!P.small) P.text(CAP, 2000, "offer at cost: 2,000", { anchor: "end", dx: -4, dy: -6 });
        c.jumps.forEach(j => P.line([[j.x, j.y], [j.x, j.else]], "soft thin dash"));
        c.lines.forEach(p => P.line(p, "cx thick"));
        c.jumps.forEach(j => { P.dot(j.x, j.else, { r: 5, cls: "ring cx" }); P.dot(j.x, j.y, { r: 6, cls: "cx" }); });
        P.dot(b, r.profit[0], { r: 8, cls: "ink" });
      }
    });
    L.reads({ price: "Price, $/MWh", sold: "Leader sells, MW", own: ["Its profit, $", "cx"], rival: ["Profit of rival 1, $", "s1"], pays: "Load pays, $" });
    const ctl = L.side.querySelector(".cxl-ctl"), line = H("div", { class: "cx-try", style: "margin:0" }, ctl);
    H("span", { text: "Offer, $/MWh" }, line);
    const ask = field(line, "The leader's offer, dollars per megawatt-hour", v => { b = ask.now = v; paint(); }, keep);
    const tie = L.choice("At equal offers", [["last", "Leader last"], ["first", "Leader first"]], v => { first = v === "first"; paint(); }, "last");
    L.button("Record this offer", keep, true); L.button("Clear the list", () => { list = []; tell(); });
    const table = L.table(L.side);
    L.goals([["best", "At equal offers the leader comes last. Earn more than $2,499."],
      ["same", "Earn exactly $2,000 with two offers more than $15 apart. What does the load pay in each case?"],
      ["tie", "Offer 60 and change who goes first. Which of the two profits can the leader rely on?"]]);

    function words() {
      const p = "$" + usd(r.profit[0]), swap = "$" + usd(clear([b, 30, 60], !first).profit[0]);
      if (b < 30) return ["The leader is accepted first and sells all 100 MW. Rival 1 serves the other 50 MW and sets the price. Every offer below 30 earns the same " + p + "."];
      if (b === 30) return ["Two offers at 30, and the operator takes the " + (first ? "leader" : "rival") + " first. The leader earns " + p + ". The other way it would earn " + swap + "."];
      if (b < 60) return ["Rival 1 runs at full output. The leader serves the other 50 MW and sets the price. " + (r.profit[0] < 2000 ? "It earns less than with an offer at cost." : r.profit[0] > 2000 ? "It earns more than with an offer at cost, and rival 1 gains even more." : "It earns as much as with an offer at cost."), r.profit[0] > 2000 ? "ok" : ""];
      if (b === 60) return ["Two offers at 60, and the operator takes the " + (first ? "leader first. This is the optimistic case." : "rival first. The leader sells nothing.") + " The other way it would earn " + swap + ".", first ? "ok" : "no"];
      return ["Rival 2 is cheaper. The leader sells nothing, and rival 2 sets the price.", "no"];
    }
    function tell() {
      const best = Math.max(...list.map(x => x.p)); table.el.hidden = !list.length;
      table.set({ head: ["No.", "Offer", "MW", "Profit, $", "Load pays, $"], rows: list.map((x, i) => [String(x.n), { t: two(x.b), nr: true }, { t: String(x.q), nr: true }, { t: usd(x.p), nr: true, cls: x.p === best ? "on" : "" }, { t: usd(x.pays), nr: true }]) });
      window.dispatchEvent(new Event("resize"));
    }
    function keep() { list = list.concat({ n: (list.length ? list[list.length - 1].n : 0) + 1, b, q: r.sold[0], p: r.profit[0], pays: r.pays }).slice(-8); tell(); }
    function paint() {
      r = clear([b, 30, 60], first); merit.render(); curve.render(); L.say(...words());
      L.read("price", two(r.price)); L.read("sold", String(r.sold[0])); L.read("own", usd(r.profit[0])); L.read("rival", usd(r.profit[1])); L.read("pays", usd(r.pays));
      merit.aria("The three offers from the lowest to the highest. The leader offers " + two(b) + " and sells " + r.sold[0] + " MW at a price of " + two(r.price) + ".");
      curve.aria("Profit of the leader over its offer. At " + two(b) + " it earns " + usd(r.profit[0]) + " dollars. Arrow keys move the offer.");
      if (!first && r.profit[0] > 2499) L.win("best");
      if (r.profit[0] === 2000) seen.add(b < 31 ? "low" : "high"); if (seen.has("low") && seen.has("high")) L.win("same");
      if (b === 60) seen.add("60 " + first); if (seen.has("60 true") && seen.has("60 false")) L.win("tie");
    }
    const put = v => { b = v; ask.put(v); paint(); };
    curve.drag({ at: () => [b, r.profit[0]], step: [1], set: (x, y, key) => put(key ? cents(x) : Math.round(x)) });
    ask.put(b); r = clear([b, 30, 60], first); tell(); paint();
    L.demo(st => {
      const go = (v, t, l) => { first = t; tie.set(t ? "first" : "last", true); list = []; l.forEach(x => { put(x); keep(); }); if (!l.length) tell(); put(v); return true; };
      if (st === "mid") return go(59.99, false, [10, 45, 60, 59.99]);
      if (st === "start") return go(45, false, []);
      if (st === "tie") return go(60, true, []);
      if (st === "lost") return go(60, false, [29, 60, 55, 59, 59.99, 70, 10, 40]);
      if (st === "cost") return go(10, false, []);
    });
  });

  // ---------------------------------------------------------------- two owners
  CX.lab("c2-25-bilevel-pair", function (L) {
    let o = [10, 30, 60], first = false, list = [], r, last = ""; const seen = new Set();
    const merit = CX.Plane(L.stage, Object.assign({ get ratio() { return L.stage.clientWidth < 480 ? 0.7 : 0.5; }, draw(P) { stack(P, o, r, ["A", "B", "plant 3"]); } }, AXES));
    const table = L.table();
    L.reads({ price: "Price, $/MWh", pays: "Load pays, $" });
    const form = H("div", { class: "cx-try", style: "display:block;margin:0" }, L.side.querySelector(".cxl-ctl")), t = H("table", { class: "cxl-table" }, form), mid = "padding:3px 10px 3px 0;vertical-align:middle";
    const hd = H("tr", null, H("thead", null, t)), tb = H("tbody", null, t);
    ["Owner, cost", "Offer", "MW", "Profit, $"].forEach((s, i) => H("th", { scope: "col", text: s, class: i > 1 ? "nr" : null }, hd));
    const rows = ["A, 10", "B, 30"].map((n, i) => {
      const tr = H("tr", null, tb); H("th", { scope: "row", text: n, style: mid }, tr);
      const f = field(H("td", { style: mid }, tr), "Offer of owner " + n[0] + ", dollars per megawatt-hour", v => { o[i] = f.now = v; last = ""; paint(); }, keep);
      return { f, mw: H("td", { class: "nr", style: mid }, tr), gain: H("td", { class: "nr", style: mid }, tr) };
    });
    const tie = L.choice("At equal offers", [["last", "Lower cost last"], ["first", "Lower cost first"]], v => { first = v === "first"; paint(); }, "last");
    L.button("Record this hour", keep, true); L.button("A answers", () => reply(0)); L.button("B answers", () => reply(1)); L.button("Start again", () => { list = []; o = [10, 30, 60]; last = ""; rows.forEach((x, i) => x.f.put(o[i])); tell(); paint(); });
    L.goals([["lead", "You are A. Choose an offer, let B answer it, and earn more than $4,900."],
      ["two", "Find two equilibria: A sets the price in one of them, B in the other."]]);

    function words() {
      const g = [gain(0, o, first), gain(1, o, first)], rest = [0, 1].filter(i => r.sold[i] === SIZE).map(i => "AB"[i]);
      const who = r.setter === 2 ? "Plant 3 sets the price at 60." : "AB"[r.setter] + " sets the price at " + two(r.price) + " and sells " + r.sold[r.setter] + " MW" + (rest.length ? ". " + rest[0] + " sells 100 MW at the same price." : ".");
      const calm = !g[0] && !g[1];
      return [who + " " + (calm ? "Neither owner can earn more with another offer of its own: an equilibrium." : g[0] && g[1] ? "Each of the two could earn more with another offer." : (g[0] ? "A" : "B") + " could earn $" + usd(g[0] || g[1]) + " more with another offer."), calm ? "ok" : ""];
    }
    function tell() {
      table.el.hidden = !list.length; const phone = L.stage.clientWidth < 480, nr = (v, cls) => ({ t: v, nr: true, cls: cls || "" });
      const row = (n, a, b, c, p, cls) => [n, nr(a), nr(b)].concat(phone ? [] : nr(c), nr(usd(p[0]), cls), nr(usd(p[1]), cls));
      table.set({ head: ["Hour", "Offer A", "Offer B"].concat(phone ? ["A, $", "B, $"] : ["Price", "Profit A, $", "Profit B, $"]),
        rows: list.map((x, i) => row(String(i + 1), two(x.o[0]), two(x.o[1]), two(x.price), x.p)).concat(list.length ? [row("Sum", "", "", "", [0, 1].map(k => sum(list.map(x => x.p[k]))), "on")] : []) });
      window.dispatchEvent(new Event("resize"));
    }
    function keep() { list = list.concat({ o: o.slice(), price: r.price, p: r.profit.slice() }).slice(-6); tell(); }
    function reply(i) { o[i] = answer(i, o, first); rows[i].f.put(o[i]); last = "AB"[i]; paint(); }
    function paint() {
      r = clear(o, first); merit.render(); L.say(...words()); L.read("price", two(r.price)); L.read("pays", usd(r.pays));
      rows.forEach((x, i) => { x.mw.textContent = String(r.sold[i]); x.gain.textContent = usd(r.profit[i]); x.gain.className = "nr" + (r.profit[i] < 0 ? " bad" : ""); });
      merit.aria("The offers of A at " + two(o[0]) + ", of B at " + two(o[1]) + " and of plant 3 at 60, from the lowest to the highest. A earns " + usd(r.profit[0]) + " and B " + usd(r.profit[1]) + " dollars.");
      if (last === "B" && r.profit[0] > 4900) L.win("lead");
      if (r.setter < 2 && !gain(0, o, first) && !gain(1, o, first)) seen.add(r.setter); if (seen.size === 2) L.win("two");
    }
    rows.forEach((x, i) => x.f.put(o[i])); r = clear(o, first); tell(); paint();
    L.demo(st => {
      const go = (a, c, l) => { first = false; tie.set("last", true); list = []; last = ""; l.forEach(p => { o = [p[0], p[1], 60]; r = clear(o, first); keep(); }); o = [a, c, 60]; rows.forEach((x, i) => x.f.put(o[i])); if (!l.length) tell(); paint(); return true; };
      if (st === "mid") return go(10, 59.99, [[59.99, 30], [59, 58], [10, 59.99]]);
      if (st === "start") return go(10, 30, []);
      if (st === "lead") return go(59.99, 30, []);
      if (st === "full") return go(40, 55, [[59.99, 30], [59, 58], [10, 59.99], [70, 65], [45, 40], [10, 30]]);
    });
  });
})();
