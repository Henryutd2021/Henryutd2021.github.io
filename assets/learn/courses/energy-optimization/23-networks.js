/* 23-networks.js: the lab of the session on a new line. Plant 1 at bus 1 (10 $/MWh) serves a town at bus 3 over an old path of two
   lines of 300 MW; plant 3 stands in the town (30 $/MWh). The reader gives the town a direct line, a stronger old path or a
   battery, of any size and at any cost per megawatt, and sees the flows of an hour and the cost of the year. The chart shows the
   sizes the reader has passed. No line is a point of its own beside the curve, which starts at a line of 0 MW in service.
   Pure model (Node: _tests/courses/test_c1-23-networks.js): dispatch, year. */
(function () {
  "use strict";
  const LOADS = [600, 300, 150], HOURS = [1000, 4000, 3760], C1 = 10, C3 = 30, PATH = 300;   // MW, h, $/MWh, MW
  const SHARE = 2 / 3;                       // of plant 1's output on the direct line: reactance x next to 2x
  const BATTERY = 124000, BACK = 0.85;       // $ per MW per year; share of the energy that the battery returns
  // one hour: kind "line", "path" or "battery", its size in MW (0: nothing is built), the load in MW
  function dispatch(kind, size, load) {
    const built = kind === "line" && size > 0, room = kind === "path" ? PATH + size : PATH;
    const top = built ? Math.min(size / SHARE, PATH / (1 - SHARE)) : room, p1 = Math.min(load, top);
    const battery = kind === "battery" ? Math.min(size, Math.max(0, load - room)) : 0;       // it helps when the old path is full
    return { p1, p3: load - p1 - battery, battery, direct: built ? SHARE * p1 : null, path: built ? (1 - SHARE) * p1 : p1, room };
  }
  // one year, in $: the congestion cost (for the battery the best case), the cost of the option, what the next megawatt saves
  function year(kind, size, price) {
    const congestion = s => LOADS.reduce((sum, d, i) => { const r = dispatch(kind, s, d); return sum + HOURS[i] * ((C3 - C1) * r.p3 + (C1 / BACK - C1) * r.battery); }, 0);
    const now = congestion(size), cost = size * (kind === "battery" ? BATTERY : kind === "path" ? 2 * price : price);
    const short = LOADS.reduce((h, d, i) => h + (kind === "line" && size > 0 && d > size / SHARE + 1e-9 ? HOURS[i] : 0), 0);   // hours in which the line holds plant 1 back
    return { congestion: now, cost, total: now + cost, next: kind === "line" && !size ? null : now - congestion(size + 1), short };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { LOADS, HOURS, SHARE, dispatch, year };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX, NONE = year("line", 0, 0).total, MAX = 500, STEP = 10, TOP = 48;
  CX.lab("c1-23-networks", function (L) {
    const o = { kind: "line", size: 100, price: 8000, load: 300, seen: { line: { 100: 1 }, path: {}, battery: {} } };
    const mil = (v, d) => (Math.abs(v) / 1e6).toFixed(d == null ? 1 : d), usd = v => "$" + Math.round(v).toLocaleString("en-US"), mw = v => CX.fmt(Math.round(v * 10) / 10) + " MW";
    const box = LX.H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px 24px;align-items:start" }, L.stage);
    const one = LX.H("div", { style: "min-width:0" }, box), two = LX.H("div", { style: "min-width:0" }, box);
    let r, y;   // the hour and the year now

    // ---------------------------------------------------------------- the town: a faint band for the limit, a solid line for the flow
    const AT = [[22, 38], [47, 68], [72, 38]], OWN = [84, 38], STORE = [84, 48];
    const net = CX.Plane(one, {
      x: [0, 100], y: [0, 86], equal: true, ticks: false, margin: { l: 4, r: 4, t: 4, b: 4 },
      draw(P) {
        const u = 1 / (P.px(1) - P.px(0)), wide = v => 1.5 + v / 40;   // data units per pixel; pixels for a flow
        const link = (a, b, flow, limit) => {
          const full = flow > limit - 1e-6, cls = full ? "warn" : "cx", w = wide(flow), n = Math.hypot(b[0] - a[0], b[1] - a[1]), v = [(b[0] - a[0]) / n, (b[1] - a[1]) / n], h = (9 + w * 1.5) * u;
          const band = P.line([a, b], cls); if (band) { band.style.strokeWidth = wide(limit) + 5; band.style.opacity = 0.2; }
          const line = P.line([a, b], cls); if (line) line.style.strokeWidth = w;
          const m = [(a[0] + b[0] + v[0] * h) / 2, (a[1] + b[1] + v[1] * h) / 2], q = [m[0] - v[0] * h, m[1] - v[1] * h], s = h * 0.52;
          P.poly([m, [q[0] - v[1] * s, q[1] + v[0] * s], [q[0] + v[1] * s, q[1] - v[0] * s]], cls + " solid");
          return mw(flow) + (full ? ", full" : "");
        };
        const t = link(AT[0], AT[1], r.path, r.room); link(AT[1], AT[2], r.path, r.room);
        const off = 12 + wide(r.room) / 2; P.text(36, 55, t, { dx: -off, anchor: "end" }); P.text(58, 55, t, { dx: off });
        if (r.direct != null) P.text(47, 38, link(AT[0], AT[2], r.direct, o.size), { dy: -11 - wide(o.size) / 2, anchor: "middle" });
        else P.text(47, 38, "no direct line", { dy: 5, anchor: "middle", cls: "soft" });
        P.line([AT[2], OWN], "ink thin");
        P.dot(AT[0][0], AT[0][1], { r: 6 + r.p1 / 60, cls: "s1" }); P.dot(AT[1][0], AT[1][1], { r: 6 }); P.dot(AT[2][0], AT[2][1], { r: 10 }); P.dot(OWN[0], OWN[1], { r: 5 + r.p3 / 60, cls: "s4" });
        const own = ["Bus 3", "load: " + mw(o.load), "plant 3: " + mw(r.p3)];
        if (o.kind === "battery") { P.line([AT[2], STORE], "ink thin"); P.dot(STORE[0], STORE[1], { r: 5 + r.battery / 80, cls: "bat" }); own.push("battery: " + mw(r.battery)); }
        P.text(AT[1][0], AT[1][1], "Bus 2", { dy: -15, anchor: "middle" });
        P.text(AT[0][0], AT[0][1], "Bus 1", { dy: 34, anchor: "middle" }); P.text(AT[0][0], AT[0][1], "plant 1: " + mw(r.p1), { dy: 53, anchor: "middle" });
        own.forEach((t, i) => P.text(AT[2][0], AT[2][1], t, { dy: 34 + 19 * i, anchor: "middle" }));
      }
    });

    // ---------------------------------------------------------------- the year against the size; the reader drags the size
    const chart = CX.Plane(two, {
      x: [0, MAX], y: [0, TOP], xlabel: "Size, MW", ylabel: "Million $ a year", ratio: 1.25, max: 420, margin: { l: 58, r: 16, t: 10, b: 46 },
      draw(P) {
        const at = Object.keys(o.seen[o.kind]).map(Number).sort((a, b) => a - b), v = at.map(s => year(o.kind, s, o.price)), rows = [];
        at.forEach((s, i) => { if (i && at[i - 1] === s - STEP) { const p = v[i - 1], q = v[i]; rows.push([s - STEP, p, s, q]); P.poly([[s - STEP, p.congestion / 1e6], [s, q.congestion / 1e6], [s, q.total / 1e6], [s - STEP, p.total / 1e6]], "cx"); } });
        P.line([[0, NONE / 1e6], [MAX, NONE / 1e6]], "ink thin dash");
        rows.forEach(w => { P.line([[w[0], w[1].congestion / 1e6], [w[2], w[3].congestion / 1e6]], "warn thick"); P.line([[w[0], w[1].total / 1e6], [w[2], w[3].total / 1e6]], "ink thick"); });
        P.line([[o.size, 0], [o.size, TOP]], "soft thin");
        P.dot(0, NONE / 1e6, { r: 6, cls: "ink ring" });
        P.text(MAX, NONE / 1e6, (o.kind === "line" ? "no line: " : "nothing built: ") + mil(NONE), { dx: -6, dy: -9, anchor: "end" });
        if (o.size || o.kind !== "line") [["congestion", "warn"], ["total", "ink"]].forEach(k => { if (y[k[0]] <= TOP * 1e6) P.dot(o.size, y[k[0]] / 1e6, { r: 7, cls: k[1] }); });
        if (y.total > TOP * 1e6) P.text(o.size, 45, "total " + mil(y.total) + ", above the chart", { dx: o.size > 250 ? -9 : 9, anchor: o.size > 250 ? "end" : "start" });
      }
    });

    L.reads({ congestion: ["Congestion cost, million $ a year", "warn"], cost: ["Cost of the option, million $ a year", "cx"], total: ["Total, million $ a year", "ink"], next: "The next megawatt saves, $ a year" });
    function words() {
      const gain = NONE - y.total, own = Math.abs(gain) < 5e4 ? "Counting its own cost, it is as good as doing nothing." : "Counting its own cost, it " + (gain > 0 ? "saves" : "loses") + " $" + mil(gain) + " million a year.", more = y.congestion - NONE;
      if (!o.size) return "Nothing is built. In the 1,000 hours with 600 MW the old path is full, and plant 3 produces 300 MW.";
      if (o.kind === "path") return (o.size < PATH ? "Each line of the old path carries " + mw(o.size) + " more. " : "The old path can now carry every load. ") + "Every megawatt is paid for on both lines. " + own;
      if (o.kind === "battery") return (o.size <= PATH ? "At best a megawatt of battery saves $" + CX.fmt(Math.round(1000 * (C3 - C1 / BACK))) + " a year, in the 1,000 hours with 600 MW. " : "With 300 MW the battery already replaces plant 3 completely. A larger one saves nothing more. ") + "Each megawatt costs $" + CX.fmt(BATTERY) + " a year. " + own;
      if (!y.short) return "The direct line can carry its share of every load. No congestion cost is left. " + own;
      const hours = "The direct line lets plant 1 produce " + mw(o.size / SHARE) + ", too little in " + (y.short === 8760 ? "every hour" : y.short.toLocaleString("en-US") + " hours") + " of the year. ";
      if (Math.abs(more) < 1e3) return "This line can just carry its share of 300 MW. The congestion cost is the same as without a line. " + own;
      return hours + "The congestion cost is $" + mil(more) + " million " + (more > 0 ? "higher" : "lower") + " than without a line. " + own;
    }
    function paint() {
      r = dispatch(o.kind, o.size, o.load); y = year(o.kind, o.size, o.price); o.seen[o.kind][o.size] = 1;
      L.say(words(), y.total < NONE - 5e4 ? "ok" : "");
      L.read("congestion", mil(y.congestion)); L.read("cost", mil(y.cost)); L.read("total", mil(y.total), y.total < NONE - 5e4 ? "ok" : ""); L.read("next", y.next == null ? "no line" : CX.fmt(Math.round(y.next)));
      if (o.kind === "line" && o.size === 200) L.win("a");
      if (o.kind === "line" && o.size === 400 && o.price === 8000) L.win("b");
      if (o.kind === "line" && o.size === 400 && Math.abs(y.total - NONE) < 1) L.win("c");
      if (o.kind === "path" && o.size === PATH && Math.abs(y.total - NONE) < 1) L.win("d");
      net.aria("The town at a load of " + o.load + " MW. Plant 1 produces " + mw(r.p1) + ", plant 3 " + mw(r.p3) + ". The old path carries " + mw(r.path) + (r.direct == null ? "." : ", the direct line " + mw(r.direct) + " with a limit of " + o.size + " MW."));
      chart.aria("Yearly cost against the size of the option. At " + o.size + " MW the congestion cost is " + mil(y.congestion) + " and the total " + mil(y.total) + " million dollars. Doing nothing costs " + mil(NONE) + ". The left and right arrow keys change the size.");
      net.render(); chart.render();
    }
    function resize(v) {   // the chart keeps every size on the way; a line of 0 MW does not count, because 0 stands for no line
      const to = LX.clamp(Math.round(v / STEP) * STEP, 0, MAX), low = o.kind === "line" ? STEP : 0;
      if (o.size >= low) for (let s = Math.max(low, Math.min(o.size, to)); s <= Math.max(o.size, to); s += STEP) o.seen[o.kind][s] = 1;
      o.size = to; size.set(to); paint();
    }
    chart.drag({ at: () => [o.size, 0], step: STEP, set: x => resize(x) });
    const kind = L.choice("What the town builds", [["line", "direct line"], ["path", "stronger old path"], ["battery", "battery"]], v => { o.kind = v; paint(); }, o.kind);
    const size = L.slider({ label: "Size", min: 0, max: MAX, step: STEP, value: o.size, unit: "MW", onChange: resize });
    const price = L.slider({ label: "Cost of a line per MW per year", min: 2000, max: 20000, step: 1000, value: o.price, fmt: v => "$" + CX.fmt(v), onChange: v => { o.price = v; paint(); } });
    const load = L.choice("Hour in the picture", LOADS.map(d => [d, d + " MW"]), v => { o.load = v; paint(); }, o.load);
    L.goals([["a", "Find the smallest direct line that does no harm: its congestion cost is no higher than with no line."],
      ["b", "The line costs $8,000 per megawatt. Find the limit with the lowest total."],
      ["c", "Keep this limit and raise the cost of the line until building no line is just as good. Is a smaller line better at that cost?"],
      ["d", "Make the old path strong enough to end the congestion. At what cost per megawatt is it as good as doing nothing?"]]);
    paint();
    L.demo(st => {
      const go = (k, s, f, d, from, to) => { o.kind = k; o.size = s; o.price = f; o.load = d; o.seen[k] = {}; for (let q = from; q <= to; q += STEP) o.seen[k][q] = 1; kind.set(k, true); size.set(s); price.set(f); load.set(d, true); paint(); return true; };
      if (st === "mid") return go("line", 100, 8000, 300, 10, 260);
      if (st === "best") return go("line", 400, 8000, 600, 10, 500);
      if (st === "tie") return go("line", 400, 15000, 600, 10, 500);
      if (st === "path") return go("path", 300, 8000, 600, 0, 400);
      if (st === "battery") return go("battery", 100, 8000, 600, 0, 200);
    });
  });
})();
