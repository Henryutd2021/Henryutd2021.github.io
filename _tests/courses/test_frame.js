// The shared scripts of the course pages (assets/learn/courses/components): their pure parts, against known answers.
const assert = require("node:assert"), D = "../../assets/learn/courses/components/";
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-9), a + " is not " + b);

// ---------------------------------------------------------------- numbers typed by a student
const K = require(D + "class.js");
for (const [t, v] of [["6,200", 6200], ["$6,200", 6200], ["\u221230 $/MWh", -30], ["-$30", -30], ["1/3", 1 / 3], ["2.5e3", 2500], [".5", 0.5], ["12 MW", 12], ["3 each", 3], ["about 5", null], ["", null], [null, null]])
  v === null ? assert.equal(K.num(t), null, t) : near(K.num(t), v);
for (const [v, a, tol, say] of [[32, 32, 0.5, "right"], [32.4, 32, 0.5, "right"], [-32, 32, 0.5, "sign"], [6.2, 6200, 5, "thousand"], [6200000, 6200, 5, "thousand"], [10, 0.1, 0.001, "percent"], [30, 32, 0.5, "close"], [50, 32, 0.5, "no"], [0, 0, 0.1, "right"], [1, 0, 0.1, "no"], [100.4, 100, null, "right"]])
  assert.equal(K.judge(v, a, tol), say, v + " for " + a);
assert.deepEqual(K.clockParts("1 alone, 2 in pairs, 2 together"), [{ m: 1, name: "alone" }, { m: 2, name: "in pairs" }, { m: 2, name: "together" }]);
assert.deepEqual(K.clockParts("3"), [{ m: 3, name: "3 min" }]); assert.deepEqual(K.clockParts(""), []);

// ---------------------------------------------------------------- the code editor's colors: [class, text] of every colored piece
const P = require(D + "python.js");
const pieces = c => Array.from(P.highlight(c).matchAll(/<span class="t-(\w)">([\s\S]*?)<\/span>/g), m => [m[1], m[2].replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&")]);
const plain = c => P.highlight(c).replace(/<[^>]*>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
assert.deepEqual(pieces('island = load("island_2025")'), [["s", '"island_2025"']]);
assert.deepEqual(pieces('chart(x, {"Load": a["load"][0:24]}, ylabel="MW")'), [["s", '"Load"'], ["s", '"load"'], ["n", "0"], ["n", "24"], ["s", '"MW"']]);
assert.deepEqual(pieces("print(f'{a:.1f}')  # say 'it'"), [["s", "f'{a:.1f}'"], ["c", "# say 'it'"]]);
assert.deepEqual(pieces("def f(x):\n    return 2.5e3*x if x>=.5 else None"), [["k", "def"], ["f", "f"], ["k", "return"], ["n", "2.5e3"], ["k", "if"], ["n", ".5"], ["k", "else"], ["k", "None"]]);
assert.deepEqual(pieces('"""a "word" here"""\nx2 = y_1 + 10_000'), [["s", '"""a "word" here"""'], ["n", "10_000"]]);
for (const c of ['a = "open', "s = ['a', \"b\"]; t<u&v", "x = r'\\d+' + b'z' # 5 < 6"]) assert.equal(plain(c), c);
assert.ok(P.same("cost 6,200.0\n", "cost 6,200.0")); assert.ok(P.same("x 1.00001", "x 1.00002")); assert.ok(!P.same("x 1.0", "x 1.1")); assert.ok(!P.same("x 1", "y 1")); assert.ok(!P.same("a 1", "a 1\nb 2"));

// ---------------------------------------------------------------- the plane of the labs
const L = require(D + "lab.js"), box = { x: [0, 10], y: [0, 10] };
const area = p => Math.abs(p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - a[1] * b[0]; }, 0)) / 2;
near(area(L.polygon([], box)), 100); near(area(L.polygon([[1, 1, 10]], box)), 50); near(area(L.polygon([[1, 1, 10], [-1, 0, -2]], box)), 32);
assert.equal(L.polygon([[1, 0, -1]], box).length, 0);                                   // nothing left
assert.deepEqual(L.chord(1, 1, 10, box).map(p => p.map(Math.round)).sort(), [[0, 10], [10, 0]]); assert.equal(L.chord(1, 0, 20, box).length, 0); assert.equal(L.chord(0, 1, 4, box).length, 2);
const disc = L.cellsOf((x, y) => (x - 5) ** 2 + (y - 5) ** 2, box, 100, 9, true).reduce((s, p) => s + area(p), 0); near(disc, Math.PI * 9, 0.05);
const ring = L.cellsOf((x, y) => (x - 5) ** 2 + (y - 5) ** 2, box, 100, 9).reduce((s, q) => s + Math.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1]), 0); near(ring, 2 * Math.PI * 3, 0.05);

