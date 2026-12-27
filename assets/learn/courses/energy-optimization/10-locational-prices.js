/* 10-locational-prices.js: the lab of the session on prices that differ by location. The triangle of session 9: plant 1 at bus 1
   (10 $/MWh), plant 2 at bus 2 (the reader sets its offer), 400 MW each, 300 MW of load at bus 3, a limit on line 1-3.
   Every price is measured as the page defines it: one more megawatt of load at the bus, solved again. The price chart keeps the
   limits the reader has tried and holds a marker for a prediction; the bars split the payment of the load.
   Pure model (Node: _tests/courses/test_c1-10-locational-prices.js): flows, least, probe, state. */
(function () {
  "use strict";
  const LINES = [[0, 1], [0, 2], [1, 2]], CAP = 400, LOAD = 300, OFFER1 = 10;
  // flows of balanced injections on three equal lines, bus 3 as the reference bus
  const flows = p => [(p[0] - p[1]) / 3, (2 * p[0] + p[1]) / 3, (p[0] + 2 * p[1]) / 3];
  // least cost for the offers c, the loads D at the three buses and the limit of line 1-3; null if no dispatch serves the loads
  function least(c, D, limit) {
    const T = D[0] + D[1] + D[2], shift = 2 * D[0] + D[1] - T;              // flow on line 1-3 = (P1 - shift) / 3
    const lo = Math.max(0, T - CAP, shift - 3 * limit), hi = Math.min(CAP, T, shift + 3 * limit);
    if (hi < lo - 1e-9) return null;
    const p1 = c[0] <= c[1] ? hi : lo, P = [p1, T - p1];
    return { P, cost: c[0] * P[0] + c[1] * P[1], f: flows([P[0] - D[0], P[1] - D[1]]) };
  }
  // what changes with one more megawatt: of load at bus 1, 2 or 3 (k = 0, 1, 2), or of the limit (k = 3)
  function probe(c, limit, k) {
    const D = [0, 0, LOAD], a = least(c, D, limit), E = D.map((d, n) => d + (n === k ? 1 : 0)), b = least(c, E, limit + (k === 3 ? 1 : 0));
    return { dP: b.P.map((v, i) => v - a.P[i]), df: b.f.map((v, i) => v - a.f[i]), cost: b.cost - a.cost };
  }
  function state(c, limit) {
    const a = least(c, [0, 0, LOAD], limit), price = [0, 1, 2].map(k => probe(c, limit, k).cost), mu = 0 - probe(c, limit, 3).cost;
    const pays = price[2] * LOAD, gets = a.P.map((v, i) => v * price[i]);
    return { P: a.P, f: a.f, cost: a.cost, price, mu, pays, gets, rent: pays - gets[0] - gets[1], full: Math.abs(a.f[1] - limit) < 1e-9 };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { LINES, CAP, LOAD, OFFER1, flows, least, probe, state };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, FREE = flows([LOAD, 0])[1], COLOR = ["s1", "s4", "ink"];   // FREE: line 1-3 without a limit
  CX.lab("c1-10-locational-prices", function (L) {
    const o = { limit: 150, offer: 30, ask: -1, mark: 120, marked: false, seen: { 150: 1 }, past: false };
    const c = () => [OFFER1, o.offer], usd = v => "$" + Math.round(v).toLocaleString("en-US"), mw = v => (Math.abs(v) < 0.05 ? "0" : CX.fmt(Math.round(v * 10) / 10));
    const box = LX.H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px 24px;align-items:start" }, L.stage);
    const part = more => LX.H("div", { style: "min-width:0;" + (more || "") }, box), one = part(), two = part(), three = part("grid-column:1/-1");
    let s, d;   // the state now, and the change for one more megawatt (null: none asked for)

    // ---------------------------------------------------------------- the triangle, with prices, outputs and flows
    const AT = [[25, 23], [50, 52], [75, 23]];
    const net = CX.Plane(one, {
      x: [0, 100], y: [0, 72], equal: true, ticks: false, margin: { l: 4, r: 4, t: 4, b: 4 },
      draw(P) {
        const u = 1 / (P.px(1) - P.px(0));   // data units per pixel
        const put = (x, y, before, change, after, a) => {   // a number, its change in the accent color, a unit
          const t = P.text(x, y, before, a); if (!change) return void (t.textContent += after);
          LX.S("tspan", { style: "fill:var(--cx-ink);font-weight:600" }, t).textContent = (change > 0 ? " + " : " \u2212 ") + mw(Math.abs(change)); LX.S("tspan", null, t).textContent = after;
        };
        LINES.forEach((l, k) => {
          const f = s.f[k], col = k === 1 && s.full ? "warn" : "cx", none = Math.abs(f) < 0.05, a = AT[l[0]], b = AT[l[1]];
          const e = P.line([a, b], none ? "soft" : col), w = 1.5 + Math.abs(f) / 40; if (e) e.style.strokeWidth = w.toFixed(1);
          if (none) return;
          const g = f > 0 ? 1 : -1, v = [g * (b[0] - a[0]), g * (b[1] - a[1])], n = Math.hypot(v[0], v[1]), h = (9 + w * 1.6) * u, q = [v[0] / n * h, v[1] / n * h];
          const m = [(a[0] + b[0]) / 2 + q[0] / 2, (a[1] + b[1]) / 2 + q[1] / 2];   // an arrowhead at the middle, in the direction of the power
          P.poly([m, [m[0] - q[0] - q[1] * 0.55, m[1] - q[1] + q[0] * 0.55], [m[0] - q[0] + q[1] * 0.55, m[1] - q[1] - q[0] * 0.55]], col + " solid");
        });
        const df = d ? d.df.map(v => Math.round(v * 10) / 10) : [0, 0, 0], dP = d ? d.dP : [0, 0];
        put(37.5, 37.5, mw(s.f[0]), df[0], " MW", { dx: -12, anchor: "end" }); put(62.5, 37.5, mw(s.f[2]), df[2], " MW", { dx: 12 });
        put(50, 23, mw(s.f[1]), df[1], (s.full && !df[1] ? " MW, full" : " MW"), { dy: -14, anchor: "middle" });
        const bus = (n, r, name, q, dq) => {
          P.dot(AT[n][0], AT[n][1], { r, cls: COLOR[n] }); const up = n === 1, y = up ? [-38, -19] : [31, 50];
          P.text(AT[n][0], AT[n][1], "Bus " + (n + 1) + ": " + usd(s.price[n]) + "/MWh", { dy: y[0], anchor: "middle" }).style.fontWeight = 600;
          put(AT[n][0], AT[n][1], name + " " + mw(q), dq, " MW", { dy: y[1], anchor: "middle" });
        };
        bus(0, 6 + s.P[0] / 50, "plant 1:", s.P[0], dP[0]); bus(1, 6 + s.P[1] / 50, "plant 2:", s.P[1], dP[1]); bus(2, 12, "load:", LOAD, o.ask === 2 ? 1 : 0);
      }
    });

    // ---------------------------------------------------------------- prices at the limits tried so far, and the prediction
    const chart = CX.Plane(two, {
      x: [100, 260], y: [0, 120], xlabel: "Limit of line 1-3, MW", ylabel: "Price, $/MWh", ratio: 0.8, max: 330, margin: { l: 58, r: 60, t: 8, b: 46 },
      draw(P) {
        P.line([[o.mark, 0], [o.mark, 120]], "cx dash"); P.dot(o.mark, 0, { r: 8, cls: "cx" });
        P.text(o.mark, 112, "your prediction", { dx: o.mark > 180 ? -8 : 8, dy: 4, anchor: o.mark > 180 ? "end" : "start", cls: "cx" });
        P.line([[o.limit, 0], [o.limit, 104]], "soft thin");
        const at = Object.keys(o.seen).map(Number).sort((a, b) => a - b), wide = [7, 4.4, 1.8];   // equal prices lie on top of each other: three widths
        [2, 1, 0].forEach(n => at.forEach((x, i) => {
          const y = state(c(), x).price[n], z = at[i + 1];
          if (z === x + 10) { const e = P.line([[x, y], [z, state(c(), z).price[n]]], COLOR[n]); if (e) e.style.strokeWidth = wide[2 - n]; }
          else if (at[i - 1] !== x - 10 && x !== o.limit) P.dot(x, y, { r: 3 + n, cls: COLOR[n] });
        }));
        if (s.full) [2, 1, 0].forEach(n => { P.dot(266, s.price[n], { r: 4, cls: COLOR[n] }); P.text(266, s.price[n], "bus " + (n + 1), { dx: 9, dy: 5 }); });   // the key, at the height of the price
        else P.text(o.limit, s.price[0], "all three buses", { dy: -13, anchor: "middle" });
        [2, 1, 0].forEach(n => P.dot(o.limit, s.price[n], { r: 5 + (s.full ? 1 : 1.6 * n), cls: COLOR[n] }));
      }
    });

    // ---------------------------------------------------------------- the payment of the load and where it goes
    const bars = CX.Plane(three, {
      x: [0, 33000], y: [0, 4], ticks: false, ratio: 1, max: 116, margin: { l: 122, r: 70, t: 4, b: 4 },
      draw(P) {
        const rows = [["Load pays", 0, s.pays, "ink"], ["Plant 1 receives", 0, s.gets[0], "s1"], ["Plant 2 receives", s.gets[0], s.gets[1], "s4"], ["Congestion rent", s.gets[0] + s.gets[1], s.rent, "warn"]];
        rows.forEach((r, i) => {
          const y = 3.5 - i;
          if (r[2] > 1) P.poly([[r[1], y - 0.33], [r[1] + r[2], y - 0.33], [r[1] + r[2], y + 0.33], [r[1], y + 0.33]], r[3] + " solid");
          P.text(0, y, r[0], { dx: -10, dy: 5, anchor: "end" }); P.text(33000, y, usd(r[2]), { dx: 64, dy: 5, anchor: "end" });
        });
      }
    });

    L.reads({ mu: "Shadow price of the limit, $ per MW per hour", diff: "Price difference across line 1-3, $/MWh", rent: ["Shadow price times limit, $ per hour", "warn"] });
    function words() {
      const k = o.ask, gain = o.offer - OFFER1, one = "One more megawatt ";
      if (k === 3) return s.full ? one + "of the limit: 3 MW move from plant 2 to plant 1, and each saves $" + gain + ". The cost falls by $" + s.mu + " per hour." : one + "of the limit changes nothing. Its shadow price is zero.";
      if (k >= 0 && !s.full) return one + "at bus " + (k + 1) + " comes from plant 1, whose lines have room. It costs $" + s.price[k] + ".";
      if (k === 2) return one + "at bus 3: plant 2 produces 2 MW more, and plant 1 produces 1 MW less, so that line 1\u20113 stays at its limit. It costs 2\u00a0\u00d7\u00a0" + o.offer + "\u00a0\u2212\u00a0" + OFFER1 + "\u00a0=\u00a0$" + s.price[2] + ".";
      if (k >= 0) return one + "at bus " + (k + 1) + ": plant " + (k + 1) + " produces it, and no flow changes. It costs $" + s.price[k] + ".";
      if (s.full) return "Line 1\u20113 is full, and every bus has its own price. The load pays " + usd(s.rent) + " more than the plants receive.";
      return "No line is full, and all three prices are $" + s.price[2] + ". Without a limit, line 1\u20113 carries " + mw(FREE) + " MW." + (o.marked ? " You predicted " + o.mark + " MW." : "");
    }
    function paint() {
      s = state(c(), o.limit); d = o.ask < 0 ? null : probe(c(), o.limit, o.ask); o.seen[o.limit] = 1; if (!s.full) o.past = true;
      L.say(words(), s.full ? "" : "ok");
      L.read("mu", s.mu); L.read("diff", s.price[2] - s.price[0]); L.read("rent", s.mu * o.limit);
      if (o.marked && !s.full) L.win("a");
      if (o.past && o.limit === 190) L.win("b");
      if (o.limit === 150 && s.price[2] === 100) L.win("c");
      net.aria("Triangle of three buses. Prices " + s.price.map(usd).join(", ") + " per megawatt-hour. Plant 1 produces " + mw(s.P[0]) + " MW, plant 2 " + mw(s.P[1]) + " MW. Line 1-3 carries " + mw(s.f[1]) + " MW.");
      chart.aria("Prices of the three buses against the limit of line 1-3. Your prediction is at " + o.mark + " MW. The left and right arrow keys move it.");
      bars.aria("The load pays " + usd(s.pays) + ". Plant 1 receives " + usd(s.gets[0]) + ", plant 2 " + usd(s.gets[1]) + ", and the congestion rent is " + usd(s.rent) + ".");
      net.render(); chart.render(); bars.render();
    }
    chart.drag({ at: () => [o.mark, 0], step: 10, set: x => { o.mark = LX.clamp(Math.round(x / 10) * 10, 110, 250); o.marked = true; paint(); } });
    // at exactly 200 MW the prices are not unique: the slider goes past this value
    const limit = L.slider({ label: "Limit of line 1-3", min: 110, max: 250, step: 10, value: o.limit, unit: "MW", onChange: v => { if (v === FREE) { v = o.limit < FREE ? FREE + 10 : FREE - 10; limit.set(v, true); } o.limit = v; paint(); } });
    const offer = L.slider({ label: "Offer of plant 2", min: 20, max: 60, step: 5, value: o.offer, unit: "$/MWh", fmt: v => "$" + v + "/MWh", onChange: v => { o.offer = v; paint(); } });
    const ask = L.choice("One more megawatt", [[-1, "none"], [0, "at bus 1"], [1, "at bus 2"], [2, "at bus 3"], [3, "of the limit"]], v => { o.ask = v; paint(); }, -1);
    L.goals([["a", "At which limit will the three prices become equal? Drag the marker in the price chart to your prediction. Then raise the limit until they do."],
      ["b", "Go back to the limit with the largest congestion rent. How much does the load pay there, and how much at 110 MW?"],
      ["c", "Set the limit to 150 MW. Which offer of plant 2 makes the load pay $100/MWh? One more megawatt at bus 3 shows the rule."]]);
    paint();
    L.demo(st => {
      const go = (lim, off, a, mark, seen) => { o.seen = {}; seen.forEach(x => { o.seen[x] = 1; }); o.mark = mark; o.marked = true; o.limit = lim; o.offer = off; o.ask = a; limit.set(lim, true); offer.set(off, true); ask.set(a, true); paint(); return true; };
      if (st === "mid") return go(150, 30, 2, 170, [110, 120, 130, 140, 150, 160, 170, 180, 190]);
      if (st === "merged") return go(220, 30, -1, 170, [110, 120, 130, 140, 150, 160, 170, 180, 190, 210, 220]);
      if (st === "hundred") return go(150, 55, 2, 200, [140, 150, 160]);
    });
  });
})();
