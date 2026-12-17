// test_m04-storage-multienergy.js — Node tests for M4 (assets/learn/m04-storage-multienergy.js) with the vendored HiGHS.
//   - the weeks: 9-15 December and 14-20 July 2025 read like lesson 9's day; Meridian Town's price is $0, $40 or $100 and
//     no hour is short; heat demand follows the town's shape to its stated peaks
//   - the LP: every configuration optimal; the power, hydrogen and heat balances, levels (each ending where it starts),
//     the tank's limits and the heat network's limit hold in every hour of the solved plan
//   - the reported numbers are optimal values or differences of optimal values (the same for every best plan); the
//     configurations nest (each adds devices), so each step's cost cannot rise
//   - minimum load: relaxed LP <= exact mixed-integer program <= LP forced on (the page's bound claim), and the MILP's
//     cost is in the reference block
//   - prices: every hour the page offers has unique marginal values (raising and lowering that hour's
//     demand by 0.01 changes the cost at the same rate, for each carrier), and its sentence holds (heat = power ÷ 3 when
//     the heat pump sets it, the boiler's $15 when the boiler does, and so on)
//   - every number on the page (fallback, explain, Go deeper, myths, quiz) against the model and the reference block;
//     the notebook reads the same data and asserts the same reference
//   - the notebook's practice tasks: their answers (reference block, "practice") re-solved here, and its check functions
//   - text budget: page elements, every step's result line and the notebook's prose, 40 words at most
//   - the page on a stub document with a solver that fails, then works
// Usage (from the site folder):  node _tests/learn/test_m04-storage-multienergy.js [--write]
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const SITE = path.resolve(__dirname, "..", "..");
const ID = "m04-storage-multienergy";
const L = p => path.join(SITE, "assets/learn", p);
const sctx = { window: { LX: {} }, module: { exports: {} }, performance };
vm.runInNewContext(fs.readFileSync(L("components/solver.js"), "utf8"), sctx);
const { core, VERSION } = sctx.module.exports;
const pctx = { window: { LX: {} }, module: { exports: {} } };
vm.runInNewContext(fs.readFileSync(L("components/profiles.js"), "utf8"), pctx);
const PR = pctx.module.exports;
const M = require(L(ID + ".js"));
const J = p => JSON.parse(fs.readFileSync(L("data/" + p), "utf8"));
const DPATH = L("data/" + ID + ".json");
const readOr = p => (fs.existsSync(p) ? fs.readFileSync(p, "utf8") : "");
const PAGE = fs.readFileSync(path.join(SITE, "learn", ID + ".qmd"), "utf8"), JS = fs.readFileSync(L(ID + ".js"), "utf8");
const NB = readOr(path.join(SITE, "learn/notebooks", ID + ".ipynb")), SIDE = readOr(path.join(SITE, "learn/_w1", ID + ".yml"));
const NBJ = NB ? JSON.parse(NB) : { cells: [] }, NBS = NBJ.cells.map(c => c.source.join("")).join("\n");   // the notebook's own text
let checks = 0, fails = 0;
function ok(c, msg) { checks++; if (!c) { fails++; console.log("FAIL:", msg); } }
const near = (a, b, t) => Math.abs(a - b) <= (t == null ? 1e-6 : t);
const PAGE0 = PAGE.replace(/ data-label="[^"]*"/g, "");
const onPage = (s, what) => ok(PAGE0.includes(s), `page states ${what}: "${s}"`);
const fm = M.fm, r1 = v => Math.round(v * 10) / 10;
const DAYN = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

