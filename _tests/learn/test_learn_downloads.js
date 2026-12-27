// test_learn_downloads.js — the lesson data files that Learn pages offer for download (a link to
// ../assets/learn/data/<name>.json in learn/*.qmd) carry a reader-facing `dataset` block and no maintenance wording.
//   dataset: { creator, date (the data's last revision, YYYY-MM-DD), status (Illustrative, Simulated or Real ...),
//              source (how the numbers were produced), license (the course's copyright notice with the address of the terms
//              page, as path.json carries it; then the terms of the data the file was made from: third-party values keep
//              their publishers' terms) }, among the file's first three keys
//   no string in the file reads as an instruction to the course's maintainers: no test or script paths, no "--write",
//   no "node <file>.js", no "never this block", no "do not edit by hand", no "written by the test"
// Also: the data files of A3, A5, A8, A9 and A12, read by their pages but not offered, carry no maintenance wording either.
// Not covered here: the shared data of Meridian City and of engine E3, whose `about` blocks are written by their own data
// builders. Meridia's data and engine E4's files are covered.
// The notice itself is checked in every data file that states a license, offered or not, and in the notebooks: none of
// them may offer the course's own material under the open licenses of its first editions.
// Run from the site folder: node _tests/learn/test_learn_downloads.js
"use strict";
const fs = require("fs"), path = require("path");
const SITE = path.resolve(__dirname, "..", "..");
const LEARN = path.join(SITE, "learn"), DATA = path.join(SITE, "assets/learn/data");
const NOT_COVERED = /^(e3-|meridian-city)/;
let checks = 0, fails = 0;
function ok(c, msg) { checks++; if (!c) { fails++; console.log("FAIL:", msg); } }

