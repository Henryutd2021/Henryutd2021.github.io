/* pyworker.js — Python for the course pages, in a module worker (one per page; python.js starts it at the first Run).
   Messages in: {type: "start", data: URL of the course data folder, py: URL of the folder with course_tools.py and cell.py}
                {type: "run", id, code}      out: {type: "state", text} | {type: "ready"} | {type: "result", id, text, charts, error, ms}
                | {type: "failed", id, text, dead}: the cell did not run; after a crash (dead) the page needs a new worker
   Python, NumPy, SciPy, CVXPY, HiGHS and Clarabel come from the Pyodide distribution on jsDelivr, at an exact version; only
   the packages a cell imports are fetched. A course's own modules (LOCAL) come from the course data folder. Nothing a
   student writes leaves the browser. */
const VERSION = "v314.0.8", CDN = "https://cdn.jsdelivr.net/pyodide/" + VERSION + "/full/";
const say = (type, more) => postMessage(Object.assign({ type }, more));
let py = null, cell = null, ns = null, queue = Promise.resolve();
const have = new Set(), LOCAL = { meridia: ["highspy", "scipy"] };               // modules of the courses, and what they need
const SCIPY = /\b(scipy|cvxpy|clarabel|sklearn|skimage|statsmodels|xgboost|lightgbm)\b/;   // what brings SciPy with it
let folder = "";

async function local(name) {
  const r = await fetch(folder + name + ".py"); if (!r.ok) throw new Error(name + ".py: " + r.status);
  py.FS.writeFile("/home/pyodide/" + name + ".py", await r.text()); have.add(name);
  py.runPython("import importlib; importlib.invalidate_caches()");
}
async function start(o) {
  say("state", { text: "Loading Python" });
  const mod = await import(CDN + "pyodide.mjs");
  py = await mod.loadPyodide({ indexURL: CDN });
  folder = o.py; await local("course_tools"); await local("cell");
  py.runPython("import course_tools; course_tools._base = " + JSON.stringify(o.data));
  cell = py.pyimport("cell"); ns = py.runPython("{'__name__': '__main__'}");
  say("ready");
}

// the packages a cell needs: Pyodide finds them from the imports; CVXPY's solvers are loaded with it. SciPy has a HiGHS of its
// own, and of two copies in one browser page the one loaded second crashes ("null function", "memory access out of bounds"):
// so the package highspy always comes before SciPy, in a call of its own, and SciPy's linprog and milp are not for the browser
async function packages(code) {
  if (/\b(linprog|milp)\s*\(/.test(code)) throw new Error("SciPy's linprog and milp do not work in the browser next to HiGHS. Use highspy or CVXPY in this page.");
  if (/^\s*(from|import)\s+matplotlib\b/m.test(code)) throw new Error("Matplotlib cannot draw in this page. Use chart() from course_tools.");
  const want = [];
  if (/\bcvxpy\b/.test(code)) want.push("cvxpy-base", "clarabel");
  if (/\bload\s*\(/.test(code)) want.push("numpy");
  for (const name in LOCAL) if (new RegExp("^\\s*(from|import)\\s+" + name + "\\b", "m").test(code)) { want.push(...LOCAL[name]); if (!have.has(name)) await local(name); }
  if (have.has("meridia") && /\bqp\b/.test(code)) want.push("clarabel");
  const quiet = { messageCallback: () => {}, errorCallback: m => console.warn(m) };
  const load = async list => {
    const need = list.filter(p => !have.has(p)); if (!need.length) return;
    say("state", { text: "Loading " + (need.includes("cvxpy-base") ? "CVXPY and its solvers" : need.join(", ")) }); await py.loadPackage(need, quiet);
    const miss = need.filter(p => !py.loadedPackages[p]); need.forEach(p => { if (!miss.includes(p)) have.add(p); });   // a download that failed is tried again at the next Run
    if (miss.length) throw new Error(miss.join(", ") + " could not be downloaded. Check the network, then press Run again.");
  };
  if (/\bhighspy\b/.test(code) || SCIPY.test(code) || want.includes("highspy")) await load(["highspy"]);
  await load(want);
  await py.loadPackagesFromImports(code, quiet);
}

async function run(m) {
  await packages(m.code);
  say("state", { text: "Running" });
  const t = performance.now(); let r;
  try { r = JSON.parse(cell.run(m.code, ns)); }                                 // errors of the cell come back as text
  catch (e) { throw Object.assign(new Error("Python crashed (" + String(e && e.message || e).split("\n")[0].slice(0, 120) + "). The next Run starts it afresh."), { dead: true }); }
  say("result", { id: m.id, text: r.text, charts: r.charts, error: r.error, ms: performance.now() - t });
}

// Pyodide does not reject when the download of its WebAssembly file breaks off: without this the page would wait for ever
onunhandledrejection = e => { if (!cell) say("failed", { text: String(e.reason && e.reason.message || e.reason), dead: true }); };
onmessage = e => {
  const m = e.data;
  queue = queue.then(() => m.type === "start" ? start(m) : run(m)).catch(err => say("failed", { id: m.id, text: String(err && err.message || err), dead: !!(err && err.dead) }));
};
