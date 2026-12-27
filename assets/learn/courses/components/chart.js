/* chart.js — CX.chart(host, spec): the chart a Python cell asks for with course_tools.chart(), drawn with LX.Plot in the
   colors of the course. spec = {kind: line|step|area|bar|stack|dots, x: [numbers or names], series: {name: [values]},
   xlabel, ylabel, title, marks: [[x, y, label]], refs: [[y, label]], ymin, ymax}; page scripts may call it too.
   A series named after a technology gets that technology's color on every page; others take the course's series colors in
   order. Pure parts (Node): niceStep, axis, plotSpec. */
(function () {
  "use strict";
  function niceStep(span, n) {
    if (!(span > 0)) return 1;
    const raw = span / n, p = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / p;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p;
  }
  // round limits and a step for values from a to b, about n intervals; zero: include 0
  function axis(a, b, n, zero) {
    if (zero) { a = Math.min(0, a); b = Math.max(0, b); }
    if (a === b) { a -= Math.abs(a) * 0.1 || 1; b += Math.abs(b) * 0.1 || 1; }
    const s = niceStep(b - a, n || 4);
    return { min: +(Math.floor(a / s + 1e-9) * s).toPrecision(12), max: +(Math.ceil(b / s - 1e-9) * s).toPrecision(12), step: +s.toPrecision(12) };
  }
  function fmt(v) {
    const a = Math.abs(v);
    if (a >= 1e6) return (v / 1e6).toLocaleString("en-US", { maximumFractionDigits: 2 }).replace("-", "\u2212") + "M";
    return v.toLocaleString("en-US", { maximumFractionDigits: a >= 100 ? 1 : a >= 1 ? 2 : 4 }).replace("-", "\u2212");
  }
  // one format for all numbers of an axis: as many decimals as the finest of them needs ("0.0, 0.5, 1.0"), millions with an M
  function axisFmt(ticks) {
    const big = ticks.some(v => Math.abs(v) >= 1e6), of = v => +(big ? v / 1e6 : v).toPrecision(9);
    const dec = Math.max.apply(null, [0].concat(ticks.map(v => { const s = String(of(v)); return /e/.test(s) ? 6 : (s.split(".")[1] || "").length; }))), n = Math.min(dec, 6);
    return v => big && !v ? "0" : of(v).toLocaleString("en-US", { minimumFractionDigits: n, maximumFractionDigits: n }).replace("-", "\u2212") + (big ? "M" : "");
  }
  const steps = (a, b, s) => { const t = []; for (let v = a; v <= b + 1e-9 * s; v += s) t.push(+v.toPrecision(12)); return t; };
  const nth = k => k + (k % 100 > 10 && k % 100 < 14 ? "th" : ["th", "st", "nd", "rd"][k % 10] || "th");
  const TECH = [[/unserved|not served|\bshed\b/i, "--lx-ink"], [/\bbase\b/i, "--cx-base"], [/solar|\bpv\b/i, "--lx-solar"], [/wind/i, "--lx-wind"], [/peaker|\bct\b|oil/i, "--lx-pk"],
    [/\bmid\b|gas|ccgt|\bcc\b|coal/i, "--lx-cc"], [/batter|storage|discharg/i, "--lx-bat"], [/hydro\b|\bhydropower/i, "--lx-hyd"], [/geotherm/i, "--lx-geo"], [/demand response|shift/i, "--lx-dr"],
    [/\b(net )?(load|demand)\b/i, "--lx-demand"]];
  // one color per series: the technology's own, else the course's series colors in order; no color twice
  function colors(names) {
    const used = new Set(); let k = 0;
    return names.map(n => {
      const t = TECH.find(p => p[0].test(n) && !used.has(p[1]));
      if (t) { used.add(t[1]); return "var(" + t[1] + ")"; }
      k = k % 5 + 1; return "var(--cx-s" + k + ")";
    });
  }
  // the LX.Plot spec for a chart
  function plotSpec(c) {
    const names = Object.keys(c.series), cols = colors(names), cat = typeof c.x[0] === "string", n = c.x.length;
    const kind = c.kind || "line", xs = cat ? c.x.map((_, i) => i + 0.5) : c.x;
    const dx = n > 1 && !cat ? Math.min.apply(null, xs.slice(1).map((v, i) => v - xs[i]).filter(d => d > 0)) : 1;
    let lo = Infinity, hi = -Infinity;
    if (kind === "stack") xs.forEach((_, i) => { let p = 0, m = 0; names.forEach(s => { const v = c.series[s][i] || 0; if (v > 0) p += v; else m += v; }); lo = Math.min(lo, m); hi = Math.max(hi, p); });
    else names.forEach(s => c.series[s].forEach(v => { if (v != null) { lo = Math.min(lo, v); hi = Math.max(hi, v); } }));
    (c.refs || []).forEach(r => { lo = Math.min(lo, r[0]); hi = Math.max(hi, r[0]); });
    (c.marks || []).forEach(m => { lo = Math.min(lo, m[1]); hi = Math.max(hi, m[1]); });
    if (!isFinite(lo)) { lo = 0; hi = 1; }
    const ya = axis(c.ymin != null ? c.ymin : lo, c.ymax != null ? c.ymax : hi, 4, c.ymin == null && kind !== "line" && kind !== "dots" || lo >= 0 && lo < 0.4 * hi && c.ymin == null);
    if (c.ymin != null) ya.min = c.ymin; if (c.ymax != null) ya.max = c.ymax;
    const wide = kind === "step" || (kind === "stack" && !cat);
    let x;
    if (cat) x = { min: 0, max: n, ticks: c.x.map((t, i) => [i + 0.5, t, "middle"]) };
    else {
      const a = Math.min.apply(null, xs) - (kind === "bar" ? dx / 2 : 0), b = Math.max.apply(null, xs) + (wide ? dx : kind === "bar" ? dx / 2 : 0), s = niceStep(b - a, 6), t = [];
      const day = b - a >= 18 && b - a <= 48.001 && /hour/i.test(c.xlabel || "") ? 6 : /hour/i.test(c.xlabel || "") && b - a > 48 && b - a <= 336 ? 24 : s;
      const at = steps(Math.ceil(a / day - 1e-9) * day, b, day), f = axisFmt(at); at.forEach(v => t.push([v, f(v)]));
      x = { min: a, max: b === a ? a + 1 : b, ticks: t };
      if (t.length * (2 + Math.max.apply(null, t.map(q => q[1].length))) > 36) x.ticksN = t.filter((_, i) => i % 2 === 0);   /* on a phone every second label, before two of them touch */
    }
    const yf = axisFmt(steps(ya.min, ya.max, ya.step));
    const out = { x, y: { min: ya.min, max: ya.max, step: ya.step, fmt: yf, unit: c.ylabel || "", zero: ya.min < 0 }, title: c.title || null, lines: [], bars: [], marks: [], refs: [] };
    const widest = Math.max.apply(null, steps(ya.min, ya.max, ya.step).map(v => yf(v).length));
    out.margin = { l: Math.max(40, 14 + 7 * widest), t: c.ylabel ? 22 : 12, b: c.xlabel ? 28 : 24 };
    if (kind === "bar") {
      const w = 0.8 * (cat ? 1 : dx) / names.length;
      names.forEach((s, k) => c.series[s].forEach((v, i) => { if (v != null) out.bars.push({ x0: xs[i] - 0.4 * (cat ? 1 : dx) + k * w, x1: xs[i] - 0.4 * (cat ? 1 : dx) + (k + 1) * w, y0: 0, y1: v, color: cols[k] }); }));
    } else if (kind === "stack") {
      xs.forEach((v, i) => { let p = 0, m = 0; names.forEach((s, k) => { const h = c.series[s][i] || 0; if (!h) return; const from = h > 0 ? p : m; if (h > 0) p += h; else m += h;
        out.bars.push({ x0: cat ? v - 0.35 : v, x1: cat ? v + 0.35 : v + dx, y0: from, y1: from + h, color: cols[k] }); }); });
    } else names.forEach((s, k) => out.lines.push({ pts: xs.map((v, i) => [v, c.series[s][i]]), color: cols[k], step: kind === "step" ? dx : 0, dots: kind === "dots", width: kind === "dots" ? 0 : 2.4, area: kind === "area" ? 0.18 : 0 }));
    (c.refs || []).forEach(r => out.refs.push({ y: r[0], label: r[1], dash: "5 4" }));
    (c.marks || []).forEach(m => out.marks.push({ x: m[0], y: m[1], label: m[2] }));
    if (names.length > 1) out.legend = names.map((s, k) => ({ label: s, color: cols[k] }));
    out.aria = (c.title ? c.title + ". " : "") + names.join(", ") + (c.xlabel ? " by " + c.xlabel.toLowerCase() : "") + ". The table below the chart lists the values.";
    const show = n > 48 ? xs.map((_, i) => i).filter(i => i % Math.ceil(n / 48) === 0) : xs.map((_, i) => i);
    out.text = { head: [c.xlabel || "x"].concat(names), rows: show.map(i => [cat ? c.x[i] : fmt(c.x[i])].concat(names.map(s => c.series[s][i] == null ? "" : fmt(c.series[s][i])))), note: show.length < n ? "Every " + nth(Math.ceil(n / 48)) + " value of " + n + "." : null };
    const at = v => { if (cat) return Math.max(0, Math.min(n - 1, Math.floor(v))); let best = 0; xs.forEach((q, i) => { if (wide ? q <= v : Math.abs(q - v) < Math.abs(xs[best] - v)) best = i; }); return best; };
    out.tip = v => { const i = at(v); return "<b>" + esc((c.xlabel && !cat ? c.xlabel + " " : "") + (cat ? c.x[i] : fmt(c.x[i]))) + "</b>" + names.map(s => "<br>" + esc(s) + ": " + (c.series[s][i] == null ? "none" : esc(fmt(c.series[s][i])))).join(""); };
    out.tipStep = cat ? 1 : dx;
    return out;
  }
  const esc = s => String(s).replace(/[&<>"]/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
  if (typeof module !== "undefined" && module.exports) module.exports = { niceStep, axis, fmt, axisFmt, nth, plotSpec, colors };
  if (typeof window === "undefined" || !window.LX) return;

  const LX = window.LX, CX = window.CX = window.CX || {};
  CX.axis = axis; CX.fmt = fmt; CX.axisFmt = axisFmt; CX.plotSpec = plotSpec;
  CX.chart = function (host, c, o) {
    const box = LX.H("div", { class: "cx-chart" }, host), P = LX.Plot(box, Object.assign({ text: "Values" }, o || {}));
    const s = plotSpec(c); s.height = c.height || 240; s.heightN = 210;
    if (s.title) { P.el.before(LX.H("p", { class: "cx-chart-h", text: s.title })); s.title = null; }   // as text above the drawing: it can wrap, and it never meets the unit of the axis
    P.render(s);
    if (c.xlabel) { const p = LX.H("p", { class: "cx-xlabel", text: c.xlabel }); P.el.after(p); }
    return P;
  };
})();