// ---------------------------------------------------------------- charts
const C = require(D + "chart.js");
assert.deepEqual(C.axis(0, 913, 4, true), { min: 0, max: 1000, step: 250 }); assert.deepEqual(C.axis(5, 5, 4), C.axis(4.5, 5.5, 4)); near(C.niceStep(7, 4), 2); near(C.niceStep(0, 4), 1);
assert.equal(C.fmt(-1234.5), "\u22121,234.5"); assert.equal(C.fmt(2500000), "2.5M"); assert.equal(C.fmt(0.12345), "0.1235");
assert.deepEqual(C.colors(["Wind", "Price", "Base", "Mid", "Peaker", "Load", "Unserved"]), ["--lx-wind", "--cx-s1", "--cx-base", "--lx-cc", "--lx-pk", "--lx-demand", "--lx-ink"].map(v => "var(" + v + ")"));
const twice = C.colors(["Gas A", "Gas B", "Gas C"]); assert.equal(new Set(twice).size, 3);                    // no color twice
const row = t => t.map(C.axisFmt(t)).join(" ");
assert.equal(row([0, 0.5, 1]), "0.0 0.5 1.0"); assert.equal(row([0, 1000, 2000]), "0 1,000 2,000"); assert.equal(row([0, 5e5, 1e6]), "0 0.5M 1.0M"); assert.equal(row([-0.04, 0]), "\u22120.04 0.00");
assert.equal([1, 2, 3, 4, 11, 12, 21, 102, 113].map(C.nth).join(" "), "1st 2nd 3rd 4th 11th 12th 21st 102nd 113th");
const st = C.plotSpec({ kind: "stack", x: [0, 1, 2], series: { Base: [4, 4, 4], Mid: [1, 2, 3] }, ylabel: "MW" }); assert.ok(st.y.min === 0 && st.y.max >= 7);
const ln = C.plotSpec({ kind: "line", x: [0, 1, 2], series: { a: [90, 95, null] } }); assert.ok(ln.y.min > 0 && ln.y.max >= 95);
const nm = C.plotSpec({ kind: "bar", x: ["A", "B"], series: { a: [1, -2] } }); assert.equal(nm.x.ticks.length, 2); assert.ok(nm.y.min <= -2);

// ---------------------------------------------------------------- the classroom clock
const T = require(D + "present.js"); assert.deepEqual(T.plan([7, 13, 55], 1, 900), { start: 7, end: 20, over: -5 }); assert.equal(T.plan([7, 13, 55], 0, 600).over, 3);
// ---------------------------------------------------------------- the Python worker: what it loads for a cell, and in which order
(async () => {
  const src = require("node:fs").readFileSync(require("node:path").join(__dirname, D, "pyworker.js"), "utf8").replace('await import(CDN + "pyodide.mjs")', "PYODIDE");
  async function worker(cells, crash, broken = 0) {   // broken: so many downloads fail first; Pyodide then only leaves the package out
    const calls = [], out = [], load = async l => { calls.push([].concat(l).join("+")); if (broken-- <= 0) [].concat(l).forEach(p => { py.loadedPackages[p] = "default channel"; }); };
    const run = code => { if (crash) throw new Error("null function"); return JSON.stringify({ text: code, charts: [], error: null }); };
    const py = { loadedPackages: {}, FS: { writeFile() {} }, runPython: () => ({}), pyimport: () => ({ run }), loadPackage: load, loadPackagesFromImports: async code => { if (/scipy/.test(code)) await load("scipy"); } };
    const box = require("node:vm").createContext({ PYODIDE: { loadPyodide: async () => py }, postMessage: m => out.push(m), fetch: async () => ({ ok: true, text: async () => "" }), performance, console });
    require("node:vm").runInContext(src, box); box.onmessage({ data: { type: "start", data: "d/", py: "p/" } });
    cells.forEach((code, i) => box.onmessage({ data: { type: "run", id: i + 1, code } }));
    while (out.filter(m => m.id).length < cells.length) await new Promise(r => setTimeout(r, 1));
    return { calls, out: out.filter(m => m.id) };
  }
  const loads = async (...cells) => (await worker(cells)).calls;
  assert.deepEqual(await loads("import numpy as np", 'a = load("island")'), ["numpy"]);
  assert.deepEqual(await loads("from scipy.stats import t", "import highspy"), ["highspy", "scipy"]);              // HiGHS before SciPy, in a call of its own
  assert.deepEqual(await loads("import scipy.sparse as sp\nfrom meridia import lp"), ["highspy", "scipy", "scipy"]);
  assert.deepEqual(await loads("import cvxpy as cp", "import highspy"), ["highspy", "cvxpy-base+clarabel"]);
  assert.deepEqual(await loads("from meridia import qp\nqp(1)"), ["highspy", "scipy+clarabel"]);
  let r = (await worker(["from scipy.optimize import linprog\nlinprog([1])", "1 + 1"])).out;
  assert.ok(r[0].type === "failed" && /highspy or CVXPY/.test(r[0].text) && !r[0].dead && r[1].type === "result");
  r = (await worker(["1 + 1"], true)).out[0]; assert.ok(r.type === "failed" && r.dead && /afresh/.test(r.text));    // a crash asks for a new worker
  r = await worker(["import highspy", "import highspy"], false, 1);                                                 // a download that failed is said, and tried again
  assert.ok(r.out[0].type === "failed" && /highspy could not be downloaded/.test(r.out[0].text) && !r.out[0].dead && r.out[1].type === "result"); assert.deepEqual(r.calls, ["highspy", "highspy"]);
  r = (await worker(["import matplotlib.pyplot as plt"])).out[0]; assert.ok(r.type === "failed" && /Use chart\(\)/.test(r.text));
  console.log("frame: ok");
})();
