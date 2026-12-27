/* 10-lazy-constraints.js: the lab of the session on cuts and lazy constraints. Meridian Island, six buses, eight lines, 600 MW.
   Left, for the checkers: the map with the flows of the current dispatch; a click on a line takes it out of service. Right, for
   the solvers: the plane of Base and Mid (Peaker makes the rest) with the region that the model allows so far. A limit is handed
   from left to right only when the dispatch violates it. The table keeps the log.
   Pure model (Node: _tests/courses/test_c2-10-lazy-constraints.js): grid(buses, lines) gives H, F (outage factors), flows,
   after, worst, row, fixed, solve, holds, tidy. A limit is {l, k, s}: line l after the loss of line k, in the direction s. */
(function () {
  "use strict";
  function grid(buses, lines) {
    const at = lines.from.map((a, l) => [buses.bus.indexOf(a), buses.bus.indexOf(lines.to[l])]), n = buses.bus.length, m = at.length;
    const D = buses.load, total = D.reduce((a, b) => a + b, 0), cap = buses.pmax.slice(0, 3), cost = buses.cost.slice(0, 3);
    // angles for one megawatt from bus i to the reference bus 0: Gauss-Jordan on the balances of the other buses
    const M = Array.from({ length: n - 1 }, (_, i) => Array.from({ length: 2 * (n - 1) }, (_, j) => j === i + n - 1 ? 1 : 0));
    at.forEach(([a, b], l) => { const y = 1 / lines.x[l]; [[a, a, y], [b, b, y], [a, b, -y], [b, a, -y]].forEach(([i, j, v]) => { if (i && j) M[i - 1][j - 1] += v; }); });
    for (let c = 0; c < n - 1; c++) {
      let p = c; for (let r = c; r < n - 1; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      [M[c], M[p]] = [M[p], M[c]]; const d = M[c][c]; M[c] = M[c].map(v => v / d);
      for (let r = 0; r < n - 1; r++) if (r !== c) { const q = M[r][c]; M[r] = M[r].map((v, j) => v - q * M[c][j]); }
    }
    const angle = (i, j) => i && j ? M[i - 1][j - 1 + n - 1] : 0;
    const H = at.map(([a, b], l) => buses.bus.map((_, j) => (angle(a, j) - angle(b, j)) / lines.x[l]));
    const share = H.map(h => at.map(([a, b]) => h[a] - h[b]));                       // of a transfer over the ends of line k
    const F = share.map((r, l) => r.map((v, k) => l === k ? -1 : v / (1 - share[k][k])));
    const outputs = P => [P[0], P[1], total - P[0] - P[1]];
    const flows = P => { const p = outputs(P); return H.map(h => h.reduce((s, v, j) => s + v * ((p[j] || 0) - D[j]), 0)); };
    const after = (P, k) => { const f = flows(P); return f.map((v, l) => v + F[l][k] * f[k]); };   // the lost line itself carries nothing
    // the limit of line l after the loss of k (k < 0: all lines in service) as a Base + b Mid <= c
    function row(q, rating) {
      const h = H[q.l].map((v, j) => q.s * (v + (q.k < 0 ? 0 : F[q.l][q.k] * H[q.k][j]))), c = lines.limit[q.l] * (q.k < 0 ? 1 : rating);
      return [h[0] - h[2], h[1] - h[2], c + h.reduce((s, v, j) => s + v * D[j], 0) - total * h[2]];
    }
    // what the solvers know from the start: capacities, Peaker = total - Base - Mid, normal limits both ways
    const fixed = [[-1, 0, 0], [1, 0, cap[0]], [0, -1, 0], [0, 1, cap[1]], [1, 1, total], [-1, -1, cap[2] - total]]
      .concat(...at.map((_, l) => [1, -1].map(s => row({ l, k: -1, s }, 1))));
    const price = P => outputs(P).reduce((s, v, i) => s + cost[i] * v, 0), holds = (rows, P) => rows.every(r => r[0] * P[0] + r[1] * P[1] <= r[2] + 1e-6);
    // the cheapest corner of the region; null if the region is empty
    function solve(rows) {
      let top = null;
      rows.forEach((r, i) => rows.slice(i + 1).forEach(q => {
        const d = r[0] * q[1] - r[1] * q[0]; if (Math.abs(d) < 1e-9) return;
        const P = [(r[2] * q[1] - r[1] * q[2]) / d, (r[0] * q[2] - r[2] * q[0]) / d];
        if (holds(rows, P) && (!top || price(P) < price(top) - 1e-7)) top = P;
      }));
      return top;
    }
    // the largest excess over the emergency rating after the loss of line k
    function worst(P, k, rating) {
      return after(P, k).map((v, l) => ({ l, k, s: v < 0 ? -1 : 1, flow: Math.abs(v), over: Math.abs(v) - rating * lines.limit[l] })).filter(q => q.l !== k).reduce((a, b) => b.over > a.over + 1e-9 ? b : a);
    }
    return { at, H, F, D, total, cap, cost, limit: lines.limit, outputs, flows, after, row, fixed, price, holds, solve, worst };
  }
  // a row with whole coprime coefficients, the first one positive: [a, b, c, "<=" or ">="]
  function tidy(r) {
    const gcd = (a, b) => b ? gcd(b, a % b) : a;
    for (let d = 1; d < 400; d++) {
      const a = Math.round(r[0] * d), b = Math.round(r[1] * d); if (!a && !b || Math.abs(a - r[0] * d) > 1e-6 || Math.abs(b - r[1] * d) > 1e-6) continue;
      const s = ((a || b) < 0 ? -1 : 1) / gcd(Math.abs(a), Math.abs(b));
      return [s * a + 0, s * b + 0, +(s * d * r[2]).toFixed(6), s < 0 ? "\u2265" : "\u2264"];
    }
    return null;
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { grid, tidy };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  CX.lab("c2-10-lazy-constraints", function (L, data) {
    const buses = data.island_buses.columns, G = grid(buses, data.island_lines.columns), ids = G.at.map((_, l) => l), near = (a, b) => Math.abs(a - b) < 0.005;
    const PAIRS = [].concat(...ids.map(k => [].concat(...ids.filter(l => l !== k).map(l => [{ l, k, s: 1 }, { l, k, s: -1 }]))));   // the 112 limits
    const o = { rating: 1.25 };   // k: the lost line; P: Base and Mid; rows: limits written; log: solves; tested: losses; best: cost of a secure dispatch
    const num = (v, d) => (Math.abs(v) < 0.5 * Math.pow(10, -d) ? 0 : v).toLocaleString("en-US", { maximumFractionDigits: d }).replace("-", "\u2212"), one = v => num(v, 1);
    const usd = v => "$" + v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const rowsOf = list => list.map(q => G.row(q, o.rating)), model = () => G.fixed.concat(rowsOf(o.rows)), last = () => o.log[o.log.length - 1];
    const worst = k => G.worst(o.P, k, o.rating), top = () => ids.map(worst).reduce((a, b) => b.over > a.over + 1e-9 ? b : a), tested = () => ids.filter(k => o.tested[k]).length;
    const fresh = () => o.rows.some(q => q.round === o.log.length), proved = () => o.best !== null && near(o.best, last().cost);
    function words(q) {
      const t = tidy(G.row(q, o.rating)), part = (v, n) => (Math.abs(v) === 1 ? "" : Math.abs(v) + " ") + n;
      return (t[0] ? part(t[0], "Base") : "") + (t[0] && t[1] ? (t[1] < 0 ? " \u2212 " : " + ") : "") + (t[1] ? part(t[1], "Mid") : "") + " " + t[3] + " " + num(t[2], 2);
    }

    const box = LX.H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:12px 22px;align-items:start" }, L.stage), half = () => LX.H("div", { style: "min-width:0" }, box);

    // ---------------------------------------------------------------- the map: places, names, and where the flow of each line is written
    const XY = [[50, 90], [88, 68], [86, 20], [50, 51], [44, 12], [10, 46]], NAME = [[0, -14, "middle"], [0, -14, "middle"], [0, 27, "middle"], [13, 5, "start"], [0, 27, "middle"], [0, 27, "middle"]];
    const TAG = [[10, -10, "start", 1], [-10, 40, "end"], [-13, -9, "end", 1], [-13, 8, "end"], [-21, -11, "middle", 1], [10, -14, "middle", 1], [14, 5, "start", 1], [-8, 24, "end"]];   // 1: a second row goes above
    const map = CX.Plane(half(), {
      x: [0, 100], y: [0, 100], ticks: false, ratio: 0.92, margin: { l: 4, r: 4, t: 6, b: 6 },
      draw(P) {
        const f = o.k < 0 ? G.flows(o.P) : G.after(o.P, o.k), out = G.outputs(o.P);
        G.at.forEach(([a, b], l) => {
          const A = XY[a], B = XY[b], mid = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], most = G.limit[l] * (o.k < 0 ? 1 : o.rating), v = Math.abs(f[l]), lost = l === o.k, t = TAG[l];
          const c = lost ? "soft" : v > most + 1e-6 ? "bad" : v > most - 1e-6 ? "warn" : "cx", e = P.line([A, B], c + (lost ? " dash" : "")); e.style.strokeWidth = lost ? 1.5 : 1.5 + v / 32;
          if (v >= 0.05) {                                                    // an arrowhead beside the number of the line, in the direction of the power
            const s = f[l] > 0 ? 1 : -1, X = s * (P.px(B[0]) - P.px(A[0])), Y = s * (P.py(B[1]) - P.py(A[1])), n = Math.hypot(X, Y), h = 9 + v / 28, u = [X / n, Y / n], tip = [P.px(mid[0]) + u[0] * (12 + h), P.py(mid[1]) + u[1] * (12 + h)];
            const at = (i, j) => (tip[0] - u[0] * i - u[1] * j).toFixed(1) + " " + (tip[1] - u[1] * i + u[0] * j).toFixed(1); LX.S("path", { class: "dt " + c, style: "stroke:none", d: "M" + at(0, 0) + "L" + at(h, h / 2) + "L" + at(h, -h / 2) + "Z" }, P.svg);
          }
          P.dot(mid[0], mid[1], { r: 10, cls: "paper" }); P.text(mid[0], mid[1], String(l + 1), { dy: 5, anchor: "middle", cls: lost ? "ink b" : "soft" });
          const tell = lost ? ["lost"] : c === "cx" ? [one(v)] : [one(v), "of " + one(most)];
          tell.forEach((w, i) => P.text(mid[0], mid[1], w, { dx: t[0], dy: t[1] + 16 * (i - (t[3] ? tell.length - 1 : 0)), anchor: t[2], cls: c === "cx" || lost ? "ink" : c }));
        });
        buses.bus.forEach((b, i) => { P.dot(XY[i][0], XY[i][1], { r: i < 3 ? 6 + out[i] / 60 : 5, cls: ["base", "mid", "peak"][i] || "ink" }); P.text(XY[i][0], XY[i][1], b, { dx: NAME[i][0], dy: NAME[i][1], anchor: NAME[i][2] }); });
      }
    });
    map.svg.style.cursor = "pointer";
    map.svg.addEventListener("click", e => {                                  // the nearest line within reach of a finger
      const r = map.svg.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * map.w, y = (e.clientY - r.top) / r.height * map.h, pt = b => [map.px(XY[b][0]), map.py(XY[b][1])]; let hit = -1, far = 22;
      G.at.forEach(([a, b], l) => { const p = pt(a), q = pt(b), d = [q[0] - p[0], q[1] - p[1]], t = LX.clamp(((x - p[0]) * d[0] + (y - p[1]) * d[1]) / (d[0] * d[0] + d[1] * d[1]), 0.1, 0.9), z = Math.hypot(p[0] + t * d[0] - x, p[1] + t * d[1] - y); if (z < far) { far = z; hit = l; } });
      if (hit >= 0) lose(hit === o.k ? -1 : hit);
    });

    // ---------------------------------------------------------------- the plane of the two outputs; Peaker makes the rest of the load
    const plane = CX.Plane(half(), {
      x: [80, 410], y: [0, 325], xlabel: "Base, MW", ylabel: "Mid, MW", ratio: 0.92,
      draw(P) {
        const q = o.k >= 0 && worst(o.k), px = v => [P.px(v[0]), P.py(v[1])], far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]); P.half(model(), "cx"); if (proved()) P.half(G.fixed.concat(rowsOf(PAIRS)), "good solid");
        const walls = o.rows.map(r => P.wall(...G.row(r, o.rating), "ink").map(px)), busy = [].concat(...o.log.map(r => px(r.P)).map(d => [d, [d[0] + 11, d[1] - 10]]), [px(o.P)]);
        o.rows.forEach((r, i) => {                                            // a limit carries the number of the solve that it cuts off, at the end where there is most room
          let best = null; if (walls[i].length < 2) return;
          walls[i].forEach(e => [[9, -10], [-9, -10], [9, 10], [-9, 10]].forEach(d => {
            const c = [LX.clamp(e[0] + d[0], P.px(P.x[0]) + 7, P.px(P.x[1]) - 7), LX.clamp(e[1] + d[1], P.py(P.y[1]) + 9, P.py(P.y[0]) - 9)];
            const room = Math.min(...busy.map(b => far(c, b) - 8), ...walls.filter(w => w.length > 1).map(w => Math.abs((w[1][0] - w[0][0]) * (c[1] - w[0][1]) - (w[1][1] - w[0][1]) * (c[0] - w[0][0])) / far(w[0], w[1])));
            if (!best || room > best.room + 0.5) best = { c, room };
          }));
          busy.push(best.c); P.text(P.x[0], P.y[0], String(r.round), { dx: best.c[0] - P.px(P.x[0]), dy: best.c[1] + 5 - P.py(P.y[0]), anchor: "middle", cls: "ink b" });
        });
        if (q && q.over > 1e-6) P.wall(...G.row(q, o.rating), "bad dash");
        o.log.slice(0, -1).forEach((r, i) => P.dot(r.P[0], r.P[1], { r: 5, cls: "soft", label: String(i + 1), dx: 8, dy: -6, lcls: "soft" }));
        P.dot(o.P[0], o.P[1], { r: 8, cls: proved() && near(G.price(o.P), o.best) ? "good" : "ink" });
      }
    });
    plane.drag({
      at: () => o.P, step: 5,
      set: (x, y) => {                                                        // the plants keep the balance and their capacities
        x = Math.round(LX.clamp(x, G.total - G.cap[1] - G.cap[2], G.cap[0])); y = Math.round(LX.clamp(y, Math.max(0, G.total - G.cap[2] - x), Math.min(G.cap[1], G.total - x)));
        o.P = [x, y]; o.hand = true; if (tested() < 8) o.tested = {}; paint();
      }
    });
    const table = L.table(LX.H("div", { style: "grid-column:1/-1;min-width:0" }, box));

    // ---------------------------------------------------------------- the exchange
    L.reads({ cost: "Cost of this dispatch", low: "Lower bound", high: "Best secure dispatch", rows: "Limits written" });
    const loss = L.choice("Lost line, and the largest overload in MW", [[-1, "None"]].concat(ids.map(k => [k, String(k + 1)])), v => lose(v), -1), keys = Array.from(L.side.querySelectorAll(".cxl-opts button"));
    const test = L.button("Test all eight", () => { ids.forEach(k => { o.tested[k] = 1; }); const q = top(); o.k = q.over > 1e-6 ? q.k : -1; paint(); });
    const next = (from, to, fn) => { const had = document.activeElement === from; fn(); if (had) to.focus(); };     // a pressed button goes out of use: the keyboard moves on to the next one
    const write = L.button("Write its worst limit", () => next(write, again, hand)), again = L.button("Solve the model", () => next(again, test, solve), true);
    L.button("Start again", start);
    const rate = L.choice("Emergency rating, of the normal limit", [[1.2, "120%"], [1.25, "125%"], [1.3, "130%"], [1.5, "150%"]], v => { o.rating = v; start(); }, 1.25);

    function lose(k) { o.k = k; if (k >= 0) o.tested[k] = 1; paint(); }
    function hand() {
      const q = worst(o.k); if (fresh() || o.hand || top().over > q.over + 1e-6) o.rules = false;      // by the rules: one limit in a round, the most violated
      o.rows.push(Object.assign(q, { round: o.log.length })); last().wrote.push("line " + (q.l + 1) + " without " + (q.k + 1) + ": " + words(q)); o.k = -1; paint();
    }
    function solve() {
      if (o.log.length && !fresh()) o.P = last().P;                           // nothing new: back to the dispatch of the last solve
      else { const P = G.solve(model()); o.none = !P; if (P) o.P = P; o.log.push({ P: o.P, cost: P ? G.price(P) : Infinity, wrote: [] }); }
      o.k = -1; o.tested = {}; o.hand = false; paint();
    }
    function start() { Object.assign(o, { k: -1, rows: [], log: [], tested: {}, best: null, none: false, hand: false, rules: true }); solve(); }
    function say() {
      const f = G.flows(o.P), n = o.rows.length, c = G.price(o.P), bad = ids.filter(k => worst(k).over > 1e-6).length, full = f.findIndex((v, l) => Math.abs(v) > G.limit[l] + 1e-6);
      if (o.none) { if (o.rating === 1.2) L.win("d"); return ["No dispatch satisfies the " + n + " limits written, so none satisfies all 112. At this rating no dispatch is secure.", "no"]; }
      if (tested() === 8 && !bad && G.holds(model(), o.P)) {
        if (o.best === null || c < o.best) o.best = c;
        if (proved() && near(c, o.best)) {
          if (o.rating === 1.25 && n === 4 && o.rules) L.win("a"); if (o.rating === 1.25 && n === 2) L.win("b");
          return ["Secure: all eight losses are tested and none overloads a line. The cost equals the lower bound, so no secure dispatch is cheaper. The model contains " + n + " of the 112 limits.", "ok"];
        }
        if (!n && o.rating === 1.25) L.win("c");
        return ["Secure: no loss overloads a line. So the least cost is at most " + usd(o.best) + ", and by the last solve at least " + usd(last().cost) + "."];
      }
      if (o.k >= 0) {
        const q = worst(o.k), t = q.s * G.F[q.l][o.k] * f[o.k];
        if (q.over <= 1e-6) return ["The loss of line " + (o.k + 1) + " overloads nothing at this dispatch.", "ok"];
        return ["After the loss of line " + (o.k + 1) + ", line " + (q.l + 1) + " carries " + one(q.s * f[q.l]) + (t < 0 ? " \u2212 " : " + ") + num(Math.abs(G.F[q.l][o.k]), 3) + " \u00b7 " + one(Math.abs(f[o.k])) + " \u2248 " + one(q.flow) + " MW. Its emergency rating is " + one(o.rating * G.limit[q.l]) + " MW.", "no"];
      }
      if (full >= 0) return ["Line " + (full + 1) + " carries " + one(Math.abs(f[full])) + " MW with all lines in service. Its normal limit is " + G.limit[full] + " MW.", "no"];
      if (!o.hand && fresh()) return ["The dispatch violates the new limit " + words(o.rows[n - 1]) + ". Solve the model again."];
      if (!G.holds(model(), o.P)) return ["This dispatch violates a limit that is already written.", "no"];
      if (o.hand) return ["A dispatch chosen by hand. " + (tested() === 8 ? bad + (bad === 1 ? " loss overloads" : " losses overload") + " a line." : "Test the losses.")];
      return ["The cheapest dispatch with " + (n ? n + " of the" : "none of the") + " 112 limits. No secure dispatch costs less. Which loss overloads a line?"];
    }
    function paint() {
      const t = say(), low = last().cost; L.say(t[0], t[1]); loss.set(o.k, true);
      L.read("cost", usd(G.price(o.P))); L.read("low", o.none ? "infeasible" : usd(low), o.none ? "no" : ""); L.read("high", o.best === null ? "none yet" : usd(o.best), proved() ? "ok" : ""); L.read("rows", o.rows.length + " of 112");
      ids.forEach(k => { const q = worst(k); keys[k + 1].textContent = (k + 1) + (o.tested[k] ? q.over > 1e-6 ? ": +" + one(q.over) : ": ok" : ""); });
      write.disabled = o.none || o.k < 0 || worst(o.k).over <= 1e-6 || o.rows.some(q => q.l === worst(o.k).l && q.k === o.k); again.disabled = o.none || !fresh() && !o.hand;
      const thin = box.clientWidth < 480, five = ["Solve", "Base", "Mid", "Peaker", "Cost, $ an hour"], blank = { t: "", nr: true };    // on a phone the limit gets a row of its own
      table.set({ caption: "Log. In the plane a dispatch and the limit written after it have the number of the solve.", head: thin ? five : five.concat("Limits written after it"), last: true,
        rows: o.log.map((r, i) => [String(i + 1)].concat(r.cost < Infinity ? G.outputs(r.P).concat(r.cost).map(v => ({ t: usd(v).slice(1), nr: true })) : [blank, blank, blank, { t: "infeasible", nr: true }], thin ? [] : r.wrote.join("; "))) });
      if (thin) {                                                             // five columns fit a phone if the last one wraps its head and ends at the edge
        table.el.querySelectorAll("tr > :nth-child(5)").forEach(c => { c.style.cssText = "padding-right:0;white-space:normal"; });
        table.el.querySelectorAll("tbody tr").forEach((tr, i) => o.log[i].wrote.slice().reverse().forEach(w => { Array.from(tr.children).forEach(c => { c.style.borderBottom = "0"; }); const r = LX.H("tr"); LX.H("td", { colspan: 5, text: w }, r); tr.after(r); }));
        CX.scrollers();
      }
      map.aria("Map of the island with " + (o.k < 0 ? "all lines in service" : "line " + (o.k + 1) + " lost") + ". Flows in MW: " + (o.k < 0 ? G.flows(o.P) : G.after(o.P, o.k)).map((v, l) => "line " + (l + 1) + " " + one(Math.abs(v))).join(", ") + ".");
      plane.aria("Plane of the outputs of Base and Mid. Base " + one(o.P[0]) + " MW, Mid " + one(o.P[1]) + " MW. Arrow keys move the dispatch."); map.render(); plane.render();
    }
    L.goals([["a", "125%: play both sides by the rules. Test all eight losses, write the most violated limit, solve, repeat. How many limits do you write?"],
      ["b", "Start again and finish with two limits. Which two?"],
      ["c", "Start again and write nothing. Test all eight losses, then drag the dispatch until none overloads a line. What does its cost tell you?"],
      ["d", "Set the rating to 120%. Show that no dispatch is secure."]]);
    start();
    L.demo(st => {
      const all = () => ids.forEach(k => { o.tested[k] = 1; }), play = (rating, moves) => { o.rating = rating; rate.set(rating, true); start(); moves.forEach(k => { all(); o.k = k; hand(); solve(); }); };
      const go = { start: () => play(1.25, []), mid: () => { play(1.25, [0]); lose(3); }, done: () => { play(1.25, [0, 3, 4, 5]); all(); }, two: () => { play(1.25, [4, 5]); all(); }, hand: () => { play(1.25, []); all(); o.P = [230, 180]; o.hand = true; }, none: () => play(1.2, [0, 3, 4, 5]) }[st];
      if (!go) return false; go(); paint(); return true;
    });
  });
})();