// the course's copyright notice, as its build step writes it into path.json: name, reservation and the terms page's address
const NOTICE = JSON.parse(fs.readFileSync(path.join(DATA, "path.json"), "utf8")).license, TERMS = "https://henryutd2021.github.io/copyright.html";
ok(typeof NOTICE === "string" && /^© 20\d\d Honglin Li, all rights reserved \(/.test(NOTICE) && NOTICE.endsWith("(" + TERMS + ")."), "path.json: the copyright notice names the creator, reserves all rights and gives the terms page's address");
ok(/^\*\*© 20\d\d Honglin Li\. All rights reserved\.\*\*/m.test(fs.readFileSync(path.join(SITE, "copyright.qmd"), "utf8")), "the terms page exists and opens with the notice");
const noticed = s => typeof s === "string" && (s === NOTICE || s.startsWith(NOTICE + " "));

// every offered file, from the live pages' links
const offered = {};
fs.readdirSync(LEARN).filter(f => f.endsWith(".qmd")).forEach(f => {
  const q = fs.readFileSync(path.join(LEARN, f), "utf8");
  for (const m of q.matchAll(/href="\.\.\/assets\/learn\/data\/([a-z0-9_-]+)\.json"/g)) (offered[m[1]] = offered[m[1]] || []).push(f);
});
// This one reference export has its own versioned contract in test_glossary_export.js.
const names = Object.keys(offered).sort(), covered = names.filter(n => n !== "glossary-export" && !NOT_COVERED.test(n));
ok(covered.length >= 27, "the offered files are found (" + covered.length + " covered, " + (names.length - covered.length) + " not covered)");

const MAINT = [
  [/_tests\//, "a test path"], [/--write\b/, "a write flag"], [/\bnode\s+\S+\.js\b/, "a node command"],
  [/never this block/i, "an editing rule"], [/do not edit by hand/i, "an editing rule"], [/(^|[\s("'`])scripts\//, "a script path"],
  [/\b(written|checked|re-?solved|recomputed|copied) by (the )?(same |Node )?tests?\b/i, "the test as an author"],
  [/\bthe (Node )?tests? (prove|re-?solves?|recomputes?|checks?|writes?)\b/i, "the test as an author"], [/\bvendored\b/i, "a build term"]
];
function strings(x, at, out) {
  if (typeof x === "string") out.push([at, x]);
  else if (Array.isArray(x)) { if (x.some(v => v && typeof v === "object" || typeof v === "string")) x.forEach((v, i) => strings(v, at + "[" + i + "]", out)); }
  else if (x && typeof x === "object") Object.keys(x).forEach(k => strings(x[k], at ? at + "." + k : k, out));
  return out;
}
const today = new Date().toISOString().slice(0, 10);
covered.forEach(n => {
  const p = path.join(DATA, n + ".json");
  ok(fs.existsSync(p), n + ".json exists (offered by " + offered[n].join(", ") + ")");
  if (!fs.existsSync(p)) return;
  const raw = fs.readFileSync(p, "utf8"), D = JSON.parse(raw), B = D.dataset;
  ok(B && typeof B === "object", n + ": has a dataset block");
  if (!B) return;
  ok(Object.keys(D).indexOf("dataset") <= 2, n + ": the dataset block is among the first three keys");
  ok(Object.keys(B).join() === "creator,date,status,source,license", n + ": dataset keys are creator, date, status, source, license (in order)");
  ok(B.creator === "Honglin Li", n + ": creator");
  ok(/^20\d\d-\d\d-\d\d$/.test(B.date) && B.date <= today, n + ": date is a revision date, not in the future (" + B.date + ")");
  ok(/^(Illustrative|Simulated|Real)\b/.test(B.status) && B.status.length > 20, n + ": status says illustrative, simulated or real");
  ok(typeof B.source === "string" && B.source.length > 20, n + ": source says how the numbers were produced");
  ok(noticed(B.license), n + ": license opens with the course's copyright notice (creator, terms page's address): " + B.license);
  // third-party data named in the file are named in the license line, with their terms
  if (/\bEIA\b/.test(raw.replace(JSON.stringify(B), ""))) ok(/\bEIA\b.*public domain/.test(B.license), n + ": the license line gives EIA data's terms");
  if (/\bOpenAlex\b/.test(raw.replace(JSON.stringify(B), ""))) ok(/OpenAlex data are CC0/.test(B.license), n + ": the license line gives OpenAlex data's terms");
  strings(D, "", []).forEach(([at, s]) => MAINT.forEach(([rx, what]) => ok(!rx.test(s), n + ": " + at + " has no maintenance wording (" + what + "): " + s.slice(0, 120))));
});

// every data file that states a license, offered or not, and every notebook: the notice, and no open license for the course's own material
const OLD = /creativecommons\.org|opensource\.org|Text CC BY|code MIT|(this file|this extract|derived (profiles|files))[^.;]{0,12} CC BY|CC BY 4\.0[^.;]{0,60}Honglin Li/i;
let stated = 0;
fs.readdirSync(DATA).filter(f => f.endsWith(".json")).forEach(f => {
  const raw = fs.readFileSync(path.join(DATA, f), "utf8"), D = JSON.parse(raw);
  ["meta", "dataset"].forEach(k => { if (D[k] && typeof D[k].license === "string") { stated++; ok(noticed(D[k].license), f + ": " + k + ".license opens with the course's copyright notice: " + D[k].license.slice(0, 120)); } });
  ok(!OLD.test(raw), f + ": no open license for the course's own material: " + (raw.match(OLD) || [""])[0]);
});
ok(stated >= 52, "data files that state a license are found (" + stated + " statements)");
fs.readdirSync(path.join(LEARN, "notebooks")).filter(f => f.endsWith(".ipynb")).forEach(f => {
  const raw = fs.readFileSync(path.join(LEARN, "notebooks", f), "utf8");
  ok(!OLD.test(raw) && (!/all rights reserved/i.test(raw) || raw.includes("© " + NOTICE.slice(2, 6) + " Honglin Li") && raw.includes(TERMS)), f + ": no open license for the notebook; where it states rights, it names the creator and links the terms page");
});
["b02-python-data", "r04-data"].forEach(n => ok(/All rights reserved\. You may run this notebook and change it for your own study/.test(JSON.parse(fs.readFileSync(path.join(LEARN, "notebooks", n + ".ipynb"), "utf8")).cells.map(c => c.source.join("")).join("\n")), n + ".ipynb: its last lines say what a reader may do"));

// data files the pages read but do not offer, whose about lines once held maintenance wording: none of it may come back
const READ_ONLY = ["a03-market-design", "a05-adequacy", "a08-storage-duration", "a09-hazards", "a12-policy-instruments"];
READ_ONLY.forEach(n => {
  const D = JSON.parse(fs.readFileSync(path.join(DATA, n + ".json"), "utf8"));
  strings(D, "", []).forEach(([at, s]) => MAINT.forEach(([rx, what]) => ok(!rx.test(s), n + ": " + at + " has no maintenance wording (" + what + "): " + s.slice(0, 120))));
});

console.log("learn downloads: " + covered.length + " offered data files checked, " + (names.length - covered.length) + " not covered; " + checks + " checks, " + fails + " failed");
process.exit(fails ? 1 : 0);