(async () => {
  const highs = await require(L(`vendor/highs-${VERSION}/highs.js`))();
  const solve = m => core.solveWith(highs, m, { timeLimit: 120 });
  const town = J("town.json"), year = J("town_year.json"), T = J("cf_targets.json");
  let D = J(ID + ".json");
  const Wk = {}; D.weeks.forEach(w => { Wk[w.id] = M.prepare(D, town, year, T, PR.townProfile, w.id); });
  const cfg = id => M.cfgOf(D, id), shown = D.configs.filter(c => !c.hidden);
  const run = (w, c, o) => { const r = solve(M.build(Wk[w], D, cfg(c), o)); return { r, o: M.read(Wk[w], D, cfg(c), r) }; };
  const rowOf = { power: "p", h2: "h", heat: "q" };
  const clone = x => JSON.parse(JSON.stringify(x));
  const opt = (m, what) => { const r = solve(m); if (r.status !== "optimal") throw new Error(what + ": " + r.status); return r; };
  // the answers of the notebook's practice tasks, solved with this model (LP relaxation unless named)
  function practiceBlock() {
    const P = { about: "Answers to the notebook's practice tasks, solved with this model in HiGHS (the LP relaxation unless named). Savings in $ a week against Power only with the same changes; sizes in MW; one-sided values in $ per MWh." };
    const sav = Dx => { const v = { h2: {}, heat: {}, all: {} }; D.weeks.forEach(w => { const base = opt(M.build(Wk[w.id], Dx, M.cfgOf(Dx, "power")), "power").objective;
      ["h2", "heat", "all"].forEach(c => { v[c][w.id] = r1(base - opt(M.build(Wk[w.id], Dx, M.cfgOf(Dx, c)), c).objective); }); }); return v; };
    { const Dx = clone(D); Dx.plant.exportMW = 100; Dx.plant.importMW = 100; P.wider = { mw: 100, value: sav(Dx) }; }
    { const Dx = clone(D); Dx.electrolyzer.minLoad = 0.05; const c = M.cfgOf(Dx, "h2");
      P.pem = { minLoad: 0.05, relaxed: r1(opt(M.build(Wk.winter, Dx, c), "pem relaxed").objective), exact: r1(opt(M.build(Wk.winter, Dx, c, { minLoad: "binary" }), "pem exact").objective), on: r1(opt(M.build(Wk.winter, Dx, c, { minLoad: "on" }), "pem on").objective) }; }
    { const crf = 0.04 / (1 - Math.pow(1.04, -30)), wk = 2000 * 1000 * crf * 168 / 8760, Dx = clone(D); Dx.electrolyzer.MW = 1e4;
      P.size = { config: "h2", perKW: 2000, rate: 0.04, years: 30, weeklyPerMW: r1(wk), MW: {} };
      D.weeks.forEach(w => { const m = M.build(Wk[w.id], Dx, M.cfgOf(Dx, "h2")); m.variables.push({ name: "X", cost: wk });
        for (let t = 0; t < Wk[w.id].T; t++) m.constraints.push({ name: "sz" + t, terms: { ["ez" + t]: 1, X: -1 }, le: 0 });
        P.size.MW[w.id] = Math.round(opt(m, "size").values.X * 100) / 100; }); }
    { const Dx = clone(D); Dx.heat.boilerPerMWh = D.heat.boilerPerMWh + 50 * 0.2; Dx.hydrogen.truckPerKg = D.hydrogen.truckPerKg + 50 * 0.01; P.co2 = { perT: 50, boilerT: 0.2, truckKg: 10, value: sav(Dx) }; }
    { const Wc = clone(Wk.winter); Wc.wind[0] = D.plant.exportMW; const c = M.cfgOf(D, "nobat"), f = d => opt(M.build(Wc, D, c, d ? { delta: { p0: d } } : {}), "corner").objective, f0 = f(0);
      P.corner = { config: "nobat", week: "winter", t: 0, wind: D.plant.exportMW, price: Wk.winter.price[0], up: Math.round((f0 - f(0.01)) / 0.01 * 1e4) / 1e4, down: Math.round((f(-0.01) - f0) / 0.01 * 1e4) / 1e4 }; }
    return P;
  }
  function sameTree(a, b, tol, at) { if (typeof a === "number" && typeof b === "number") return Math.abs(a - b) <= tol || (console.log("  differs at " + at + ": " + a + " vs " + b), false);
    if (a && typeof a === "object") return b && typeof b === "object" && Object.keys(a).length === Object.keys(b).length && Object.keys(a).every(k => sameTree(a[k], b[k], tol, at + "." + k)); return a === b || (console.log("  differs at " + at), false); }
  // one-sided changes of the optimal cost when the hour's demand of a carrier rises or falls by d
  function sides(w, c, t, key, f0, d) {
    const row = rowOf[key] + t, sg = key === "power" ? -1 : 1;
    const up = solve(M.build(Wk[w], D, cfg(c), { delta: { [row]: sg * d } })).objective, dn = solve(M.build(Wk[w], D, cfg(c), { delta: { [row]: -sg * d } })).objective;
    return [(up - f0) / d, (f0 - dn) / d];
  }
  const label = (w, t) => { const d = new Date(Date.parse(D.weeks.find(x => x.id === w).date + "T00:00:00Z") + Math.floor(t / 24) * 864e5); return DAYN[d.getUTCDay()] + " " + d.getUTCDate() + " " + MON[d.getUTCMonth()] + ", " + String(t % 24).padStart(2, "0") + ":00"; };

  if (process.argv.includes("--write")) {
    const ref = { about: "Reference results, solved with the lesson's model in HiGHS. Costs in $ a week (negative: the plant earns), energy in MWh, hydrogen in kg.", costs: {}, value: {} };
    D.weeks.forEach(w => { ref.costs[w.id] = {}; D.configs.forEach(c => { ref.costs[w.id][c.id] = r1(run(w.id, c.id).o.cost); }); });
    shown.filter(c => c.id !== "power").forEach(c => { ref.value[c.id] = {}; D.weeks.forEach(w => { ref.value[c.id][w.id] = r1(ref.costs[w.id].power - ref.costs[w.id][c.id]); }); });
    ref.on = { cost: r1(run("winter", "h2", { minLoad: "on" }).o.cost) };
    const b = solve(M.build(Wk.winter, D, cfg("h2"), { minLoad: "binary" }));
    ref.binary = { cost: r1(b.objective), status: b.status, gap: b.mipGap };
    const all = run("winter", "all"), A = all.o;
    ref.flows = { wind: r1(Wk.winter.windMWh), exp: r1(A.exp), imp: r1(A.imp), kg: Math.round(A.kg), tr: Math.round(A.tr), hp: r1(A.hpHeat), boil: r1(A.boil), rec: r1(A.rec) };
    ref.priceHours = { zero: Wk.winter.price.filter(x => x === 0).length, cc: Wk.winter.price.filter(x => x === 40).length, pk: Wk.winter.price.filter(x => x === 100).length };
    const m0 = M.build(Wk.winter, D, cfg("all")); ref.size = { cols: m0.variables.length, rows: m0.constraints.length };
    ref.series = {}; D.weeks.forEach(w => { ref.series[w.id] = { wind: Wk[w.id].wind, price: Wk[w.id].price, heat: Wk[w.id].heat }; });
    const pats = [
      { id: "free", test: (p, t) => near(p.power, 0, 1e-6) && near(p.h2, 0, 1e-6) && near(p.heat, 0, 1e-6) && Wk.winter.price[t] > 0 && near(all.r.values["exp" + t], D.plant.exportMW, 1e-6) && all.r.values["ez" + t] < D.electrolyzer.MW - 1e-6,
        why: (p, t) => "The connection is full: 50 MW already sold at the town's $" + Wk.winter.price[t] + ". One more MWh could make more hydrogen or heat, but it would only replace some that costs nothing to make: $0 to the plant." },
      { id: "pump", test: p => near(p.power, 40, 1e-6) && near(p.heat, 40 / 3, 1e-4) && near(p.h2, 0, 1e-6),
        why: p => "The heat pump sets heat's price: $40 ÷ 3 = $13.33 per MWh of heat. Hydrogen is worth $0: the tank links this hour to hours of curtailed wind." },
      { id: "dear", test: p => near(p.power, 100, 1e-6) && near(p.heat, D.heat.boilerPerMWh, 1e-6) && p.h2 > 0.01 && p.h2 < D.hydrogen.truckPerKg - 0.01,
        why: p => "Power is dear ($100 per MWh), so the boiler sets heat's price at $15, below $100 ÷ 3. Hydrogen is worth " + fm.p(p.h2) + " per kg, set through the tank by other hours, below the $2.50 truck." }
    ];
    ref.hours = [];
    pats.forEach(pt => {
      for (let t = 0; t < Wk.winter.T; t++) {
        const p = M.prices(all.r, t); if (!pt.test(p, t)) continue;
        const okU = ["power", "h2", "heat"].every(k => { const s = sides("winter", "all", t, k, all.r.objective, 0.01); return near(s[0], s[1], 1e-4); });
        if (!okU) continue;
        ref.hours.push({ id: pt.id, t, label: label("winter", t), power: Math.round(p.power * 1e4) / 1e4, h2: Math.round(p.h2 * 1e4) / 1e4, heat: Math.round(p.heat * 1e4) / 1e4, why: pt.why(p, t) });
        break;
      }
    });
    ref.practice = practiceBlock();
    D.reference = ref; fs.writeFileSync(DPATH, JSON.stringify(D, null, 1) + "\n"); D = J(ID + ".json");
    console.log("  wrote the reference block");
  }
  const R = D.reference;
  ok(R && R.costs && R.hours, "the data file has a reference block (run with --write once)");

  // ---------------- the weeks
  ok(Wk.winter.i0 === M.startIndex(year, D.weeks[0]) && Wk.winter.T === 168 && Wk.summer.T === 168, "two weeks of 168 hours, read by local date");
  D.weeks.forEach(w => { const W = Wk[w.id];
    ok(W.price.every(p => p === 0 || p === 40 || p === 100) && W.short === 0, `${w.id}: Meridian Town's price is $0, $40 or $100 in every hour, and no hour is short`);
    ok(near(Math.max(...W.heat), w.heatPeakMW, 0.01) && W.heat.every(h => h > 0), `${w.id}: heat demand peaks at ${w.heatPeakMW} MW`);
  });
  ok(R.priceHours.zero === Wk.winter.price.filter(x => x === 0).length && R.priceHours.zero + R.priceHours.cc + R.priceHours.pk === 168, "the winter week's price hours");
  D.weeks.forEach(w => ok(JSON.stringify(R.series[w.id]) === JSON.stringify({ wind: Wk[w.id].wind, price: Wk[w.id].price, heat: Wk[w.id].heat }), `${w.id}: the series in the reference block (the notebook rebuilds and checks them) are the model's`));
  ok(Wk.winter.spare > Wk.summer.spare, "the winter week has more wind above the connection than the summer week");

  // ---------------- the LP, configuration by configuration
  const sol = {};
  D.weeks.forEach(w => D.configs.forEach(c => {
    const x = run(w.id, c.id), v = x.r.values, W = Wk[w.id], o = x.o; sol[w.id + c.id] = x;
    ok(x.r.status === "optimal" && near(o.cost, R.costs[w.id][c.id], 0.06), `${w.id} ${c.id}: optimal, ${fm.k(o.cost)} for the week`);
    let good = true; const k = 1000 / D.electrolyzer.kWhPerKg, lam = 1 - Math.pow(0.98, 1 / 24);
    for (let t = 0; t < W.T; t++) {
      const pr = (t + 167) % 168, val = n => v[n + t], pv = n => v[n + pr];
      if (!near(val("exp") + val("bc") + val("ez") + val("hp") + val("cur") - val("imp") - val("bd"), W.wind[t], 1e-5)) good = false;
      if (!near(k * val("ez") + val("tr") + pv("L") - val("L"), D.hydrogen.demandKgPerHour, 1e-4)) good = false;
      if (!near(3 * val("hp") + val("rec") - val("hin") + val("hout") + val("boil"), W.heat[t], 1e-5)) good = false;
      if (3 * val("hp") + val("rec") - val("hin") + val("hout") > D.heat.networkMW + 1e-6) good = false;
      if (!near(val("s"), pv("s") + D.battery.eta * val("bc") - val("bd"), 1e-5) || !near(val("Q"), (1 - lam) * pv("Q") + val("hin") - val("hout"), 1e-5)) good = false;
      if (val("L") < D.tank.minKg - 1e-6 || val("L") > D.tank.kg + 1e-6 || val("rec") > 0.2 * val("ez") + 1e-6) good = false;
    }
    ok(good, `${w.id} ${c.id}: balances, levels (ending where they start), tank and network limits hold every hour`);
  }));
  D.weeks.forEach(w => { const C = R.costs[w.id]; ok(C.nobat >= C.power - 1e-6 && C.power >= C.h2 - 1e-6 && C.h2 >= C.heat - 1e-6 && C.heat >= C.all - 1e-6, `${w.id}: each configuration adds devices, so its cost cannot rise`); });
  ok(R.value.heat.summer - R.value.h2.summer < 0.25 * (R.value.heat.winter - R.value.h2.winter), "step 6's answer: heat coupling saves much less in summer than in winter");
  ok(R.value.h2.winter > 0 && R.value.h2.summer > 0, "hydrogen coupling saves money in both weeks");

  // ---------------- minimum load
  const relaxed = R.costs.winter.h2;
  ok(R.binary.status === "optimal" && R.binary.gap <= 1e-6 && relaxed <= R.binary.cost + 0.1 && R.binary.cost <= R.on.cost + 0.1, `relaxed ${fm.k(relaxed)} <= exact MILP ${fm.k(R.binary.cost)} <= forced on ${fm.k(R.on.cost)}`);
  const bx = solve(M.build(Wk.winter, D, cfg("h2"), { minLoad: "binary" }));
  ok(bx.status === "optimal" && near(bx.objective, R.binary.cost, 0.06) && bx.duals === null, "the MILP re-solves to the reference cost and gives no duals");
  ok(near(run("winter", "h2", { minLoad: "on" }).o.cost, R.on.cost, 0.06), "forced on re-solves to the reference");
  ok(Math.abs(R.binary.cost - relaxed) < 1 ? JS.includes(": the same as the relaxed LP, so here the low-load hours can be avoided at no cost.") : true, "step 4 says the MILP equals the relaxed LP only when it does");
  ok(sol.winterh2.o.below > 0, "the solved relaxed plan runs the electrolyzer below 15% in some hours (the page names it 'this relaxed plan')");
  // every result of the relaxed LP after step 3 says so; "all devices available", not "on"
  ok((JS.match(/text: RELAX/g) || []).length >= 4 && /RELAX \+ " Prices of the exact on\/off model are not shown\."/.test(JS) && /all devices available; LP relaxation/.test(JS) && !/all devices on/.test(JS) && /Saving against separate systems[^"]*LP relaxation/.test(JS),
     "steps 3, 5, 6 and 7, the diagram and the comparison table label the LP relaxation");
  ok(PAGE.includes("LP relaxation: in these runs the electrolyzer may run below its 15% minimum load.") && /<dt>LP relaxation<\/dt>/.test(PAGE), "the fallback and the explain fallback label the LP relaxation");
  { const hb = solve(M.build(Wk.winter, D, cfg("heat"), { minLoad: "binary" })).objective;
    ok(Math.abs(hb - R.costs.winter.heat) > 0.5 && /the exact on\/off cost is shown only for the winter hydrogen case/.test(PAGE), `the exact model equals the relaxed one only for winter hydrogen (winter heat: relaxed ${fm.k(R.costs.winter.heat)}, exact ${hb.toFixed(1)}); the page claims no more`); }
  // the curtailment the connection forces (the same in every best plan) and optional $0 curtailment
  { const nb = sol.winternobat, Wn = Wk.winter; let extraPaid = 0;
    for (let t = 0; t < 168; t++) { const f = Math.max(0, Wn.wind[t] - D.plant.exportMW); if (nb.r.values["cur" + t] > f + 1e-6 && Wn.price[t] > 0) extraPaid += nb.r.values["cur" + t] - f; }
    ok(nb.o.cur >= Wn.spare - 1e-6 && extraPaid < 1e-6, `step 1: ${fm.mwh(Wn.spare)} must be curtailed (wind above the connection); the plan's ${fm.mwh(nb.o.cur - Wn.spare)} more falls only in $0 hours`);
    ok(/It must curtail " \+ fm\.mwh\(W\.spare\) \+ ", the wind above its 50 MW connection; this plan curtails " \+ fm\.mwh\(x\.cur - W\.spare\) \+ " more in \$0 hours, when selling earns nothing\./.test(JS) && !/the connection is full when the wind is strong/.test(JS), "step 1 tells forced from optional curtailment");
    ok(sol.winterpower.o.imp > 0 && /spare wind or power bought from the grid/.test(JS) && /"Curtailed \(one best plan\)"/.test(JS), "step 2: the battery shifts wind and bought power (this plan buys " + fm.mwh(sol.winterpower.o.imp) + "); curtailment is labelled as one best plan"); }
  // storage links hours, so coupling needs no simultaneity
  ok(!/at the same time/.test(PAGE + JS) && JS.includes("**Coupling saves operating cost when conversion and storage connect cheap supply with useful demand, within the devices' limits.**"), "step 6's conclusion lets storage connect different hours");
  // exact coefficients in every equation the reader sees
  ok(!/0\.83 <var>|0\.83\\,c|17\.5\\,y|\b0\.83 \+|"17\.5"\)/.test(PAGE + JS + NB) && JS.includes("<var>η</var> = \" + D.battery.eta") && PAGE.includes("| $\\eta$ | the battery's round trip, 0.8259 (DOE's 82.59%) | share |") && PAGE.includes("| $k$ | $1000 / 57$, about 17.54: kg of hydrogen per MWh | kg/MWh |"),
     "the equations use eta = 0.8259 and k = 1000/57, named, with rounded values marked as such");
  ok(NB.includes("$k = 1000/57 \\\\approx 17.54$") && NB.includes("$\\\\eta = 0.8259$") && !/\$17\.5\\\\,y|0\.83\\\\,c/.test(NB), "the notebook names k and eta with their exact values (as JSON text)");
  { const D2 = JSON.parse(JSON.stringify(D)); D2.battery.eta = 0.83;
    ok(Math.abs(solve(M.build(Wk.winter, D2, cfg("h2"))).objective - R.costs.winter.h2) > 1, "a rounded 0.83 would change the winter hydrogen cost: the exact value matters"); }
  // one notation; every symbol of the equation card is a button with a meaning and a unit
  { const syms = ["p", "exp", "imp", "cur", "bc", "bd", "hp", "w", "rec", "hin", "hout", "s", "Q", "eta", "lam", "tr", "boil", "ez", "k", "L", "cop", "H"];
    ok(syms.every(k => new RegExp("sym\\(\"" + k + "\"").test(JS) && new RegExp("\\b" + k + ": \\{ name: [^}]*unit: ").test(JS)), "equation card: every symbol is a button with a name and a unit: " + syms.filter(k => !new RegExp("\\b" + k + ": \\{ name: [^}]*unit: ").test(JS)).join(","));
    ["exp", "imp", "cur", "bc", "bd", "ez", "tr", "hp", "rec", "hin", "hout", "boil"].forEach(n => ok(PAGE.includes("\\mathit{" + n + "}") && NB.includes("\\\\mathit{" + n + "}"), "the algebra and the notebook use the code's name " + n)); }
  ok(JS.includes('"min Σ<sub><var>t</var></sub> [ " + sym("p"') && JS.includes('sym("boil", "<var>boil</var>") + " ]"') && NBS.includes("\\min \\sum_t \\big[") && PAGE.includes("\\min \\sum_t \\Big("), "the objective's hourly terms sit inside its sum (equation card, notebook, algebra)");
  ok(/boil: \{ name: "boil_t", [^}]*unit: "MW of heat"/.test(JS) && /rec: \{ name: "rec_t", [^}]*unit: "MW of heat"/.test(JS) && !/track power's/.test(JS), "boiler and recovered heat in MW of heat, as the algebra's table; k states the conversion, not a price rule");
  ok(/\["hp", "net", "heat"\], \["store", "net", "heat"\], \["ez", "net", "waste heat"\], \["net", "town", "≤ 12 MW"\]/.test(JS) && !/\["store", "town"|\["ez", "town"/.test(JS) && /id: "net", g: "q", label: "Heat network", text: "At most 12 MW of heat in each hour: the heat pump, the store and waste heat share it\./.test(JS),
     "the diagram: one heat-network node carries the shared 12 MW limit of the pump, the store and waste heat");
  ok(/Whether a device pays for itself needs its investment cost/.test(JS) && /<dt>Savings, not payback<\/dt>/.test(PAGE) && !/In some other hours several prices fit/.test(JS) && /\*\*Not always\.\*\* At a corner of the cost/.test(PAGE), "step 6 and the explain layer tell operating savings from payback; no unchecked claim about other hours' prices");
  ok(/\["s", "state of charge at the end of hour t, MWh/.test(JS) && /\["bc, bd", "charging and discharging/.test(JS), "step 2 defines every symbol beside its equation");
  // the efficiency is an illustrative value inside the alkaline range; the 33.8% names its source
  ok(/illustrative value for the alkaline unit/.test(D.electrolyzer.source.label) && /50-78 kWh per kg/.test(D.electrolyzer.rangeSource.label) && 57 >= 50 && 57 <= 78 && PAGE.includes("Illustrative here: IRENA gives 50–78 for alkaline systems.") && PAGE.includes('<span class="lx-term" data-term="pem-electrolyzer">proton exchange membrane (PEM)</span> electrolyzer, another type') && /\[\[pem-electrolyzer\|PEM\]\] \(proton exchange membrane\)/.test(JS), "57 kWh per kg is labelled illustrative for the alkaline unit, inside IRENA's alkaline range; PEM is spelled out and marked where it first appears");
  ok(/EIA's " \+ CF\.year \+ " capacity factor of the U\.S\. utility-scale wind fleet \(" \+ CFsrc\.short/.test(JS) && T.targets.wind.cf === 0.338 && T.source.accessed && PAGE.includes("33.8%, the U.S. wind fleet's 2025 capacity factor"), "the diagram and the data note give the 33.8% benchmark its geography, year and source");

  // ---------------- prices: unique in every offered hour, and the sentence holds
  ok(R.hours.length === 3 && R.hours.map(h => h.id).join() === "free,pump,dear", "three hours offered: free power, heat pump sets heat, dear power");
  const all = sol.winterall;
  R.hours.forEach(h => {
    const p = M.prices(all.r, h.t);
    ok(near(p.power, h.power, 1e-3) && near(p.h2, h.h2, 1e-3) && near(p.heat, h.heat, 1e-3), `${h.label}: the duals are the reference's`);
    ["power", "h2", "heat"].forEach(k => { const s = sides("winter", "all", h.t, k, all.r.objective, 0.01); ok(near(s[0], s[1], 1e-4) && near(s[0], p[k], 1e-3), `${h.label}, ${k}: unique (one-sided ${s[0].toFixed(4)} and ${s[1].toFixed(4)})`); });
    ok(h.why.split(" ").length <= 40 && h.label === label("winter", h.t), `${h.label}: short sentence and the right label`);
  });
  { const fr = R.hours.find(h => h.id === "free"), t = fr.t, x = all.r.values;
    ok(Wk.winter.price[t] > 0 && near(x["exp" + t], D.plant.exportMW, 1e-6) && x["ez" + t] < D.electrolyzer.MW - 1e-6 && fr.why.includes("at the town's $" + Wk.winter.price[t] + "."),
       `${fr.label}: the plant's power is worth $0 while the town pays $${Wk.winter.price[t]}: the connection is full (${x["exp" + t]} MW sold) and the electrolyzer has room (${x["ez" + t].toFixed(2)} of 20 MW)`);
    ok(!/neither sold nor used/.test(JSON.stringify(D)) && /kpi\(k, "Town's price", fm\.p\(W\.price\[hr\.t\]\)/.test(JS) && /"Power, to the plant"/.test(JS), "step 7 names the town's price beside the plant's own value of power"); }
  { const P = practiceBlock(); ok(R.practice && sameTree(R.practice, P, 0.06, "practice"), "the notebook's practice answers in the reference block re-solve (tasks 1 to 5)");
    ok(P.wider.value.h2.winter < R.value.h2.winter - 10000 && P.wider.value.h2.summer < R.value.h2.summer - 10000 && ["winter", "summer"].every(w => R.value.h2[w] - P.wider.value.h2[w] > (R.value.heat[w] - R.value.h2[w]) - (P.wider.value.heat[w] - P.wider.value.h2[w])),
       "task 1: with 100 MW each way, the electrolyzer and tank lose the most value in both weeks");
    ok(P.pem.relaxed <= P.pem.exact + 0.1 && P.pem.exact <= P.pem.on + 0.1 && P.pem.on - P.pem.relaxed < R.on.cost - R.costs.winter.h2, "task 2: at 5% the two LP bounds sit closer than at 15%");
    ok(P.size.MW.winter > P.size.MW.summer + 1 && P.size.MW.winter < 20, `task 3: the weeks choose different sizes (${P.size.MW.winter} and ${P.size.MW.summer} MW)`);
    { const up = c => w => P.co2.value[c][w] - (c === "h2" ? 0 : P.co2.value[c === "heat" ? "h2" : "heat"][w]) - (R.value[c][w] - (c === "h2" ? 0 : R.value[c === "heat" ? "h2" : "heat"][w]));
      ok(up("heat")("winter") > up("h2")("winter") && up("h2")("summer") > up("heat")("summer") && up("h2")("winter") > up("all")("winter"), "task 4: the CO2 price raises the heat pump's value most in winter, the electrolyzer's in summer"); }
    ok(near(P.corner.up, 0, 1e-4) && near(P.corner.down, P.corner.price, 1e-4) && P.corner.price > 0, `task 5: at 50 MW of wind the two one-sided values differ (${P.corner.up} and ${P.corner.down} $/MWh): a corner`); }
  const hp = R.hours.find(h => h.id === "pump"), dr = R.hours.find(h => h.id === "dear");
  ok(near(hp.heat, hp.power / 3, 1e-3) && near(dr.heat, 15, 1e-6) && dr.power / 3 > 15 && dr.h2 < 2.5, "the sentences: heat = power ÷ 3 when the pump sets it; boiler $15 below $100 ÷ 3; hydrogen below the truck");

  // ---------------- numbers on the page
  const V = R.value;
  onPage(`<tr><td>+ electrolyzer and tank</td><td>${fm.k(V.h2.winter)}</td><td>${fm.k(V.h2.summer)}</td></tr>`, "the fallback row: hydrogen");
  onPage(`<tr><td>+ heat pump and heat store</td><td>${fm.k(V.heat.winter)}</td><td>${fm.k(V.heat.summer)}</td></tr>`, "the fallback row: heat");
  onPage(`<tr><td>+ waste heat from the electrolyzer</td><td>${fm.k(V.all.winter)}</td><td>${fm.k(V.all.summer)}</td></tr>`, "the fallback row: waste heat");
  onPage(`relaxed ${fm.k(relaxed)}, exact ${fm.k(R.binary.cost)}, forced on ${fm.k(R.on.cost)}`.replace(/\$/g, "\\$"), "Go deeper: the three minimum-load costs");
  onPage(`${R.size.cols.toLocaleString("en-US")} columns and ${R.size.rows.toLocaleString("en-US")} rows`, "the LP's size");
  ok(M.build(Wk.winter, D, cfg("all")).variables.length === R.size.cols, "the LP's size is the reference's");
  onPage(`heat coupling saves ${fm.k(V.heat.winter - V.h2.winter)} in the winter week and ${fm.k(V.heat.summer - V.h2.summer)} in the summer week`, "myth 1");
  onPage(`costs ${fm.k(R.on.cost - relaxed)} more`, "myth 2: forcing the unit on");
  onPage("$40 ÷ 3 = $13.33", "the heat pump price relation");
  onPage("1,000 ÷ 57 = 17.5", "the quiz"); ok(near(1000 / 57, 17.54, 0.005), "17.5 kg per MWh");
  ok(!/always|never/i.test((JS.replace(/\/\/.*$/gm, "").match(/"[^"\n]*"/g) || []).join(" ").replace(/whenever/g, "")), "no 'always' or 'never' in the page's strings");
  const stepTexts = (JS.match(/\{ text: "([^"]+)"/g) || []).map(s => s.slice(9, -1));
  ok(stepTexts.length === 8 && stepTexts.every(t => t.split(/\s+/).length <= 40 && t.split(/[.?!](?:\s|$)/).filter(x => x.trim()).length <= 2), "eight step texts of 40 words and two sentences at most (review 8): " + stepTexts.filter(t => t.split(/[.?!](?:\s|$)/).filter(x => x.trim()).length > 2).map(t => t.slice(0, 40)).join(" | "));
  // every element of the page's own text stays within budget; the data note is three entries
  { const OWN = PAGE.replace(/<!-- learn:(meta|next|footer):start[\s\S]*?learn:\1:end -->/g, "").replace(/<!--[\s\S]*?-->/g, "").replace(/^---[\s\S]*?\n---\n/, "").replace(/<div class="lx-card lx-sources">[\s\S]*?<\/div>/, "").replace(/<style>[\s\S]*?<\/style>/g, "").replace(/\$\$[\s\S]*?\$\$/g, "");
    const els = OWN.replace(/^- (.*)$/gm, "<li>$1</li>").replace(/^\|(.*)\|$/gm, "<td>$1</td>").split(/<\/?(?:p|li|dd|dt|td|th|summary|blockquote|footer)\b[^>]*>/i).map(x => x.replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim()).filter(x => /[A-Za-z]/.test(x));
    const long = els.filter(x => x.split(" ").length > 40);
    ok(long.length === 0, "every page element is 40 words or fewer: " + long.map(x => x.slice(0, 60) + " (" + x.split(" ").length + ")").join(" | "));
    ok((PAGE.match(/class="lx-datanote[ "]/g) || []).length === 3 && /<b>Illustrative plant and prices\.<\/b>/.test(PAGE) && /<b>Real shapes\.<\/b>/.test(PAGE) && /<b>Efficiencies\.<\/b><ul>\n(<li>[^\n]+<\/li>\n){4}<\/ul>/.test(PAGE), "the data note is three labelled entries; the efficiencies one item per device"); }

  // ---------------- sources, scope, notebook, sidecar
  ok(D.battery.source.url && D.electrolyzer.source.url && D.electrolyzer.loadSource.url && D.heat.copSource.url, "efficiencies carry sources");
  ok(/illustrative/i.test(D.hydrogen.note) && /illustrative/i.test(D.heat.note) && /illustrative/i.test(D.tank.note) && /Illustrative/.test(D.plant.note), "prices and sizes are labelled illustrative");
  const NUC = /nuclear|reactor|\bSMR\b|small modular/i;
  const prose = (PAGE.replace(/<!-- learn:(meta|next|footer):start[\s\S]*?learn:\1:end -->/g, "") + (JS.match(/"[^"\n]*"/g) || []).join(" ") + SIDE + NB);
  ok(!NUC.test(prose.replace(/town\.fleet|f\.nuclear\.mw|nuclear\.mw|f\[\\"nuclear\\"\]\[\\"mw\\"\]|f\["nuclear"\]\["mw"\]/g, "")), "no nuclear term in the page, its strings, the sidecar or the notebook (the town's fleet is read in code only)");
  ok(!/\bAI\b|data cent/i.test(PAGE + JS), "no AI wording, no data centers");
  ok(/github\.com\/Henryutd2021\/reopt-hydrogen-framework/.test(PAGE) && !/projects\/|research\.html/.test(PAGE), "the allow-listed repository is linked; no project page");
  ok(NB.includes(ID + ".json") && NB.includes("reference") && NB.includes("assert") && NB.includes("linprog") && NB.includes("milp"), "notebook: reads the reference block and asserts it with linprog and milp");
  // the practice tasks: each one with a check function that reads its answer from the reference block
  { const tasks = { check_wider: "wider", check_pem: "pem", check_size: "size", check_co2: "co2", check_corner: "corner" };
    ok(NBS.includes('P = REF["practice"]') && Object.keys(tasks).every(f => new RegExp("def " + f + "\\(").test(NBS) && NBS.includes("`" + f + "(") && NBS.includes('P["' + tasks[f] + '"]')),
       "notebook: practice tasks 1 to 5 each name a check function, defined on the reference block's answers");
    ok(NBS.includes('`D["plant"]["exportMW"]`') && NBS.includes('`E["minLoad"] = 0.05`') && NBS.includes("set the winter week's wind in hour 0 to exactly 50 MW") && NBS.includes("\\$2,000 per kW at 4% real over 30 years"),
       "notebook: the practice tasks state the changes the reference answers were solved with"); }
  // the notebook's prose: every paragraph, list item and table cell 40 words at most
  { const els = []; NBJ.cells.filter(c => c.cell_type === "markdown").forEach(c => c.source.join("").replace(/\$\$[\s\S]*?\$\$/g, "").split(/\n\s*\n|\n(?=\d+\. |- |\|)/).forEach(e => (e.startsWith("|") ? e.split("|") : [e]).forEach(x => { if (x.trim()) els.push(x.trim()); })));
    const long = els.filter(x => x.split(/\s+/).length > 40);
    ok(els.length > 40 && long.length === 0, "every notebook paragraph, list item and table cell is 40 words or fewer: " + long.map(x => x.slice(0, 60) + " (" + x.split(/\s+/).length + ")").join(" | ")); }
  ["reservoir-limit", "sector-coupling", "value-of-coupling"].forEach(id => ok(new RegExp("id: " + id + "\\b").test(SIDE), "sidecar defines " + id));
  const E3 = "Compared with wind and a battery alone, adding an electrolyzer reduced total system cost by about 7%, and using hydrogen as the storage medium for fuel cells reduced it by about 26%.";
  const q = [...PAGE.matchAll(/<blockquote class="lx-excerpt" data-source="([^"]+)"><p>([\s\S]*?)<\/p><footer>/g)];
  ok(q.length === 1 && q[0][1] === "excerpt:wind-hydrogen" && q[0][2] === E3, "the excerpt is E3.4, word for word");

  // ---------------- the page on a stub document: a solve that fails, then works
  {
    const { env, load } = require("./stubdom.js");
    const E = env();
    E.LX.ready = () => {}; E.LX.progress.guess = () => null; E.LX.visible = E.LX.visible || (() => false); E.LX.onTheme = E.LX.onTheme || (() => {}); E.LX.reduced = E.LX.reduced || (() => true);
    ["solver", "cards", "predict", "controls", "plot", "profiles", "solvestep"].forEach(n => load(n, E));
    const specs = [], P0 = E.LX.Plot;   // the stub never shows a chart, so the specs passed to LX.Plot are read directly
    E.LX.Plot = (h, o) => { const p = P0(h, o), r0 = p.render; p.render = (sp, a) => { specs.push(sp); return r0(sp, a); }; return p; };
    let failing = true, calls = 0;
    const slv = E.LX.solver; slv.preload = () => Promise.resolve("worker"); slv.mode = "worker";
    slv.solve = m => { calls++; if (failing) return Promise.resolve({ status: "time-limit", ok: false, values: null, ms: { roundTrip: 10000 } }); const r = solve(m); r.ms = Object.assign({ roundTrip: 1 }, r.ms); return Promise.resolve(r); };
    let init = null, demo = null;
    E.LX.mount = (slug, f) => { if (slug === ID) init = f; };
    E.LX.demo = (root, fn, cards) => { demo = { fn, cards }; return () => null; };
    const mctx = { window: E.window, document: E.document, location: E.location, navigator: {}, console, module: { exports: {} }, performance: E.window.performance, setTimeout: () => 0, clearTimeout: () => {} };
    vm.runInNewContext(JS, mctx);
    const root = E.LX.H("div", { class: "lx-interactive", "data-learn": ID }, E.body), live = E.LX.H("div", { class: "lx-live" }, root);
    const unhandled = []; const onUn = e => unhandled.push(String(e && e.message || e)); process.on("unhandledRejection", onUn);
    let threw = null;
    try { init(live, { m04_storage_multienergy: D, town, town_year: year, cf_targets: T }, root); } catch (e) { threw = e.message; }
    ok(!threw && demo && demo.cards, "the page mounts on the stub document" + (threw ? ": " + threw : ""));
    const flush = () => new Promise(r => setImmediate(r));
    const card = () => demo.cards.el, btns = re => card().querySelectorAll("button").filter(b => re.test(b.textContent)), next = () => btns(/Next/)[0], failBox = () => card().querySelector(".m4-fail");
    const saws = {}, saw = i => { const b = card().querySelector(".lx-saw"); saws[i] = b ? b.textContent.replace(/\s+/g, " ").trim() : ""; };
    try {
      demo.cards.go(2); failing = true; calls = 0;
      btns(/Solve with hydrogen/)[0].click(); await flush();
      ok(failBox() && failBox().getAttribute("role") === "alert" && /time limit/.test(failBox().textContent) && /Try again/.test(failBox().textContent), "step 3: a failed solve shows a plain message and Try again");
      ok(card().getAttribute("aria-busy") == null && next().disabled && !btns(/Solve with hydrogen/)[0].disabled, "step 3: busy cleared, the button works again, Next waits");
      failing = false; calls = 0; btns(/Try again/)[0].click(); await flush();
      ok(!failBox() && /Value of coupling/.test(card().textContent) && !next().disabled && calls === 2, "step 3: Try again solves both configurations and unlocks Next (" + calls + " solves)"); saw(3);
      demo.cards.go(5); failing = false; calls = 0; card().querySelectorAll(".lx-choice")[0].click(); await flush();
      ok(card().querySelectorAll(".m4-tbl tbody tr").length === 3 && !next().disabled && calls === 6, "step 6: the eight cases solve (one already solved) and the table has three rows (" + calls + " solves)"); saw(6);
      // the tank's chart has an hourly text version, with its lowest and highest level
      const tankTxt = specs.find(sp => /kg in the tank/.test(sp.text.head[1])).text;
      ok(tankTxt.rows.length === 168 && tankTxt.rows[0][0] === "9 Dec 00:00" && /^Lowest [\d,]+ \(\d+ Dec \d\d:00\), highest [\d,]+ \(\d+ Dec \d\d:00\)/.test(tankTxt.note), "step 3: the tank's text version lists all 168 hours, with the lowest and highest level and when (" + tankTxt.rows.length + " rows)");
      // step 7 fails, keeps the chosen hour, and "Try again" shows its prices and removes the note
      demo.cards.go(6); failing = true; calls = 0;
      const hr = R.hours[1], hb = () => card().querySelectorAll(".lx-seg button");
      delete root.lxLesson.res["winter|all|stop|50"];
      hb()[1].click(); await flush();
      ok(failBox() && /Try again/.test(failBox().textContent) && !/\/kg/.test(card().textContent) && card().getAttribute("aria-busy") == null, "step 7: a failed solve shows the note and no prices");
      failing = false; btns(/Try again/)[0].click(); await flush();
      const p7 = M.prices(root.lxLesson.res["winter|all|stop|50"].r, hr.t);
      ok(!failBox() && card().textContent.includes(fm.p(p7.heat) + "/MWh") && card().textContent.includes("Town's price" + fm.p(Wk.winter.price[hr.t]) + "/MWh") && hb()[1].getAttribute("aria-pressed") === "true", "step 7: Try again solves, shows the chosen hour's prices (" + hr.label + ") beside the town's price, and removes the note");
      hb()[0].click(); await flush();
      ok(!next().disabled && /Coupling ties the carriers' prices together/.test(card().textContent), "step 7: a second hour unlocks Next"); saw(7);
      // steps 1, 2, 4 and 5 solved too; every result line within budget: 40 words, two sentences
      for (const [i, re] of [[1, /Solve: power only/], [2, /Solve with the battery/], [4, /Solve both/], [5, /Solve with heat/]]) { demo.cards.go(i - 1); btns(re)[0].click(); await flush(); saw(i); }
      { const n = t => t.split(" ").length, sn = t => t.split(/[.?!](?:\s|$)/).filter(x => x.trim()).length, bad = Object.keys(saws).filter(i => !saws[i] || n(saws[i]) > 40 || sn(saws[i]) > 2);
        ok(Object.keys(saws).length === 7 && bad.length === 0, "steps 1 to 7: each result line is 40 words and two sentences at most: " + bad.map(i => i + " (" + n(saws[i]) + " words, " + sn(saws[i]) + " sentences)").join(", ")); }
      ok(/forcing it on costs \$6\.0k more\. The two LPs bound the exact answer\./.test(saws[4]) && card().textContent !== "", "step 4: two sentences; the forced-on cost difference in the table too");
    } catch (e) { ok(false, "the stub page test threw: " + (e && e.stack || e)); }
    process.removeListener("unhandledRejection", onUn);
    ok(!unhandled.length, "no unhandled promise rejection: " + unhandled.join(" | "));
  }

  console.log(`test_m04-storage-multienergy: ${checks - fails}/${checks} checks passed`);
  process.exit(fails ? 1 : 0);
})().catch(e => { console.log("FAIL: the test threw:", e && e.stack || e); process.exit(1); });
