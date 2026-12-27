/* 21-capacity-expansion.js — the lab of the capacity expansion session: a year counted from its most expensive hour.
   Three pictures share one axis, the hours in the order of their price: the load with the least-cost plants under it, the
   price, and what one megawatt of each plant has collected above its running cost. The reader counts hours from the left; the
   three sums reach the three fixed costs exactly after 10, 1,000 and 6,000 hours, whatever the load looks like. A price cap
   takes the same sum from every plant. When investors react to it, profits return to zero and the shortage grows.
   In a real year several hours can have the same load, and the least-cost plan is then not unique: a slice of load that runs
   exactly the breakeven hours may be served by either plant. The lab shows the whole range of a capacity in that case.
   Pure model (Node: _tests/courses/test_c1-21-capacity-expansion.js): PLANTS, V, T, hours, loadAt, plan, margin, unserved. */
(function () {
  "use strict";
  const PLANTS = [{ name: "Base", cls: "base", F: 339000, c: 10 }, { name: "Mid", cls: "mid", F: 159000, c: 40 }, { name: "Peaker", cls: "peak", F: 99000, c: 100 }];
  const V = 10000, T = 8760, PEAK = 1000;
  // breakeven hours of each plant with the next one; for the last plant with load that is not served and costs top
  const hours = top => PLANTS.map((p, i) => i < 2 ? (p.F - PLANTS[i + 1].F) / (PLANTS[i + 1].c - p.c) : p.F / (top - p.c));
  // the load exceeded in h hours: a straight line from PEAK down to y.low, or the hourly loads of a real year, sorted
  const loadAt = (h, y) => y.sorted ? y.sorted[Math.min(T - 1, Math.floor(h + 1e-9))] : PEAK - (PEAK - y.low) * h / T;
  // the least-cost plants when the price may rise to top: H breakeven hours; up and most, the least and the most that the plants
  // up to i can have together in an optimal plan; K the capacities as [least, most]
  function plan(y, top) {
    const H = hours(top), up = H.map(h => loadAt(h, y)), whole = h => Math.abs(h - Math.round(h)) < 1e-9;
    const most = H.map((h, i) => y.sorted && whole(h) ? y.sorted[Math.round(h) - 1] : up[i]);
    return { H, up, most, K: up.map((u, i) => i ? [u - most[i - 1], most[i] - up[i - 1]] : [u, most[i]]) };
  }
  // what one megawatt of plant i has collected above its running cost after the h most expensive hours, the first H[2] at top
  function margin(i, h, H, top) {
    const cut = [0, H[2], H[1], H[0], T], at = [top, PLANTS[2].c, PLANTS[1].c, PLANTS[0].c];
    return at.reduce((s, p, k) => s + Math.max(0, p - PLANTS[i].c) * Math.max(0, Math.min(h, cut[k + 1]) - cut[k]), 0);
  }
  // energy not served in the year, MWh, as [least, most]
  const unserved = (y, q) => [q.most[2], q.up[2]].map(k => y.sorted ? y.sorted.reduce((s, d) => s + Math.max(0, d - k), 0) : (PEAK - k) * q.H[2] / 2);
  if (typeof module !== "undefined" && module.exports) module.exports = { PLANTS, V, T, PEAK, hours, loadAt, plan, margin, unserved };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  CX.lab("c1-21-capacity-expansion", function (L, data) {
    const range = (a, b, s) => { const r = []; for (let v = a; v <= b; v += s) r.push(v); return r; };
    const STOPS = [].concat(range(0, 9, 1), range(10, 90, 10), range(100, 900, 100), range(1000, 8750, 250), [T]);
    const island = data.island_2025.columns.load.slice().sort((a, b) => b - a);
    let y = { low: 562 }, cap = V, react = false, n = 0, last = "", seen = {};
    const h = () => STOPS[n], fmt = CX.fmt, one = v => fmt(Math.round(v * 10) / 10), usd = v => "$" + fmt(Math.round(v));
    const span = r => one(r[0]) === one(r[1]) ? one(r[0]) : one(r[0]) + " to " + one(r[1]);
    const state = () => { const q = plan(y, react ? cap : V); q.short = PLANTS[2].F - margin(2, T, q.H, cap); return q; };
    let q = state();

    // ---------------------------------------------------------------- the three pictures, one above the other
    const M = { l: 76, r: 12, t: 12, b: 10 }, log = Math.log10, X = [0, T];
    const common = P => {                                    // the borders between the prices, and how far the count has come
      const [lo, hi] = P.y; q.H.forEach(b => P.line([[b, lo], [b, hi]], "soft thin dash")); P.line([[h(), lo], [h(), hi]], "ink");
    };
    const load = CX.Plane(L.stage, {
      x: X, y: [0, 1110], ylabel: "Load, MW", ratio: 0.5, max: 165, margin: M, ticks: false,
      draw(P) {
        const grid = range(0, T, 120).concat(q.H, [h(), T]).sort((a, b) => a - b), top = grid.map(x => [x, loadAt(x, y)]);
        const band = (a, b, cls) => [[top.filter(p => p[0] <= h()), "solid"], [top.filter(p => p[0] >= h()), "faint"]].forEach(([s, f]) => {
          if (s.length > 1) P.poly(s.map(p => [p[0], LX.clamp(p[1], a, b)]).concat([[s[s.length - 1][0], a], [s[0][0], a]]), cls + " " + f); });
        PLANTS.forEach((p, i) => band(i ? q.up[i - 1] : 0, q.up[i], p.cls)); band(q.up[2], PEAK, "bad");
        q.up.forEach(u => P.line([[0, u], [T, u]], "soft thin"));
        common(P); P.line(top, "ink");
        PLANTS.forEach((p, i) => {
          const mid = i ? (q.up[i - 1] + q.up[i]) / 2 : Math.min(q.up[0], loadAt(T, y)) / 2;
          P.text(T, i < 2 ? mid : q.up[2], p.name + " " + span(q.K[i]) + " MW", { dx: -4, dy: i < 2 ? 5 : -5, anchor: "end" });
          if (i < 2 && q.up[i] === q.most[i]) P.text(0, q.up[i], one(q.up[i]), { dx: -8, dy: 5, anchor: "end", cls: "soft" });
        });
      }
    });
    const price = CX.Plane(L.stage, {
      x: X, y: [0.85, 4.15], ylabel: "$/MWh, log scale", ratio: 0.42, max: 130, margin: M, ticks: false,
      draw(P) {
        const cut = [0, q.H[2], q.H[1], q.H[0], T], at = [cap, 100, 40, 10], was = react ? hours(V)[2] : q.H[2];
        common(P); P.text(T, P.y[1], "Price", { dx: -4, dy: 16, anchor: "end" });
        if (cap < V) P.line([[0, 4], [was, 4], [was, log(cap)]], "bad thin dash");
        const path = at.reduce((r, p, k) => r.concat([[cut[k], log(p)], [cut[k + 1], log(p)]]), []);
        P.line(path, "soft"); P.line(path.filter(p => p[0] <= h()).concat(h() ? [[h(), log(at[cut.findIndex(c => c >= h()) - 1])]] : []), "ink thick");
        at.forEach((p, k) => {
          P.text(0, log(p), fmt(p), { dx: -8, dy: [5, 3, 7, 5][k], anchor: "end", cls: "soft" });
          P.text(k ? cut[k] : cut[1], log(p), one(cut[k + 1] - cut[k]) + " h", { dx: 7, dy: k ? -6 : 4 });
        });
      }
    });
    const money = CX.Plane(L.stage, {
      x: X, y: [0, 375], xlabel: "Hours counted, most expensive first", ylabel: "Collected, $1,000 per MW", ratio: 0.68, max: 215, margin: { l: 76, r: 12, t: 12, b: 46 },
      draw(P) {
        common(P);
        PLANTS.forEach((p, i) => {
          const m = x => margin(i, x, q.H, cap) / 1000, F = p.F / 1000, xs = [0].concat(q.H.slice().reverse().filter(b => b < h()), [h()]);
          P.line([[0, F], [T, F]], p.cls + " dash"); P.text(T, F, p.name + " needs " + F, { dx: -40, dy: -6, anchor: "end" });
          P.line(xs.map(x => [x, m(x)]), p.cls + " thick"); P.dot(h(), m(h()), { r: 4.5, cls: p.cls });
          if (h() >= q.H[0] && F - m(h()) > 0.5) P.arrow([T - (10 + 10 * i) * T / (P.w - 88), m(h())], [0, F - m(h())], "bad");   // what is missing
        });
        P.dot(h(), 0, { r: 8, cls: "ink" });
      }
    });

    // ---------------------------------------------------------------- what it means
    L.reads({ count: "Hours counted", b: ["Base, $1,000 per MW", "base"], m: ["Mid, $1,000 per MW", "mid"], p: ["Peaker, $1,000 per MW", "peak"], top: "Hours at the highest price", out: "Load not served, MWh" });
    function sentence() {
      const x = h(), [B, M1, S] = q.H, pct = i => Math.round(100 * margin(i, x, q.H, cap) / PLANTS[i].F) + "%";
      if (last === "load") return ["The plants have changed. The hours at each price have not: " + [S, M1 - S, B - M1, T - B].map(one).join(", ") + ". The costs alone decide them." +
        (y.sorted ? " At some borders several hours have the same load, and other prices with the same sums are optimal too." : ""), ""];
      if (cap < V && !react) {
        if (!x) return ["The cap cuts the price in the " + one(S) + " most expensive hours from " + usd(V) + " to " + usd(cap) + ". The plants are still those of the least-cost plan.", ""];
        if (x < B) return ["So far the cap has taken " + usd((V - cap) * Math.min(x, S)) + " from one megawatt of every plant.", ""];
        return ["At these prices every plant is " + usd(q.short) + " per megawatt short of its fixed cost. The missing money is the same for all three.", "no"];
      }
      if (cap < V && x >= B) return ["Every plant covers its fixed cost again. This needs " + one(S) +" hours at the highest price instead of " + one(hours(V)[2]) + ", and " + span(unserved(y, q)) +" MWh go unserved instead of " + span(unserved(y, plan(y, V))) + ".", "no"];
      if (!x) return ["The hours are sorted by price. Nothing has been counted yet.", ""];
      if (x < S) return ["All plants are full, and one more megawatt would go unserved. In each of these hours Base collects " + usd(cap - 10) + ", Mid " + usd(cap - 40) +" and Peaker " + usd(cap - 100) + ".", ""];
      if (x === S) return ["Peaker has collected its fixed cost exactly. Mid has " + pct(1) + " of its own and Base " + pct(0) + ".", "ok"];
      if (x < M1) return ["Peaker sets the price and collects nothing more. In each of these hours Mid collects $60 and Base $90.", ""];
      if (x === M1) return ["Mid has collected its fixed cost exactly. From here on the price is $40 or less.", "ok"];
      if (x < B) return ["Mid sets the price. Only Base still collects, $30 in every hour.", ""];
      if (x === B) return ["Base has collected its fixed cost exactly. All three plants break even, and no hour is left in which one of them earns more.", "ok"];
      return ["Base sets the price. In these hours no plant collects anything above its running cost.", ""];
    }
    function paint(what) {
      last = what || ""; q = state(); const x = h();
      L.read("count", x);
      ["b", "m", "p"].forEach((k, i) => { const m = margin(i, x, q.H, cap); L.read(k, one(m / 1000) + " of " + PLANTS[i].F / 1000, m > PLANTS[i].F - 0.5 ? "ok" : x >= q.H[0] ? "no" : ""); });
      L.read("top", one(q.H[2])); L.read("out", span(unserved(y, q)));
      const s = sentence(); L.say(s[0], s[1]);
      if (cap === V && [10, 1000, 6000].includes(x)) { seen[x] = 1; if (seen[10] && seen[1000] && seen[6000]) L.win("a"); }
      if (!y.sorted && q.K[1][0] > 350) L.win("b");
      if (cap === 1000 && !react && x >= q.H[0]) L.win("c");
      if (cap === 1000 && react && x >= q.H[0]) L.win("d");
      money.aria("Money collected by one megawatt of each plant after " + fmt(x) + " hours: Base " + one(margin(0, x, q.H, cap)) + ", Mid " + one(margin(1, x, q.H, cap)) + ", Peaker " + one(margin(2, x, q.H, cap)) + " dollars. Left and right arrow keys count hours.");
      load.aria("Load of the year from the highest hour to the lowest, with Base " + span(q.K[0]) + ", Mid " + span(q.K[1]) + " and Peaker " + span(q.K[2]) + " MW.");
      price.aria("Price duration curve: " + usd(cap) + " in " + one(q.H[2]) + " hours, $100, $40 and $10 in the others.");
      [load, price, money].forEach(P => P.render());
    }

    // ---------------------------------------------------------------- controls
    const go = k => { n = LX.clamp(k, 0, STOPS.length - 1); count.set(n); paint(); };
    money.drag({ at: () => [h(), 0], set: (x, v, key) => go(key ? n + Math.sign(x - h()) : STOPS.reduce((b, s, k) => Math.abs(s - x) < Math.abs(STOPS[b] - x) ? k : b, 0)), step: 10 });
    const count = L.slider({ label: "Hours counted", min: 0, max: STOPS.length - 1, step: 1, value: 0, fmt: k => fmt(STOPS[k]) + " h", onChange: go });
    const toCap = k => k ? k * 1000 : 500;
    const top = L.slider({ label: "Highest price allowed", min: 0, max: 10, step: 1, value: 10, fmt: k => k === 10 ? "no cap" : usd(toCap(k)), onChange: k => { cap = toCap(k); paint(); } });
    const who = L.choice("Plants", [["plan", "Least-cost plan"], ["react", "After investors react"]], v => { react = v === "react"; paint(); });
    const shape = L.choice("Load", [["line", "Toy year"], ["island", "The island, 2025"]], v => setLoad(v === "island" ? { sorted: island } : { low: 562 }));
    const low = L.slider({ label: "Load in the lowest hour", min: 200, max: 700, step: 2, value: 562, unit: "MW", onChange: v => { y = { low: v }; paint("load"); } });
    function setLoad(v, quiet) { y = v; low.el.hidden = !!v.sorted; if (!v.sorted) low.set(v.low); if (!quiet) paint("load"); }
    L.goals([["a", "After how many hours has each plant collected its fixed cost?"],
      ["b", "Lower the lowest load until Mid exceeds 350 MW. Do the hours at each price change?"],
      ["c", "Cap the price at $1,000 and count the whole year. Which plant loses the most?"],
      ["d", "Keep the cap and let investors react. What has the island lost?"]]);
    paint();
    L.demo(st => {
      const put = (k, c, r, v) => { n = STOPS.indexOf(k); cap = c; react = r; count.set(n); top.set(c === 500 ? 0 : c / 1000); who.set(r ? "react" : "plan", true); shape.set(v.sorted ? "island" : "line", true); setLoad(v, true); paint(); return true; };
      if (st === "mid") return put(1000, V, false, { low: 562 });
      if (st === "start") return put(0, V, false, { low: 562 });
      if (st === "cap") return put(T, 1000, false, { low: 562 });
      if (st === "react") return put(T, 1000, true, { low: 562 });
      if (st === "island") return put(6000, V, false, { sorted: island });
      if (st === "low") return put(250 + 1000, V, false, { low: 300 });
    });
  });
})();
