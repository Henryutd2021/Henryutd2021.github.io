// r04-data.js — Research studio R4, "Data you can defend: sources, cleaning, licenses and provenance".
//
// Data (real, Southwest Power Pool 2025, from EIA Form EIA-930; the same raw extract as lesson B2):
//   assets/learn/data/b02-python-data.json  demand, wind and solar in MW from EIA's adjusted columns, before any cleaning;
//                                           index i = the hour ENDING at start_utc + i hours, in UTC (EIA-930 convention)
//   assets/learn/data/r04-data.json         the studio's text: the decisions and their options, the license cards, the
//                                           spatial-layer question, the exemplars, the rubric lines, sources with dates
//
// B2 finds the problems (a one-hour spike, frozen telemetry, 23- and 25-hour days). R4 is about defending what you do
// about them: for each problem the reader picks an option, the page cleans the real year with that option, and four
// reported numbers move (annual demand energy, the lowest hour of demand, the clock time of the peak hour, annual wind
// energy). A sensitivity table then varies one choice at a time, the log writes itself from the choices, and the reader
// finishes a data note. The rules are the course's own documented example (the data build step that
// makes Meridian Town's shapes): spikes under half the median, runs of 3 or more identical non-zero readings, gaps filled
// from the same hour on nearby valid days (7, then 21, then 45 days each side). The course's build fills demand from the
// rescaled day-ahead forecast, which this raw file does not carry, so here every column uses the same-hour rule.
//
// Local time follows the U.S. rule used in B2 (Central daylight time, UTC-5, from 08:00 UTC on the second Sunday in March
// to 07:00 UTC on the first Sunday in November; standard time, UTC-6, otherwise). The Node test checks it against B2's
// model and the ICU time-zone database.
//
// Shared components: LX.StepCards, LX.CardSort (the license sort), LX.Plot (the frozen week), LX.Flowchart,
// LX.CompareTable, LX.Checklist, LX.Exemplars, LX.Rubric. Lesson-local: the decision buttons, the four-number readout,
// the sensitivity table and the data-note form; CSS injected once with --lx-* tokens only.
//
// Flags are provisional (implausible, suspected), not proof; the same-hour
// fill is the same UTC hour (rows 24 apart); a night check on solar runs after cleaning and its failures are logged as a
// known limit; every log line carries its effect against the alternative; the spatial log records the coordinate systems
// the reader chose as proposed, not as processing done; the starter notebook learn/notebooks/r04-data.ipynb repeats the
// pipeline and asserts the same numbers.
//
// The pure model is exported for Node (_tests/learn/test_r04-data.js checks every number the page states).
(function () {
  "use strict";
  var HOUR = 3600000, WINDOWS = [7, 21, 45];
  var COLS = ["demand", "wind", "solar"];

  // ---------------------------------------------------------------- pure model
  function frame(file) {
    return { t0: Date.parse(file.start_utc + "Z"), n: file.demand.length, cols: { demand: file.demand, wind: file.wind, solar: file.solar } };
  }
  function nthSunday(y, month, k) { var dow = new Date(Date.UTC(y, month, 1)).getUTCDay(); return 1 + (7 - dow) % 7 + 7 * (k - 1); }
  function dstBounds(y) { return [Date.UTC(y, 2, nthSunday(y, 2, 2), 8), Date.UTC(y, 10, nthSunday(y, 10, 1), 7)]; }
  function centralOffset(ms) { var b = dstBounds(new Date(ms).getUTCFullYear()); return ms >= b[0] && ms < b[1] ? -5 : -6; }
  function pad(v) { return (v < 10 ? "0" : "") + v; }
  var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  // the clock reading of the START of row i's hour in a time base: "utc", "cst" (UTC-6 all year) or "local" (Central with
  // daylight saving); zone is the label a reader sees (UTC, CST, CDT)
  function clock(F, i, base) {
    var start = F.t0 + (i - 1) * HOUR, off = base === "utc" ? 0 : base === "cst" ? -6 : centralOffset(start);
    var t = new Date(start + off * HOUR);
    return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate(), h: t.getUTCHours(), off: off,
             zone: base === "utc" ? "UTC" : off === -5 ? "CDT" : "CST",
             date: t.getUTCFullYear() + "-" + pad(t.getUTCMonth() + 1) + "-" + pad(t.getUTCDate()) };
  }
  function dateText(iso) { var p = iso.split("-"); return (+p[2]) + " " + MONTHS[+p[1] - 1] + " " + p[0]; }
  function hourLabel(c) { return pad(c.h) + ":00–" + pad((c.h + 1) % 24) + ":00 " + c.zone + ", " + c.d + " " + MONTHS[c.m - 1]; }
  // rows per local day (hour start, Central with daylight saving): 9 March 2025 has 23, 2 November 25
  function localDays(F) {
    var keys = [], per = {};
    for (var i = 0; i < F.n; i++) { var k = clock(F, i, "local").date; if (!(k in per)) { per[k] = 0; keys.push(k); } per[k]++; }
    return keys.map(function (k) { return { date: k, hours: per[k] }; });
  }
  function median(a) {
    var v = a.filter(function (x) { return x != null; }).sort(function (x, y) { return x - y; }), n = v.length;
    return n % 2 ? v[(n - 1) / 2] : (v[n / 2 - 1] + v[n / 2]) / 2;
  }
  function meanSd(a) {
    var v = a.filter(function (x) { return x != null; }), n = v.length, s = 0, ss = 0, i;
    for (i = 0; i < n; i++) s += v[i];
    var m = s / n;
    for (i = 0; i < n; i++) ss += (v[i] - m) * (v[i] - m);
    return { mean: m, sd: Math.sqrt(ss / (n - 1)) };
  }
  // spike rules for demand: "half" (under half the median, the course's rule) or "sd3" (more than 3 standard deviations
  // below the mean); "keep" flags nothing
  function spikeFlags(a, rule) {
    var f = a.map(function () { return false; });
    if (rule === "keep") return f;
    var lim = rule === "sd3" ? (function (s) { return s.mean - 3 * s.sd; })(meanSd(a)) : 0.5 * median(a);
    a.forEach(function (v, i) { if (v != null && v < lim) f[i] = true; });
    return f;
  }
  function spikeLimit(a, rule) { if (rule === "sd3") { var s = meanSd(a); return s.mean - 3 * s.sd; } return 0.5 * median(a); }
  // frozen readings: runs of minRun or more identical non-zero values (0 = off); zeros are legitimate (solar at night)
  function runs(a, minRun) {
    var out = [], i = 0;
    while (i < a.length) {
      var j = i;
      while (j + 1 < a.length && a[j + 1] === a[i]) j++;
      if (a[i] && j - i + 1 >= minRun) out.push({ start: i, len: j - i + 1, value: a[i] });
      i = j + 1;
    }
    return out;
  }
  function runFlags(a, minRun) {
    var f = a.map(function () { return false; });
    if (minRun) runs(a, minRun).forEach(function (r) { for (var k = r.start; k < r.start + r.len; k++) f[k] = true; });
    return f;
  }
  // fill flagged hours: "drop" (leave them out of every total), "linear" (a straight line between the valid hours either
  // side), "same" (the mean of the same row on valid days nearby: 7, then 21, then 45 days each side, as the course's
  // data build does for wind and solar)
  function fill(a, flags, method) {
    var out = a.slice(), n = a.length, i, j, k;
    if (method === "drop") { for (i = 0; i < n; i++) if (flags[i]) out[i] = null; return out; }
    if (method === "linear") {
      i = 0;
      while (i < n) {
        if (!flags[i]) { i++; continue; }
        j = i; while (j < n && flags[j]) j++;
        var L = i > 0 ? a[i - 1] : a[j], R = j < n ? a[j] : L;
        for (k = i; k < j; k++) out[k] = L + (R - L) * (k - i + 1) / (j - i + 1);
        i = j;
      }
      return out;
    }
    for (i = 0; i < n; i++) {
      if (!flags[i]) continue;
      out[i] = 0;
      for (var w = 0; w < WINDOWS.length; w++) {
        var s = 0, c = 0;
        for (k = -WINDOWS[w]; k <= WINDOWS[w]; k++) { var q = i + 24 * k; if (k && q >= 0 && q < n && !flags[q]) { s += a[q]; c++; } }
        if (c) { out[i] = s / c; break; }
      }
    }
    return out;
  }
  // forcing every local day to 24 rows: the spring day gets a copy of its last standard-time hour where the clock jumped,
  // the autumn day loses its second 01:00 hour. Returns {a, added, dropped} (row indices in the original series).
  function dstForce(F, a) {
    var b = dstBounds(new Date(F.t0).getUTCFullYear());
    var add = Math.round((b[0] - F.t0) / HOUR) + 1;   // first row whose hour starts at the spring jump (08:00 UTC)
    var drop = Math.round((b[1] - F.t0) / HOUR) + 1;  // the row whose hour starts at 07:00 UTC in autumn: the second 01:00
    var out = a.slice(0, add).concat([a[add - 1]], a.slice(add, drop), a.slice(drop + 1));
    return { a: out, added: add - 1, dropped: drop };
  }
  var DEFAULT = { time: "label", spike: "half", frozen: 3, fill: "same" };
  // the whole pipeline for one set of choices: time, spike, frozen, fill (see DEFAULT; time "utc", "label", "cst", "force")
  function clean(F, ch) {
    ch = Object.assign({}, DEFAULT, ch || {});
    var flags = {}, out = {}, count = {};
    COLS.forEach(function (k) {
      var f = runFlags(F.cols[k], ch.frozen), sp = k === "demand" ? spikeFlags(F.cols[k], ch.spike) : null;
      count[k] = { frozen: f.filter(Boolean).length, spike: sp ? sp.filter(function (x, i) { return x && !f[i]; }).length : 0, runs: ch.frozen ? runs(F.cols[k], ch.frozen).length : 0 };
      if (sp) f = f.map(function (x, i) { return x || sp[i]; });
      flags[k] = f;
      out[k] = fill(F.cols[k], f, ch.fill);
    });
    var forced = null;
    if (ch.time === "force") COLS.forEach(function (k) { var r = dstForce(F, out[k]); out[k] = r.a; forced = r; });
    return { choice: ch, flags: flags, cols: out, count: count, forced: forced };
  }
  function sum(a) { var s = 0; for (var i = 0; i < a.length; i++) if (a[i] != null) s += a[i]; return s; }
  function argExt(a, sign) { var b = -1; for (var i = 0; i < a.length; i++) if (a[i] != null && (b < 0 || sign * a[i] > sign * a[b])) b = i; return b; }
  // the four reported numbers (and the rows): demand TWh, lowest hour (GW and when), peak hour (when, in the time base the
  // reader chose; UTC rows when labels are UTC), wind TWh
  function report(F, R) {
    var d = R.cols.demand, base = R.choice.time === "utc" ? "utc" : R.choice.time === "cst" ? "cst" : "local";
    var lo = argExt(d, -1), hi = argExt(d, 1);
    // with forced days the rows after the spring copy are one place late until the autumn drop: map back to the true row
    var row = function (i) { var f = R.forced; return !f ? i : i <= f.added ? i : i <= f.dropped ? i - 1 : i; };
    return {
      rows: d.length, hours: d.filter(function (v) { return v != null; }).length,
      demandTWh: sum(d) / 1e6, windTWh: sum(R.cols.wind) / 1e6, solarTWh: sum(R.cols.solar) / 1e6,
      minGW: d[lo] / 1e3, minAt: hourLabel(clock(F, row(lo), base)), peakGW: d[hi] / 1e3, peakAt: hourLabel(clock(F, row(hi), base)),
      peakHour: clock(F, row(hi), base).h, peakZone: clock(F, row(hi), base).zone
    };
  }
  var OPTIONS = {
    time: ["utc", "label", "cst", "force"],
    spike: ["keep", "half", "sd3"],
    frozen: [0, 2, 3, 4, 6, 12, 24],
    fill: ["drop", "linear", "same"]
  };
  // vary one decision at a time from the reader's choices: a row per alternative, with its four numbers
  function sensitivity(F, ch) {
    ch = Object.assign({}, DEFAULT, ch || {});
    var base = report(F, clean(F, ch)), rows = [];
    Object.keys(OPTIONS).forEach(function (key) {
      OPTIONS[key].forEach(function (opt) {
        if (opt === ch[key]) return;
        var c = Object.assign({}, ch); c[key] = opt;
        rows.push({ key: key, option: opt, rep: report(F, clean(F, c)) });
      });
    });
    return { base: base, rows: rows };
  }
  // the largest absolute change of each reported number across the alternatives of each decision
  function swings(S) {
    var out = {};
    S.rows.forEach(function (r) {
      var o = out[r.key] = out[r.key] || { demandTWh: 0, minGW: 0, windTWh: 0, peak: 0 };
      o.demandTWh = Math.max(o.demandTWh, Math.abs(r.rep.demandTWh - S.base.demandTWh));
      o.minGW = Math.max(o.minGW, Math.abs(r.rep.minGW - S.base.minGW));
      o.windTWh = Math.max(o.windTWh, Math.abs(r.rep.windTWh - S.base.windTWh));
      if (r.rep.peakAt !== S.base.peakAt) o.peak = 1;
    });
    return out;
  }
  // what each step changes, against the same pipeline with that step switched off (time in UTC, every value kept, the
  // frozen rule off) or, for the fill, against the other two fills; the other choices stay as the reader set them
  var FILLNAME = { drop: "left out", linear: "straight line", same: "same hour" }, effMemo = {};
  function stepEffects(F, ch) {
    ch = Object.assign({}, DEFAULT, ch || {});
    var key = JSON.stringify(ch); if (effMemo[key]) return effMemo[key];
    var rep = report(F, clean(F, ch)), alt = function (k, v) { var c = Object.assign({}, ch); c[k] = v; return report(F, clean(F, c)); }, e = {};
    var u = alt("time", "utc");
    e.time = ch.time === "utc" ? "peak hour " + rep.peakAt : "peak hour labeled " + rep.peakAt + " (" + u.peakAt + " in UTC)";
    if (ch.time === "force") e.time += "; wind " + f2(rep.windTWh) + " TWh (" + f2(u.windTWh) + " with the rows kept)";
    var k = alt("spike", "keep");
    e.spike = ch.spike === "keep" ? "none (no rule): lowest hour " + f1(rep.minGW) + " GW" : "lowest hour " + f1(rep.minGW) + " GW (" + f1(k.minGW) + " GW with every value kept)";
    var o = alt("frozen", 0);
    e.frozen = !ch.frozen ? "none (rule off): demand " + f2(rep.demandTWh) + " TWh, wind " + f2(rep.windTWh) + " TWh" :
      "demand " + f2(rep.demandTWh) + " TWh, wind " + f2(rep.windTWh) + " TWh (" + f2(o.demandTWh) + " and " + f2(o.windTWh) + " with the rule off)";
    e.fill = "demand " + f2(rep.demandTWh) + " TWh (" + OPTIONS.fill.filter(function (x) { return x !== ch.fill; }).map(function (x) { return FILLNAME[x] + ": " + f2(alt("fill", x).demandTWh); }).join("; ") + ")";
    effMemo[key] = e;
    return e;
  }
  // a check the rules do not make: solar above 5% of its cleaned peak in hours starting 00:00 to 03:00 local time (lesson
  // B2's physics check); filled = those hours that the fill wrote
  function nightSolar(F, R) {
    var s = R.cols.solar, mx = 0, n = 0, filled = 0, i;
    for (i = 0; i < s.length; i++) if (s[i] != null && s[i] > mx) mx = s[i];
    var row = function (j) { var f = R.forced; return !f ? j : j <= f.added ? j : j <= f.dropped ? j - 1 : j; };
    for (i = 0; i < s.length; i++) if (s[i] != null && s[i] > 0.05 * mx && clock(F, row(i), "local").h < 4) { n++; if (R.flags.solar[row(i)]) filled++; }
    return { hours: n, filled: filled, limitMW: 0.05 * mx };
  }
  // the three quantities against the raw file, in percent, and whether the peak's clock label moved (a relabelling)
  var QTY = ["demandTWh", "minGW", "windTWh"];
  function vsRaw(rep, raw) {
    var pct = {};
    QTY.forEach(function (k) { pct[k] = 100 * (rep[k] - raw[k]) / raw[k]; });
    var most = QTY.slice().sort(function (a, b) { return Math.abs(pct[b]) - Math.abs(pct[a]); })[0];
    return { pct: pct, most: Math.abs(pct[most]) < 0.005 ? null : most, peakMoved: rep.peakAt !== raw.peakAt };
  }
  // the year's demand with the flagged hours left out and with the same-hour fill, the reader's other choices kept
  function fillContrast(F, ch) {
    ch = Object.assign({}, DEFAULT, ch || {});
    var d = report(F, clean(F, Object.assign({}, ch, { fill: "drop" }))).demandTWh, s = report(F, clean(F, Object.assign({}, ch, { fill: "same" }))).demandTWh;
    return { drop: d, same: s, diff: s - d };
  }
  // the spatial log line from the reader's own picks: proposed coordinate systems, nothing processed yet
  function spatialLine(D, picks) {
    var Sp = D.spatial;
    if (!picks || !Sp.questions.every(function (q) { return picks[q.id]; })) return "";
    return Sp.log.replace("{buffer}", Sp.names[picks.buffer]).replace("{area}", Sp.names[picks.area]);
  }
  // the cleaning log, one line per step, from the choices (D: the studio's text for each option)
  function f1(v) { return (Math.round(v * 10) / 10).toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 }); }
  function f2(v) { return (Math.round(v * 100) / 100).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function f0(v) { return Math.round(v).toLocaleString("en-US"); }
  function logLines(F, R, D, why) {
    var ch = R.choice, c = R.count, rep = report(F, R), w = why || {};
    var opt = function (key) {
      var o = D.decisions[key].options.filter(function (x) { return String(x.id) === String(ch[key]); })[0];
      return { log: o.log.replace("{limit}", f0(spikeLimit(F.cols.demand, ch.spike))) };
    };
    var lines = [], e = stepEffects(F, ch), nt = nightSolar(F, R);
    lines.push({ key: "time", step: "Time base", what: opt("time").log, count: ch.time === "force" ? "1 hour copied (9 March), 1 hour dropped (2 November)" : "8,760 rows kept",
                 effect: e.time, why: w.time || "" });
    lines.push({ key: "spike", step: "Spike rule", what: opt("spike").log,
                 count: ch.spike === "keep" ? "0 hours flagged" : c.demand.spike + " demand hour" + (c.demand.spike === 1 ? "" : "s") + " flagged", effect: e.spike, why: w.spike || "" });
    lines.push({ key: "frozen", step: "Frozen-reading rule", what: opt("frozen").log,
                 count: ch.frozen ? COLS.map(function (k) { return k + " " + f0(c[k].frozen) + " h"; }).join(", ") : "none flagged", effect: e.frozen, why: w.frozen || "" });
    lines.push({ key: "fill", step: "Fill method", what: opt("fill").log,
                 count: f0(COLS.reduce(function (s, k) { return s + R.flags[k].filter(Boolean).length; }, 0)) + " flagged values " + (ch.fill === "drop" ? "left out" : "filled"), effect: e.fill, why: w.fill || "" });
    lines.push({ key: "check", step: "Night check (after cleaning)", what: "Solar above 5% of its cleaned peak in hours starting 00:00 to 03:00 local time: not fixed by these rules (a night rule is the next step, B2)",
                 count: nt.hours + " hours, " + nt.filled + " of them filled", effect: "", why: "" });
    lines.push({ key: "result", step: "Result", what: "Demand " + f2(rep.demandTWh) + " TWh; lowest hour " + f1(rep.minGW) + " GW; peak hour " + rep.peakAt + "; wind " + f2(rep.windTWh) + " TWh",
                 count: f0(rep.hours) + " of " + f0(rep.rows) + " demand rows with values", effect: "", why: "" });
    return lines;
  }
  // the data note as plain text: provenance from the data file's meta, the log, and the reader's own lines
  function dataNote(meta, F, R, D, notes, spatial) {
    var n = notes || {}, L = logLines(F, R, D, n.why), out = [], sp = spatialLine(D, spatial);
    out.push("DATA NOTE");
    out.push("Dataset: " + meta.title);
    out.push("Source: " + meta.source + " (" + meta.source_url + ")");
    out.push("Upstream files and SHA-256: " + meta.files.map(function (f) { return f.name + " " + f.sha256; }).join("; "));
    out.push("Accessed: " + meta.accessed);
    out.push("Extraction (before this note's cleaning): " + meta.not_cleaned + (meta.built_by ? " (" + meta.built_by + ")" : ""));
    if (D.input) { out.push("Input file: " + D.input.name + ", SHA-256 " + D.input.sha256); out.push("Cleaning code: " + D.input.code + ", or this page with the choices below"); }
    out.push("License: " + (n.licence || meta.license));
    out.push("Units: " + meta.units);
    out.push("Time: " + meta.time);
    out.push("Cleaning log:");
    L.forEach(function (l, i) { out.push("  " + (i + 1) + ". " + l.step + ": " + l.what + " [" + l.count + "]" + (l.effect ? " Effect: " + l.effect + "." : "") + (l.why ? " Why: " + l.why : "")); });
    if (sp) out.push(sp);
    out.push("Known limits: " + (n.limits || ""));
    out.push("Rerun: " + (n.rerun || ""));
    return out.join("\n");
  }
  // the December freeze for the chart: rows from..to (local dates 12 to 24 December), raw and filled
  function week(F, R, from, to) {
    var i0 = -1, i1 = -1;
    for (var i = 0; i < F.n; i++) { var dt = clock(F, i, "local").date; if (dt >= from && i0 < 0) i0 = i; if (dt <= to) i1 = i; }
    return { i0: i0, i1: i1, raw: F.cols.wind.slice(i0, i1 + 1), clean: R.cols.wind.slice(i0, i1 + 1), flags: R.flags.wind.slice(i0, i1 + 1) };
  }
  // the chart's text version: each flagged run in the window, split where the raw value changes (first and last hour,
  // length, the repeated raw value or "varies" for a spike, the mean after the fill) and a row per local day (raw mean,
  // mean after the fill, hours flagged)
  function weekText(F, W) {
    var n = W.raw.length, runs = [], days = [], byDay = {}, i = 0;
    var mean = function (a) { var v = a.filter(function (x) { return x != null; }); return v.length ? v.reduce(function (s, x) { return s + x; }, 0) / v.length : null; };
    while (i < n) {
      if (!W.flags[i]) { i++; continue; }
      var j = i; while (j + 1 < n && W.flags[j + 1] && W.raw[j + 1] === W.raw[i]) j++;
      var seg = W.raw.slice(i, j + 1);
      runs.push({ first: hourLabel(clock(F, W.i0 + i, "local")), last: hourLabel(clock(F, W.i0 + j, "local")), hours: j - i + 1,
                  value: seg.every(function (v) { return v === seg[0]; }) ? seg[0] : null, filled: mean(W.clean.slice(i, j + 1)) });
      i = j + 1;
    }
    for (i = 0; i < n; i++) {
      var c = clock(F, W.i0 + i, "local"), k = c.date;
      if (!byDay[k]) { byDay[k] = { label: c.d + " " + MONTHS[c.m - 1], raw: [], clean: [], flagged: 0 }; days.push(byDay[k]); }
      byDay[k].raw.push(W.raw[i]); byDay[k].clean.push(W.clean[i]); if (W.flags[i]) byDay[k].flagged++;
    }
    return { runs: runs, days: days.map(function (d) { return { label: d.label, raw: mean(d.raw), clean: mean(d.clean), flagged: d.flagged }; }) };
  }
  function weekHTML(F, W, fill) {
    var T = weekText(F, W), v = function (x) { return x == null ? "left out" : f0(x); };
    var said = { drop: "Left out: the flagged hours have no value, so they leave a hole in every total.", linear: "A straight line from the hour before each run to the hour after it.", same: "Each flagged hour takes the mean of the same UTC hour on nearby valid days." }[fill] || "";
    return "<p>SPP wind output, 12 to 24 December 2025 (local dates), raw and after your fill. " + said + "</p>" +
      '<table class="lx-facts"><caption>Flagged runs</caption><thead><tr><th scope="col">First hour</th><th scope="col">Last hour</th><th scope="col">Hours</th><th scope="col">Raw value, MW</th><th scope="col">After your fill, mean MW</th></tr></thead><tbody>' +
      (T.runs.length ? T.runs.map(function (r) { return "<tr><td>" + r.first + "</td><td>" + r.last + "</td><td>" + r.hours + "</td><td>" + (r.value == null ? "varies" : f0(r.value) + ", repeated") + "</td><td>" + v(r.filled) + "</td></tr>"; }).join("") : '<tr><td colspan="5">No hour flagged with your rules.</td></tr>') +
      '</tbody></table><table class="lx-facts"><caption>Each day</caption><thead><tr><th scope="col">Day</th><th scope="col">Raw mean, MW</th><th scope="col">After your fill, mean MW</th><th scope="col">Hours flagged</th></tr></thead><tbody>' +
      T.days.map(function (d) { return "<tr><td>" + d.label + "</td><td>" + f0(d.raw) + "</td><td>" + v(d.clean) + "</td><td>" + d.flagged + "</td></tr>"; }).join("") + "</tbody></table>";
  }
  var RAW = { time: "utc", spike: "keep", frozen: 0, fill: "same" };
  // the two data-note excerpts of the exemplars, written from the model so every number is the page's own
  function exemplarParts(F, meta, D) {
    var base = clean(F, DEFAULT), rb = report(F, base), raw = report(F, clean(F, RAW)), drop = report(F, clean(F, Object.assign({}, DEFAULT, { fill: "drop" })));
    var c = base.count, sp = F.cols.demand.indexOf(Math.min.apply(null, F.cols.demand)), when = clock(F, sp, "local");
    var weak = ["Data from ", { text: "EIA", note: "Which form, area, files, download date and license? A reader cannot find the same file." }, ". We ",
      { text: "removed outliers", note: "No rule and no count; and removing is not flagging: the hours vanish from every total." }, " and ",
      { text: "filled missing values", note: "EIA's adjusted file has no blanks: the gaps are the hours you flagged. Which method, and how many hours?" }, ", and ",
      { text: "converted times to local time", note: "Which zone, and what happened to the 23- and 25-hour days?" }, ". Annual demand was ",
      { text: "about " + f0(rb.demandTWh) + " TWh", note: "Raw or cleaned? Here both round to " + f0(rb.demandTWh) + " TWh (" + f2(raw.demandTWh) + " and " + f2(rb.demandTWh) + "), so only a log can say which." }, "."];
    var nt = nightSolar(F, base);
    var good = ["Source: ",
      { text: "EIA Form EIA-930 six-month BALANCE files, balancing authority SWPP, 2025, accessed " + dateText(meta.accessed) + ", SHA-256 " + meta.files.map(function (x) { return x.sha256.slice(0, 8); }).join("… and ") + "…", note: "Date and checksums let anyone confirm they downloaded the same EIA files." },
      ".\nExtraction: ", { text: "EIA's adjusted columns; each fuel's columns summed, negative values set to 0", note: "Even an extract changes values: the clipping belongs in the audit trail." },
      "; input file b02-python-data.json, SHA-256 ", { text: (D && D.input ? D.input.sha256.slice(0, 8) : "") + "…", note: "The extract itself, by its own checksum: the exact file this note's cleaning starts from." },
      ".\nLicense: ", { text: "EIA data public domain, cited with the date; the course's extract © 2026 Honglin Li, all rights reserved, used for study under its terms", note: "Two layers of terms: the numbers stay public domain whoever extracts them; the extract's notes and arrangement have their own." },
      ".\nTime: ", { text: "rows kept in UTC, hour ending; results labeled in Central time with daylight saving", note: "No hour is lost or doubled, and every clock time on the page is named." },
      ".\nSpikes: ", { text: "demand under half the median (" + f0(spikeLimit(F.cols.demand, "half")) + " MW): " + c.demand.spike + " hour, " + when.d + " " + MONTHS[when.m - 1] + ", " + f0(F.cols.demand[sp]) + " MW", note: "Rule, threshold, count and the value itself." },
      ", flagged as implausible; to check against SPP's records.\nFrozen: ",
      { text: "runs of 3 or more identical non-zero readings: demand " + f0(c.demand.frozen) + " h, wind " + f0(c.wind.frozen) + " h, solar " + f0(c.solar.frozen) + " h", note: "Counts per column, so the reader sees what each rule flagged." },
      "; suspected stuck feeds, as in the course's data build.\nFill: the same UTC hour on valid days within 7, 21 or 45 days, to keep the daily shape.\nEffect: ",
      { text: "annual demand " + f2(rb.demandTWh) + " TWh (raw " + f2(raw.demandTWh) + "); lowest hour " + f1(rb.minGW) + " GW (raw " + f1(raw.minGW) + ")", note: "Raw against cleaned: the reader sees what cleaning changed." }, "; ",
      { text: "leaving the flagged hours out would give " + f2(drop.demandTWh) + " TWh", note: "The rejected alternative and its effect: the choice is defended, not just made." },
      ".\nKnown limits: ", { text: nt.hours + " night hours still show solar above 5% of its peak, " + nt.filled + " of them filled; a night rule comes next", note: "A check the rules fail, reported rather than hidden." },
      ".\nRerun: ", { text: "the starter notebook r04-data.ipynb, with these four settings, prints the four numbers", note: "Anyone can rebuild the numbers from the note and one file." },
      ".\nValidation: ", { text: "not yet; studio R5 adds the verification log and a check against an independent source", note: "Proficient for R4's part, the audit trail: the rubric's verification log and validation come in R5." }, "."];
    return { weak: weak, good: good };
  }
  function exemplarsSpec(F, meta, D) {
    var P = exemplarParts(F, meta, D);
    return { title: "Two data notes for the same file", task: "Write the data note for your cleaned SPP 2025 file.", id: "r4-ex",
      answers: [{ key: "weak", label: "Weak answer", level: "Developing", parts: P.weak }, { key: "good", label: "Strong answer", level: "Proficient (audit trail)", parts: P.good }], lines: true,
      diff: [{ label: "Provenance", weak: "“EIA”", good: "Form, area, year, access date, checksums, extraction, license" },
             { label: "Each step", weak: "A verb", good: "Rule, threshold, count, and a flag called provisional" },
             { label: "Effect", weak: "One rounded number", good: "Raw against cleaned, and the rejected alternative" },
             { label: "Limits and rerun", weak: "None", good: "A failed check reported; a notebook that rebuilds the numbers" }],
      note: "Both notes are illustrative; every number in them is computed on this page from the raw file." };
  }
  // the no-JS version of the task (what to produce is the page's task card, above the interactive): the four numbers raw
  // and with the course's choices, the one-choice-at-a-time table, the license sort and the coordinate systems, as HTML
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  // glossary marks (double brackets around a slug, a bar and the words): as term spans for the no-JS blocks, or as words
  function rich(s) { return esc(s).replace(/\[\[([a-z0-9-]+)\|([^\]]+)\]\]/g, function (m, id, w) { return "<span class=\"lx-term\" data-" + "term=\"" + id + "\">" + w + "</span>"; }); }
  function plain(s) { return String(s).replace(/\[\[[a-z0-9-]+\|([^\]]+)\]\]/g, "$1"); }
  function staticTask(F, D, build) {
    var raw = report(F, clean(F, RAW)), S = sensitivity(F, DEFAULT), h = [];
    var v = function (rep, id) { return id === "peakAt" ? rep.peakAt : id === "minGW" ? f1(rep.minGW) + " GW" : f2(rep[id]) + " TWh"; };
    var lab = function (key, id) { return D.decisions[key].options.filter(function (o) { return String(o.id) === String(id); })[0].label; };
    h.push('<p class="lx-eyebrow">Four numbers, raw and with the course\'s choices</p>');
    h.push('<div class="lx-scroll-x"><table class="lx-facts"><thead><tr><th scope="col">Choices</th>' + D.numbers.map(function (n) { return '<th scope="col">' + esc(n.label) + "</th>"; }).join("") + "</tr></thead><tbody>");
    h.push("<tr><td>Raw: UTC labels, no rules</td>" + D.numbers.map(function (n) { return '<td class="n">' + esc(v(raw, n.id)) + "</td>"; }).join("") + "</tr>");
    h.push("<tr><td>The course's: " + ["time", "spike", "frozen", "fill"].map(function (k) { return esc(D.decisions[k].label.toLowerCase() + ": " + lab(k, DEFAULT[k]).replace(/ \(the course's rule\)/, "")); }).join("; ") + "</td>" +
      D.numbers.map(function (n) { return '<td class="n">' + esc(v(S.base, n.id)) + "</td>"; }).join("") + "</tr>");
    S.rows.forEach(function (r) {
      h.push("<tr><td>Change " + esc(D.decisions[r.key].label.toLowerCase()) + ": " + esc(lab(r.key, r.option).replace(/ \(the course's rule\)/, "")) + "</td>" +
        D.numbers.map(function (n) { return '<td class="n">' + esc(v(r.rep, n.id)) + "</td>"; }).join("") + "</tr>");
    });
    h.push("</tbody></table></div>");
    var c = clean(F, DEFAULT).count;
    h.push("<p>With the course's rules the counts match its data build: demand " + f0(c.demand.frozen + c.demand.spike) + " hours flagged (" + f0(build.demand_hours_flagged_as_implausible) +
      " in the build), wind " + f0(c.wind.frozen) + " (" + f0(build.frozen_hours_filled.wind) + "), solar " + f0(c.solar.frozen) + " (" + f0(build.frozen_hours_filled.solar) + ").</p>");
    h.push('<p class="lx-eyebrow">Licenses: what each source asks of you</p><div class="lx-scroll-x"><table class="lx-facts"><thead><tr><th scope="col">Source</th><th scope="col">Kind of terms</th><th scope="col">What they ask</th></tr></thead><tbody>');
    D.licences.cards.forEach(function (k) { var b = D.licences.bins.filter(function (x) { return x.id === k.bin; })[0]; h.push("<tr><td>" + esc(k.text) + "</td><td>" + esc(b.label) + "</td><td>" + rich(k.why) + "</td></tr>"); });
    h.push("</tbody></table></div>");
    var nt = nightSolar(F, clean(F, DEFAULT));
    h.push('<p class="lx-eyebrow">A check the rules do not pass</p><ul><li><b>Rule:</b> solar above 5% of its peak in hours starting 00:00 to 03:00 local time fails.</li>' +
      "<li><b>Result:</b> with the course's choices, " + nt.hours + " night hours fail, " + nt.filled + " of them written by the same-hour fill.</li>" +
      "<li><b>Next action:</b> the log reports it as a known limit; a night rule is the next step (B2).</li></ul>");
    h.push('<p class="lx-eyebrow">A spatial layer</p><p>' + rich(D.spatial.context) + "</p><p>" + rich(D.spatial.systems) + "</p><ul>");
    D.spatial.questions.forEach(function (q) { h.push("<li>" + esc(q.q) + " " + rich(q.why[q.answer]) + "</li>"); });
    h.push("</ul>");
    return h.join("\n");
  }
  var model = { staticTask: staticTask, dateText: dateText, RAW: RAW, exemplarParts: exemplarParts, exemplarsSpec: exemplarsSpec, HOUR: HOUR, WINDOWS: WINDOWS, DEFAULT: DEFAULT, OPTIONS: OPTIONS, frame: frame, dstBounds: dstBounds, centralOffset: centralOffset,
    clock: clock, hourLabel: hourLabel, localDays: localDays, median: median, meanSd: meanSd, spikeFlags: spikeFlags, spikeLimit: spikeLimit, runs: runs, runFlags: runFlags,
    fill: fill, dstForce: dstForce, clean: clean, report: report, sensitivity: sensitivity, swings: swings, logLines: logLines, dataNote: dataNote, week: week,
    stepEffects: stepEffects, nightSolar: nightSolar, vsRaw: vsRaw, fillContrast: fillContrast, spatialLine: spatialLine, weekText: weekText, weekHTML: weekHTML,
    rich: rich, plain: plain, f0: f0, f1: f1, f2: f2 };
  if (typeof module !== "undefined" && module.exports) module.exports = model;
  if (typeof window === "undefined" || !window.LX) return;

  // ---------------------------------------------------------------- view
  var LX = window.LX, H = LX.H;
  function injectCSS() {
    if (document.getElementById("r4-css")) return;
    var css = [
      ".r4-read{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}",
      ".r4-tile{display:grid;gap:2px;align-content:start;padding:9px 11px;border-radius:12px;border:1px solid var(--lx-line);background:var(--lx-surface)}",
      ".r4-tile .k{font-family:var(--lx-f-display);font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:var(--lx-ink-3)}",
      ".r4-tile .v{font-family:var(--lx-f-mono);font-weight:600;font-size:17px;color:var(--lx-ink);line-height:1.25}",
      ".r4-tile .r{font-size:12.5px;color:var(--lx-ink-3)}",
      ".r4-tile.moved{border-color:var(--lx-accent);box-shadow:inset 0 0 0 1px var(--lx-accent)}",
      ".r4-opts{display:grid;gap:8px}",
      ".r4-opts .lx-choice{text-align:left;justify-content:flex-start;font:inherit;font-size:15px;color:var(--lx-ink);background:var(--lx-surface)}",
      ".r4-opts .lx-choice .tag{margin-left:auto;font-size:12px;color:var(--lx-ink-3);white-space:nowrap}",
      ".r4-log{margin:0;padding:8px 10px;border-radius:10px;background:var(--lx-surface-2);border:1px solid var(--lx-line);font-family:var(--lx-f-mono);font-size:12.5px;line-height:1.5;color:var(--lx-ink);white-space:pre-wrap;word-break:break-word}",
      ".r4-tbl{border-collapse:collapse;font-size:13.5px;width:100%}",
      ".page-learn .r4-tbl>:not(caption)>*>*{background:transparent!important;color:inherit;box-shadow:none!important}",
      ".r4-tbl th,.r4-tbl td{position:relative;padding:5px 8px;border-bottom:1px solid var(--lx-line);text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}",   // relative: a cell's hidden screen-reader text stays inside the scrolling box
      ".r4-tbl th{font-family:var(--lx-f-display);font-weight:500;font-size:12px;color:var(--lx-ink-3)}",
      ".r4-tbl th[scope=row],.r4-tbl td.l{text-align:left;white-space:normal}",
      ".r4-tbl tr.base td,.r4-tbl tr.base th{font-weight:600;background:var(--lx-surface-2)!important}",
      ".r4-tbl td.big{color:var(--lx-bad);font-weight:600}",
      ".r4-form{display:grid;gap:10px}",
      ".r4-form label{display:grid;gap:4px;font-family:var(--lx-f-display);font-weight:500;font-size:14px;color:var(--lx-ink)}",
      ".r4-form textarea{font:inherit;font-size:14.5px;min-height:44px;padding:7px 10px;border-radius:10px;border:1px solid var(--lx-line-2);background:var(--lx-surface);color:var(--lx-ink);resize:vertical;width:100%}",
      ".r4-form .lx-hint{font-family:var(--lx-f-body,inherit);font-weight:400}",
      ".r4-row{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center}",
      ".r4-plan{margin:0;padding-left:1.2rem;font-size:14px;color:var(--lx-ink-2)} .r4-plan li{margin:3px 0}",
      ".r4-opts.compact{grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}",
      "@media (max-width:760px){.r4-read{grid-template-columns:repeat(2,minmax(0,1fr))}}",
      // on phones the sensitivity table becomes one card per row, each value with its label
      "@media (max-width:640px){.r4-tbl.cards thead{display:none}.r4-tbl.cards,.r4-tbl.cards tbody{display:block}" +
      ".r4-tbl.cards tr{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:2px 10px;padding:8px 0;border-bottom:1px solid var(--lx-line)}" +
      ".r4-tbl.cards th[scope=row]{grid-column:1/-1;border:0;padding:0 0 2px}.r4-tbl.cards td{border:0;padding:0;text-align:left;white-space:normal}" +
      ".r4-tbl.cards td::before{content:attr(data-l);display:block;font-size:11px;color:var(--lx-ink-3);font-weight:400}}"
    ].join("\n");
    H("style", { id: "r4-css", text: css }, document.head);
  }
  function saw(host, ok, html) { host.innerHTML = ""; H("div", { class: "lx-saw" + (ok ? "" : " no"), html: LX.icon(ok ? "check" : "question") + "<div>" + html + "</div>" }, host); }
  function val(rep, id) { return id === "peakAt" ? rep.peakAt : id === "minGW" ? f1(rep.minGW) + " GW" : f2(rep[id]) + " TWh"; }
  // the four numbers as tiles: now, and the raw value under it; tiles that just moved are outlined
  function Readout(host, D, raw) {
    var box = H("div", { class: "r4-read", role: "group", "aria-label": "Your four reported numbers" }, host), tiles = {};
    var live = H("p", { class: "lx-sr", "aria-live": "polite" }, host);
    D.numbers.forEach(function (n) { var t = H("div", { class: "r4-tile" }, box); H("span", { class: "k", text: n.label }, t); tiles[n.id] = { t: t, v: H("span", { class: "v" }, t), r: H("span", { class: "r", text: "raw: " + val(raw, n.id) }, t) }; });
    return { set: function (rep, prev) {
      var said = [];
      D.numbers.forEach(function (n) {
        var x = tiles[n.id], now = val(rep, n.id), was = prev ? val(prev, n.id) : now;
        x.v.textContent = now; x.t.classList.toggle("moved", now !== was);
        if (now !== was) said.push(n.label + ": " + was + " to " + now);
      });
      live.textContent = said.length ? "Changed: " + said.join("; ") + "." : "No number changed.";
    } };
  }
  function optLabel(D, key, id) { return D.decisions[key].options.filter(function (o) { return String(o.id) === String(id); })[0]; }

  function view(live, data, root) {
    var D = data.r04_data, F = frame(data.b02_python_data), meta = data.b02_python_data.meta, build = data.town_days.stats;
    var stored = LX.store.get("r4-choice", null) || {}, ch = Object.assign({}, RAW, stored), R = clean(F, ch), rep = report(F, R);
    var raw = report(F, clean(F, RAW)), picked = LX.store.get("r4-picked", {}) || {};
    function setChoice(key, id) {
      var prev = rep; ch[key] = id; picked[key] = true;
      LX.store.set("r4-choice", ch); LX.store.set("r4-picked", picked);
      R = clean(F, ch); rep = report(F, R);
      return prev;
    }
    // a decision card: the options, the readout, the verdict and the log line
    function decision(key, extra) {
      return function (act, api) {
        var dec = D.decisions[key], ro;
        H("p", { class: "lx-eyebrow", text: dec.q }, act);
        var opts = H("div", { class: "r4-opts" + (dec.options.length > 4 ? " compact" : ""), role: "group", "aria-label": dec.q }, act), fb = H("div", { "aria-live": "polite" }, act);
        var roBox = H("div", null, act); ro = Readout(roBox, D, raw); ro.set(rep);
        var more = H("div", null, act), logp = H("pre", { class: "r4-log", hidden: true }, act);
        var bs = dec.options.map(function (o) {
          var b = H("button", { class: "lx-choice", type: "button", "aria-pressed": picked[key] && String(ch[key]) === String(o.id) ? "true" : "false" }, opts);
          b.appendChild(document.createTextNode(o.label));
          b.addEventListener("click", function () {
            var prev = setChoice(key, o.id);
            bs.forEach(function (x, i) { x.setAttribute("aria-pressed", dec.options[i] === o ? "true" : "false"); });
            ro.set(rep, prev);
            saw(fb, o.verdict !== "bad", "<b>" + (o.verdict === "good" ? "Defensible." : o.verdict === "ok" ? "Defensible if you say so." : "Hard to defend.") + "</b> " + LX.rich(o.note));
            var line = logLines(F, R, D).filter(function (l) { return l.key === key; })[0];
            logp.hidden = false; logp.textContent = "Log: " + line.step + ": " + line.what + " [" + line.count + "] Effect: " + line.effect + ".";
            if (extra) extra(more, o);
            api.done();
          });
          return b;
        });
        if (extra) extra(more, null);
      };
    }
    // ---- step 1: predict
    function predictStep(act, api) {
      var q = D.predict, pick = LX.store.get("r4-predict", null), qty = D.numbers.filter(function (n) { return n.unit; });
      if (!qty.some(function (n) { return n.id === pick; })) pick = null;
      H("p", { class: "lx-eyebrow", text: q.q }, act);
      var g = H("div", { class: "lx-qbtns", role: "group", "aria-label": q.q }, act);
      var ro = Readout(H("div", null, act), D, raw); ro.set(raw);
      H("p", { class: "lx-hint", text: "The EIA-adjusted extract of SPP 2025, before this studio's cleaning, with UTC clock times. Step 6 compares your result with these raw values." }, act);
      qty.forEach(function (n) {
        var b = H("button", { class: "lx-choice", type: "button", "aria-pressed": pick === n.id ? "true" : "false", text: n.label }, g);
        b.addEventListener("click", function () {
          pick = n.id; LX.store.set("r4-predict", pick);
          [].forEach.call(g.children, function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
          api.done(); api.saw("Locked in. Now make the four choices one at a time and watch which tiles move.");
        });
      });
      if (pick) api.done();
    }
    // ---- step 4 extra: counts per column against the course's data build
    function frozenExtra(host) {
      host.innerHTML = "";
      if (!picked.frozen) return;
      var t = H("table", { class: "r4-tbl" }, H("div", { class: "lx-scroll-x" }, host)), hr = H("tr", null, H("thead", null, t));
      ["Column", "Hours flagged", "Runs", "The course's build (3 h)"].forEach(function (x, i) { H("th", { scope: "col", text: x, class: i ? "" : "l" }, hr); });
      var tb = H("tbody", null, t), bc = { demand: build.demand_hours_flagged_as_implausible, wind: build.frozen_hours_filled.wind, solar: build.frozen_hours_filled.solar };
      COLS.forEach(function (k) {
        var tr = H("tr", null, tb); H("th", { scope: "row", text: k }, tr);
        H("td", { text: f0(R.count[k].frozen + R.count[k].spike) }, tr); H("td", { text: f0(R.count[k].runs) }, tr); H("td", { text: f0(bc[k]) + (k === "demand" ? " (with the spike)" : "") }, tr);
      });
      var match = ch.frozen === 3 && ch.spike !== "keep" && COLS.every(function (k) { return R.count[k].frozen + R.count[k].spike === bc[k]; });
      H("p", { class: "lx-hint", text: match ? "Your counts match the course's data build exactly." : "Demand counts include the spike hour when your spike rule flags it." }, host);
    }
    // ---- step 5 extra: the December freeze, raw and filled
    function fillExtra(host) {
      host.innerHTML = "";
      var W = week(F, R, "2025-12-12", "2025-12-24"), n = W.raw.length, spans = [], i = 0;
      while (i < n) { if (!W.flags[i]) { i++; continue; } var j = i; while (j + 1 < n && W.flags[j + 1]) j++; spans.push({ x0: i, x1: j, color: "var(--lx-bad-soft)" }); i = j + 1; }
      var ticks = function (Wd) { var t = [], every = Wd < 480 ? 96 : 48; for (var k = 0; k < n; k += every) { var c = clock(F, W.i0 + k, "local"); t.push([k, c.d + (k === 0 || Wd >= 480 ? " Dec" : ""), k === 0 ? "start" : "middle"]); } return t; };
      var P = LX.Plot(host, { box: true, text: "Text version of the chart" });
      var mx = Math.max.apply(null, W.raw.concat(W.clean.filter(function (v) { return v != null; })));
      var flagged = W.flags.filter(Boolean).length;
      P.render({ x: { min: 0, max: n - 1, ticks: ticks }, y: { min: 0, max: Math.ceil(mx / 5000) * 5000, step: 5000, fmt: function (v) { return f0(v); } }, title: "Wind output, MW",
        height: 210, heightN: 180, margin: { l: 52, r: 8, t: 10, b: 22 }, spans: spans,
        lines: [{ values: W.raw, color: "var(--lx-ink-3)", width: 1.2, dash: "4 3" }, { values: W.clean, color: "var(--lx-wind)", width: 1.8 }],
        legend: [{ label: "Raw", color: "var(--lx-ink-3)", dash: "4 3" }, { label: "After your fill", color: "var(--lx-wind)" }],
        aria: "SPP wind output from 12 to 24 December 2025, raw and after your fill, with the " + flagged + " flagged hours shaded.",
        text: { html: weekHTML(F, W, ch.fill) } }, true);
      H("p", { class: "lx-hint", text: "Wind, 12 to 24 December (local dates). Shaded: hours your rules flagged. " + (ch.fill === "drop" ? "Left out, they leave a hole in every total." : ch.fill === "linear" ? "The straight-line fill removes the within-gap fluctuations and the daily cycle." : "The fill borrows the same UTC hour from nearby valid days.") }, host);
      var nt = nightSolar(F, R);
      H("p", { class: "lx-hint", text: "Check after cleaning: " + nt.hours + " night hours (starting 00:00 to 03:00 local) still show solar above 5% of its peak, " + nt.filled + " of them filled. Your log reports it as a known limit." }, host);
    }
    // ---- step 6: one choice at a time
    function sensStep(act, api) {
      var S = sensitivity(F, ch), pick = LX.store.get("r4-predict", null);
      var t = H("table", { class: "r4-tbl cards" }, H("div", { class: "lx-scroll-x" }, act)), hr = H("tr", null, H("thead", null, t));
      H("th", { scope: "col", class: "l", text: "Change one choice" }, hr);
      D.numbers.forEach(function (n) { H("th", { scope: "col", text: n.label }, hr); });
      var tb = H("tbody", null, t), b0 = H("tr", { class: "base" }, tb); H("th", { scope: "row", text: "Your choices" }, b0);
      D.numbers.forEach(function (n) { H("td", { text: val(S.base, n.id), "data-l": n.label }, b0); });
      S.rows.forEach(function (r) {
        var tr = H("tr", null, tb), o = optLabel(D, r.key, r.option);
        H("th", { scope: "row", text: D.decisions[r.key].label + ": " + o.label.replace(/ \(the course's rule\)/, "") }, tr);
        D.numbers.forEach(function (n) {
          var v = val(r.rep, n.id), big = n.id === "peakAt" ? v !== val(S.base, n.id) : n.id === "minGW" ? Math.abs(r.rep.minGW - S.base.minGW) > 1 : Math.abs(r.rep[n.id] - S.base[n.id]) > 1;
          var td = H("td", { class: big ? "big" : "", "data-l": n.label }, tr); if (big) H("span", { "aria-hidden": "true", text: "◆ " }, td); td.appendChild(document.createTextNode(v)); if (big) H("span", { class: "lx-sr", text: " (moved)" }, td);
        });
      });
      H("p", { class: "lx-hint", text: "Red with ◆: more than 1 TWh or 1 GW away from your choices, or a different clock time." }, act);
      var fc = fillContrast(F, ch), rw = vsRaw(S.base, raw), name = function (id) { return D.numbers.filter(function (n) { return n.id === id; })[0].label.toLowerCase(); };
      H("p", { class: "lx-hint", text: Math.abs(fc.diff) < 0.005 ? "Your rules flag nothing, so the fill changes nothing." :
        "With your other choices, leaving the flagged hours out gives " + f2(fc.drop) + " TWh of demand and the same-hour fill " + f2(fc.same) + " TWh: " + f2(Math.abs(fc.diff)) + " TWh " + (fc.diff > 0 ? "more" : "less") + " with the fill." }, act);
      var pc = function (v) { var a = Math.abs(v); return (v < 0 ? "−" : "+") + (a >= 100 ? f0(a) : f1(a)) + "%"; };
      api.done();
      api.saw((rw.most ? "Against the raw file, your choices move the **" + name(rw.most) + "** most: " + pc(rw.pct[rw.most]) + "." : "Against the raw file, your choices move none of the three quantities.") +
        " The peak's clock label " + (rw.peakMoved ? "changed too: a relabelling, not a change in demand." : "did not change.") +
        (pick ? (pick === rw.most ? " Your prediction was right." : " You predicted the " + name(pick) + ".") : ""));
    }
    // ---- step 7: licenses
    function licenceStep(act, api) {
      var L = D.licences;
      LX.CardSort(act, { bins: L.bins, cards: L.cards, checkLabel: "Check my sort",
        onCheck: function (g) { api.done(); api.saw("**" + g.right + " of " + g.total + "** right. Public domain still asks for a citation. For share-alike data, check whether your output is a derived database or a produced work, such as a map: the terms differ.", g.right < g.total - 2); } });
    }
    // ---- step 8: a spatial layer
    function spatialStep(act, api) {
      var Sp = D.spatial, st0 = LX.store.get("r4-spatial", null), answered = st0 && typeof st0 === "object" ? st0 : {};
      H("p", { html: LX.rich(Sp.context) }, act);
      H("p", { class: "lx-hint", html: LX.rich(Sp.systems) }, act);
      function all() { return Sp.questions.every(function (q) { return answered[q.id]; }); }
      Sp.questions.forEach(function (q) {
        H("p", { class: "lx-eyebrow", text: q.q }, act);
        var g = H("div", { class: "lx-qbtns", role: "group", "aria-label": q.q }, act), fb = H("div", { "aria-live": "polite" }, act), bs = {};
        function mark(id) {
          q.options.forEach(function (o) { bs[o[0]].setAttribute("aria-pressed", o[0] === id ? "true" : "false"); bs[o[0]].classList.remove("right", "wrong"); });
          var ok = id === q.answer; bs[id].classList.add(ok ? "right" : "wrong");
          saw(fb, ok, LX.rich(q.why[id]));
        }
        q.options.forEach(function (o) {
          var b = bs[o[0]] = H("button", { class: "lx-choice", type: "button", "aria-pressed": "false", text: o[1] }, g);
          b.addEventListener("click", function () {
            answered[q.id] = o[0]; LX.store.set("r4-spatial", answered); mark(o[0]);   // saved at once, so the note never keeps an older pick
            if (all()) { api.done(); api.saw("Log line: " + spatialLine(D, answered)); }
          });
        });
        if (answered[q.id] && bs[answered[q.id]]) mark(answered[q.id]);   // a revisit shows the saved pick
      });
      if (all()) { api.done(); api.saw("Log line: " + spatialLine(D, answered)); }
    }
    // ---- step 9: the data note
    function noteStep(act, api) {
      var notes = LX.store.get("r4-note", {}) || {}; notes.why = notes.why || {};
      var form = H("div", { class: "r4-form" }, act), pre = H("pre", { class: "r4-log" }, act);
      ["time", "spike", "frozen", "fill"].forEach(function (k) {
        var o = optLabel(D, k, ch[k]), lab = H("label", null, form); H("span", { text: "Your reason · " + D.decisions[k].label + ": " + o.label.replace(/ \(the course's rule\)/, "") }, lab);
        var ta = H("textarea", { rows: 1 }, lab); ta.value = notes.why[k] || "";
        ta.addEventListener("input", function () { notes.why[k] = ta.value; save(); });
      });
      D.note_fields.forEach(function (f) {
        var lab = H("label", null, form); H("span", { text: f.label }, lab); H("span", { class: "lx-hint", text: f.hint }, lab);
        var ta = H("textarea", { rows: 2 }, lab); ta.value = notes[f.id] || "";
        ta.addEventListener("input", function () { notes[f.id] = ta.value; save(); });
      });
      var row = H("div", { class: "r4-row" }, act), cp = H("button", { class: "lx-btn small", type: "button", text: "Copy the data note" }, row), st = H("span", { class: "lx-hint", "aria-live": "polite", text: "Your note stays in this browser." }, row);
      cp.addEventListener("click", function () { LX.copyText(pre.textContent).then(function (ok) { st.textContent = ok ? "Copied." : "Select the note and copy it."; }); api.done(); });
      function save() { LX.store.set("r4-note", notes); draw(); }
      function draw() { var sp = LX.store.get("r4-spatial", null); pre.textContent = dataNote(meta, F, R, D, notes, sp && typeof sp === "object" ? sp : null); if (Object.keys(notes.why).filter(function (k) { return (notes.why[k] || "").trim(); }).length >= 2) api.done(); }
      draw();
      var pl = H("details", { class: "lx-textalt" }, act); H("summary", { text: "Your own practice: about 2 hours" }, pl);
      var ol = H("ol", { class: "r4-plan" }, pl);
      D.practice.forEach(function (p) { H("li", { text: p.task + " (" + p.min + " min)" }, ol); });
      var dl = H("p", { class: "r4-row" }, pl);
      H("a", { class: "lx-btn small ghost", href: "notebooks/r04-data.ipynb", download: "", text: "Starter notebook (.ipynb)" }, dl);
      H("a", { class: "lx-btn small ghost", href: "../assets/learn/data/b02-python-data.json", download: "", text: "Raw SPP data (JSON)" }, dl);
      H("p", { class: "lx-hint", html: "The notebook needs only the raw file. Part 3 is the spatial layer in <a href=\"https://qgis.org/\">QGIS</a>, with turbines from the <a href=\"https://energy.usgs.gov/uswtdb/\">U.S. Wind Turbine Database</a>." }, pl);
    }
    var steps = [
      { text: "You will report four numbers from SPP's raw 2025 file. Before you clean anything, predict which one your cleaning will move most.", build: predictStep },
      { text: "EIA stamps each hour in [[utc|UTC]] at the hour's end (B2). Choose how your study keeps time; the clock time of the peak depends on it.", build: decision("time") },
      { text: "One demand hour reads 1,505 MW on 21 June (B2). Choose a rule for implausible values: one uses the [[median|median]], one the [[standard-deviation|standard deviation]]. Watch the lowest hour.", build: decision("spike") },
      { text: "A stuck feed repeats its last reading ([[frozen-telemetry|frozen telemetry]]); a long repeat is a suspect, not proof. Choose how long a run must be before you flag it.", build: decision("frozen", frozenExtra) },
      { text: "Flagged hours are now gaps. Choose how to fill them, and watch the December freeze and the year's totals.", build: decision("fill", fillExtra) },
      { text: "Now vary one choice at a time from yours. Which choices move which numbers? This table is what defends your choices.", build: sensStep },
      { text: "Data come with a [[data-licence|license]]. Sort eight sources by what their terms ask of you.", build: licenceStep },
      { text: "A spatial layer needs its own decisions. Pick a [[coordinate-reference-system|coordinate system]] for each job: 1 km [[buffer|buffers]], then an area. Your log records them as proposed.", build: spatialStep },
      { text: "Write the [[data-note|data note]]: your log writes itself, with each step's effect; add a reason for each choice, the known limits and how to rerun.", build: noteStep }
    ];
    var cards = LX.StepCards(live, { id: "r4-steps", steps: steps });
    return { cards: cards, D: D, F: F, meta: meta, choose: function (c) { Object.keys(c).forEach(function (k) { setChoice(k, c[k]); }); } };
  }
  function explain(D, F, meta) {
    var x = document.getElementById("r04-exemplars"); if (!x) return;
    x.innerHTML = "";
    LX.Exemplars(H("div", { class: "lx-xcard" }, x), exemplarsSpec(F, meta, D));
    var base = report(F, clean(F, DEFAULT)), raw = report(F, clean(F, RAW)), drop = report(F, clean(F, Object.assign({}, DEFAULT, { fill: "drop" })));
    LX.Flowchart(H("div", { class: "lx-xcard" }, x), {
      title: "Defending one cleaning step", lede: "The same route for every suspect value. Trace three real cases from SPP's 2025 file.",
      nodes: {
        s: { t: "A suspect value", k: "end" },
        q1: { t: "Plausible next to its neighbors?", tN: ["Plausible next", "to neighbors?"], k: "q" },
        q2: { t: "A real event?", tN: ["A real", "event?"], k: "q" },
        keep: { t: "Keep it, say why", tN: ["Keep it,", "say why"] },
        flag: { t: "Flag by a stated rule", tN: ["Flag by a", "stated rule"], s: "count the hours", sN: "count them" },
        fill: { t: "Fill or leave out", tN: ["Fill or", "leave out"], s: "and log which", sN: "log which" },
        rerun: { t: "Rerun with the alternative", tN: ["Rerun with the", "alternative"] },
        q3: { t: "Does the result move?", tN: ["Does the", "result move?"], k: "q" },
        both: { t: "Report both numbers", tN: ["Report both", "numbers"], k: "end" },
        rob: { t: "Insensitive to this choice", tN: ["Insensitive to", "this choice"], s: "name the metric, alternative and tolerance", sN: "name all three", k: "end" }
      },
      cols: 3, at: { s: [1, 0], q1: [1, 1], q2: [2, 2], keep: [2, 3], flag: [1, 3], fill: [1, 4], rerun: [1, 5], q3: [1, 6], both: [0, 7], rob: [2, 7] },
      colsN: 2, atN: { s: [0, 0], q1: [0, 1], q2: [1, 2], keep: [1, 3], flag: [0, 3], fill: [0, 4], rerun: [0, 5], q3: [0, 6], both: [0, 7], rob: [1, 7] },
      edges: [["s", "q1"], ["q1", "flag", "no"], ["q1", "q2", "yes"], ["q2", "keep", "yes"], ["q2", "flag", "no"], ["flag", "fill"], ["fill", "rerun"], ["rerun", "q3"], ["q3", "both", "yes"], ["q3", "rob", "no"]],
      traces: [
        { label: "21 June · the spike", path: ["s", "q1", "flag", "fill", "rerun", "q3", "both"], text: "1,505 MW is implausible next to the hours around it: flag it provisionally and check the operator's records. The lowest hour moves from **" + f1(raw.minGW) + "** to **" + f1(base.minGW) + " GW**." },
        { label: "December · the freeze", path: ["s", "q1", "q2", "flag", "fill", "rerun", "q3", "both"], text: "Each value is plausible, but 155 identical hours in a row point to a stuck feed: corroborate, then flag. Demand: **" + f2(base.demandTWh) + " TWh** filled against **" + f2(drop.demandTWh) + "** left out." },
        { label: "2 November · 25 hours", path: ["s", "q1", "q2", "keep"], text: "The clocks went back: a real 25-hour day. Keep every row; label it in local time." }
      ], sel: 0 });
    LX.CompareTable(H("div", { class: "lx-xcard" }, x), { title: "Ways to fill a gap, and when each is defensible", text: true,
      lede: "No fill is neutral. Pick the one that fits the gap and the question, and log it.",
      columns: [{ key: "name", label: "Fill", main: true }, { key: "shape", label: "Daily shape" }, { key: "fits", label: "Fits" }, { key: "risk", label: "Risk" }],
      rows: [
        { key: "drop", name: "Leave out", shape: "Not needed", fits: "Statistics of real readings only", risk: "Totals add up fewer hours: energy is understated" },
        { key: "lin", name: "Straight line", shape: "Lost over long gaps", fits: "Gaps of an hour or two", risk: "Flattens a week-long freeze" },
        { key: "same", name: "Same hour, nearby days", note: "the course's rule for wind and solar", shape: "Kept", fits: "Gaps of hours to weeks", risk: "Borrows other days' weather and can copy bad night readings; log the hours filled and check solar at night" },
        { key: "fc", name: "Scaled day-ahead forecast", note: "the course's rule for demand", shape: "Kept", fits: "Demand, when a forecast column exists", risk: "Inherits errors in the forecast's daily shape; the course rescales it to the demand around each gap" },
        { key: "model", name: "A model of the series", note: "for example a regression on weather", shape: "Kept", fits: "Long gaps with good inputs", risk: "Needs its own validation, and more to explain" }
      ] });
  }
  function selfcheck(D) {
    var x = document.getElementById("r04-rubric"); if (!x) return;
    x.innerHTML = "";
    LX.Rubric(H("div", { class: "lx-xcard" }, x), { id: "r4-rubric", code: "R4", title: "Rate your data note against the rubric", lede: "Use the note you wrote, not the worked one.", competences: D.rubric });
    LX.Checklist(H("div", { class: "lx-xcard" }, x), { id: "r4-checklist", title: "A data note you can defend", columns: 2,
      lede: "Tick each line for your own file before you use it in a result: together they are its [[provenance|provenance]].", doneText: "Ask someone to rerun your numbers from it.",
      items: [
        { id: "source", label: "Source", text: "Agency, form or product, area, years and the address." },
        { id: "files", label: "Files and checksums", text: "File names and SHA-256, so the same bytes can be found." },
        { id: "date", label: "Access date", text: "When you downloaded it: data are revised." },
        { id: "licence", label: "License", text: "The terms, and the attribution line they ask for." },
        { id: "units", label: "Units", text: "[[power|MW]] or [[energy|MWh]], per what period." },
        { id: "time", label: "Time base", text: "Zone, hour start or end, daylight saving." },
        { id: "steps", label: "Each step", text: "Rule, threshold, count and reason." },
        { id: "effect", label: "Effect", text: "Raw against cleaned, and the alternative you rejected." },
        { id: "limits", label: "Known limits", text: "What the cleaning cannot catch." },
        { id: "rerun", label: "Rerun", text: "The script and command that rebuild the file." }
      ] });
  }

  LX.mount("r04", function (live, data, root) {
    injectCSS();
    var V = view(live, data, root);
    explain(V.D, V.F, V.meta); selfcheck(V.D);
    root.lxLesson = { model: model, view: V };
    // demo states: "mid" = the course's choices made, step 5 (fill) open; "sens" = step 6
    LX.demo(root, function (st) {
      if (st !== "mid" && st !== "sens") return null;
      V.choose(DEFAULT);
      V.cards.go(st === "mid" ? 4 : 5);
      if (st === "mid") setTimeout(function () { var b = live.querySelector(".r4-opts .lx-choice"); if (b) b.click(); }, 40);
      return { view: st === "mid" ? "step 5, fill chosen" : "step 6" };
    }, V.cards);
  });
})();
