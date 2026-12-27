/* 05-interior-point.js — the lab of the session on interior-point methods. Three plants serve 100 MW for one hour. Their limits are 80, 60
   and 60 MW, their costs 10, c2 and 50 $/MWh. With p3 = 100 - p1 - p2 every dispatch is a point of the plane, and the six limits bound a
   region with six vertices.
   Left: the region, the central path, the path point at which the next step aims, and the step (solid: the part that is taken, dashed: the
   rest). Right: slack times multiplier for each limit, divided by their mean, on a logarithmic scale; on the path all six are equal. A step
   ends where the first of the twelve numbers would reach zero: a slack (then its wall is marked on the left) or a multiplier.
   The reader chooses the centering parameter of every step and the start. The multipliers start on the path for mu = 1,000. They satisfy
   the linear equations of the dual, and so do all later ones; slacks times multipliers therefore add up to the true duality gap.
   Pure model (Node: _tests/courses/test_c2-05-interior-point.js): slack, cost, center, multipliers, step, inner, gapOf. */
(function () {
  "use strict";
  const LOAD = 100, LIMIT = [80, 60, 60], MU0 = 1000, G = [[-1, 0], [1, 0], [0, -1], [0, 1], [1, 1], [-1, -1]], h = [0, LIMIT[0], 0, LIMIT[1], LOAD, LIMIT[2] - LOAD];
  const VERTEX = [[0, 40], [0, 60], [40, 60], [80, 20], [80, 0], [40, 0]], dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
  const slack = x => G.map((g, i) => h[i] - dot(g, x)), cost = (c, x) => dot(c, [x[0], x[1], LOAD - x[0] - x[1]]);
  const slope = c => [c[0] - c[2], c[1] - c[2]];                          // of the cost, in the plane of p1 and p2
  const gapOf = (x, z) => dot(slack(x), z);
  // solves (sum of t_i g_i g_i') d = r, two equations
  function solve(t, r) {
    let a = 0, b = 0, d = 0; G.forEach((g, i) => { a += t[i] * g[0] * g[0]; b += t[i] * g[0] * g[1]; d += t[i] * g[1] * g[1]; });
    return [(d * r[0] - b * r[1]) / (a * d - b * b), (a * r[1] - b * r[0]) / (a * d - b * b)];
  }
  // the point of the central path for mu: Newton's method on cost + mu * barrier, from a strictly feasible x
  function center(c, mu, x) {
    x = x || [40, 30];
    for (let k = 0; k < 300; k++) {
      const s = slack(x), r = slope(c).map((q, j) => -q - mu * G.reduce((v, g, i) => v + g[j] / s[i], 0)), d = solve(s.map(v => mu / (v * v)), r);
      const t = Math.min(1, 0.9 / Math.max(1e-12, ...G.map((g, i) => dot(g, d) / s[i])));
      x = [x[0] + t * d[0], x[1] + t * d[1]]; if (Math.hypot(d[0], d[1]) < 1e-11) break;
    }
    return x;
  }
  const multipliers = c => slack(center(c, MU0)).map(s => MU0 / s);
  // one step of the primal-dual method, aimed at the path point with sigma times the present mean of the products
  function step(c, x, z, sigma) {
    const s = slack(x), target = sigma * dot(s, z) / 6, r = slope(c).map((q, j) => -q - G.reduce((v, g, i) => v + g[j] * target / s[i], 0));
    const dx = solve(s.map((v, i) => z[i] / v), r), ds = G.map(g => -dot(g, dx)), dz = z.map((v, i) => (target - v * (s[i] + ds[i])) / s[i]);
    const reach = (v, d) => v.map((w, i) => d[i] < 0 ? -w / d[i] : Infinity), S = reach(s, ds), Z = reach(z, dz), far = Math.min(...S, ...Z);
    const share = Math.min(1, 0.99 * far), go = (p, d) => p.map((v, i) => v + share * d[i]), wall = S.indexOf(far) >= 0;
    // stop: the limit whose slack (wall) or multiplier ends the step, or -1
    return { share, wall: share < 1 && wall, stop: share < 1 ? (wall ? S : Z).indexOf(far) : -1, full: [x[0] + dx[0], x[1] + dx[1]], x: go(x, dx), z: go(z, dz) };
  }
  // how many of the three outputs lie strictly between their limits
  const inner = x => [x[0], x[1], LOAD - x[0] - x[1]].filter((p, i) => p > 0.05 && p < LIMIT[i] - 0.05).length;
  if (typeof module !== "undefined" && module.exports) module.exports = { LOAD, LIMIT, MU0, G, h, VERTEX, slack, cost, center, multipliers, step, inner, gapOf };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, usd = v => (v < -0.5 ? "\u2212$" : "$") + CX.fmt(Math.abs(v) >= 100 ? Math.round(Math.abs(v)) : +Math.abs(v).toFixed(v < 9.995 ? 2 : 1)), pct = v => Math.round(100 * v) + "%";
  const sum = v => usd(v).replace("$", "");                                 // the same without its unit, for a column with the unit in the head
  const NAME = ["plant 1 \u2265 0", "plant 1 \u2264 80", "plant 2 \u2265 0", "plant 2 \u2264 60", "plant 3 \u2265 0", "plant 3 \u2264 60"], START = [2, 58], BEST = [80, 20], MOST = 60, at = x => "(" + x.map(v => CX.fmt(+v.toFixed(1))).join(",\u00a0") + ")";
  // two pictures side by side; under them a table on the left and the controls on the right (on a phone all in one column)
  const planes = L => { L.wide(); L.side.style.gridTemplateColumns = "repeat(auto-fit,minmax(min(100%,370px),1fr))"; return LX.H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:14px 24px" }, L.stage); };
  const sheet = L => { const T = L.table(L.side); L.side.insertBefore(T.el, L.side.children[1]); return T; };

  CX.lab("c2-05-interior-point", function (L) {
    const o = { c: [10, 30, 50], sigma: 0, start: START, x: START, z: [], log: [], done: false, vertex: false, simplex: false }; let route = [], next = null;
    const two = planes(L), ratio = L.stage.clientWidth < 620 ? 0.84 : 0.62, tie = () => o.c[1] === o.c[0];
    const left = CX.Plane(two, {
      x: [-6, 98], y: [-6, 70], xlabel: "Output of plant 1, MW", ylabel: "Output of plant 2, MW", ratio,
      draw(P) {
        P.poly(VERTEX, "cx faint"); P.line(VERTEX.concat([VERTEX[0]]), "soft");
        if (tie()) P.line([VERTEX[2], BEST], "good thick"); else P.dot(BEST[0], BEST[1], { r: 5, cls: "good" });
        P.line(route, "cx"); P.text(P.small ? 43 : 35, 30, "central path", { dy: P.small ? 37 : 22, anchor: "middle", cls: "cx" });   // clear of the path for every cost of plant 2
        if (o.simplex) { const w = tie() ? VERTEX.slice(1, 3) : VERTEX.slice(1, 4); P.line(w, "s1 thick"); w.forEach(v => P.dot(v[0], v[1], { r: 4, cls: "s1" })); P.text(20, 60, "simplex path", { dy: -8, anchor: "middle" }); }
        if (next && next.wall) P.wall(G[next.stop][0], G[next.stop][1], h[next.stop], "bad");
        const w = [o.start].concat(o.log.map(r => r.x)); P.line(w, "ink thin"); w.slice(0, -1).forEach(v => P.dot(v[0], v[1], { r: 3, cls: "ink" }));
        if (next) {
          const a = next.aim; P.line([o.x, next.full], "ink thin dash"); P.arrow(o.x, [next.x[0] - o.x[0], next.x[1] - o.x[1]], "ink");
          P.dot(a[0], a[1], { r: P.small ? 5 : 6, cls: "cx ring", label: "aim", dx: a[0] > 66 ? 9 : 0, dy: a[0] > 66 ? -6 : -11, anchor: a[0] > 66 ? "start" : "middle", lcls: "cx" });
        }
        P.dot(o.x[0], o.x[1], { r: P.small ? 6 : 7, cls: "ink" });
      }
    });
    const right = CX.Plane(two, {
      x: [-3, 1], y: [0, 6.7], xlabel: "Slack times multiplier, relative to the mean", ticks: false, margin: { l: 92 }, ratio,
      draw(P) {
        const s = slack(o.x), mean = gapOf(o.x, o.z) / 6;
        const stop = next ? next.stop : -1, len = i => o.vertex ? -3 : Math.max(-2.97, Math.log10(s[i] * o.z[i] / mean));
        let words = stop < 0 ? "" : P.small ? "ends the step" : "its " + (next.wall ? "slack" : "multiplier") + " ends the step";
        if (words && P.px(1) - P.px(len(stop)) < 7.3 * words.length + 12) words = "";                      // beside the bar, if there is room
        const from = words ? P.px(len(stop)) : 0, to = from + 7.3 * words.length + 12, row = 5.5 - stop;
        const rule = (v, cls) => { const cut = words && P.px(v) > from && P.px(v) < to; P.line([[v, 6.7], [v, cut ? row + 0.36 : 0]], cls); if (cut) P.line([[v, row - 0.36], [v, 0]], cls); };
        rule(0, "soft"); [0.001, 0.01, 0.1, 1, 10].forEach((v, i) => P.text(i - 3, 0, CX.fmt(v), { dy: 17, anchor: i === 4 ? "end" : "middle", cls: "soft" }));
        NAME.forEach((n, i) => {
          const y = 5.5 - i, v = len(i);
          P.poly([[-3, y - 0.3], [v, y - 0.3], [v, y + 0.3], [-3, y + 0.3]], stop === i ? "bad solid" : "cx solid"); P.text(-3, y, n, { dx: -8, dy: 5, anchor: "end" });
        });
        if (words) P.text(len(stop), row, words, { dx: 8, dy: 5 });
        if (next && o.sigma > 0.001) { const v = Math.log10(o.sigma); rule(v, "cx dash"); P.text(v, 6.7, "aim", { dx: -6, dy: 15, anchor: "end", cls: "cx" }); }
        P.text(0, 6.7, "mean", { dx: 6, dy: 15, cls: "soft" });
      }
    });
    const book = sheet(L);

    function say(gap) {
      const k = o.log.length, f = cost(o.c, o.x);
      if (o.vertex) return [(tie() ? "Crossover moves along the optimal points to the vertex " + at(o.x) + "." : "Crossover ends at the vertex " + at(o.x) + ", the only optimal point.") + " One output is strictly between its limits, as many as there are equations.", "ok"];
      if (o.done) return ["After " + k + " steps the gap is below $1" + (tie() ? ", at " + at(o.x) + " on the edge of optimal points. Two outputs are strictly between their limits, so this is no vertex."
        : ". The dispatch " + at(o.x) + " costs " + usd(f) + ", and none costs less than " + usd(f - gap) + "."), "ok"];
      if (k >= MOST) return ["After " + k + " steps the gap is still " + usd(gap) + ". Start again with a smaller \u03c3.", "no"];
      if (next.stop < 0) return [o.sigma > 0.99 ? "The step aims at the path point with the present gap. The six products become more equal, and the gap stays as it is." : "The whole step can be taken. It leaves " + pct(o.sigma) + " of the gap."];
      return ["The step can go only " + pct(next.share) + " of its way. There the " + (next.wall ? "slack" : "multiplier") + " of the limit \u201c" + NAME[next.stop].replace(/ /g, "\u00a0") + "\u201d is almost zero."];
    }
    const money = (gap, f, cls) => [gap, f, f - gap].map(v => ({ t: sum(v), nr: true, cls }));
    function paint() {
      const gap = gapOf(o.x, o.z), f = cost(o.c, o.x), k = o.log.length; o.done = gap < 1;
      next = o.done || o.vertex || k >= MOST ? null : step(o.c, o.x, o.z, o.sigma);
      if (next) next.aim = o.sigma > 0.001 ? center(o.c, o.sigma * gap / 6, route[12]) : route[route.length - 1];
      const rows = [["start", "", ""].concat(money(o.first, cost(o.c, o.start)))].concat(o.log.map((r, i) => [String(i + 1), { t: r.sigma.toFixed(2), nr: true }, { t: pct(r.share), nr: true }].concat(money(r.gap, cost(o.c, r.x))))).slice(-6);
      if (next) rows.push(["next", { t: o.sigma.toFixed(2), nr: true, cls: "dim" }, { t: pct(next.share), nr: true, cls: next.stop < 0 ? "good" : "bad" }].concat(money(gapOf(next.x, next.z), cost(o.c, next.x), "dim")));
      if (o.vertex) rows.push([{ t: "vertex", cls: "new" }, "", ""].concat(money(0, f, "new")));
      book.set({ head: ["Step", { t: "\u03c3", nr: true }, { t: "Share", nr: true }, "Gap,\u00a0$", "Cost,\u00a0$", "Bound,\u00a0$"], rows });
      if (L.stage.clientWidth < 480) book.el.querySelectorAll("th, td").forEach(e => { e.style.paddingRight = e.nextSibling ? "8px" : 0; });      // six columns on a phone
      const [text, tone] = say(gap); L.say(text, tone); crossing.disabled = !o.done || o.vertex;
      if (o.done && o.c[1] === 30 && o.start === START) { if (o.log.every(r => !r.sigma)) L.win("straight"); if (k <= 6) L.win("six"); }
      if (o.vertex && tie()) L.win("tie");
      left.aria("Dispatch of plants 1 and 2 after " + k + " steps: " + at(o.x) + " megawatts, gap " + usd(o.vertex ? 0 : gap) + ". The arrow keys move the starting point.");
      right.aria("Slack times multiplier of the six limits, relative to their mean: " + slack(o.x).map((s, i) => NAME[i] + ": " + (o.vertex ? 0 : +(s * o.z[i] * 6 / gap).toPrecision(2))).join(", ") + ".");
      left.render(); right.render();
    }
    function begin() { o.x = o.start; o.z = multipliers(o.c); o.first = gapOf(o.x, o.z); o.log = []; o.vertex = false; paint(); }
    function model() { let x = null; route = []; for (let e = 6; e > -4; e -= 0.25) route.push(x = center(o.c, Math.pow(10, e), x)); steps.reset(); }
    const sig = L.slider({ label: "Centering \u03c3", min: 0, max: 1, step: 0.05, value: o.sigma, fmt: v => v.toFixed(2), onChange: v => { o.sigma = v; paint(); } });
    const price = L.slider({ label: "Cost of plant 2", min: 10, max: 40, step: 5, value: 30, fmt: v => "$" + v + "/MWh", onChange: v => { o.c = [10, v, 50]; model(); } });
    const steps = L.steps({ step() { if (!next) return false; o.log.push({ sigma: o.sigma, share: next.share, gap: gapOf(next.x, next.z), x: next.x }); o.x = next.x; o.z = next.z; paint(); return !!next; }, reset: begin, every: 600 });
    const crossing = L.button("Crossover", () => { o.x = tie() && o.x[0] < 60 ? VERTEX[2] : BEST; o.vertex = true; paint(); });
    L.check("Show the path of the simplex method", v => { o.simplex = v; left.render(); });
    left.drag({ at: () => o.start, set: (a, b) => { a = LX.clamp(Math.round(a), 1, 79); o.start = [a, LX.clamp(Math.round(b), Math.max(1, 41 - a), Math.min(59, 99 - a))]; if (o.start[0] === START[0] && o.start[1] === START[1]) o.start = START; steps.reset(); }, step: 5 });
    L.goals([["straight", "With \u03c3 = 0 every step aims at the optimum itself. Run to the end and count the steps."],
      ["six", "Start again from (2, 58) and bring the gap below $1 in six steps or fewer. You may change \u03c3 before every step."],
      ["tie", "Give plant 2 the cost of plant 1 and run to the end. Where does the method stop? Then use crossover."]]);
    model();
    L.demo(st => {
      const put = (c2, start, list, n) => { o.c = [10, c2, 50]; price.set(c2); o.start = start; model(); for (let i = 0; i < n; i++) { o.sigma = list[Math.min(i, list.length - 1)]; paint(); steps.step(); } o.sigma = list[Math.min(n, list.length - 1)]; sig.set(o.sigma); paint(); return true; };
      if (st === "mid") return put(30, START, [0], 4);
      if (st === "start") return put(30, START, [0], 0);
      if (st === "center") return put(30, START, [1, 0], 1);
      if (st === "end") return put(30, START, [1, 0.1], 6);
      if (st === "tie") return put(10, START, [0.2], 8);
      if (st === "cross") { put(10, START, [0.2], 8); crossing.click(); return true; }
    });
  });
})();
