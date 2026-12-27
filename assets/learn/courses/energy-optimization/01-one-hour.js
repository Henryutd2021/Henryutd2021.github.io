/* 01-one-hour.js — the lab of the first session: a load moved across the supply curve of three plants.
   Each block is a plant: as wide as its capacity, as high as its running cost. The area left of the load is the cost of the
   hour, the height just right of it the cost of one more megawatt. The reader first marks the loads where that cost jumps;
   only then is it shown. Two capacities can be changed: one moves the average cost, the other the cost of the next megawatt.
   Pure model (Node: _tests/courses/test_c1-01-one-hour.js): PLANTS, dispatch, total, next, saved, jumps, marginal. */
(function () {
  "use strict";
  const PLANTS = [{ name: "Base", cls: "base", cost: 10 }, { name: "Mid", cls: "mid", cost: 40 }, { name: "Peaker", cls: "peak", cost: 100 }];
  const total = cap => cap.reduce((a, c) => a + c, 0);
  // the merit order: PLANTS stands in the order of the running costs; short is the load that no plant can serve
  function dispatch(load, cap) {
    let left = load;
    const P = cap.map(c => { const p = Math.min(c, left); left -= p; return p; });
    return { P, cost: P.reduce((s, p, i) => s + p * PLANTS[i].cost, 0), short: left };
  }
  // the cost of one more megawatt and the saving of one less, each as a difference of two costs; null when there is none
  function next(load, cap) { const more = dispatch(load + 1, cap); return more.short > 0 ? null : more.cost - dispatch(load, cap).cost; }
  function saved(load, cap) { return load < 1 || load > total(cap) ? null : dispatch(load, cap).cost - dispatch(load - 1, cap).cost; }
  // the first plant with room, by its place in the merit order; -1 when all are full
  const marginal = (load, cap) => dispatch(load, cap).P.findIndex((p, i) => p < cap[i]);
  // the loads at which the cost of one more megawatt changes
  const jumps = cap => cap.slice(0, -1).map((_, i) => total(cap.slice(0, i + 1)));
  if (typeof module !== "undefined" && module.exports) module.exports = { PLANTS, dispatch, total, next, saved, jumps, marginal };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  CX.lab("c1-01-one-hour", function (L) {
    const NOW = [400, 300, 200], XMAX = 1200, YMAX = 120, TOP = 1000;
    let load = 600, cap = NOW.slice(), marks = [], open = false, moved = false, verdict = null;
    const mw = v => CX.fmt(v) + " MW", usd = v => "$" + CX.fmt(v), nm = i => PLANTS[i].name;

    const plane = CX.Plane(L.stage, {
      x: [0, XMAX], y: [0, YMAX], xlabel: "Load, MW", ylabel: "Running cost, $/MWh", ratio: 0.85, max: 430, margin: { t: 36, r: 22 },
      draw(P) {
        const d = dispatch(load, cap), all = total(cap), avg = load ? d.cost / load : 0, dash = load > 0 && !d.short;
        const lx = P.px(load), ay = P.py(avg), x0 = P.px(0), y0 = P.py(0), top = P.py(YMAX); let x = 0;
        const put = (X, Y, t, a) => P.text(0, 0, t, Object.assign({ dx: X - x0, dy: Y - y0 }, a));      // text at a point in pixels
        cap.forEach((c, i) => {
          const p = PLANTS[i], box = (a, b, f) => P.poly([[a, 0], [b, 0], [b, p.cost], [a, p.cost]], p.cls + " " + f), w = 4 * p.name.length + 8;
          if (d.P[i] < c) box(x + d.P[i], x + c, "faint"); if (d.P[i] > 0) box(x, x + d.P[i], "solid");
          P.line([[x, 0], [x, p.cost], [x + c, p.cost], [x + c, 0]], p.cls);
          // the name stands above its block, clear of the average line, and steps aside for the load, toward the middle of the block
          let X = P.px(x + c / 2), Y = P.py(p.cost) - 9;
          if (i === 0 && dash) { if (!P.small) X = P.px(c) - w; if (ay > Y - 14 && ay < Y + 4) Y = ay - 6; }
          if (Math.abs(lx - X) < w) X = X < lx && lx - 2 * w + 8 > x0 ? lx - w : lx + w;
          put(X, Y, p.name, { anchor: "middle" }); x += c;
        });
        if (d.short) { P.poly([[all, 0], [load, 0], [load, YMAX], [all, YMAX]], "bad"); if (!P.small) put(lx + 8, y0 - 10, mw(d.short) + " short", { cls: "bad" }); }
        marks.forEach(m => P.line([[m, 0], [m, YMAX]], "good dash"));
        if (dash) { P.line([[0, avg], [load, avg]], "ink dash"); if (!P.small) put(lx - x0 > 68 ? x0 + 6 : lx + 10, ay - 6, "average"); }
        P.line([[load, 0], [load, YMAX]], "ink thick"); P.dot(load, YMAX, { r: 8, cls: "ink" }); put(lx, top - 15, mw(load), { anchor: "middle", cls: "ink b" });
        const n = next(load, cap); if (open && n != null) P.dot(load, n, { r: 8, cls: "cx" });
      }
    });

    L.reads({ out: "Base, Mid, Peaker, MW", cost: "Cost, $ per hour", avg: ["Average cost, $/MWh", "ink"], next: ["One more megawatt, $", "cx"] });
    // "Base is full", "Base and Mid are full"; empty when none is
    const full = d => { const f = PLANTS.filter((p, i) => d.P[i] >= cap[i]).map(p => p.name); return f.length > 1 ? f.slice(0, -1).join(", ") + " and " + f[f.length - 1] + " are full" : f.length ? f[0] + " is full" : ""; };
    // what the picture shows now, and what it means
    function sentence(d, n) {
      if (d.short > 0) return ["No dispatch exists: the plants can produce " + mw(total(cap)) + " and the load is " + mw(load) + ".", "no"];
      const m = marginal(load, cap), s = saved(load, cap), runs = m >= 0 && d.P[m] > 0 ? nm(m) + " runs at " + mw(d.P[m]) : "";
      if (!open) return [load === 0 ? "Nothing runs yet. Does the cost of one more megawatt jump here?" : [full(d), runs].filter(Boolean).join(", and ") + ". Does the cost of one more megawatt jump at this load?", ""];
      if (n == null) return ["Every plant is full. This load is served, but one more megawatt cannot be.", ""];
      if (load === 0) return ["Nothing runs. The first megawatt would come from Base and cost " + usd(n) + ".", ""];
      if (s !== n) return [nm(m - 1) + " is exactly full. One more megawatt comes from " + nm(m) + " and costs " + usd(n) + ". One less saves " + usd(s) + ".", ""];
      return [(m ? full(d) + ". " : "") + nm(m) + " has room for " + mw(cap[m] - d.P[m]) + ", so it is the marginal plant: one more megawatt costs " + usd(n) + ".", ""];
    }
    function paint() {
      const d = dispatch(load, cap), n = next(load, cap), ok = !d.short, avg = ok && load ? d.cost / load : null, was = dispatch(600, NOW).cost, said = verdict || sentence(d, n);
      L.read("out", ok ? d.P.map(CX.fmt).join(", ") : "none", ok ? "" : "no");
      L.read("cost", ok ? CX.fmt(d.cost) : "none", ok ? "" : "no");
      L.read("avg", avg == null ? "none" : avg.toFixed(2));
      L.read("next", !open ? "?" : n == null ? "cannot be served" : CX.fmt(n));
      L.say(said[0], said[1]);
      const same = i => cap[i] === NOW[i], at600 = load === 600 && ok;
      if (open && moved) {                                                                          // the other tasks need a move of their own
        if (same(0) && same(1) && avg && n > 4 * avg + 1e-9) L.win("b");
        if (at600 && d.cost < was && n === 40 && same(1)) L.win("c");
        if (at600 && d.cost === was && n > 40 && same(0)) L.win("d");
      }
      plane.aria("Supply curve of three plants. Load " + mw(load) + ", " + (ok ? "cost " + usd(d.cost) + " per hour" : "not served") + ". Left and right arrow keys move the load.");
      plane.render();
    }
    // the prediction: a mark is right where a plant is exactly full and another one follows
    function mark() {
      const j = jumps(cap), d = dispatch(load, cap), m = marginal(load, cap);
      if (d.short > 0 || m < 0) verdict = ["No jump to mark: " + (m < 0 && !d.short ? "every plant is full, and one more megawatt cannot be served." : "this load cannot be served."), "no"];
      else if (!j.includes(load)) verdict = ["No jump at " + mw(load) + ": " + (load ? "the megawatt before and the megawatt after come from the same plant, " + nm(m) + "." : "nothing runs yet, and Base has room."), "no"];
      else if (marks.includes(load)) verdict = ["This jump is marked already. Find the other one.", ""];
      else {
        marks.push(load);
        if (marks.length < j.length) verdict = ["Right. At " + mw(load) + " " + nm(m - 1) + " is full, and the next megawatt comes from " + nm(m) + ". One more jump is left.", "ok"];
        else { verdict = ["Right. The cost of one more megawatt jumps where a plant is full: at " + j.map(mw).join(" and ") + ". The readout shows it from now on.", "ok"]; show(); L.win("a"); }
      }
      paint();
    }
    function show() {
      const used = [bm, bs].includes(document.activeElement);
      open = true; moved = false; marks = []; bm.hidden = bs.hidden = true;
      if (used) plane.svg.focus({ preventScroll: true });       // the keyboard goes on at the drawing
    }
    const move = v => { load = LX.clamp(v, 0, TOP); moved = true; verdict = null; sl.set(load); paint(); };
    const resize = (i, v) => { cap[i] = v; moved = true; if (!open) marks = []; verdict = null; paint(); };
    plane.drag({ at: () => [load, 0], set: (x, y, key) => move(key ? load + 10 * Math.sign(x - load) : Math.round(x / 10) * 10), step: 10 });
    const sl = L.slider({ label: "Load", min: 0, max: TOP, step: 10, value: load, fmt: mw, onChange: move });
    const bm = L.button("Mark a jump here", mark, true), bs = L.button("Show the cost instead", () => { show(); verdict = null; paint(); });
    const sb = L.slider({ label: "Capacity of Base", min: 300, max: 700, step: 10, value: cap[0], fmt: mw, onChange: v => resize(0, v) });
    const sm = L.slider({ label: "Capacity of Mid", min: 100, max: 300, step: 10, value: cap[1], fmt: mw, onChange: v => resize(1, v) });
    L.goals([["a", "Predict first: move the load to the two places where the cost of one more megawatt jumps, and mark each one."],
      ["b", "With the plants as they are, find a load at which one more megawatt costs more than four times the average."],
      ["c", "At 600 MW, change one capacity so that the hour gets cheaper and one more megawatt still costs $40."],
      ["d", "At 600 MW, change the other capacity so that the hour costs the same and one more megawatt costs $100."]]);
    paint();
    L.demo(st => {
      const put = (l, c, o) => { load = l; cap = c.slice(); marks = []; verdict = null; if (o) show(); else { open = false; bm.hidden = bs.hidden = false; } sl.set(l); sb.set(c[0]); sm.set(c[1]); paint(); return true; };
      if (st === "mid") return put(600, NOW, true);
      if (st === "start") return put(600, NOW, false);
      if (st === "step") return put(400, NOW, true);
      if (st === "infeasible") return put(1000, NOW, true);
      if (st === "cheap") return put(600, [550, 300, 200], true);
      if (st === "tight") return put(600, [400, 200, 200], true);
    });
  });
})();
