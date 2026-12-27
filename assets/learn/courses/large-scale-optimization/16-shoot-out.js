/* 16-shoot-out.js — the lab of the session on computational experiments: one record of runs, summed up in several ways.
   The record (data file race_runs.json): twelve planning models, solved by four methods and in one piece, with both bounds after
   every round. A target gap turns it into a table of times. A summary and a reference turn the table into a headline. The reader
   changes the gap, the summary, the reference and the set of methods, and sees which statements survive the change. The
   performance profile of the same table stands above it; it needs no reference and no number for a run that failed.
   Pure model (Node: _tests/courses/test_c2-16-shoot-out.js): unpack, timesTo, summary, against, ratios, share, wins. */
(function () {
  "use strict";
  const LIMIT = 10;   // seconds: the time limit of the recorded runs
  function unpack(file) {
    const c = file.columns, runs = c.regions.map(() => c.methods.map(() => []));
    c.case.forEach((i, k) => runs[i][c.method[k]].push([c.seconds[k], c.lower[k], c.upper[k]]));
    return { names: c.methods, cases: c.regions.map((r, i) => ({ regions: r, weeks: c.weeks[i], rows: c.rows[i] })), runs };
  }
  // seconds until the gap (upper - lower) / upper is at most `gap`; Infinity if the run ended before
  const timesTo = (runs, gap) => runs.map(row => row.map(run => { const hit = run.find(r => r[2] - r[1] <= gap * r[2]); return hit ? hit[0] : Infinity; }));
  const capped = v => Math.min(v, LIMIT);
  // one number for method s against the method ref: kind "mean" and "geo" average the ratios, "total" divides the totals
  function against(T, kind, s, ref) {
    const r = T.map(row => capped(row[s]) / capped(row[ref])), add = a => a.reduce((x, y) => x + y, 0);
    if (kind === "total") return add(T.map(row => capped(row[s]))) / add(T.map(row => capped(row[ref])));
    return kind === "geo" ? Math.exp(add(r.map(Math.log)) / r.length) : add(r) / r.length;
  }
  const summary = (T, kind, ref) => T[0].map((_, s) => against(T, kind, s, ref));
  // the times of method s divided by the best time of the methods in `set`, instance by instance
  const ratios = (T, s, set) => T.map(row => { const best = Math.min(...set.map(k => row[k])); return isFinite(row[s]) ? row[s] / best : Infinity; });
  const share = (r, tau) => r.filter(v => v <= tau * (1 + 1e-12)).length / r.length;
  const wins = (T, set) => T[0].map((_, s) => set.includes(s) ? ratios(T, s, set).filter(v => v === 1).length : 0);
  if (typeof module !== "undefined" && module.exports) module.exports = { LIMIT, unpack, timesTo, summary, against, ratios, share, wins };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX;
  CX.lab("c2-16-shoot-out", function (L, files) {
    const D = unpack(files.race_runs), STOPS = [0.2, 0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001], CLS = ["s1", "s2", "s3", "s4", "ink"];
    const KEYS = ["b", "c", "a", "f", "w"], FULL = ["Benders decomposition", "column generation", "ADMM", "the first-order method", "the whole model in one piece"];
    const Up = s => s[0].toUpperCase() + s.slice(1), four = [0, 1, 2, 3], TOP = 7, N = D.cases.length;
    const pct = v => { const p = v * 100; return (p < 10 ? p.toFixed(1) : p.toFixed(0)).replace(/\.0$/, "") + "%"; };
    const o = { stop: 4, kind: "mean", ref: 0, whole: false };
    let T = null, seen = {}, turned = new Set(), first = {};   // seen: references tried at this gap; first: methods that were fastest on most instances
    const set = () => o.whole ? [0, 1, 2, 3, 4] : four, narrow = () => L.stage.clientWidth < 480;

    const plane = CX.Plane(L.stage, {
      x: [0, TOP], y: [0, 1.06], get ratio() { return narrow() ? 0.74 : 0.45; }, max: 220, margin: { l: 78 }, ticks: false, xlabel: "Time divided by the fastest time", ylabel: "Share of the instances",
      draw(P) {
        const h = 0.6 * 1.06 / (P.h - 58), w = 0.6 * TOP / (P.w - 92);   // half a hairline, in data units
        for (let k = 0; k <= TOP; k++) { P.poly([[k - w, 0], [k + w, 0], [k + w, 1.06], [k - w, 1.06]], "soft"); if (k < TOP) P.text(k, 0, String(2 ** k), { dy: 18, anchor: "middle", cls: "soft" }); }
        [0, 0.25, 0.5, 0.75, 1].forEach(v => { P.poly([[0, v - h], [TOP, v - h], [TOP, v + h], [0, v + h]], "soft"); P.text(0, v, v * 100 + "%", { dx: -8, dy: 5, anchor: "end", cls: "soft" }); });
        set().slice().reverse().forEach(s => {
          const up = (s - 2) * 0.005, r = ratios(T, s, set()).filter(isFinite).sort((a, b) => a - b), pts = [];   // up: keeps equal curves apart
          let y = 0; r.forEach((v, i) => { const x = Math.log2(v); pts.push([x, y + up], [x, (i + 1) / N + up]); y = (i + 1) / N; });
          pts.push([TOP, y + up]); if (r.length && r[0] === 1) pts.shift();
          P.line(pts, CLS[s] + " thick" + (s === 4 ? " dash" : ""));
        });
      }
    });
    const table = L.table(); table.el.style.lineHeight = "1.15";   // twelve rows: a little closer than usual
    L.reads({ b: ["Benders", "s1"], c: ["Columns", "s2"], a: ["ADMM", "s3"], f: ["First order", "s4"], w: ["Whole model", "ink"], wins: "Fastest on" });

    const claim = (s, ref, v) => FULL[s] + " takes " + (v >= 2 ? v.toFixed(1) + " times as long as " : v >= 1 ? pct(v - 1) + " longer than " : pct(1 - v) + " less time than ") + FULL[ref] + ".";
    const biggest = s => { const t = T.map(r => capped(r[s])); return Math.max(...t) / t.reduce((a, b) => a + b, 0); };
    function paint() {
      T = timesTo(D.runs, STOPS[o.stop]);
      const S = summary(T, o.kind, o.ref), won = wins(T, set());
      const rival = four.filter(s => s !== o.ref).reduce((a, s) => S[s] < S[a] ? s : a, o.ref === 0 ? 1 : 0);
      // a method that looks slower from here, while from its own side the present reference looked slower
      const flip = o.kind === "mean" ? four.find(s => s !== o.ref && seen[s] && S[s] > 1 && against(T, "mean", o.ref, s) > 1) : undefined;
      let say, tone = "";
      if (o.whole) say = "None of the four methods is the fastest anywhere. The simplex method solves the whole model in less time on all " + N + " instances.";
      else if (flip !== undefined) { say = Up(claim(flip, o.ref, S[flip])) + " With the reference turned around, " + claim(o.ref, flip, against(T, "mean", o.ref, flip)) + " Each looks slower than the other."; tone = "no"; }
      else say = Up(claim(rival, o.ref, S[rival])) + (o.kind === "geo" ? " This holds from either side: turned around, the ratio is the reciprocal." : o.kind === "total" ? " A single instance makes up " + pct(biggest(o.ref)) + " of the total of " + FULL[o.ref] + "." : " This is a mean of ratios: another reference may say the opposite.");
      if (four.some(s => T.some(r => !isFinite(r[s]))) && !o.whole) say += " Runs over " + LIMIT + " s count as " + LIMIT + " s.";
      L.say(say, tone);
      KEYS.forEach((k, s) => L.read(k, s === 4 && !o.whole ? "not in the set" : s === o.ref ? "1, the reference" : CX.fmt(+S[s].toPrecision(3)) + " times"));
      L.read("wins", set().filter(s => won[s]).map(s => D.names[s] + " " + won[s]).join("<br>"));
      const thin = narrow(), head = [thin ? "Regions, weeks" : "Seconds to a gap of " + STOPS[o.stop] * 100 + "%"].concat(set().map(s => D.names[s]));
      table.set({ head, rows: D.cases.map((c, i) => [thin ? c.regions + ", " + c.weeks : c.regions + " regions, " + c.weeks + " weeks"].concat(set().map(s => {
        const v = T[i][s], best = Math.min(...set().map(k => T[i][k])); return isFinite(v) ? { t: v < 1 ? v.toFixed(3) : v.toFixed(2), nr: 1, cls: v === best ? "on" : "" } : { t: (thin ? "> " : "over ") + LIMIT, nr: 1, cls: "dim" };
      }))) });
      if (!o.whole) four.forEach(s => { if (won[s] > N / 2) first[s] = 1; });
      if (flip !== undefined) L.win("a");
      if (o.kind === "geo" && turned.size > 1) L.win("b");
      if (first[0] && first[3]) L.win("c");
      if (o.whole && four.every(s => !won[s])) L.win("d");
      plane.aria("Performance profile. " + set().map(s => { const r = ratios(T, s, set()); return D.names[s] + ": fastest on " + pct(share(r, 1)) + ", within 4 times the fastest on " + pct(share(r, 4)) + " of the instances"; }).join(". ") + ".");
      plane.render();
    }
    const gap = L.slider({ label: "Gap to reach", min: 0, max: STOPS.length - 1, step: 1, value: o.stop, fmt: v => STOPS[v] * 100 + "%", onChange: v => { o.stop = v; seen = { [o.ref]: 1 }; paint(); } });
    const kind = L.choice("Summary", [["mean", "Mean of the ratios"], ["geo", "Geometric mean"], ["total", "Ratio of the totals"]], v => { o.kind = v; seen = { [o.ref]: 1 }; turned = new Set([o.ref]); paint(); }, "mean");
    const ref = L.choice("Reference", four.map(s => [s, D.names[s]]), v => { o.ref = v; seen[v] = 1; turned.add(v); paint(); }, 0);
    const whole = L.check("Add the whole model, solved in one piece", v => { o.whole = v; paint(); });
    L.goals([["a", "Find a gap and two methods of which each looks slower than the other."],
      ["b", "Find a summary of the ratios that says the same from either side."],
      ["c", "Change only the gap until another method wins most instances."],
      ["d", "Make all four methods lose on every instance."]]);
    seen[0] = 1; turned.add(0); paint();
    L.demo(st => {
      const put = (stop, k, r, w, was) => { gap.set(stop, true); kind.set(k, true); ref.set(r, true); whole.set(w, true); Object.assign(o, { stop, kind: k, ref: r, whole: w }); seen = { [was]: 1, [r]: 1 }; paint(); return true; };
      if (st === "mid") return put(2, "mean", 1, false, 2);
      if (st === "geo") return put(2, "geo", 1, false, 2);
      if (st === "whole") return put(4, "geo", 0, true, 0);
    });
  });
})();
