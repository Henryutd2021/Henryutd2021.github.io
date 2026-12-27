/* 20-reserves.js — the second market round: eight units of Base with separate owners offer energy and reserve for one hour, and the
   operator accepts both together at the least cost of the accepted offers. The reader moves the requirement, sees which units back down,
   and types offers for one unit (a class: for all eight). A blank field is a simulated owner: energy at cost, and for reserve first the
   margin that it may give up, half of the last ask after each clearing in which Base holds reserve.
   The reserve price is the ask of the unit that holds the last megawatt plus the margin that this unit gives up on energy. So it stops
   at 30, although in the end everybody asks almost nothing.
   With a load of 525 MW and requirements of 10, 30, ..., 210 MW every price is unique, whatever is offered (the test shows it).
   Pure model (Node: _tests/courses/test_c1-20-reserves.js): clear, fleet, half, LOAD, NEEDS. */
(function () {
  "use strict";
  const LOAD = 525, NEEDS = [10, 210, 20], N = 8, COST = 10, UNIT = 50, EPS = 1e-9, FIRST = 30;
  // b, r: asked for energy and for reserve; K: size; Q: most it can hold ready; c: its true cost
  const MID = { id: "Mid", b: 40, r: 0, K: 300, Q: 60, c: 40 }, PEAK = { id: "Peaker", b: 100, r: 0, K: 200, Q: 0, c: 100 };
  const fleet = (energy, reserve) => Array.from({ length: N }, (_, i) => ({ id: String(i + 1), b: energy[i], r: reserve[i], K: UNIT, Q: 20, c: COST })).concat(MID, PEAK);
  const sum = (a, f) => a.reduce((s, x, i) => s + f(x, i), 0), cents = v => Math.round(v * 100), half = v => Math.floor(cents(v) / 2) / 100;
  /* The least-cost way to serve the load and hold the reserve, megawatt by megawatt along the cheapest path: a unit with spare capacity
     takes it, or it takes over the other product from a unit that changes to this one. Equal costs: the lower true cost first. */
  function clear(units, load, need) {
    const at = { P: units.map(() => 0), R: units.map(() => 0) }, ask = { P: units.map(u => cents(u.b)), R: units.map(u => cents(u.r)) };
    const room = (X, i) => (X === "P" ? units[i].K : units[i].Q) - at[X][i], spare = i => units[i].K - at.P[i] - at.R[i], own = (X, i) => X === "P" ? units[i].c : 0;
    function next(X) {
      const Y = X === "P" ? "R" : "P"; let w = null;
      const way = (cost, second, q, i, j) => { if (q > EPS && (!w || cost < w.cost || (cost === w.cost && second < w.second))) w = { cost, second, q, i, j }; };
      units.forEach((_, i) => {
        way(ask[X][i], own(X, i), Math.min(spare(i), room(X, i)), i);
        units.forEach((_, j) => { if (j !== i) way(ask[Y][i] - ask[Y][j] + ask[X][j], own(Y, i) - own(Y, j) + own(X, j), Math.min(spare(i), room(Y, i), at[Y][j], room(X, j)), i, j); });
      });
      return w;
    }
    for (const [X, all, Y] of [["P", load, "R"], ["R", need, "P"]]) for (let left = all; left > EPS;) {
      const w = next(X); if (!w) return null;
      const q = Math.min(w.q, left); left -= q;
      if (w.j == null) at[X][w.i] += q; else { at[Y][w.i] += q; at[Y][w.j] -= q; at[X][w.j] += q; }
    }
    // each price is the cost of the next megawatt; units with the same offers share
    const e = next("P"), h = next("R"), lam = e ? e.cost / 100 : null, rho = h ? h.cost / 100 : null, last = h && units[h.j == null ? h.i : h.j];
    const same = u => units.map((v, j) => j).filter(j => ["b", "r", "K", "Q", "c"].every(k => units[j][k] === u[k])), mean = (u, a) => { const g = same(u); return sum(g, j => a[j]) / g.length; };
    const out = units.map(u => { const P = mean(u, at.P), R = mean(u, at.R); return { id: u.id, P, R, profit: (lam - u.c) * P + rho * R }; });
    return { units: out, lam, rho, cost: sum(units, (u, i) => u.c * at.P[i]), asked: sum(units, (u, i) => u.b * at.P[i] + u.r * at.R[i]), pays: lam * load + rho * need,
      last: last && { id: last.id, ask: last.r, margin: rho - last.r }, held: sum(out.slice(0, N), x => x.R) };
  }
  // what a typed offer counts as: a price from 0 to 200 with whole cents; null when the field is blank or holds no number
  const counts = text => { const v = parseFloat(text); return isFinite(v) ? cents(Math.min(Math.max(v, 0), 200)) / 100 : null; };
  if (typeof module !== "undefined" && module.exports) module.exports = { clear, fleet, half, counts, LOAD, NEEDS };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, H = LX.H;
  const usd = v => { v = Math.round(v * 100) / 100; return Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 }); };
  const num = v => (cents(v) < 0 ? "\u2212" : "") + usd(v), mw = v => CX.fmt(Math.round(v * 10) / 10), two = v => v.toFixed(2), box = (x0, x1, y0, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  const inClass = () => document.body.classList.contains("cx-present"), phone = L => L.stage.clientWidth < 480;
  const list = a => a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1];
  // a field for an offer; read(): the price that counts, or null when it is blank; a field that is left shows the price that counts
  function field(host, label) {
    const i = H("input", { type: "number", min: 0, max: 200, step: "any", inputmode: "decimal", autocomplete: "off", "aria-label": label, style: "width:min(4.7em,15vw);padding:3px 5px;min-height:" + (matchMedia("(pointer: coarse)").matches ? 38 : 26) + "px" }, host);
    i.read = () => counts(i.value);
    i.addEventListener("change", () => { const v = i.read(); if (v != null && parseFloat(i.value) !== v) i.value = two(v); });
    return i;
  }

  CX.lab("c1-20-reserves", function (L) {
    let need = 50, sim = FIRST, now = null, log = [];
    const short = v => phone(L) && v % 1 === 0 ? String(v) : two(v);      // the cells are narrow on a phone
    const either = (v, w) => v == null ? w : v, typed = () => rows.filter(x => x.b.read() != null || x.r.read() != null);
    const offers = () => fleet(rows.map(x => either(x.b.read(), COST)), rows.map(x => either(x.r.read(), sim)));

    const plane = CX.Plane(L.stage, {
      x: [0, 900], y: [0, 112], xlabel: "Capacity, MW", ylabel: "$/MWh or $/MW", get ratio() { return phone(L) ? 0.9 : 0.48; },
      draw(P) {
        const { offers, r } = now, own = typed().map(x => x.id); let x = 0;
        offers.forEach((o, i) => {
          const u = r.units[i], cls = o.id === "Mid" ? "mid" : o.id === "Peaker" ? "peak" : "base", a = x + u.P, b = a + u.R, top = o.c + r.rho;
          if (u.P > EPS) { P.poly(box(x, a, 0, o.c), cls); if (r.lam !== o.c) P.poly(box(x, a, Math.min(o.c, r.lam), Math.max(o.c, r.lam)), r.lam > o.c ? "cx" : "bad"); P.line([[x, 0], [x, o.c], [a, o.c], [a, 0]], cls); }
          if (u.R > EPS) { P.poly(box(a, b, o.c, top), "s1"); P.line([[a, 0], [a, top], [b, top], [b, 0]], "s1"); }
          if (x + o.K - b > EPS) P.line([[b, 0], [b, o.c], [x + o.K, o.c], [x + o.K, 0]], cls + " thin dash");
          if (cls === "base") P.text(x + UNIT / 2, 0, o.id, { anchor: "middle", dy: -5, cls: own.includes(o.id) ? "ink b" : "soft" });
          else P.text(x + (u.P > 60 ? u.P : o.K) / 2, o.c, o.id, { anchor: "middle", dy: 18 });
          if (cls === "mid" && r.rho) P.text((a + b) / 2, top, two(r.rho), { anchor: "middle", dy: -7 });      // the payment for a megawatt held
          x += o.K;
        });
        P.line([[0, r.lam], [900, r.lam]], "cx thick"); P.text(900, r.lam, (P.small ? "" : "energy price ") + two(r.lam), { dx: -3, dy: -8, anchor: "end" });
      }
    });
    const key = H("p", { class: "lx-hint", style: "margin:0" }, L.stage), table = L.table(); table.el.style.minHeight = "8.5rem"; L.side.querySelector(".cxl-say").style.minHeight = "7em";
    key.textContent = "Teal: margin on energy. Blue: payment for reserve, from the running cost upward. Dashed: not used.";

    L.reads({ lam: ["Energy price, $/MWh", "cx"], rho: ["Reserve price, $/MW", "s1"], pays: "Load pays, $", cost: "Production costs, $" });
    const slide = L.slider({ label: "Reserve required", min: NEEDS[0], max: NEEDS[1], step: NEEDS[2], value: need, unit: "MW", onChange: v => { need = v; run(true); } });
    const form = H("div", { class: "cx-try", style: "display:block;margin:0" }, L.side.querySelector(".cxl-ctl")), t = H("table", { class: "cxl-table" }, form);
    const hd = H("tr", null, H("thead", null, t)), tb = H("tbody", null, t), gap = phone(L) ? "min(5px,5vw - 13px)" : "8px", pad = (y, i) => "padding:" + y + "px " + (i < 5 ? gap : 0) + " " + y + "px 0;vertical-align:middle;white-space:nowrap";      // from 320 px on
    ["Unit", "Energy", "Reserve", "Runs", "Holds", "Profit, $"].forEach((s, i) => H("th", { scope: "col", text: s, class: i > 2 ? "nr" : null, style: pad(4, i) + ";font-size:min(14px,2.5vw + 5px)" + (i === 5 ? ";white-space:normal" : "") }, hd));
    const rows = Array.from({ length: N }, (_, i) => {
      const tr = H("tr", null, tb), id = String(i + 1), cell = i => H("td", { class: "nr", style: pad(1, i) }, tr); H("th", { scope: "row", text: id, style: pad(1, 0) }, tr);
      return { id, b: field(H("td", { style: pad(1, 1) }, tr), "Energy offer of unit " + id + ", $/MWh"), r: field(H("td", { style: pad(1, 2) }, tr), "Reserve offer of unit " + id + ", $/MW"), out: [cell(3), cell(4), cell(5)] };
    });
    form.addEventListener("keydown", e => { if (e.key !== "Enter") return; e.preventDefault(); go(); if (inClass()) e.target.blur(); });
    L.button("Clear the market", go, true); L.button("Start again", start);
    L.goals([["wind", "Require 110 MW instead of 50. Who backs down, and what sets the reserve price?"],
      ["low", "At 110 MW, let unit 1 ask less than the others. What does it hold, and what does it earn?"],
      ["stop", "Clear again until the others ask almost nothing. Where does the reserve price stop?"],
      ["storm", "Require 210 MW. Why does the energy price rise as well?"]]);

    // the price in words, then what it means for the reader's own unit, or for a class with several offers
    function words() {
      const { r, offers } = now, mine = typed(), base = r.units.slice(0, N), l = r.last, i = r.units.findIndex(u => u.id === l.id), who = l.id.length > 1 ? l.id : "Unit " + l.id;
      const price = l.margin < 0.005 ? who + " has room to spare: it holds " + mw(r.units[i].R) + " MW along with " + mw(r.units[i].P) + " MW of output and gives up nothing. " + (l.ask ? "Its ask of " + two(l.ask) + " is the reserve price." : "The reserve price is 0.")
        : "Base holds " + mw(r.held) + " MW and produces " + mw(sum(base, u => u.P)) + ". " + (r.lam === PEAK.b ? "Mid is full, and Peaker runs. " : "Mid produces the rest. ") + "Reserve price: the last ask, " + two(l.ask) + ", plus the margin given up on energy, " + two(l.margin) + ".";
      const alone = Math.max(0, r.lam - COST) * UNIT, holders = base.filter(u => u.R > EPS);
      if (mine.length === 1) {
        const k = +mine[0].id - 1, u = base[k], more = u.profit - alone, me = " Unit " + u.id;
        if (u.P < EPS) return [price + me + " asks " + two(offers[k].b) + " for energy and produces none. It earns $" + usd(u.profit) + "; at its cost it would earn at least $" + usd(alone) + ".", "no"];
        if (u.R < EPS) return [price + me + (r.held > EPS ? " holds nothing, because others ask less. It earns $" : " produces 50 MW and earns $") + usd(u.profit) + "."];
        return [price + me + " holds " + mw(u.R) + " MW and earns $" + usd(u.profit) + (Math.abs(more) < 0.5 ? ", as with energy alone." : more > 0 ? ", $" + usd(more) + " more than with energy alone." : ", $" + usd(-more) + " less than with energy alone."), more < -0.5 ? "no" : ""];
      }
      if (mine.length > 1 && holders.length && holders.length < N) {
        const g = holders.map(u => u.profit), lo = Math.min(...g), hi = Math.max(...g);
        return [price + " " + (holders.length > 1 ? "Units " : "Unit ") + list(holders.map(u => u.id)) + (holders.length > 1 ? " back down and earn $" : " backs down and earns $") + usd(lo) + (hi - lo > 0.5 ? " to $" + usd(hi) : "") + "."];
      }
      return [price];
    }
    function paint() {
      const { r, offers } = now, mine = typed(), high = Math.max(r.lam, ...r.units.map((u, i) => u.R > EPS ? offers[i].c + r.rho : 0));
      plane.y[1] = 112 + 30 * Math.max(0, Math.ceil((high - 104) / 30)); plane.render();
      rows.forEach((x, i) => {
        const u = r.units[i], dim = mine.length && !mine.includes(x) ? " dim" : ""; x.b.placeholder = short(COST); x.r.placeholder = short(sim);
        [u.P, u.R, Math.round(u.profit)].forEach((v, k) => { x.out[k].textContent = k < 2 ? mw(v) : num(v); x.out[k].className = "nr" + (k === 2 && v < 0 ? " bad" : dim); });
      });
      L.read("lam", two(r.lam)); L.read("rho", two(r.rho)); L.read("pays", num(Math.round(r.pays))); L.read("cost", num(Math.round(r.cost))); L.say(...words());
      plane.aria("Capacity of the eight units of Base, of Mid and of Peaker, divided into energy and reserve. Energy price " + two(r.lam) + ", reserve price " + two(r.rho) + ". " + r.units.filter(u => u.P + u.R > EPS).map(u => (u.id.length > 1 ? u.id : "Unit " + u.id) + " produces " + mw(u.P) + " and holds " + mw(u.R) + " MW").join(", ") + ".");
      const kept = log.length > 5 ? [log[0]].concat(log.slice(-4)) : log, small = phone(L), n = (t, cls) => ({ t, nr: true, cls });
      table.set({ head: small ? ["MW", "Asks", "Energy", "Reserve", "Load pays, $"] : ["Required, MW", "Base asks for reserve", "Energy price", "Reserve price", "Load pays, $"],
        rows: kept.map((g, i) => [String(g.need), n(g.asks), n(two(g.lam)), n(two(g.rho), i === kept.length - 1 ? "on" : ""), n(num(Math.round(g.pays)))]) });
      if (need === 110 && r.held > EPS) L.win("wind");
      if (mine.length === 1 && r.held > EPS && offers[+mine[0].id - 1].r < sim && r.units[+mine[0].id - 1].profit > (r.lam - COST) * UNIT + 0.5) L.win("low");
      if (r.held > EPS && sim < 0.5 && r.last.ask < 0.5 && r.last.margin > 0) L.win("stop");
      if (r.lam === PEAK.b && need === NEEDS[1]) L.win("storm");
    }
    // live: the requirement moves and the offers stay; its row in the table is replaced until the next clearing
    function run(live) {
      const o = offers(), r = clear(o, LOAD, need), asks = o.slice(0, N).map(x => x.r), lo = Math.min(...asks), hi = Math.max(...asks);
      const row = { need, live, asks: lo === hi ? (phone(L) ? "" : "all\u00a0") + two(lo) : phone(L) ? short(lo) + "\u2013" + short(hi) : two(lo) + " to " + two(hi), lam: r.lam, rho: r.rho, pays: r.pays }, was = log[log.length - 1];
      now = { offers: o, r };
      if (was && (was.live || ["need", "asks", "lam", "rho", "pays"].every(k => was[k] === row[k]))) log.pop(); log.push(row); paint();
    }
    function go() { if (now.r.held > EPS) sim = half(sim); run(false); }
    function start() { need = 50; sim = FIRST; log = []; slide.set(need); rows.forEach(x => { x.b.value = x.r.value = ""; }); run(false); }
    start();
    L.demo(st => {
      const play = (mw, energy, reserve, times) => { start(); need = mw; slide.set(mw); energy.forEach((v, i) => { rows[i].b.value = v; }); reserve.forEach((v, i) => { rows[i].r.value = v; }); run(true); for (let k = 0; k < times; k++) go(); return true; };
      if (st === "start") { start(); return true; }
      if (st === "mid") return play(110, [], [0], 1);
      if (st === "wind") return play(110, [], [], 0);
      if (st === "high") return play(110, [], [40], 0);
      if (st === "stop") return play(110, [], [], 7);
      if (st === "storm") return play(210, [], [], 7);
      if (st === "wrong") return play(110, [45], [0], 1);
      if (st === "class") return play(110, [10, 10, 12, 10, 25, 10, 10, 0], [0, 30, 5, 29.5, 10, 40, 30, 12], 0);
    });
  });
})();
