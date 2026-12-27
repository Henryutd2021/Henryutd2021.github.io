// test_06-three-jobs.js — Node tests for Lesson 6 (assets/learn/06-three-jobs.js), its data
// (assets/learn/data/06-three-jobs.json + town_year.json) and every number the lesson page states.
// Usage (from the site folder):  node _tests/learn/test_06-three-jobs.js
"use strict";
const fs = require("fs");
const path = require("path");
const SITE = path.resolve(__dirname, "..", "..");
const M = require(path.join(SITE, "assets/learn/06-three-jobs.js"));
const year = JSON.parse(fs.readFileSync(path.join(SITE, "assets/learn/data/town_year.json"), "utf8"));
const D = JSON.parse(fs.readFileSync(path.join(SITE, "assets/learn/data/06-three-jobs.json"), "utf8"));
const QMD = fs.readFileSync(path.join(SITE, "learn/06-three-jobs.qmd"), "utf8");
const JS = fs.readFileSync(path.join(SITE, "assets/learn/06-three-jobs.js"), "utf8");
const T = {}; D.tech.forEach(t => { T[t.key] = t; });

let checks = 0, fails = 0;
function ok(cond, msg) { checks++; if (!cond) { fails++; console.log("FAIL:", msg); } }
const pct = (x, d) => (x * 100).toFixed(d === undefined ? 1 : d) + "%";

