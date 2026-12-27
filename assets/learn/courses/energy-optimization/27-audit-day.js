/* 27-audit-day.js — the lab of the audit day: one study with six planted defects. A program finds the best day of a pumped-storage plant
   behind a line of 10 MW, multiplies the profit by 365 and compares forty years of it with the investment. The reader runs a check, reads
   what was expected and what was found, and names the line of the program that is behind a failed check; the right line is repaired, and
   the day, the value and the recommendation change. Each check fails exactly as long as its own defect is there, whatever else is wrong.
   Three defects are lost conditions: their repair can only lower the value. Two are wrong numbers: they move it either way. One is a wrong
   reading: its repair changes nothing but the report.
   Pure model (Node: _tests/courses/test_c1-27-audit-day.js): day (an exact dynamic program), worth, checks. */
(function () {
  "use strict";
  const DATA = { price: [20, 15, 45, 30, 70, 40], hours: 4, most: 12, least: 5, line: 10, full: 120, first: 20, eff: 0.8, start: 500 };   // MW, MWh, $
  const STUDY = { perkW: 1900, years: 40, real: 0.04, inflation: 0.025 };
  const DEFECTS = ["line", "starts", "end", "units", "money", "sign"], STEP = 0.8, NONE = -1e15;

  // The most profitable day. Between two blocks the store moves on a grid of STEP megawatt-hours; every corner of the problem lies on it.
  // bad: the defects that are still in the program. line: the limit of the line in MW.
  function day(bad, line, data, step) {
    const d = data || DATA, s = step || STEP, T = d.price.length, n = Math.round(d.full / s), n0 = Math.round(d.first / s);
    const out = Math.min(d.most, line), into = bad.has("line") ? d.most : out, up = Math.floor(into * d.hours * d.eff / s + 1e-9), down = Math.floor(out * d.hours / s + 1e-9);
    const low = Math.ceil(d.least * d.hours / s - 1e-9), go = [];
    let next = [0, 1].map(() => Array.from({ length: n + 1 }, (_, i) => bad.has("end") || i >= n0 ? 0 : NONE));
    for (let t = T - 1; t >= 0; t--) {
      const best = [[], []]; go[t] = [[], []];
      for (let on = 0; on < 2; on++) for (let i = 0; i <= n; i++) {
        let v = NONE, to = i;
        const offer = (j, gain, run) => { const w = gain + next[run][j]; if (w > v + 1e-7) { v = w; to = j; } };
        offer(i, 0, 0);
        for (let k = 1; k <= up && i + k <= n; k++) offer(i + k, -d.price[t] * k * s / d.eff, 0);
        for (let k = low; k <= down && k <= i; k++) offer(i - k, d.price[t] * k * s - (on || bad.has("starts") ? 0 : d.start), 1);
        best[on][i] = v; go[t][on][i] = to;
      }
      next = best;
    }
    const pump = [], turbine = [], store = [n0 * s]; let i = n0, on = 0, starts = 0;
    for (let t = 0; t < T; t++) {
      const j = go[t][on][i], run = j < i ? 1 : 0;
      pump.push(j > i ? (j - i) * s / d.eff / d.hours : 0); turbine.push(run ? (i - j) * s / d.hours : 0); store.push(j * s);
      if (run && !on) starts++; i = j; on = run;
    }
    return { profit: next[0][n0], pump, turbine, store, starts, paid: bad.has("starts") ? 0 : starts };
  }
  const sum = a => a.reduce((x, y) => x + y, 0), annuity = r => (1 - Math.pow(1 + r, -STUDY.years)) / r, nominal = (1 + STUDY.real) * (1 + STUDY.inflation) - 1;
  const memo = {};
  function worth(bad) {                                                   // the whole study: day, investment, present value, report
    const key = DEFECTS.filter(k => bad.has(k)).join(" "); if (memo[key]) return memo[key];
    const d = day(bad, DATA.line), invest = STUDY.perkW * DATA.most * (bad.has("units") ? 1 : 1000), each = annuity(bad.has("money") ? nominal : STUDY.real);
    const more = day(bad, DATA.line + 1).profit - d.profit;
    return memo[key] = { d, invest, each, more, report: bad.has("sign") ? -more : more, npv: 365 * d.profit * each - invest };
  }
  // every check: what is expected, what is found, and whether they agree
  function checks(bad) {
    const w = worth(bad), d = w.d, same = (a, b) => Math.abs(a - b) < 1e-6 * Math.max(1, Math.abs(a)), H = DATA.hours;
    const both = sum(Array.from({ length: STUDY.years }, (_, y) => Math.pow((1 + STUDY.inflation) / (1 + nominal), y + 1)));   // $1 of today a year, in dollars of each year
    const gap = Math.max(...DATA.price.map((_, t) => Math.abs(d.store[t + 1] - d.store[t] - H * (DATA.eff * d.pump[t] - d.turbine[t]))));
    const bought = H * sum(d.pump), sold = H * sum(d.turbine), into = Math.max(...d.pump), out = Math.max(...d.turbine), cost = STUDY.perkW * DATA.most * 1000;
    return {
      units: { expected: cost, found: w.invest, ok: same(cost, w.invest) },
      money: { expected: both, found: w.each, ok: same(both, w.each) },
      balance: { expected: 0, found: gap, ok: gap < 1e-6 },
      line: { expected: DATA.line, found: into, out, ok: Math.max(into, out) <= DATA.line + 1e-6 },
      sign: { expected: w.more, found: w.report, ok: same(w.more, w.report) },
      end: { expected: DATA.eff * bought, found: sold, bought, ok: sold <= DATA.eff * bought + 1e-6 },
      starts: { expected: d.starts, found: d.paid, ok: d.starts === d.paid }
    };
  }
  const D = DATA, S = STUDY, full = v => Math.round(v).toLocaleString("en-US"), cash = v => v < 0 ? "−\u2060$" : "$", usd = v => cash(v) + full(Math.abs(v)), pct = r => +(100 * r).toFixed(1) + "%";   // the sign never stands alone at the end of a line
  const flow = "365 equal days a year, " + S.years + " years, in today’s dollars, at ";
  // the program, line by line: name, the text as reported; for a defect also its key, the repaired text and a short name for the picture
  const LINES = [
    ["Store", "energy after = energy before + " + D.hours + " h × (" + D.eff + " × pump − turbine)"],
    ["Reservoir", "energy between 0 and " + D.full + " MWh"],
    ["Line", "turbine ≤ " + D.line + " MW", "line", "turbine ≤ " + D.line + " MW and pump ≤ " + D.line + " MW", "line"],
    ["Machine", "pumps at most " + D.most + " MW, or generates " + D.least + " to " + D.most + " MW"],
    ["Starts", "start = 0 or 1", "starts", "start ≥ on now − on before", "starts"],
    ["End of the day", "energy ≥ 0 MWh", "end", "energy ≥ " + D.first + " MWh, as at midnight", "end of day"],
    ["Profit of a day", D.hours + " h × price × (turbine − pump) − " + usd(D.start) + " × start"],
    ["Investment", usd(S.perkW) + " per kW × " + D.most + " MW = " + usd(S.perkW * D.most), "units", usd(S.perkW) + " per kW × " + full(1000 * D.most) + " kW = " + usd(1000 * S.perkW * D.most), "investment"],
    ["Present value", flow + pct(nominal) + " nominal", "money", flow + pct(S.real) + " real", "rate"],
    ["Report", "", "sign", "", "report"]
  ];
  const line = (i, bad) => { const l = LINES[i]; return l[2] === "sign" ? "one more megawatt of line changes the profit of a day by " + usd(worth(bad).report) : l[2] && !bad.has(l[2]) ? l[3] : l[1]; };
  if (typeof module !== "undefined" && module.exports) module.exports = { DATA, STUDY, DEFECTS, STEP, LINES, line, day, worth, checks, annuity, nominal };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, H = window.LX.H, mio = v => cash(v) + Math.abs(v / 1e6).toFixed(1) + " million", num = v => CX.fmt(Math.round(v * 100) / 100), advice = v => v > 0 ? "build" : "do not build";
  const at = k => LINES.findIndex(l => l[2] === k), LOST = ["line", "starts", "end"];
  const CHECKS = [["units", "Units"], ["money", "Money"], ["balance", "Balance"], ["line", "Limits"], ["sign", "Multipliers"], ["end", "Conservation"], ["starts", "On-off"]];

  CX.lab("c1-27-audit-day", function (L) {
    let bad, run, past;
    // a check, its result and the program stand together; numbers and pictures follow at the side (below, on a phone)
    const said = L.side.querySelector(".cxl-say"), pick = L.choice("Run a check", CHECKS, k => { run = k; paint(result(k), checks(bad)[k].ok ? "" : "no"); }, "");
    L.stage.append(L.side.querySelector(".cxl-choice"), said);
    const body = H("tbody", null, H("table", { class: "cxl-table" }, L.stage));
    const rows = LINES.map((l, i) => {
      const tr = H("tr", null, body); H("th", { scope: "row", text: String(i + 1) }, tr);
      const td = H("td", { style: "width:100%" }, tr); H("b", { text: l[0] + ". " }, td);
      return { text: H("span", null, td), btn: H("button", { type: "button", class: "cx-btn", onclick: () => repair(i) }, H("td", { style: "padding-right:0;text-align:right" }, tr)) };
    });
    L.reads({ status: "Solver status", profit: ["Profit of the best day", "bat"], npv: ["Net present value", "cx"], advice: "Recommendation" });
    const two = H("div", { style: "display:grid;gap:14px" }), tick = (P, x, y, v, a) => { P.text(x, y, num(v), a).style.stroke = "none"; }; L.side.querySelector(".cxl-readbox").after(two);
    const edge = e => { e.style.stroke = "currentColor"; e.style.strokeWidth = 1.5; return e; };   // a tint alone is too faint against the ground
    const plan = CX.Plane(two, {
      x: [0, 24], y: [-14, 14], xlabel: "Price in each block of four hours, $/MWh", ylabel: "Sold, bought (−), MW", ratio: 0.72, max: 240, ticks: false,
      draw(P) {
        const d = worth(bad).d, h = D.hours, over = run === "line", bar = (t, a, b, c) => edge(P.poly([[t * h + 0.25, a], [(t + 1) * h - 0.25, a], [(t + 1) * h - 0.25, b], [t * h + 0.25, b]], c));
        [D.line, 0, -D.line].forEach(v => tick(P, 0, v, v, { dx: -8, dy: 5, anchor: "end", cls: "soft" })); D.price.forEach((v, t) => tick(P, (t + 0.5) * h, -14, v, { dy: 17, anchor: "middle", cls: "soft" }));
        d.turbine.forEach((v, t) => { if (v > 0) bar(t, 0, v, "bat solid"); });
        d.pump.forEach((v, t) => { if (v > 0) bar(t, 0, -(over ? Math.min(v, D.line) : v), "bat"); if (over && v > D.line + 1e-6) bar(t, -D.line, -v, "bad solid"); });
        P.line([[0, 0], [24, 0]], "ink thin"); [D.line, -D.line].forEach(v => P.line([[0, v], [24, v]], "ink dash thin"));
        P.text(0, D.line, "limit of the line", { dx: 6, dy: -6 });
        if (run === "starts") d.turbine.forEach((v, t) => { if (v > 0 && !(t && d.turbine[t - 1] > 0)) P.dot(t * h + 0.25, 0, { cls: "bad", label: "start", dx: -9, dy: -9, anchor: "end", r: 5 }); });
      }
    });
    const path = CX.Plane(two, {
      x: [-14, 28], y: [6.6, -0.6], xlabel: "Net present value after each repair, million $", ratio: 0.72, max: 240, ticks: false, margin: { l: 14 },
      draw(P) {
        [-10, 0, 10, 20].forEach(v => tick(P, v, 6.6, v, { dy: 17, anchor: "middle", cls: "soft" })); P.line([[0, -0.6], [0, 6.6]], "ink");
        past.forEach((p, k) => {
          const v = p.npv / 1e6; edge(P.poly([[0, k - 0.33], [v, k - 0.33], [v, k + 0.33], [0, k + 0.33]], k === past.length - 1 ? "cx solid" : "cx"));
          P.text(0, k, p.name, { dx: v > 0 ? -6 : 6, dy: 5, anchor: v > 0 ? "end" : "start" });
        });
      }
    });

    function result(k, wrong) {
      const c = checks(bad)[k];
      return "<b>" + CHECKS.find(x => x[0] === k)[1] + ".</b> " + {
        units: () => "Expected: " + D.most + " MW are " + full(1000 * D.most) + " kW and cost " + usd(c.expected) + ". Found: " + usd(c.found) + ".",
        money: () => "Expected: $1 a year in today’s dollars is worth $" + c.expected.toFixed(2) + " over " + S.years + " years, in either kind of dollars. Found: $" + c.found.toFixed(2) + ".",
        balance: () => "Expected: in every block the store changes by what is pumped and generated. Found: the largest gap is " + num(c.found) + " MWh.",
        line: () => "Expected: at most " + c.expected + " MW on the line in both directions. Found: up to " + num(c.out) + " MW out and " + num(c.found) + " MW in.",
        sign: () => "Expected: with a line of " + (D.line + 1) + " MW, solved again, the best day earns " + usd(c.expected) + " more. Found: the report says " + usd(c.found) + ".",
        end: () => "Expected: sales of at most " + D.eff + " × " + num(c.bought) + " = " + num(c.expected) + " MWh. Found: " + num(c.found) + " MWh.",
        starts: () => "Expected: the turbine starts " + (c.expected === 1 ? "once" : c.expected + " times") + ", and every start is paid for. Found: " + c.found + " paid for."
      }[k]() + (c.ok ? " <b>Passed.</b>" : " <b>Failed.</b> " + (wrong ? "Line " + wrong + " is not behind it. Compare what was found with what each line says." : "Which line is behind it?"));
    }
    function paint(text, tone) {
      const w = worth(bad), left = bad.size;
      L.read("status", "optimal"); L.read("profit", usd(w.d.profit)); L.read("npv", mio(w.npv)); L.read("advice", advice(w.npv));
      LINES.forEach((l, i) => {
        const fixed = l[2] && !bad.has(l[2]), r = rows[i];
        r.text.textContent = line(i, bad); r.text.className = fixed ? "new" : "";
        r.btn.textContent = fixed ? "repaired" : "Repair"; r.btn.setAttribute("aria-label", (fixed ? "Repaired: line " : "Repair line ") + (i + 1) + ", " + l[0]);   // the button stays, so that the keyboard keeps its place
        r.btn.style.cssText = "min-width:68px;min-height:28px;padding:1px 6px;justify-content:center" + (fixed ? ";border-color:transparent;background:none;color:var(--cx-ink);cursor:default" : "");
      });
      said.style.minHeight = L.stage.clientWidth < 480 ? "8.4em" : "4.2em"; L.say(text, tone);
      if (past.length > 1) L.win("a");
      if (w.npv < 0 && left >= 3) L.win("c");
      if (!left) L.win("d");
      plan.aria("The plan of the day. Sales in blocks of four hours: " + w.d.turbine.map(num).join(", ") + " MW. Purchases: " + w.d.pump.map(num).join(", ") + " MW. The line carries " + D.line + " MW.");
      path.aria("Net present value: " + past.map(p => p.name + " " + mio(p.npv)).join(", ") + ".");
      plan.render(); path.render();
    }
    function repair(i) {
      const k = LINES[i][2], c = run && checks(bad)[run];
      if (k && !bad.has(k)) return;
      if (!c) return paint("Run a check first. A repair without a failed check is a guess.");
      if (c.ok) return paint("The last check passed, so it gives no reason to change a line. Run another one.");
      if (k !== run) return paint(result(run, i + 1), "no");
      const was = worth(bad); bad.delete(k); const w = worth(bad), n = "Line " + (i + 1); past.push({ name: LINES[i][4], npv: w.npv });
      let text = LOST.includes(k) ? n + " had lost a condition. The check now passes, and the best day earns " + usd(w.d.profit) + " instead of " + usd(was.d.profit) + ". Restoring a condition never raises an optimum."
        : k === "sign" ? n + "misread a correct number. The check now passes. The plan and its value stay as they were."
        : n + " had a wrong number. The check now passes, and the value " + (w.npv > was.npv ? "rises" : "falls") + " from " + mio(was.npv) + " to " + mio(w.npv) + ". A wrong number can move it either way.";
      if (k === "sign") L.win("b");
      if (!bad.size) text += " All checks pass: the plant loses " + mio(-w.npv) + ", and the first report promised a gain of " + mio(past[0].npv) + ".";
      else if (w.npv > 0 !== was.npv > 0) text += " The recommendation is now: " + advice(w.npv) + ".";
      paint(text, bad.size ? "" : "ok");
    }
    function start() {
      bad = new Set(DEFECTS); run = null; past = [{ name: "as reported", npv: worth(bad).npv }]; pick.set("", true);
      paint("The solver calls the plan optimal, and the study recommends building. Six of the ten lines are wrong. Run a check, then name the line behind a failure.");
    }
    L.button("Start again", start);
    L.goals([["a", "Run a check that fails, and repair the line behind it."], ["b", "Find the repair that changes neither the plan nor its value."],
      ["c", "Reach the recommendation <em>do not build</em> with at least three defects left."], ["d", "Repair all six. How far off was the first report, and did the solver’s status ever change?"]]);
    start();
    L.demo(st => {
      const go = (keys, then) => { start(); keys.forEach(k => { run = k; repair(at(k)); }); if (then) { run = then; pick.set(then, true); paint(result(then), checks(bad)[then].ok ? "" : "no"); } return true; };
      if (st === "start") return go([]);
      if (st === "mid") return go(["units", "money"], "end");
      if (st === "limits") return go(["units", "money", "end"], "line");
      if (st === "onoff") return go(["units", "money"], "starts");
      if (st === "sign") return go(["units", "money", "end"], "sign");
      if (st === "balance") return go(["units"], "balance");
      if (st === "done") return go(["units", "money", "end", "starts", "line", "sign"]);
    });
  });
})();
