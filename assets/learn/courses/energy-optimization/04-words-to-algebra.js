/* 04-words-to-algebra.js — the lab of the session on writing a model down: a sentence, the rows a student writes for it, and
   test plans that show where the two disagree.
   A plan is a pair (x, y) with x, y ≥ 0. A sentence allows some plans, the rows accept some plans, and the rows are exact when the
   two sets are equal. In the picture the mark of a plan says what the sentence says (full green: allowed, red ring: forbidden) and
   the tint of the plane what the rows accept. "Test every plan" paints the plans on which they disagree.
   Pure model (Node: _tests/courses/test_c1-04-words-to-algebra.js): SENTENCES, parse, accepts, compare, middle. */
(function () {
  "use strict";
  const node = typeof module !== "undefined" && module.exports;
  const geo = node ? require("../components/lab.js") : window.CX || {}, { clipHalf, polygon } = geo;
  const n = v => { const r = Math.round(v * 10) / 10; return (r === 0 ? 0 : r).toString().replace("-", "\u2212"); };

  // allows: the sentence, plan by plan. pieces: the same set as half-planes a x + b y <= c (two pieces: one or the other).
  const SENTENCES = [
    { id: "ramp", name: "Ramp", text: "From hour 1 to hour 2 the output of the plant changes by at most 15 MW.", x: ["Output in hour 1", "MW"], y: ["Output in hour 2", "MW"], size: 100, step: 5, plan: [40, 50], start: ["y - x <= 15", "", ""],
      allows: p => Math.abs(p[1] - p[0]) <= 15 + 1e-9, pieces: [[[-1, 1, 15], [1, -1, 15]]], short: p => "change " + n(Math.abs(p[1] - p[0])) + " MW", says: p => "the output changes by " + n(Math.abs(p[1] - p[0])) + " MW" },
    { id: "solar", name: "Solar share", text: "At least 30% of the energy comes from solar.", x: ["Grid energy", "MWh"], y: ["Solar energy", "MWh"], size: 100, step: 5, plan: [50, 50], start: ["", "", ""],
      allows: p => p[1] >= 0.3 * (p[0] + p[1]) - 1e-9, pieces: [[[0.3, -0.7, 0]]], short: p => "solar " + share(p), says: p => "the solar share is " + share(p) },
    { id: "tank", name: "Heat tank", text: "The tank holds 20 MWh of heat now and can hold 50 MWh. For two hours it takes in x and gives out y.", x: ["Heat in", "MW"], y: ["Heat out", "MW"], size: 30, step: 1, plan: [10, 5], start: ["", "", ""],
      allows: p => { const e = 20 + 2 * p[0] - 2 * p[1]; return e >= -1e-9 && e <= 50 + 1e-9; }, pieces: [[[2, -2, 30], [-2, 2, 20]]], short: p => "tank " + n(20 + 2 * (p[0] - p[1])) + " MWh", says: p => "the tank would hold " + n(20 + 2 * (p[0] - p[1])) + " MWh" },
    { id: "gas", name: "Gas", text: "A power unit with an efficiency of 40% and a boiler with an efficiency of 80% share at most 100 MWh of gas.", x: ["Electricity", "MWh"], y: ["Heat", "MWh"], size: 100, step: 5, plan: [20, 30], start: ["", "", ""],
      allows: p => p[0] / 0.4 + p[1] / 0.8 <= 100 + 1e-9, pieces: [[[2.5, 1.25, 100]]], short: p => "gas " + n(p[0] / 0.4 + p[1] / 0.8) + " MWh", says: p => "the two need " + n(p[0] / 0.4 + p[1] / 0.8) + " MWh of gas" },
    { id: "most", name: "At most 7", text: "The higher of the two hourly draws is at most 7 MW.", x: ["Draw in hour 1", "MW"], y: ["Draw in hour 2", "MW"], size: 12, step: 0.5, plan: [5, 3], start: ["", "", ""],
      allows: p => Math.max(p[0], p[1]) <= 7 + 1e-9, pieces: [[[1, 0, 7], [0, 1, 7]]], short: p => "higher " + n(Math.max(p[0], p[1])) + " MW", says: p => "the higher draw is " + n(Math.max(p[0], p[1])) + " MW" },
    { id: "least", name: "At least 7", text: "The higher of the two hourly draws is at least 7 MW.", x: ["Draw in hour 1", "MW"], y: ["Draw in hour 2", "MW"], size: 12, step: 0.5, plan: [8, 3], start: ["", "", ""],
      allows: p => Math.max(p[0], p[1]) >= 7 - 1e-9, pieces: [[[-1, 0, -7]], [[0, -1, -7]]], short: p => "higher " + n(Math.max(p[0], p[1])) + " MW", says: p => "the higher draw is " + n(Math.max(p[0], p[1])) + " MW" }
  ];
  function share(p) { const t = p[0] + p[1]; return t > 0 ? n(100 * p[1] / t) + "%" : "0 of 0"; }

  // a typed row, such as y >= 0.3 (x + y), as half-planes [a, b, c]; a chain 0 <= ... <= 50 gives two. Throws a sentence when it is not linear.
  function parse(text) {
    const src = text.replace(/\u2264/g, "<=").replace(/\u2265/g, ">=").replace(/[\u2212\u2013]/g, "-").replace(/[\u00b7\u00d7]/g, "*").replace(/==/g, "=").toLowerCase();
    if (/max|min|abs|\|/.test(src)) throw Error("a maximum, a minimum or an absolute value is not linear. Try several rows instead.");
    if (/\bor\b/.test(src)) throw Error("rows cannot be joined by \u201cor\u201d. All of them have to hold.");
    if (/\band\b/.test(src)) throw Error("write each statement in a field of its own. All rows have to hold.");
    if (/\^|\*\*|\u00b2/.test(src)) throw Error("a square is not linear.");
    const t = src.match(/\d*\.?\d+|[a-z]+|<=|>=|[-+*/()%<>=]|\S/g) || []; let i = 0;
    const flat = e => e[0] === 0 && e[1] === 0, sum = (a, b, s) => a.map((v, j) => v + s * b[j]);
    const times = (a, b) => { if (!flat(a) && !flat(b)) throw Error("a variable is multiplied by a variable, so the row is not linear."); const [k, e] = flat(a) ? [a[2], b] : [b[2], a]; return e.map(v => v * k); };
    const over = (a, b) => { if (!flat(b)) throw Error("the row divides by a variable, so it is not linear. If the denominator is positive, multiply both sides by it."); if (!b[2]) throw Error("the row divides by zero."); return a.map(v => v / b[2]); };
    function factor() {
      const w = t[i++];
      if (w === "-") return factor().map(v => -v); if (w === "+") return factor();
      if (w === "(") { const e = expr(); if (t[i++] !== ")") throw Error("a parenthesis is not closed."); return e; }
      if (w === "x") return [1, 0, 0]; if (w === "y") return [0, 1, 0]; if (w === "xy" || w === "yx") throw Error("a variable is multiplied by a variable, so the row is not linear.");
      if (/^[\d.]/.test(w || "")) { const v = +w; if (t[i] === "%") { i++; return [0, 0, v / 100]; } return [0, 0, v]; }
      throw Error(w ? "\u201c" + w + "\u201d is not understood. Use x, y, numbers and + \u2212 * / ( )." : "something is missing at the end.");
    }
    function term() { let e = factor(); while (i < t.length && /^([\d.(*/]|[a-z])/.test(t[i])) { const op = /[*/]/.test(t[i]) ? t[i++] : "*", f = factor(); e = op === "*" ? times(e, f) : over(e, f); } return e; }
    function expr() { let e = term(); while (t[i] === "+" || t[i] === "-") { const s = t[i++] === "+" ? 1 : -1; e = sum(e, term(), s); } return e; }
    const rows = []; let left = expr(), k = 0;
    while (/^[<>]?=?$/.test(t[i] || "!")) {
      const op = t[i++], right = expr(), d = sum(left, right, -1), le = [d[0], d[1], -d[2]], ge = le.map(v => -v); k++;
      if (op[0] !== ">") rows.push(le); if (op[0] !== "<") rows.push(ge); left = right;
    }
    if (i < t.length) throw Error("\u201c" + t[i] + "\u201d is not understood here.");
    if (!k) throw Error("the sign is missing: <=, >= or =.");
    return rows.map(r => r.map(v => v === 0 ? 0 : v));
  }

  const accepts = (rows, p) => rows.every(r => r[0] * p[0] + r[1] * p[1] <= r[2] + 1e-9);
  const area = q => Math.abs(q.reduce((s, a, i) => { const b = q[(i + 1) % q.length]; return s + a[0] * b[1] - b[0] * a[1]; }, 0)) / 2;
  const middle = (p, q) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
  // the parts of a convex polygon outside a set of half-planes
  function minus(poly, rows) {
    const out = []; let rest = poly;
    rows.forEach(r => { if (rest.length < 3) return; const cut = clipHalf(rest, -r[0], -r[1], -r[2]); if (cut.length > 2) out.push(cut); rest = clipHalf(rest, r[0], r[1], r[2]); });
    return out;
  }
  // where sentence and rows disagree in the square [0, size]²: polygons, and one clear plan for each kind
  function differ(s, rows, size) {
    const box = { x: [0, size], y: [0, size] }, tiny = 1e-7 * size * size, big = list => list.filter(q => area(q) > tiny);
    let through = [polygon(rows, box)]; s.pieces.forEach(h => { through = through.flatMap(q => q.length > 2 ? minus(q, h) : []); });
    const out = s.pieces.flatMap(h => minus(polygon(h, box), rows));
    const clear = list => {
      const q = list.slice().sort((a, b) => area(b) - area(a))[0]; if (!q) return null;
      const c = [0, 1].map(j => q.reduce((v, p) => v + p[j], 0) / q.length), ok = p => s.allows(p) !== accepts(rows, p);
      return [1, s.step / 5, 0.1, 0.001].map(g => c.map(v => +(Math.round(v / g) * g).toFixed(4))).find(ok) || c;
    };
    const a = big(through), b = big(out); return { through: a, out: b, plan: clear(a.length ? a : b) };
  }
  // exact is judged in a square a hundred times as large, so that a row outside the picture counts too
  function compare(s, rows) { const near = differ(s, rows, s.size), far = differ(s, rows, 100 * s.size); return Object.assign(near, { exact: ![near, far].some(d => d.through.length + d.out.length), plan: near.plan || far.plan }); }

  if (node) module.exports = { SENTENCES, parse, accepts, compare, middle, area };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, H = window.LX.H;
  CX.lab("c1-04-words-to-algebra", function (L) {
    const typed = SENTENCES.map(s => s.start.slice()), done = {};   // done: sentences with exact rows; slip: a forbidden ramp got through
    let k = 0, s = SENTENCES[0], p = s.plan.slice(), kept = null, all = false, rows = [], wrong = null, slip = false;
    const pair = q => "x = " + n(q[0]) + ", y = " + n(q[1]);

    const pick = L.choice("Sentence", SENTENCES.map((q, i) => [i, q.name]), i => show(i), 0);
    L.stage.append(L.side.querySelector(".cxl-choice"));       // first the sentence, then the rows, then the picture
    const text = H("p", { class: "cxl-say", style: "min-height:0" }, L.stage), form = H("div", { class: "cx-try", style: "margin:0" }, L.stage);
    H("span", { text: "Your rows" }, form);
    const fields = [0, 1, 2].map(i => H("input", { type: "text", "aria-label": "Row " + (i + 1), placeholder: "row " + (i + 1), autocomplete: "off", autocapitalize: "off", spellcheck: "false", style: "flex:1 1 9.5em;width:9.5em;min-width:0",
      oninput: e => { typed[k][i] = e.target.value; paint(); } }, form));

    const spec = { x: [0, s.size], y: [0, s.size], xlabel: "", ylabel: "", ratio: 0.6, max: 350, draw(P) {
      const now = rows.flatMap(r => r.half);
      P.half(now, "cx");
      if (all && !wrong) { const d = compare(s, now), paint = (list, c) => list.forEach(q => { P.poly(q, "paper"); P.poly(q, c); }); paint(d.through, "bad"); paint(d.out, "warn"); }
      const marks = kept ? [p, kept, middle(kept, p)] : [p], clear = q => Math.min(...marks.map(m => Math.hypot(m[0] - q[0], m[1] - q[1]))) > 0.2 * s.size;
      rows.forEach(r => r.half.forEach((h, j) => {
        const q = P.wall(h[0], h[1], h[2], "ink"); if (q.length < 2 || j) return;
        const [a, b] = q[0][1] < q[1][1] ? q : [q[1], q[0]], on = t => [0, 1].map(i => a[i] + t * (b[i] - a[i])), at = [0.86, 0.75, 0.6, 0.3].map(on).find(clear) || on(0.86);   // the number of the row, away from the plans
        // to the right of a falling or vertical line and at the left border, to the left of a rising one; none on a phone while a plan is kept: the names of the plans need the room
        if (!(kept && P.small)) P.text(at[0], at[1], "row " + r.nr, b[0] < a[0] + 1e-9 || P.px(at[0]) - P.px(0) < 48 ? { dx: 9, dy: -5 } : { dx: -7, dy: -7, anchor: "end" });
      }));
      const mark = (q, label, r) => P.dot(q[0], q[1], { r: r || 8, cls: s.allows(q) ? "good" : "bad ring", label, dx: q[0] > 0.75 * s.size ? -13 : 13, anchor: q[0] > 0.75 * s.size ? "end" : "start", dy: q[1] > 0.93 * s.size ? 18 : q[1] < 0.05 * s.size ? -10 : 5 });
      if (kept) { P.line([kept, p], "ink dash"); mark(kept, "kept plan"); mark(middle(kept, p), "midpoint", 6); }
      mark(p, kept ? "test plan" : "");
    } };
    const plane = CX.Plane(L.stage, spec);
    plane.drag({ at: () => p, set: (x, y, key) => { const g = s.step / 5; p = key ? [x, y] : [x, y].map(v => +(Math.round(v / g) * g).toFixed(4)); paint(); }, get step() { return s.step; } });

    L.reads({ plan: "Test plan x, y", sentence: "The sentence", rows: ["Your rows", "cx"] });
    const every = L.check("Test every plan", v => { all = v; paint(); });
    const keep = L.button("Keep this plan", () => { kept = kept ? null : p.slice(); paint(); });
    L.goals([["ramp", "Ramp: find a forbidden plan that row 1 accepts, then write the missing row."],
      ["rows", "Solar share, heat tank, gas: write rows that pass the test of every plan."],
      ["or", "At least 7: find two allowed plans whose midpoint is forbidden."]]);

    function show(i) {
      k = i; s = SENTENCES[i]; p = s.plan.slice(); kept = null; all = false; every.set(false, true);
      fields.forEach((f, j) => { f.value = typed[i][j]; });
      text.innerHTML = "\u201c" + s.text + "\u201d<br>x: " + s.x[0].toLowerCase() + ", " + s.x[1] + ". y: " + s.y[0].toLowerCase() + ", " + s.y[1] + ".";
      plane.x = [0, s.size]; plane.y = [0, s.size]; spec.xlabel = "x: " + s.x[0] + ", " + s.x[1]; spec.ylabel = "y: " + s.y[0] + ", " + s.y[1];
      paint();
    }
    function say(d) {
      const now = rows.flatMap(r => r.half), yes = s.allows(p), ok = accepts(now, p), no = rows.find(r => !accepts(r.half, p));
      if (wrong) return L.say("Row " + wrong[0] + ": " + wrong[1], "no");
      if (kept) {
        const m = middle(kept, p), both = s.allows(kept) && yes;
        if (kept[0] === p[0] && kept[1] === p[1]) return L.say("This plan is kept. Move the test plan to a second one, and watch the midpoint.");
        if (both && !s.allows(m)) return L.say("The sentence allows both plans and forbids their midpoint. Rows that accept both accept the midpoint too, so no rows express this sentence.", "ok");
        return L.say(both ? "The sentence allows both plans and also their midpoint, " + pair(m) + ": " + s.says(m) + "." : "The sentence has to allow both plans. Move the test plan" + (s.allows(kept) ? "." : ", or release the kept one."));
      }
      if (all && d.exact) return L.say("Your rows and the sentence agree on every plan.", "ok");
      if (all) return L.say((accepts(now, d.plan) ? "Your rows accept plans that the sentence forbids" : "Your rows reject plans that the sentence allows") + (d.through.length ? " (red)" : d.out.length ? " (orange)" : ", outside the picture") + ": at " + pair(d.plan) + " " + s.says(d.plan) + ".", "no");
      if (!rows.length) return L.say("No row is written yet, so every plan is accepted. " + (yes ? "The sentence allows this one." : "The sentence forbids this one."));
      L.say(yes === ok ? yes ? "The sentence allows this plan, and your rows accept it." : "The sentence forbids this plan, and row " + no.nr + " rejects it." : yes ? "The sentence allows this plan, but row " + no.nr + " rejects it." : "The sentence forbids this plan, but your rows accept it.", yes === ok ? "" : "no");
    }
    function paint() {
      rows = []; wrong = null;
      typed[k].forEach((t, i) => { if (!t.trim()) return; try { rows.push({ nr: i + 1, half: parse(t) }); } catch (e) { wrong = wrong || [i + 1, e.message]; } });
      fields.forEach((f, i) => f.setAttribute("aria-invalid", wrong && wrong[0] === i + 1 ? "true" : "false"));
      const now = rows.flatMap(r => r.half), yes = s.allows(p), ok = accepts(now, p), d = all && !wrong ? compare(s, now) : null, no = rows.find(r => !accepts(r.half, p));
      L.read("plan", n(p[0]) + ", " + n(p[1]) + " " + s.x[1]);
      L.read("sentence", s.short(p) + ": " + (yes ? "allowed" : "forbidden"), yes ? "ok" : "no");
      L.read("rows", wrong ? "row " + wrong[0] + " not readable" : !rows.length ? "none" : ok ? "accept it" : "row " + no.nr + " rejects it");
      keep.textContent = kept ? "Release the kept plan" : "Keep this plan";
      say(d);
      if (s.id === "ramp" && rows.length && ok && !yes) slip = true;
      if (d && d.exact) { done[s.id] = 1; if (s.id === "ramp" && slip) L.win("ramp"); if (done.solar && done.tank && done.gas) L.win("rows"); }
      if (kept && s.allows(kept) && yes && !s.allows(middle(kept, p))) L.win("or");
      plane.aria("Plane of the plans. Test plan " + pair(p) + ": " + (yes ? "allowed" : "forbidden") + " by the sentence. Arrow keys move the plan.");
      plane.render();
    }
    show(0);
    L.demo(st => {
      const put = (i, list, q, m) => { typed[i] = list.concat(["", "", ""]).slice(0, 3); pick.set(i); p = q; kept = m.kept || null; all = !!m.all; every.set(all, true); paint(); return true; };
      if (st === "mid") return put(1, ["y >= 0.3x"], [76, 24], { all: true });
      if (st === "slip") return put(0, ["y - x <= 15"], [60, 30], {});
      if (st === "exact") return put(2, ["20 + 2x - 2y <= 50", "20 + 2x - 2y >= 0"], [10, 5], { all: true });
      if (st === "midpoint") return put(5, ["x + y >= 7"], [0, 7], { kept: [7, 0] });
      if (st === "product") return put(1, ["y/(x + y) >= 30%"], [50, 50], {});
    });
  });
})();