// ---------------- data: transcribed values, checked a second time by hand from the primary sources (read 2026-11-02)
{
  Object.keys(D.sources).forEach(k => ok(/^https:\/\//.test(D.sources[k].url) && D.sources[k].as_of, `source ${k} has a URL and an as-of date`));
  // pjm.com joined the allow-list on 2026-11-02; the values were re-checked against the one-page PDF that day
  ok(D.sources.pjm_elcc.url === "https://www.pjm.com/-/media/DotCom/planning/res-adeq/elcc/28-29-bra-elcc-class-ratings.pdf" && D.sources.pjm_elcc.accessed === "2026-11-02", "PJM class ratings: URL in the data file, read 2026-11-02");
  ok(/class/i.test(D.sources.pjm_elcc.note) && /can differ/.test(D.meta.about), "data file: class ratings, a single plant's accredited capacity can differ");
  // EIA Electric Power Monthly, Tables 6.07.A and 6.07.B, 2025 (final)
  const CF = { nuclear: 0.911, cc: 0.587, pk: 0.136, wind: 0.338, solar: 0.240, hydro: 0.344, geo: 0.659 };
  // PJM, ELCC Class Ratings for the 2028/2029 BRA
  const FIRM = { nuclear: 0.96, cc: 0.78, pk: 0.67, wind: 0.34, solar: 0.07, battery: 0.59, hydro: 0.35, dr: 0.91 };
  Object.keys(CF).forEach(k => ok(T[k].cf === CF[k], `${k}: capacity factor ${CF[k]}`));
  ["battery", "dr"].forEach(k => ok(T[k].cf === null, `${k}: no capacity factor (makes no energy)`));
  Object.keys(FIRM).forEach(k => ok(T[k].firm === FIRM[k] && T[k].firmLabel === pct(FIRM[k], 0), `${k}: firm share ${pct(FIRM[k], 0)}`));
  ok(T.geo.firm === null && T.geo.firmLabel === "not rated", "geothermal: no PJM class rating");
  const SR = D.steelman.storageRatings;
  ok(SR["4"] === 0.59 && SR["6"] === 0.68 && SR["8"] === 0.71 && SR["10"] === 0.78 && D.steelman.offshoreWind === 0.60, "storage 59/68/71/78%, offshore wind 60%");
  ok(SR["4"] === T.battery.firm, "4-hour storage rating = the battery card's firm share");
  ok(T.battery.rte === 0.82 && /82%/.test(D.sources.eia_rte.as_of), "battery: 82% round trip (EIA, 2019 data)");
  ok(T.dr.drMW === 33272 && T.dr.drShare === 0.065 && /33,272 MW/.test(D.sources.ferc_dr.as_of) && /6\.5%/.test(D.sources.ferc_dr.as_of), "demand response: 33,272 MW, 6.5% of peak (FERC, 2024 data)");
  ok(/79% with a second fuel/.test(T.pk.firmNote) && /10% with tracking/.test(T.solar.firmNote) && /offshore wind 60%/.test(T.wind.firmNote) && /71% for 8-hour, 78% for 10-hour/.test(T.battery.firmNote),
     "card notes: dual fuel 79%, tracking solar 10%, offshore 60%, 8/10-hour storage");
}

// ---------------- the reference sort and the scoring
{
  const J = M.JOBS;
  D.tech.forEach(t => {
    ok(J.every(j => ["yes", "partly", "no"].indexOf(t.jobs[j]) >= 0 && typeof t.why[j] === "string" && t.why[j].length > 10), `${t.key}: a level and a reason for every job`);
    ok(J.some(j => t.jobs[j] === "yes"), `${t.key}: does at least one job well`);
    ok(!J.every(j => t.jobs[j] === "yes"), `${t.key}: does not do every job well (no single winner)`);
    J.forEach(j => ok(t.why[j].split(/(?<=[.!?])\s+/).length <= 2, `${t.key}.${j}: reason is one or two sentences`));
  });
  const ref = M.referenceMarks(D.tech), r0 = M.score(ref, D.tech);
  ok(r0.agree === r0.clear && r0.differ === 0 && r0.clear + r0.partly === D.tech.length * 3, `reference sort: ${r0.agree} of ${r0.clear} clear cells, ${r0.partly} partly`);
  const none = M.score({}, D.tech), noCells = D.tech.reduce((n, t) => n + J.filter(j => t.jobs[j] === "no").length, 0);
  ok(none.agree === noCells && none.differ === r0.clear - noCells, "empty sort: agrees exactly on the 'no' cells");
  // toggling a 'partly' cell never changes the score; toggling a clear cell always does
  D.tech.forEach(t => J.forEach(j => {
    const m = JSON.parse(JSON.stringify(ref)); m[t.key][j] = !m[t.key][j];
    const r = M.score(m, D.tech);
    ok(t.jobs[j] === "partly" ? r.agree === r0.agree : r.agree === r0.agree - 1 && r.differ === 1, `score: toggling ${t.key}.${j}`);
  }));
  // the sort's evidence agrees with the numbers: every 'yes' for firm has a high rating or no rating; every 'no' for firm a low one
  // the lesson's stated cutoff (data file, meta.about): 'yes' at 60% or more, 'no' only for solar's 7% and 10%, 'partly' between
  D.tech.forEach(t => { if (t.firm != null && t.jobs.firm === "no") ok(t.firm <= 0.10, `${t.key}: 'no' for firm matches a rating of 10% or less`); if (t.firm != null && t.jobs.firm === "yes") ok(t.firm >= 0.6, `${t.key}: 'yes' for firm matches a rating of 60% or more`);
    if (t.firm != null && t.firm > 0.10 && t.firm < 0.6) ok(t.jobs.firm === "partly", `${t.key}: a rating between 10% and 60% is 'partly' for firm`); });
  ok(/'yes' at 60% or more/.test(D.meta.about) && /teaching choice, not PJM's/.test(D.meta.about) && T.wind.jobs.firm === "partly" && T.solar.jobs.firm === "no", "firm cutoff stated in the data file; onshore wind is 'partly', solar 'no'");
  D.tech.forEach(t => { if (t.cf == null) ok(t.jobs.energy === "no", `${t.key}: makes no energy, so 'no' for cheap energy`); });
  // the no-JS table lists exactly the 'yes' technologies of each job
  const fb = (QMD.match(/<div class="lx-fallback">[\s\S]*?<\/table>/) || [""])[0];
  const name = { nuclear: "nuclear", cc: "gas plants", pk: "gas peakers", wind: "wind", solar: "solar", battery: "batteries", hydro: "hydro", geo: "geothermal", dr: "demand response" };
  [["Cheap energy", "energy"], ["Firm capacity", "firm"], ["Flexibility", "flex"]].forEach(([label, j]) => {
    const row = (fb.match(new RegExp("<tr><td>" + label + "</td><td>[^<]*</td><td>([^<]*)</td>")) || [])[1] || "";
    D.tech.filter(t => t.jobs[j] === "yes").forEach(t => ok(row.toLowerCase().indexOf(name[t.key]) >= 0 || (t.key === "cc" && /gas plants/i.test(row)) || (t.key === "pk" && /gas (plants|peakers)/i.test(row)), `fallback: ${label} lists ${t.label}`));
  });
}

// ---------------- the calm spell in the Steelman card (computed from SPP's 2025 wind shape)
{
  const L = M.lull(year.wind, D.steelman.lullThreshold);
  let best = 0;
  for (let i = 0; i < year.wind.length; i++) { let n = 0; while (i + n < year.wind.length && year.wind[i + n] < D.steelman.lullThreshold) n++; best = Math.max(best, n); }
  ok(L.hours === best && L.end - L.start + 1 === L.hours, `lull: longest run below ${D.steelman.lullThreshold}/1000 = ${L.hours} h (brute force ${best})`);
  ok(year.wind.slice(L.start, L.end + 1).every(v => v < D.steelman.lullThreshold) && year.wind[L.start - 1] >= D.steelman.lullThreshold && year.wind[L.end + 1] >= D.steelman.lullThreshold, "lull: bounded by windier hours");
  const a = M.localDate(L.start), b = M.localDate(L.end);
  ok(L.hours === 67 && a.m === 7 && a.d === 30 && b.m === 8 && b.d === 1, "lull: 67 hours, 30 August to 1 September 2025");
  ok(D.steelman.lullThreshold === 250 && JS.indexOf("below a quarter of its best 2025 hour") >= 0, "Steelman text: 'a quarter' = 250/1000");
}

// ---------------- table order
{
  const cf = M.rank(D.tech, "cf"), firm = M.rank(D.tech, "firm");
  ok(cf[0] === "nuclear" && cf.slice(-2).sort().join() === "battery,dr", "rank by capacity factor: nuclear first, no-energy technologies last");
  ok(firm[0] === "nuclear" && firm[firm.length - 1] === "geo" && firm.indexOf("pk") < firm.indexOf("wind") && firm.indexOf("solar") === firm.length - 2, "rank by firm share: unrated last, peaker above wind, solar lowest rated");
}

// ---------------- every number with a unit in the page's prose matches the data file
{
  const strip = s => s.replace(/^---[\s\S]*?\n---/, "")
    .replace(/<!-- learn:meta:start[\s\S]*?learn:meta:end -->/, "").replace(/<!-- learn:next:start[\s\S]*?learn:next:end -->/, "")
    .replace(/<!-- learn:footer:start[\s\S]*?learn:footer:end -->/, "").replace(/<style>[\s\S]*?<\/style>/, "").replace(/<!--[\s\S]*?-->/g, "")
    .replace(/<table class="lx-facts">[\s\S]*?<\/table>/, "").replace(/<div class="lx-card lx-sources">[\s\S]*?<\/div>/, "")
    .replace(/\$\$[\s\S]*?\$\$/g, " ").replace(/https?:\/\/[^\s"')]+/g, " ");
  const prose = strip(QMD);
  const P = new Set();
  D.tech.forEach(t => { if (t.cf != null) P.add(+(t.cf * 100).toFixed(1)); if (t.firm != null) P.add(Math.round(t.firm * 100)); });
  Object.values(D.steelman.storageRatings).forEach(v => P.add(Math.round(v * 100)));
  P.add(Math.round(T.battery.rte * 100)); P.add(Math.round(D.steelman.offshoreWind * 100));
  D.tech.forEach(t => ((t.firmNote || "").match(/\d+(?:\.\d+)?(?=%)/g) || []).forEach(v => P.add(+v)));   // rating notes: dual fuel, tracking, offshore
  const rx = /(\d[\d,]*(?:\.\d+)?)\s*(MWh|MW|%)/g;
  let m, seen = 0;
  while ((m = rx.exec(prose))) { seen++; const v = +m[1].replace(/,/g, ""); ok(m[2] === "%" && P.has(v), `page states "${m[0]}" — in the data file`); }
  ok(seen >= 15, `page: ${seen} numbers with units checked`);
  const facts = (QMD.match(/<table class="lx-facts">[\s\S]*?<\/table>/) || [""])[0];
  [pct(T.cc.cf), pct(T.pk.cf), T.solar.firmLabel, T.pk.firmLabel, T.battery.firmLabel, pct(T.battery.rte, 0), "33,272 MW", pct(T.dr.drShare)].forEach(s => ok(facts.indexOf(s) >= 0, `facts table: ${s}`));
  const rowsN = (facts.match(/<tr>/g) || []).length - 1, linked = (facts.match(/<td class="s"><a href="https:\/\/www\.(eia\.gov|ferc\.gov|pjm\.com)\//g) || []).length;
  ok(rowsN === 5 && linked === 5 && /PJM, ELCC Class Ratings for the 2028\/2029 Base Residual Auction/.test(facts), "facts table: every row links its source (EIA, FERC, PJM)");
  ok((QMD.split(D.sources.pjm_elcc.url).length - 1) === 3, "PJM PDF linked in the data note, the facts table and the sources");
}

// ---------------- every percentage the reader sees belongs to the technology it is written about
{
  const tech = JSON.parse(JSON.stringify(D.tech));
  tech.find(t => t.key === "battery").ratings = D.steelman.storageRatings;
  // the texts a reader sees: the page's elements (one per block tag), every string literal of the lesson JS, every string in the data file
  // (the sources list keeps publication titles exactly as published, so it is left out; a table row is one element)
  const page = QMD.replace(/<!-- learn:(meta|next|footer):start[\s\S]*?learn:\1:end -->/g, "").replace(/<style>[\s\S]*?<\/style>/, "").replace(/<!--[\s\S]*?-->/g, "")
    .replace(/<div class="lx-card lx-sources">[\s\S]*?<\/div>/, " ").replace(/\$\$[\s\S]*?\$\$/g, " ").replace(/https?:\/\/[^\s"')]+/g, " ");
  const elems = page.split(/<\/?(?:p|li|dd|dt|tr|summary|h\d)\b[^>]*>|\n\s*\n/).map(x => x.replace(/<[^>]+>/g, " ")).filter(x => /\d%/.test(x));
  const lits = [...JS.matchAll(/"((?:[^"\\\n]|\\.)*)"/g)].map(x => x[1]).filter(x => /\d%/.test(x));
  // data strings belong to their own technology: each is read after the technology's name, as the card shows it
  const vals = []; D.tech.forEach(t => (function walk(o) { if (typeof o === "string") { if (/\d%/.test(o)) vals.push(t.label + ": " + o); } else if (o && typeof o === "object") Object.values(o).forEach(walk); })(t));
  let n = 0;
  elems.concat(lits, vals).forEach(txt => M.claims(txt, tech).forEach(c => { n++; ok(c.ok, `claim ${c.value}% belongs to ${c.key || "no technology"}: "…${c.text.trim()}"`); }));
  ok(n >= 40, `${n} percentage claims attributed to their technology`);
  // regression: swapping solar's capacity factor with combined-cycle's is caught
  const bad = M.claims("Solar's capacity factor was 58.7% in 2025.", tech);
  ok(bad.length === 1 && bad[0].key === "solar" && !bad[0].ok, "regression: 'Solar ... 58.7%' is rejected");
  const good = M.claims("Solar's capacity factor was 24.0% in 2025.", tech);
  ok(good.length === 1 && good[0].ok, "control: 'Solar ... 24.0%' is accepted");
  // regression: a technology's own numbers swapped between metrics are caught too
  [["Solar capacity factor is 7%.", false], ["Solar firm share is 24.0%.", false], ["Gas peakers averaged 67% of their size.", false], ["PJM's class rating for the gas peaker is 13.6%.", false],
   ["The battery fleet gave back 59% of what it stored.", false], ["Solar firm share is 7%.", true], ["Gas peakers averaged 13.6% of their size.", true], ["Wind: a 33.8% capacity factor.", true], ["Wind: a 34% capacity factor.", false]]
    .forEach(([txt, want]) => { const c = M.claims(txt, tech); ok(c.length === 1 && c[0].ok === want && c[0].metric, `metric check: "${txt}" ${want ? "accepted" : "rejected"} (${c[0] && c[0].metric})`); });
  // the sentences the page assembles from the data (scatter feedback, Steelman card, concept map)
  const TX = M.texts(D, year), live = [TX.scatterRight].concat(TX.steelFor, Object.values(TX.map));
  let nl = 0; live.forEach(txt => M.claims(txt, tech).forEach(c => { nl++; ok(c.ok, `assembled claim ${c.value}% (${c.metric}) belongs to ${c.key}: "…${c.text.trim()}"`); }));
  ok(nl >= 14 && TX.lull.hours === 67, `${nl} percentage claims in the assembled texts; the calm spell is 67 hours`);
  // the rendered page, when present, carries the same claims
  const html = path.join(SITE, "_site/learn/06-three-jobs.html");
  if (fs.existsSync(html)) {
    const R = fs.readFileSync(html, "utf8").replace(/<script[\s\S]*?<\/script>/g, " ").replace(/<style[\s\S]*?<\/style>/g, " ");
    const main = (R.match(/<main[\s\S]*<\/main>/) || [R])[0];
    const rel = main.replace(/<div class="lx-card lx-sources">[\s\S]*?<\/div>/, " ").split(/<\/?(?:p|li|dd|dt|tr|summary|h\d)\b[^>]*>/).map(x => x.replace(/<[^>]+>/g, " ")).filter(x => /\d%/.test(x));
    let nr = 0; rel.forEach(txt => M.claims(txt, tech).forEach(c => { nr++; ok(c.ok, `rendered claim ${c.value}% belongs to ${c.key || "no technology"}: "…${c.text.trim()}"`); }));
    ok(nr >= 15, `rendered page: ${nr} percentage claims attributed`);
  }
  // capacity factor is average output over size, not time running; it does not rank cheapness
  const all = QMD + JS + JSON.stringify(D);
  ok(!/ran (only )?\d+(\.\d+)?% of (the year|2025)|runs? (only )?\d+(\.\d+)?% of the year|how much of the year it runs/i.test(all), "no 'ran X% of the year' wording");
  ok(!/ranks the energy job/.test(all), "capacity factor does not 'rank the energy job'");
  ok(/below rated speed, output rises roughly with the cube/.test(T.wind.how), "wind: cube law only below rated speed");
  ok(T.wind.jobs.flex === "partly" && T.solar.jobs.flex === "partly" && T.wind.flexSrc === "nrel_agc" && /headroom/.test(D.sources.nrel_agc.as_of), "wind and solar: flexibility 'partly', sourced");
  ok(/technology class/.test(JS) && /single plant/.test(QMD) && JS.indexOf("Each dot is a plant") < 0, "class ratings, not single plants");
  const sc = D.tech.filter(t => t.cf != null && t.firm != null && t.key !== "hydro"), low = sc.filter(t => t.firm > 0.5).sort((a, b) => a.cf - b.cf)[0];
  ok(low.key === "pk" && JS.indexOf("lowest capacity factor whose firm share is still above half") >= 0, "scatter question has one answer, the gas peaker");
  ok(JS.indexOf("stress test") >= 0 && JS.indexOf("outlast batteries") < 0 && /stress case/.test(D.steelman.about), "the calm spell is a stress case, not a battery size");
  const modeler = (QMD.match(/Go deeper · Modeler[\s\S]*?<\/details>/) || [""])[0];
  ok((modeler.match(/\$\$/g) || []).length === 2 && !/p_\{g,t\}|R_g/.test(modeler) && /\*\*Decisions\.\*\*/.test(modeler) && /10-write-it-down\.qmd/.test(modeler), "Modeler box: a preview in words, one symbolic line, a link to lesson 10");
  ok(/4 hours at full power/.test(JS) && /4-hour battery runs at full power for four hours/.test(T.battery.how), "4-hour battery explained");
  ok(/\[\[ramp-rate\|/.test(JSON.stringify(D.jobs)) && /data-term="ramp-rate"/.test(QMD), "ramp rate marked as a glossary term");
  ok(/Regions reward these services differently/.test(QMD), "real-world card: regions reward the services differently");
  // a firm share is a planning credit, not a promise of output at the peak
  const firmWords = JSON.stringify(D.jobs) + JS + QMD;
  ok(!/counts? (on )?(at the peak|in (its|the) riskiest hours)|whatever the weather|counted toward peak needs/i.test(firmWords), "firm share: no 'counts at the peak' or 'whatever the weather' wording");
  ok(/not a promise/.test(JS) && /not output promised in any hour/.test(QMD) && /not output promised in any hour/.test(JS) && /planning rating, not output guaranteed/.test(D.meta.about), "firm share described as a planning rating (step 3, data note, concept map, data file)");
  ok(!/jumps to any level/.test(JSON.stringify(D)) && /start-up, ramp and minimum-output limits/.test(T.pk.why.flex), "peaker: changes output within start-up, ramp and minimum-output limits");
  ok(/Two plants have the same size in MW/.test(QMD) && /size × firm share/.test(QMD), "quiz: firm share compared at equal size; size × firm share otherwise");
  ok(/label: "Capacity factor, running cost"/.test(JS) && /Running cost says how cheap/.test(JS), "concept map: cheap energy is measured by capacity factor and running cost");
  ok(!/td small \{ display: none/.test(QMD), "phones keep the firm-share qualifiers (onshore, fixed, 4-hour) visible");
  ok(/\$D_\\text\{peak\}\$ is the year's peak demand/.test(modeler) && /\$\\sum_g\$ adds over every technology/.test(modeler) && /illustrative planning choice/.test(modeler), "Modeler box: every symbol defined, the margin labelled illustrative");
  ok(/\[\[round-trip-efficiency\|Round-trip efficiency\]\]/.test(JS) && /data-term="capacity-market"/.test(QMD) && /data-term="reserves"/.test(QMD) && !/accredited MW/.test(QMD), "terms: round trip, capacity payments and reserves marked; no 'accredited MW'");
  // the no-JS fallback: every technology with both numbers, and both sides of the contested pairing
  const fbt = (QMD.match(/<table class="lx-mini-table lx6-fbtech">[\s\S]*?<\/table>/) || [""])[0];
  D.tech.forEach(t => { const row = (fbt.match(new RegExp("<tr><td>" + t.label + "</td><td>([^<]*)</td><td>([^<]*)</td></tr>")) || []);
    ok(row.length === 3 && (t.cf == null ? /^none/.test(row[1]) : row[1] === pct(t.cf)) && (t.firm == null ? row[2] === "not rated" : row[2].indexOf(t.firmLabel) === 0), `fallback table: ${t.label} ${row[1]} · ${row[2]}`); });
  const fbs = (QMD.match(/Contested: can wind plus storage do the firm job\?<\/summary>[\s\S]*?<\/details>/) || [""])[0];
  ok(fbs.indexOf(TX.lull.hours + " hours in a row, from 30 August to 1 September") >= 0 && /For:/.test(fbs) && /Against:/.test(fbs) && /EIA-930/.test(fbs), "fallback: both sides of the wind-plus-storage case, with the computed calm spell");
}

// ---------------- scope: deny-list, the nuclear-plus-risk combination (sentence level), links on the allow-list
{
  const deny = [/\bFOAK\b/i, /\bNOAK\b/i, /first[- ]of[- ]a[- ]kind/i, /nth[- ]of[- ]a[- ]kind/i, /learning[- ](curve|rate)/i, /order[- ]book/i, /anchor[- ](customer|buyer)/i,
    /subsidy[- ]free/i, /parity capital/i, /break[- ]even capital/i, /smr-dc/i, /smr-datacenter/i, /projects\//i, /research\.(html|qmd)/i, /\bAI\b/, /artificial intelligence/i, /ChatGPT|Claude/];
  const page = QMD.replace(/<!-- learn:meta:start[\s\S]*?learn:meta:end -->/, "").replace(/<style>[\s\S]*?<\/style>/, "").replace(/<!--[\s\S]*?-->/g, "");
  const lits = [...JS.matchAll(/"((?:[^"\\\n]|\\.)*)"/g)].map(x => x[1]);
  const vals = []; (function walk(o) { if (typeof o === "string") vals.push(o); else if (o && typeof o === "object") Object.values(o).forEach(walk); })(D);
  const visible = [page.replace(/<[^>]+>/g, " ")].concat(lits, vals).join("\n");
  deny.forEach(r => ok(!r.test(visible), `scope: no ${r}`));
  const NUC = /nuclear|reactor|\bSMR\b|small modular/i;
  const RISK = /cost (trajector|decline|reduction|fall)|learning|commerciali|subsid|credit|threshold|break[- ]even|parity|siting|site selection|suitab|screen|deliver|timing|order|anchor|buyer|data[- ]cent/i;
  visible.split(/(?<=[.!?])\s+|\n+/).forEach(s => ok(!(NUC.test(s) && RISK.test(s)), `scope: nuclear term with a risk term in "${s.slice(0, 90)}"`));
  // the lesson's own links (the course's allowed link destinations); the generated meta, next and footer blocks are the
  // course build step's (the footer links the site's terms page, which the scope scan allows), and the scope scan checks the
  // rendered page as a whole
  const own = QMD.replace(/<!-- learn:(meta|next|footer):start[\s\S]*?learn:\1:end -->/g, "");
  const ALLOW = /^(https:\/\/(www\.|docs\.)?(eia\.gov|energy\.gov|ferc\.gov|nerc\.com|nlr\.gov|nrel\.gov|pjm\.com|doi\.org)\/|#|\.\.\/assets\/|[0-9a-z-]+\.(qmd|html)(#[a-z0-9-]*)?$)/;
  let nl = 0;
  for (const h of own.matchAll(/href="([^"]+)"|\]\(([^)]+)\)/g)) { const u = h[1] || h[2]; nl++; ok(ALLOW.test(u), `link on the allow-list: ${u}`); }
  ok(nl >= 10 && !/creativecommons|opensource/.test(own), `${nl} lesson links checked; no licence domains in the lesson's own content`);
}

console.log(`${checks} checks, ${fails} failed`);
process.exit(fails ? 1 : 0);
