/* python.js — Python cells in a course page. Markup (Markdown in the page; the output is written by the build check):
     <div class="cx-py" id="..."> <pre>code</pre>  <pre class="cx-out">expected output</pre>
       <script type="application/json" class="cx-chart">{chart}</script> </div>
   Without JavaScript the page shows code and output. With it, the code can be edited and run: the first Run starts Python in
   a worker (pyworker.js), the cells above run first, and the output says whether it matches the page's. Shift+Enter runs;
   Tab indents, Escape then Tab leaves the editor. Pure (Node): highlight(code), same(a, b). */
(function () {
  "use strict";
  const KW = /^(?:False|None|True|and|as|assert|break|class|continue|def|del|elif|else|except|finally|for|from|global|if|import|in|is|lambda|nonlocal|not|or|pass|raise|return|try|while|with|yield)$/;
  const TOK = /(#[^\n]*)|([rbfRBF]{0,2}(?:"""[\s\S]*?(?:"""|$)|'''[\s\S]*?(?:'''|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?))|(\b\d[\d_]*\.?\d*(?:[eE][-+]?\d+)?\b|\B\.\d+\b)|([A-Za-z_]\w*)|(\s+|[^\w\s])/g;   // one sign at a time: a run of signs would swallow an opening quote
  const esc = s => s.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  function highlight(code) {
    let prev = "";
    return code.replace(TOK, (m, com, str, nr, word) => {
      const cls = com ? "c" : str ? "s" : nr ? "n" : word ? (KW.test(word) ? "k" : prev === "def" || prev === "class" ? "f" : "") : "";
      if (word) prev = word; else if (!/^\s+$/.test(m)) prev = "";
      return cls ? '<span class="t-' + cls + '">' + esc(m) + "</span>" : esc(m);
    });
  }
  // the same output, up to trailing space and the last digit of a rounded number
  function same(a, b) {
    const norm = s => String(s || "").replace(/[ \t]+$/gm, "").trim();
    a = norm(a); b = norm(b); if (a === b) return true;
    const nr = /-?\d+\.?\d*(?:e[-+]?\d+)?/gi;
    if (a.replace(nr, "#") !== b.replace(nr, "#")) return false;
    const x = a.match(nr) || [], y = b.match(nr) || [];
    return x.every((v, i) => Math.abs(v - y[i]) <= 1e-6 + 1e-4 * Math.abs(y[i]));
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { highlight, same };
  if (typeof window === "undefined" || !window.LX) return;

  const LX = window.LX, H = LX.H, CX = window.CX = window.CX || {};
  const HERE = (document.currentScript && document.currentScript.src || "").replace(/[^/]*$/, "");   // assets/learn/courses/
  // ---------------------------------------------------------------- one Python per page
  let W = null, wait = {}, n = 0, onState = () => {};
  function boot() {
    if (W) return;
    W = new Worker(HERE + "components/pyworker.js", { type: "module" });
    W.onmessage = e => {
      const m = e.data;
      if (m.type === "state") onState(m.text);
      else if (m.type === "result" && wait[m.id]) { wait[m.id].ok(m); delete wait[m.id]; }
      else if (m.type === "failed") { const err = new Error(m.text); if (m.id && wait[m.id] && !m.dead) { wait[m.id].no(err); delete wait[m.id]; } else fail(err); }
    };
    W.onerror = e => fail(new Error(e.message || "The Python worker did not start."));
    W.postMessage({ type: "start", data: HERE + "data/", py: HERE + "py/" });
  }
  function fail(err) { const w = wait; wait = {}; if (W) W.terminate(); W = null; cells.forEach(c => { c.ran = null; }); Object.keys(w).forEach(k => w[k].no(err)); }   // the next Run starts a new Python, with the cells above
  const send = code => new Promise((ok, no) => { boot(); const id = ++n; wait[id] = { ok, no }; W.postMessage({ type: "run", id, code }); });

  // ---------------------------------------------------------------- the cells of the page, in order
  const cells = [];
  let busy = false;
  function make(box) {
    const pre = Array.from(box.querySelectorAll("pre")).find(p => !p.classList.contains("cx-out") && !p.closest(".cx-out")); if (!pre) return;
    const start = pre.textContent.replace(/\s+$/, ""), outEl = box.querySelector(".cx-out"), expect = outEl ? outEl.textContent.replace(/\s+$/, "") : "";
    const specs = Array.from(box.querySelectorAll("script.cx-chart")).map(s => JSON.parse(s.textContent));
    const old = Array.from(box.children).filter(c => c.contains(pre) || (outEl && c.contains(outEl)));
    const c = { ran: null }, ed = H("div", { class: "cx-ed" });
    old[0].before(ed); old.forEach(x => x.remove());
    const hl = H("pre", { "aria-hidden": "true" }, ed), id = LX.uid("py");
    const ta = H("textarea", { id, spellcheck: "false", autocapitalize: "off", autocomplete: "off", wrap: "off", "aria-label": "Python code. Shift and Enter run it; Escape, then Tab, leaves the editor." }, ed);
    ta.value = start;
    const bar = H("div", { class: "cx-py-bar" }), run = CX.btn("Run", () => busy ? stop() : go(cells.indexOf(c)), bar, "main");
    const reset = CX.btn("Undo my changes", () => { ta.value = start; c.keep(); paint(); show(expect, specs, null); c.ran = null; if (!busy) state.textContent = ""; }, bar);
    const state = H("span", { class: "cx-py-state", "aria-live": "polite" }, bar);
    ed.after(bar);
    const res = H("div", { class: "cx-py-res" }); bar.after(res);
    let esc_ = false;
    function paint() { hl.innerHTML = highlight(ta.value) + "\n"; reset.hidden = ta.value === start; }
    ta.oninput = () => { c.ran = null; paint(); };
    ta.onscroll = () => { hl.scrollLeft = ta.scrollLeft; };
    ta.onkeydown = e => {
      if (e.key === "Enter" && (e.shiftKey || e.metaKey || e.ctrlKey)) { e.preventDefault(); if (!busy) go(cells.indexOf(c)); return; }
      if (e.key === "Escape") { esc_ = true; return; }
      if (e.key === "Tab" && !e.shiftKey && !esc_) { e.preventDefault(); put("    "); }
      else if (e.key === "Enter") { const line = ta.value.slice(0, ta.selectionStart).split("\n").pop(), ind = /^\s*/.exec(line)[0] + (/:\s*$/.test(line) ? "    " : ""); if (ind) { e.preventDefault(); put("\n" + ind); } }
      if (e.key !== "Tab") esc_ = false;
    };
    function put(t) { const a = ta.selectionStart, b = ta.selectionEnd; ta.setRangeText(t, a, b, "end"); ta.dispatchEvent(new Event("input")); }
    function show(text, charts, error) {
      res.innerHTML = "";
      if (text) H("pre", { class: "cx-out", text }, res);
      if (error) H("pre", { class: "cx-out err", text: error }, res);
      charts.forEach(s => CX.chart(res, s));
      LX.emit("layout");
    }
    c.code = () => ta.value;
    // what the reader has typed stays in this browser until "Undo my changes", as long as the page's own code is the same
    const key = "code:" + location.pathname.replace(/^.*\/(?=[^/]+\/[^/]+$)/, "").replace(/\.html$/, "") + ":" + cells.length;
    const mark = Array.from(start).reduce((h, x) => (h * 31 + x.charCodeAt(0)) | 0, start.length), kept = LX.store.get(key, null);
    c.keep = () => { const k = LX.store.get(key, null); if (ta.value === start ? k : !k || k.text !== ta.value) LX.store.set(key, ta.value === start ? null : { mark, text: ta.value }); };
    ta.addEventListener("change", c.keep);
    if (kept && kept.mark === mark) { ta.value = kept.text; state.textContent = "Your version from your last visit. Run it to see its output."; }
    c.box = box; c.state = t => { state.textContent = t; }; c.runBtn = run;
    c.done = (m, code) => {   // the result belongs to the code that was sent, which the reader may have changed since
      c.ran = code; show(m.text.replace(/\s+$/, ""), m.charts, m.error);
      state.textContent = m.error ? "Stopped with an error" : (code === start && expect ? (same(m.text, expect) ? "Same output as the page" : "Differs from the page's output") : "Done in " + (m.ms < 950 ? "under a second" : Math.round(m.ms / 1000) + " s")) + (code === ta.value ? "" : ", before your last change");
    };
    c.fail = err => { state.textContent = ""; show(expect, specs, "Python could not run here: " + err.message + "\nThe code also runs on your own computer; see the course's setup page."); };
    paint(); show(expect, specs, null);
    cells.push(c);
  }
  // run cell k; the cells above it run first when they have not run in this visit or have changed since
  async function go(k) {
    const list = cells.slice(0, k + 1).filter((c, i) => i === k || c.ran !== c.code()), me = cells[k];
    busy = true; cells.forEach(c => { c.runBtn.textContent = c === me ? "Stop" : "Run"; c.runBtn.disabled = c !== me; });
    try {
      for (const c of list) {
        onState = t => { me.state(t + (c !== me ? " the cells above" : "")  + (t.startsWith("Loading") ? ", once per visit" : "")); };
        onState("Running");
        const code = c.code(); c.keep();
        const m = await send(code); c.done(m, code);
        if (m.error && c !== me) { me.state("A cell above stopped with an error"); break; }
      }
    } catch (err) { if (err.message !== "stopped") me.fail(err); }
    busy = false; cells.forEach(c => { c.runBtn.textContent = "Run"; c.runBtn.disabled = false; });
  }
  function stop() { cells.forEach(c => c.state("")); fail(new Error("stopped")); }
  LX.ready(() => { document.querySelectorAll(".cx-py").forEach(make); });
  addEventListener("pagehide", () => cells.forEach(c => c.keep()));
  CX.py = { cells, run: go };
})();
