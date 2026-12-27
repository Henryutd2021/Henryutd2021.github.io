/* 14-markets.js — the two labs of the market session, on one model: the auction of one hour with block offers and block bids.
   "c1-14-markets": eight units of Base with separate owners. A class types eight offers, a reader alone types one; a blank field is a
   simulated owner. The same offers are cleared at a uniform price or paid as bid, and a table keeps what the load paid.
   "c1-14-markets-owner": one owner of all 400 MW moves the corner of its offer against the demand that the others leave.
   Clearing price: the lowest price at which the offers up to it cover the bids above it. Equal offers: in the order of a fixed list
   (Base, Mid, Peaker), which is the order of their costs, and in proportion to size within Base. Pure model (Node: _tests/courses/test_c1-14-markets.js): clear, fleet, learn, alone, left, BIDS. */
(function () {
  "use strict";
  const BIDS = [{ v: 10000, d: 500 }, { v: 60, d: 150 }, { v: 30, d: 100 }], COST = 10, UNIT = 50, N = 8, ALL = N * UNIT;
  const MID = { id: "Mid", b: 40, q: 300, c: 40 }, PEAK = { id: "Peaker", b: 100, q: 200, c: 100 };
  const sum = (a, f) => a.reduce((s, x) => s + f(x), 0), cents = v => Math.round(v * 100) / 100;
  // offers {id, b: price asked, q: MW, c: cost}; bids {v: price bid, d: MW}
  function clear(offers, bids) {
    bids = (bids || BIDS).slice().sort((a, b) => b.v - a.v);
    const upTo = l => sum(offers, o => o.b <= l ? o.q : 0), above = l => sum(bids, b => b.v > l ? b.d : 0);
    const price = [0].concat(offers.map(o => o.b), bids.map(b => b.v)).sort((a, b) => a - b).find(l => upTo(l) >= above(l));
    const q = Math.min(upTo(price), sum(bids, b => b.v >= price ? b.d : 0)), sold = {}, tied = offers.filter(o => o.b === price);
    offers.forEach(o => { sold[o.id] = o.b < price ? o.q : 0; });
    let left = q - sum(offers, o => sold[o.id]), rest = q, value = 0;
    [...new Set(tied.map(o => o.c))].sort((a, b) => a - b).forEach(c => {
      const same = tied.filter(o => o.c === c), all = sum(same, o => o.q), take = Math.min(left, all);
      same.forEach(o => { sold[o.id] = all ? take * o.q / all : 0; }); left -= take;
    });
    bids.forEach(b => { const t = Math.min(b.d, rest); value += b.v * t; rest -= t; });
    const cost = sum(offers, o => sold[o.id] * o.c), top = Math.max(...offers.filter(o => sold[o.id] > 0).map(o => o.b));
    return { price, q, sold, cost, value, top, uniform: q * price, asBid: sum(offers, o => sold[o.id] * o.b), welfare: value - cost };
  }
  // eight units of Base with these offers, and the others at cost
  const fleet = asks => Array.from({ length: N }, (_, i) => ({ id: String(i + 1), b: asks[i], q: UNIT, c: COST })).concat(MID, PEAK);
  // pay-as-bid: a simulated owner moves halfway to the highest accepted offer (in whole cents)
  const learn = (b, top) => Math.round((Math.round(b * 100) + Math.round(top * 100)) / 2) / 100;
  // one owner offers q MW of Base at b; the others at cost
  const alone = (b, q) => { const r = clear([{ id: "own", b, q, c: COST }, MID, PEAK]); r.profit = (r.price - COST) * r.sold.own; return r; };
  // what the others leave: at each step of the price, from how many MW to how many MW
  const left = () => [100, 60, 40, 30].map(l => {
    const others = f => sum([MID, PEAK], o => f(o.b) ? o.q : 0), want = f => sum(BIDS, b => f(b.v) ? b.d : 0);
    return { price: l, from: want(v => v > l) - others(b => b <= l), to: want(v => v >= l) - others(b => b < l) };
  });
  // what a typed offer counts as: a price from 0 to 200 in whole cents; null when the field is blank or holds no number
  const counts = text => { const v = parseFloat(text); return isFinite(v) ? cents(Math.min(Math.max(v, 0), 200)) : null; };
  if (typeof module !== "undefined" && module.exports) module.exports = { clear, fleet, learn, alone, left, counts, BIDS };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, H = LX.H, TOP = 112, AT_COST = clear(fleet(Array(N).fill(COST)));
  const usd = v => { v = cents(v); return Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 }); };
  const num = v => (cents(v) < 0 ? "\u2212" : "") + usd(v), two = v => v.toFixed(2);
  const box = (x0, x1, y0, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  const inClass = () => document.body.classList.contains("cx-present"), phone = L => L.stage.clientWidth < 480;
  // a field for an offer; read(): the price that counts, or null when it is blank; a field that is left shows the price that counts
  function field(host, label, width) {
    const i = H("input", { type: "number", min: 0, max: 200, step: "any", inputmode: "decimal", autocomplete: "off", "aria-label": label, style: "width:" + width + ";min-height:" + (matchMedia("(pointer: coarse)").matches ? 38 : 28) + "px" }, host);
    i.read = () => counts(i.value);
    i.addEventListener("change", () => { const v = i.read(); if (v != null && parseFloat(i.value) !== v) i.value = two(v); });
    return i;
  }

  // ---------------------------------------------------------------- eight owners
  CX.lab("c1-14-markets", function (L) {
    let rule = "uniform", sim = COST, last = null, log = [], seen = new Set();
    const offers = () => fleet(rows.map(r => { const v = r.ask.read(); return v == null ? sim : v; }));
    const typed = () => rows.filter(r => r.ask.read() != null), paid = (o, r) => rule === "bid" ? o.b : r.price;

    const plane = CX.Plane(L.stage, {
      x: [0, 900], y: [0, TOP], xlabel: "Quantity, MW", ylabel: "Offer or bid, $/MWh", get ratio() { return phone(L) ? 0.86 : 0.52; },
      draw(P) {
        const r = last && last.r, own = typed().map(t => t.id); let x = 0, free = 0;
        (last ? last.offers : offers()).slice().sort((a, b) => a.b - b.b || a.c - b.c || a.id.localeCompare(b.id)).forEach(o => {
          const cls = o.id === "Mid" ? "mid" : o.id === "Peaker" ? "peak" : "base", s = r ? r.sold[o.id] : 0, y = Math.min(o.b, TOP);
          if (s > 0) {
            const p = paid(o, r);
            P.poly(box(x, x + s, 0, Math.min(p, o.c)), cls);
            if (p !== o.c) P.poly(box(x, x + s, Math.min(p, o.c), Math.max(p, o.c)), p > o.c ? "cx" : "bad");
          }
          P.line([[x, 0], [x, y], [x + o.q, y], [x + o.q, 0]], cls + (r && !s ? " thin dash" : ""));
          if (cls === "base") P.text(x + UNIT / 2, y, o.id, { anchor: "middle", dy: P.py(0) - P.py(y) > 20 ? 16 : -5, cls: own.includes(o.id) ? "ink b" : "soft" });
          else P.text(x + o.q / 2, y, o.id, { anchor: "middle", dy: 18 });
          x += o.q; if (o.id === "Mid") free = x;
        });
        const d = [[0, TOP - 1]]; let q = 0; BIDS.forEach(b => { const y = Math.min(b.v, TOP - 1); d.push([q, y], [q += b.d, y]); }); P.line(d.concat([[q, 0]]), "ink");
        P.text(500, TOP - 1, "bids", { dx: 7, dy: 13 });
        if (!r) return;
        const y = rule === "bid" ? r.top : r.price;
        P.line([[0, y], [r.q, y]], rule === "bid" ? "cx thin dash" : "cx thick");
        P.text(Math.min(free, r.q), y, (P.small ? "" : rule === "bid" ? "highest accepted " : "price ") + two(y), { dx: -8, dy: y > 51 ? 17 : -7, anchor: "end" });   // over the block of Mid, where nothing else stands
      }
    });
    const table = L.table(); table.el.style.minHeight = "11.5rem"; L.side.querySelector(".cxl-say").style.minHeight = "4.2em";

    L.reads({ price: "Paid to a unit, $/MWh", pays: "Load pays, $", cost: "Production costs, $", rest: ["Producer surplus, $", "cx"] });
    const choice = L.choice("Round", [["uniform", "1. Uniform price"], ["bid", "2. Pay-as-bid"]], v => { rule = v; round(); });
    const form = H("div", { class: "cx-try", style: "display:block;margin:0" }, L.side.querySelector(".cxl-ctl")), t = H("table", { class: "cxl-table" }, form);
    const hd = H("tr", null, H("thead", null, t)), tb = H("tbody", null, t), mid = "padding:2px 10px 2px 0;vertical-align:middle";
    ["Unit", "Offer, $/MWh", "Runs, MW", "Profit, $"].forEach((s, i) => H("th", { scope: "col", text: s, class: i > 1 ? "nr" : null }, hd));
    const rows = Array.from({ length: N }, (_, i) => {
      const tr = H("tr", null, tb), id = String(i + 1); H("th", { scope: "row", text: id, style: mid }, tr);
      return { id, ask: field(H("td", { style: mid }, tr), "Offer of unit " + id + ", $/MWh", "6.4em"), runs: H("td", { class: "nr", style: mid }, tr), gain: H("td", { class: "nr", style: mid }, tr) };
    });
    form.addEventListener("keydown", e => { if (e.key !== "Enter") return; e.preventDefault(); go(); if (inClass()) e.target.blur(); });
    L.button("Clear the market", go, true); L.button("Start again", () => { choice.set("uniform", true); rule = "uniform"; start(); });
    L.goals([["same", "Round 1: find two offers that earn the same, and one that earns nothing."],
      ["wrong", "Round 2: let one unit ask 45. Which plant replaces it, and at what cost?"],
      ["gone", "Round 2: clear again and again. How much of the $12,000 saved is left?"]]);

    // what the result means: for the reader's own unit, or for a class with several offers (three lines at most: the controls keep their place)
    function words(r, mine) {
      const others = sim === COST ? "The simulated owners asked their cost and earned nothing. They will ask more." : "The simulated owners now ask " + two(sim) + ". Of the $12,000 saved, $" + usd(AT_COST.uniform - r.asBid) + " is left.";
      const more = r.cost - clear(fleet(Array(N).fill(COST)), [{ v: 1e4, d: r.q }]).cost, idle = rows.filter(x => !r.sold[x.id]).length;
      if (!mine.length) return rule === "bid" ? [others] : ["Every owner offers its cost, and each unit of Base earns $1,500. Type an offer for unit 1 and clear the market."];
      if (mine.length === 1) {
        const id = mine[0].id, b = mine[0].ask.read(), who = "Unit " + id, s = r.sold[id], gain = (rule === "bid" ? b - COST : r.price - COST) * s;
        if (!s) return [who + " asks " + two(b) + ", more than the highest accepted offer, and does not run. Mid replaces it, and production costs $" + usd(more) + " more.", "no"];
        if (rule === "bid") return [who + (b < COST ? " is paid less than its cost and loses $" + usd(gain) + ". " : b === COST ? " is paid its cost and earns nothing. " : " is paid its own offer and earns $" + usd(gain) + ". ") + others, b < COST ? "no" : ""];
        return [b === r.price ? who + " asks as much as Mid. Base goes first, so it runs and earns $" + usd(gain) + "." : who + " asks " + two(b) + " and is paid " + two(r.price) + ", like every accepted unit. It earns $" + usd(gain) + ", as with any other offer below " + r.price + "."];
      }
      const still = idle === N ? "No unit of Base runs." : idle > 1 ? idle + " units of Base are idle." : "One unit of Base is idle.", extra = more > 0.5 ? " Production costs $" + usd(more) + " more than needed." : "";
      if (rule === "bid") { const s = AT_COST.uniform - r.asBid; return [(idle ? still : "All eight units run.") + " The load pays $" + usd(s) + (s < 0 ? " more" : " less") + " than at a uniform price of 40." + extra]; }
      if (r.price > MID.b) return ["Two or more units ask more than 40, and the price rises to " + two(r.price) + ". " + (idle === N ? still : "No single unit could do this.") + extra, "no"];
      return idle ? ["One unit of Base asks more than 40 and does not run." + extra, "no"] : ["All eight units run, and each is paid " + two(r.price) + " whatever it asked. Production costs $" + usd(r.cost) + ", the least possible for " + r.q + " MW.", "ok"];
    }
    function paint() {
      const r = last && last.r, mine = typed(); plane.render();
      rows.forEach((x, i) => {
        const o = (last ? last.offers : offers())[i], s = r ? r.sold[x.id] : 0, g = r ? (paid(o, r) - COST) * s : 0, dim = mine.length && !mine.includes(x) ? " dim" : "";
        x.ask.placeholder = two(sim); x.runs.textContent = r ? num(s) : ""; x.gain.textContent = r ? num(g) : ""; x.runs.className = "nr" + dim; x.gain.className = "nr" + (g < 0 ? " bad" : dim);
      });
      const show = v => r ? num(v()) : "\u00a0";
      L.read("price", rule === "bid" ? "its own offer" : r ? two(r.price) : "\u00a0"); L.read("pays", show(() => last.pays)); L.read("cost", show(() => r.cost)); L.read("rest", show(() => last.pays - r.cost));
      if (r) L.say(...words(r, mine));
      else L.say(rule === "bid" ? "Round 2: every accepted unit is paid its own offer. Vote on the question below the lab, then enter the new offers." : "Round 1: every accepted unit is paid the clearing price. Enter the offers and clear the market.");
      plane.aria("Offers of all units and bids of the load as two staircases" + (r ? ". " + num(r.q) + " MW are accepted, and the load pays " + num(last.pays) + " dollars." : "."));
      const kept = log.length > 5 ? [log[0]].concat(log.slice(-4)) : log;
      table.set({ head: [phone(L) ? "Round" : "Payment rule", "Offers of Base", "Load pays, $", "Production costs, $"], rows: kept.map((g, i) => [(g.bid ? ["2", "Pay-as-bid"] : ["1", "Uniform price"])[phone(L) ? 0 : 1], { t: g.asks, nr: true }, { t: num(g.pays), nr: true, cls: i === kept.length - 1 ? "on" : "" }, { t: num(g.cost), nr: true }]) });
    }
    function go() {
      if (rule === "bid" && last) sim = learn(sim, last.r.top);
      const o = offers(), r = clear(o), asks = o.slice(0, N).map(x => x.b), lo = Math.min(...asks), hi = Math.max(...asks), pays = rule === "bid" ? r.asBid : r.uniform, mine = typed();
      last = { offers: o, r, pays }; log.push({ bid: rule === "bid", asks: lo === hi ? "all\u00a0" + two(lo) : two(lo) + "\u00a0to " + two(hi), pays, cost: r.cost });
      paint();
      if (rule === "uniform") mine.forEach(x => seen.add(r.sold[x.id] ? "runs " + x.ask.read() : "still"));
      if (seen.has("still") && seen.size > 2) L.win("same");
      if (rule === "bid" && mine.some(x => x.ask.read() > MID.b && !r.sold[x.id])) L.win("wrong");
      if (rule === "bid" && AT_COST.uniform - r.asBid < 1000) L.win("gone");
    }
    function round() { sim = COST; last = null; rows.forEach(x => { x.ask.value = ""; }); paint(); }
    function start() { log = []; round(); go(); }
    start();
    L.demo(st => {
      const play = (v, asks, times) => { choice.set("uniform", true); rule = "uniform"; start(); if (v === "bid") choice.set("bid"); asks.forEach((b, i) => { rows[i].ask.value = b; }); for (let k = 0; k < times; k++) go(); return true; };
      if (st === "start") return play("uniform", [], 0);
      if (st === "round2") return play("bid", [], 0);
      if (st === "mid") return play("bid", [39], 3);
      if (st === "still") return play("uniform", [45], 1);
      if (st === "class") return play("bid", [39.99, 39, 38.5, 35, 39.9, 41, 30, 39.5], 1);
      if (st === "high") return play("uniform", [59, 58, 25, 39, 10, 30, 39.99, 0], 1);
    });
  });

  // ---------------------------------------------------------------- one owner
  CX.lab("c1-14-markets-owner", function (L) {
    let b = 25, q = ALL, list = [], r;
    const steps = left(), stairs = [[steps[0].from, TOP]].concat(...steps.map(s => [[s.from, s.price], [s.to, s.price]]), [[steps[3].to, 0]]);
    const plane = CX.Plane(L.stage, {
      x: [0, 800], y: [0, TOP], xlabel: "Sold by the owner, MW", ylabel: "Price, $/MWh", get ratio() { return phone(L) ? 0.86 : inClass() && list.length > 4 ? 0.46 : 0.6; },
      draw(P) {
        const s = r.sold.own, set = r.price === b, y = Math.min(b, TOP - 2);
        if (s) { P.poly(box(0, s, 0, COST), "base"); P.poly(box(0, s, COST, r.price), "cx"); }
        P.line(stairs, "ink"); if (!P.small) P.text(475, 40, "residual demand", { dy: -8 });
        P.line([[0, y], [q, y], [q, TOP]], "base thick");
        if (s) { P.line([[0, r.price], [s, r.price]], "cx thick"); P.text(0, r.price, (set && !P.small ? "offer and price " : "price ") + two(r.price), { dx: 8, dy: -8 }); }
        if (!set) P.text(0, y, "offer " + two(b), { dx: 8, dy: y < 14 ? -8 : 18 });
        P.dot(q, y, { r: 8, cls: "ink" });
      }
    });
    const table = L.table();
    L.reads({ price: "Clearing price, $/MWh", sold: "Sold by the owner, MW", profit: ["Its profit, $", "cx"], pays: "Load pays, $", loss: "Welfare lost, $" });
    const cap = L.slider({ label: "Capacity offered", min: 200, max: ALL, step: UNIT, value: q, unit: "MW", onChange: v => { q = v; paint(); } });
    const line = H("div", { class: "cx-try", style: "margin:0" }); L.side.querySelector(".cxl-ctl").prepend(line); H("span", { text: "Offer, $/MWh" }, line);
    const ask = field(line, "Offer of the owner, $/MWh", "7em"); ask.value = two(b);
    ask.addEventListener("input", () => { const v = ask.read(); if (v != null) { b = v; paint(true); } });
    ask.addEventListener("change", () => { ask.value = two(b); });
    ask.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); keep(); ask.select(); } });
    L.button("Record this proposal", keep, true); L.button("Clear the list", () => { list = []; tell(); });
    L.goals([["bid", "Earn more than $17,000 while the bid at 60 is still served."],
      ["less", "Keep the offer at 10 and raise the price by offering less. Who sets the price now?"],
      ["best", "Find the best offer. How much of Base runs, and what does the load pay?"]]);

    function words() {
      const s = r.sold.own, still = num(ALL - s) + " MW of Base are idle.";
      if (!s) return ["Peaker offers 100 and is cheaper than the owner. The owner sells nothing.", "no"];
      if (b > MID.b && r.price === b) return [(b <= 60 ? "The owner sets the price. " : "The owner sets the price, and the bid at 60 is not served. ") + still];
      if (q === ALL) return ["Mid sets the price at 40. Every offer below 40 sells all 400 MW and earns $" + usd(r.profit) + "."];
      if (r.price === MID.b) return ["The owner offers exactly what the others leave between 40 and 60. This page takes the lowest price that clears the market, 40."];
      return [q > 200 ? "Less is offered, so the bid at 60 is served only in part and sets the price. " + still : "The firm load needs all 200 MW. Every price from 60 to 100 clears the market, and this page takes the lowest. " + still];
    }
    function tell() {
      const best = Math.max(...list.map(x => x.profit)); table.el.hidden = !list.length;
      table.set({ head: [phone(L) ? "No." : "Proposal", "Offer, $/MWh", phone(L) ? "MW" : "MW offered", "Price, $/MWh", "Profit, $", "Load pays, $"],
        rows: list.map((x, i) => [String(i + 1), { t: two(x.b), nr: true }, { t: num(x.q), nr: true }, { t: two(x.price), nr: true }, { t: num(x.profit), nr: true, cls: x.profit === best ? "on" : "" }, { t: num(x.pays), nr: true }]) });
      if (inClass()) { plane.render(); window.dispatchEvent(new Event("resize")); }      // a long list: the slide is fitted again
    }
    function keep() { list = list.concat({ b, q, price: r.price, profit: r.profit, pays: r.uniform }).slice(-8); tell(); }
    function paint(typing) {
      r = alone(b, q); if (!typing) ask.value = two(b); plane.render();
      L.read("price", two(r.price)); L.read("sold", num(r.sold.own)); L.read("profit", num(r.profit)); L.read("pays", num(r.uniform)); L.read("loss", num(AT_COST.welfare - r.welfare)); L.say(...words());
      plane.aria("The offer of the owner, " + q + " MW at " + two(b) + " dollars, against the demand that the others leave. It sells " + num(r.sold.own) + " MW at " + two(r.price) + ". Arrow keys move the corner of the offer.");
      if (r.profit > 17000 && r.sold.own >= 350) L.win("bid");
      if (b <= COST && r.price > MID.b) L.win("less");
      if (r.profit >= 17800) L.win("best");
    }
    // the corner of the offer: up and down is the price; left and right, near the corner only, is the capacity
    plane.drag({ at: () => [q, Math.min(b, 110)], step: [UNIT, 1], set: (x, y, key) => { if (key || x > 170) { q = LX.clamp(Math.round(x / UNIT) * UNIT, 200, ALL); cap.set(q, true); } b = key ? cents(y) : Math.round(y); paint(); } });
    r = alone(b, q); tell(); paint();
    L.demo(st => {
      const put = (o, c) => { b = o; q = c; cap.set(q, true); paint(); return true; };
      if (st === "start") { list = []; tell(); return put(25, ALL); }
      if (st === "mid") { list = []; [[25, ALL], [59, ALL], [101, ALL], [99, ALL]].forEach(p => { put(...p); keep(); }); return put(59.99, ALL); }
      if (st === "less") return put(10, 300);
      if (st === "best") return put(99.99, ALL);
      if (st === "nothing") return put(150, ALL);
    });
  });
})();
