/* 22-wind-solar-storage.js — the lab of the session on wind, solar and storage: what the next megawatt of a source is worth.
   Two pictures: who sets the price in the hours of the year, with the output of one megawatt drawn over it; below it the value
   of the next megawatt against the megawatts installed, and a line for its cost. The reader moves the capacity and the cost.
   Toy system: Base 700 MW at 10, Mid 400 MW at 40, a load of 1,000 MW, 2,000 sunny hours with 0.8 MW per megawatt, and a store
   that can charge through all sunny hours of a day. The value is a staircase; a store adds a step at 0.85 x 40 = 34 $/MWh.
   Island: the hourly year 2025. Base, Mid and Peaker are chosen anew at least cost for every capacity of the source, so their
   costs fix the number of hours at each price (session 21), and the rank of the residual load says which hours they are.
   Pure model (Node: _tests/courses/test_c1-22-wind-solar-storage.js): TOY, T, steps, toy, year. */
(function () {
  "use strict";
  const T = 8760, TOY = { D: 1000, base: 700, mid: 400, sunny: 2000, a: 0.8, eta: 0.85 }, MWH = TOY.sunny * TOY.a;
  const PRICE = [10000, 100, 40, 10, 0], EDGE = [10, 1000, 6000];          // shortage, Peaker, Mid, Base, the source itself; breakeven hours
  // the staircase of the toy system with a store of B MW: up to which capacity a step lasts, the sunny price on it, who sets it
  const steps = B => [{ to: (TOY.D - TOY.base) / TOY.a, p: 40, by: 2 }, { to: (TOY.D - TOY.base + B) / TOY.a, p: 40 * TOY.eta, by: 5 },
    { to: (TOY.D + B) / TOY.a, p: 10, by: 3 }, { to: Infinity, p: 0, by: 4 }].filter(s => B || s.by !== 5);
  // K MW installed: the step of the next megawatt, its value v in $ per year, the average price, and what all solar saves in $ per year
  function toy(K, B) {
    const s = steps(B), now = s.find(x => K < x.to); let from = 0, saved = 0;
    s.forEach(x => { saved += Math.max(0, Math.min(K, x.to) - from) * MWH * x.p; from = x.to; });
    return { v: MWH * now.p, p: now.p, by: now.by, earned: now.p, avg: (TOY.sunny * now.p + (T - TOY.sunny) * 40) / T, saved };
  }
  // the island: load D, output a of one megawatt, K MW installed. who: who sets the price in each hour; cost: of everything but the source.
  // Hours with the same residual load can stand on both sides of a border. The lower price then goes to the hour with more output: this is
  // the smallest value over all optimal prices, the value of the next megawatt.
  function year(D, a, K) {
    const r = D.map((d, t) => Math.round((d - K * a[t]) * 1e6) / 1e6), order = D.map((_, t) => t).sort((i, j) => r[j] - r[i] || a[i] - a[j]), who = new Array(T), hours = [0, 0, 0, 0, 0];
    let v = 0, sum = 0, cost = 0, out = 0;
    order.forEach((t, k) => {
      const w = r[t] <= 0 ? 4 : k < EDGE[0] ? 0 : k < EDGE[1] ? 1 : k < EDGE[2] ? 2 : 3, p = PRICE[w];
      who[t] = w; hours[w]++; v += a[t] * p; sum += p; out += a[t]; cost += p * Math.max(0, r[t]);      // strong duality: the load pays the cost
    });
    return { v, earned: v / out, avg: sum / T, cost, who, hours };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { TOY, T, steps, toy, year };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, fmt = CX.fmt;
  CX.lab("c1-22-wind-solar-storage", function (L, data) {
    const isl = data.island_2025.columns, mean = isl.solar.reduce((s, a) => s + a, 0) / T;
    const SRC = { solar: { name: "Solar", short: "solar", cls: "solar", a: isl.solar, F: 71 }, wind: { name: "Wind", short: "wind", cls: "wind", a: isl.wind, F: 138 }, even: { name: "The even source", short: "even source", cls: "s3", a: isl.solar.map(() => mean), F: 71 } };
    const WHO = [["shortage", "bad"], ["Peaker", "peak"], ["Mid", "mid"], ["Base", "base"], ["solar", "solar"], ["store", "bat"]], base0 = year(isl.load, isl.solar, 0).cost;
    let sys = "toy", src = "solar", n = 20, B = 0, F = { toy: 50, island: 71 }, S = null; const seen = {};
    const step = () => sys === "toy" ? 25 : 20, K = () => n * step(), cls = () => SRC[src].cls, isToy = () => sys === "toy";
    const usd = v => "$" + fmt(isToy() ? Math.round(v) : 1000 * Math.round(v / 1000)), cent = v => "$" + (isToy() ? v.toFixed(2).replace(".00", "") : Math.round(v));   // the island: thousands and whole dollars
    const at = k => isToy() ? toy(k, B) : year(isl.load, SRC[src].a, k);
    const grid = []; for (let k = 0; k <= 1200; k += k < 200 ? 20 : k < 600 ? 40 : 100) grid.push(k);
    const curve = s => SRC[s].curve || (SRC[s].curve = grid.map(k => [k, year(isl.load, SRC[s].a, k).v / 1000]));
    // the value against the capacity as a list of points, from 0 to k
    function path(k) {
      if (!isToy()) return curve(src).filter(p => p[0] < k).concat([[k, k === K() ? S.v / 1000 : curve(src)[grid.length - 1][1]]]);
      const r = []; let from = 0; steps(B).forEach(s => { if (from <= k) r.push([from, MWH * s.p / 1000], [Math.min(k, s.to), MWH * s.p / 1000]); from = s.to; }); return r;
    }

    // ---------------------------------------------------------------- who sets the price, and when the source produces
    const oa = { x: [0, T], y: [0, 100], ylabel: "Share of days, %", xlabel: "", max: 212, get ratio() { return L.stage.clientWidth > 480 ? 0.5 : isToy() ? 0.6 : 0.8; }, margin: { l: 58, r: 26, t: 8, b: 40 }, ticks: false, draw(P) {
      const inner = P.w - 84, items = (isToy() ? [[S.by, TOY.sunny], [2, T - TOY.sunny]] : S.hours.map((h, w) => [w, h])).reduce((r, [w, h]) => { const o = r.find(x => x[0] === w); if (o) o[1] += h; else if (h) r.push([w, h]); return r; }, []);
      items.push([-1, 0]); let x = 0, row = 0; const place = items.map(([w, h]) => { const t = w < 0 ? "output of 1 MW" : (w === 4 ? SRC[src].short : WHO[w][0]) + " " + fmt(h) + " h", size = 24 + 7.3 * t.length; if (x && x + size > inner) { x = 0; row++; } const q = { x, row, t, w, c: w === 4 ? cls() : w < 0 ? "ink" : WHO[w][1] }; x += size; return q; });
      const H = P.h - 48, top = 100 * H / (H - 21 * (row + 1) - 4), px = P.x[1] / inner, py = top / H; P.y = [0, top];
      place.forEach(q => { const y = top - (21 * q.row + 11) * py; if (q.w < 0) P.line([[q.x * px, y], [(q.x + 11) * px, y]], "ink"); else P.poly([[q.x * px, y - 5 * py], [(q.x + 11) * px, y - 5 * py], [(q.x + 11) * px, y + 5 * py], [q.x * px, y + 5 * py]], q.c + " solid"); P.text((q.x + 16) * px, y, q.t, { dy: 5 }); });
      const box = (a, b, lo, hi, c) => P.poly([[a, lo], [b, lo], [b, hi], [a, hi]], c + " solid");
      let line;
      if (isToy()) {
        [[0, TOY.sunny, WHO[S.by][1]], [TOY.sunny, T, "mid"]].forEach(([a, b, c]) => P.poly([[a, 0], [b, 0], [b, 100], [a, 100]], c)); line = [[0, 80], [TOY.sunny, 80], [TOY.sunny, 0], [T, 0]];
        P.text(TOY.sunny / 2, 0, P.small ? "sunny" : "sunny hours", { dy: 17, anchor: "middle", cls: "soft" }); P.text((T + TOY.sunny) / 2, 0, "dark hours", { dy: 17, anchor: "middle", cls: "soft" });
      } else {
        const c = Array.from({ length: 24 }, () => [0, 0, 0, 0, 0]), m = new Array(24).fill(0); S.who.forEach((w, t) => { c[t % 24][w]++; m[t % 24] += SRC[src].a[t]; });
        c.forEach((q, h) => { let lo = 0; [4, 3, 2, 1, 0].forEach(w => { const hi = lo + q[w] / 3.65; if (hi > lo) box(h + 0.04, h + 0.96, lo, hi, w === 4 ? cls() : WHO[w][1]); lo = hi; }); });
        line = m.map((s, h) => [h + 0.5, s / 3.65]); [0, 6, 12, 18, 24].forEach(h => P.text(h, 0, String(h), { dy: 17, anchor: h ? h === 24 ? "end" : "middle" : "start", cls: "soft" }));
      }
      P.line(line, "paper thick"); P.line(line, "ink");
      [0, 50, 100].forEach(v => P.text(0, v, String(v), { dx: -8, dy: 5, anchor: "end", cls: "soft" }));
    } };
    const hours = CX.Plane(L.stage, oa);

    // ---------------------------------------------------------------- the value of the next megawatt and its cost
    const worth = CX.Plane(L.stage, { x: [0, 1500], y: [0, 80], xlabel: "Installed, MW", ylabel: "Next MW, $1,000 per year", ratio: 0.72, max: 298, margin: { l: 58, r: 26, t: 10, b: 44 }, draw(P) {
      const f = F[sys], k = K(), all = path(P.x[1]), end = P.x[1];
      const pts = path(k).reduce((r, p) => { const q = r[r.length - 1]; if (q && (q[1] - f) * (p[1] - f) < 0) r.push([q[0] + (q[1] - f) / (q[1] - p[1]) * (p[0] - q[0]), f]); r.push(p); return r; }, []);
      const area = (g, c) => pts.length > 1 && P.poly(pts.map(p => [p[0], g(p[1], f)]).concat([[k, f], [0, f]]), c);
      area(Math.max, "good"); area(Math.min, "bad");
      if (!isToy()) Object.keys(SRC).forEach(s => { if (s === src || !SRC[s].curve) return; const c = SRC[s].curve, e = c[c.length - 4]; P.line(c, SRC[s].cls + " thin"); P.text(e[0], e[1], SRC[s].short, { dy: s === "wind" ? 17 : -7, anchor: "middle", cls: "soft" }); });
      P.line([[k, 0], [k, P.y[1]]], "soft thin"); P.line([[0, f], [end, f]], "ink dash"); P.line(all, cls() + " thick");
      const left = P.px(end) - P.px(k) < 72; P.text(left ? 0 : end, f, "cost " + f, { dx: left ? 4 : -4, dy: -7, anchor: left ? "start" : "end" });
      if (isToy()) { let from = 0; steps(B).forEach(s => { const to = Math.min(s.to, end), w = P.px(to) - P.px(from), t = { 40: "replaces Mid", 34: "fills the store", 10: "replaces Base", 0: "curtailed" }[s.p], u = 7.2 * t.length < w ? t : t.split(" ").pop(); if (7.2 * u.length < w) P.text((from + to) / 2, MWH * s.p / 1000, u, { dy: f > MWH * s.p / 1000 && f < MWH * s.p / 1000 + 8 ? 18 : -8, anchor: "middle" }); from = s.to; }); }
      P.dot(k, S.v / 1000, { r: 5, cls: cls() }); P.dot(k, f, { r: 8, cls: "ink" });
    } });
    let mode = null; worth.svg.addEventListener("pointerdown", () => { mode = null; }, true);      // a drag moves the cost line or the capacity, not both
    worth.drag({ at: () => [K(), F[sys]], step: [25, 1], set(x, y, key) {
      if (key) { if (Math.abs(y - F[sys]) > 1e-6) return setCost(y > F[sys] ? F[sys] + 1 : F[sys] - 1); return go(n + Math.sign(x - K())); }
      if (!mode) mode = Math.abs(worth.py(y) - worth.py(F[sys])) < 18 && Math.abs(worth.px(x) - worth.px(K())) > 18 ? "cost" : "size";
      if (mode === "cost") setCost(Math.round(y)); else go(Math.round(x / step()));
    } });

    // ---------------------------------------------------------------- what it means
    L.reads({ v: ["Value of the next megawatt", "solar"], f: ["Its cost", "ink"], e: "It earns per MWh", a: "Average price of the year", s: "Gain for the system, a year" }); const mark = L.side.querySelector(".sw.solar"), unpaid = document.createElement("span");
    unpaid.textContent = ", before the cost of the store"; L.side.querySelector(".cxl-read > div:last-child > dt").append(unpaid);      // it keeps its place while the store is 0: nothing moves under the pointer
    function sentence() {
      const f = F[sys] * 1000, k = K(), it = SRC[src].name, before = k ? at(k - step()).v : 0, by = { 2: "Mid", 3: "Base", 5: "the store" }[S.by];
      const plan = k && before > f && S.v < f, earned = cent(S.earned), avg = "$" + S.avg.toFixed(2);
      if (!k && S.v < f) return ["The first megawatt is already worth less than it costs. The least-cost plan has none.", "ok"];
      if (isToy()) {
        if (plan) return ["The last megawatt was worth " + usd(before) + " a year, and the next one is worth " + usd(S.v) + ". For every cost between the two this is the least-cost plan.", "ok"];
        if (Math.abs(TOY.a * k - TOY.D - B) < 1e-6) return ["Solar serves the whole load" + (B ? " and fills the store" : "") + " in the sunny hours. One more megawatt would be curtailed and saves nothing.", "no"];
        if (!S.p) return ["More solar is available than the load" + (B ? " and the store" : "") + " can take. The surplus is curtailed, the sunny price is zero, and one more megawatt saves nothing.", "no"];
        const why = "In the sunny hours " + by + " sets the price, " + usd(S.p) + ". ";
        return S.v > f ? [why + "The next megawatt is worth more than it costs, so the least-cost plan has more solar.", ""] : [why + "The next megawatt is worth less than it costs, and so were the last ones: there is too much solar.", "no"];
      }
      if (plan) return ["The value falls below the cost between " + fmt(k - step()) + " and " + fmt(k) + " MW. The least-cost plan has that much of this source.", "ok"];
      if (src === "even") return ["The even source has the same output in all hours and earns the average price, " + avg + ", however much is built.", ""];
      if (S.v > f) return [it + " earns " + earned + " for each megawatt-hour, and the average price is " + avg + ". The next megawatt is worth more than it costs.", ""];
      return [it + " earns " + earned + " for each megawatt-hour, and the average price is " + avg + ". " + (S.earned < S.avg ? "The expensive hours have moved to times when it produces little." : "The next megawatt is worth less than it costs."), "no"];
    }
    function paint() {
      const k = K(); S = at(k); mark.className = "sw " + cls(); unpaid.hidden = !isToy(); unpaid.style.visibility = B ? "" : "hidden"; const saved = (isToy() ? S.saved : base0 - S.cost) - k * F[sys] * 1000;
      L.read("v", usd(S.v), S.v >= F[sys] * 1000 ? "ok" : "no"); L.read("f", usd(F[sys] * 1000)); L.read("e", cent(S.earned)); L.read("a", "$" + S.avg.toFixed(2)); L.read("s", (saved < 0 ? "\u2212" : "") + "$" + Math.abs(saved / 1e6).toFixed(2) + " million");
      const s = sentence(); L.say(s[0], s[1]);
      if (isToy() && s[1] === "ok" && k) { if (F.toy === 50 && !B) L.win("a"); if (F.toy <= 25 && F.toy > 16 && !B) L.win("b"); if (F.toy === 50 && k === 500) L.win("c"); }
      if (!isToy() && k >= 1000) { seen[src] = 1; if (seen.solar && seen.wind && seen.even) L.win("d"); }
      oa.xlabel = isToy() ? "" : "Hour of the day"; oa.ylabel = isToy() ? "Output, %" : "Share of days, %"; hours.x = [0, isToy() ? T : 24]; worth.x = [0, isToy() ? 1500 : 1200]; worth.y = [0, isToy() ? 80 : 200];
      hours.aria(isToy() ? "Sunny hours: " + ["", "", "Mid", "Base", "solar", "the store"][S.by] + " sets the price, $" + S.p + ". Dark hours: Mid sets the price, $40." : "Who sets the price in each hour of the day: shortage " + S.hours[0] + ", Peaker " + S.hours[1] + ", Mid " + S.hours[2] + ", Base " + S.hours[3] + ", the source itself " + S.hours[4] + " hours of the year.");
      worth.aria("Value of the next megawatt after " + fmt(k) + " MW: " + usd(S.v) + " a year, cost " + usd(F[sys] * 1000) + ". Left and right arrow keys change the capacity, up and down the cost.");
      hours.render(); worth.render();
    }

    // ---------------------------------------------------------------- controls
    const which = L.choice("System", [["toy", "Toy system"], ["island", "The island, 2025"]], v => { change(v, "solar"); paint(); });
    const source = L.choice("Source", [["solar", "Solar"], ["wind", "Wind"], ["even", "Even output"]], v => { change("island", v); paint(); });
    const size = L.slider({ label: "Installed", min: 0, max: 60, step: 1, value: n, fmt: i => fmt(i * step()) + " MW", onChange: go });
    const tag = v => "$" + fmt(v * 1000) + " a year", costs = { toy: L.slider({ label: "Cost of a megawatt", min: 10, max: 70, step: 1, value: 50, fmt: tag, onChange: setCost }), island: L.slider({ label: "Cost of a megawatt", min: 10, max: 180, step: 1, value: 71, fmt: tag, onChange: setCost }) };
    const store = L.slider({ label: "Store", min: 0, max: 200, step: 20, value: 0, unit: "MW", onChange: v => { B = v; paint(); } }), pick = L.side.querySelectorAll("fieldset")[1];
    function go(i) { n = LX.clamp(i, isToy() ? 0 : 1, 60); size.set(n); paint(); }
    function setCost(v) {                                                                     // a cost of exactly 64 or 16 would tie: skipped
      const old = F[sys]; let c = LX.clamp(v, 10, isToy() ? 70 : 180); if (isToy() && (c === 64 || c === 16)) c += c >= old ? 1 : -1;
      F[sys] = c; costs[sys].set(c); paint();
    }
    function change(to, s) {
      if (sys !== to) n = to === "toy" ? 20 : 5; sys = to; src = s; F.island = SRC[s].F; costs.island.set(F.island); size.set(n);
      which.set(to, true); source.set(s, true); if (!isToy()) curve(s); pick.hidden = isToy(); store.el.hidden = !isToy(); costs.toy.el.hidden = !isToy(); costs.island.el.hidden = isToy();
    }
    L.goals([["a", "Toy system: which is the last megawatt worth its $50,000?"], ["b", "Cut the cost to $20,000. How much more solar is in the plan?"],
      ["c", "Back to $50,000: add a store until the plan has 500 MW of solar."], ["d", "The island: build 1,000 MW of each source. Which one keeps its value?"]]);
    change("toy", "solar"); paint();
    L.demo(st => {
      const put = (to, s, i, f, b) => { change(to, s); n = i; size.set(i); F[to] = f; costs[to].set(f); B = b; store.set(b); paint(); return true; };
      return st === "mid" || st === "start" ? put("toy", "solar", 20, 50, 0) : st === "plan" ? put("toy", "solar", 15, 50, 0) : st === "store" ? put("toy", "solar", 20, 50, 100) : st === "zero" ? put("toy", "solar", 55, 20, 0)
        : st === "island" ? put("island", "solar", 5, 71, 0) : st === "noon" ? put("island", "solar", 50, 71, 0) : st === "wind" ? put("island", "wind", 50, 138, 0) : st === "even" ? put("island", "even", 50, 71, 0) : null;
    });
  });
})();
