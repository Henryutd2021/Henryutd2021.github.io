/* class.js — the classroom blocks of a course page (learn/courses/). Every block is plain Markdown in the page (a fenced div)
   and reads in full without JavaScript; this script adds the classroom behavior. Styles: course.css.

   .cx-derive   an ordered list of lines, each with [its reason]{.cx-why}. A button hides the reasons, so a reader can
                supply each one before opening it.
   .cx-ex       a worked example: a statement, then an ordered list of steps, uncovered one at a time.
   .cx-vote     data-answer="B": a question, a list of options, then .cx-argue (what to argue about) and .cx-answer.
                Vote, argue with a neighbor, vote again, then see the answer. Without .cx-argue the first vote is final.
   .cx-audit    data-bad="3" (or "3,5"): a list of lines, at least one of them wrong, then .cx-answer. The reader points at
                the wrong line.
   .cx-discuss  data-clock="1 think, 2 pair, 3 share": a discussion with a clock for the room; data-label="In-class check":
                the graded five minutes of a session.
   .cx-prob     data-kind (hand, formulate, code, error, proof, explain, design), data-min, data-level="grad" (or "hard"); inside:
                .cx-check data-answer data-tol data-unit (a number to check; its text is the label), .cx-hint, .cx-sol.
                Hints open one at a time; the solution opens after an attempt.
                In a graded set: data-points instead, and no hints or solutions.
   .cx-ledger   a definition list with the course's four terms (first course: constraint, price, unit, meaning): one line of
                the course's ledger. The first cell is open; the class says each of the others before uncovering it.
   .cx-say      a note in the margin. A question to the class (.ask) may hold its .cx-answer: it is folded on the page, open in the
                speaker's notes and left out on paper.
   .cx-roles    a heading and a definition list: role, what that group knows and does (games, role plays, debates).
   .cx-faq      a definition list: question, answer.
   .cx-prompt   a text to hand to an AI assistant, with copy buttons; data-pack = the session's text file.

   In classroom mode (present.js) a block's cxNext() shows its next step and returns false when nothing is left; cxReset(on)
   puts it back.
   CX.num(text) reads a typed number; CX.judge(value, answer, tol) says how it compares (Node: module.exports). */
(function () {
  "use strict";
  // ---------------------------------------------------------------- pure
  // "6,200", "$6,200", "-30 $/MWh", "1/3", "2.5e3" -> a number; null when there is none
  function num(text) {
    const t = String(text == null ? "" : text).replace(/[\u2212\u2013]/g, "-").replace(/[$,\s]/g, "");
    const f = /^(-?\d*\.?\d+(?:e[-+]?\d+)?)\/(\d*\.?\d+)/i.exec(t);
    if (f && +f[2] !== 0) return +f[1] / +f[2];
    const m = /^[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/i.exec(t);
    return m ? +m[0] : null;
  }
  // how a value compares with the answer: "right", or the likeliest slip: "sign", "thousand", "percent", "close", "no"
  function judge(v, answer, tol) {
    const eps = tol == null || tol === "" || isNaN(tol) ? Math.max(1e-9, Math.abs(answer) * 0.005) : +tol;
    const near = (a, b, e) => Math.abs(a - b) <= e + 1e-12;
    if (near(v, answer, eps)) return "right";
    if (answer !== 0 && near(v, -answer, eps)) return "sign";
    if (answer !== 0 && (near(v / 1000, answer, eps) || near(v * 1000, answer, Math.max(eps, Math.abs(answer) * 0.005)))) return "thousand";
    if (answer !== 0 && (near(v / 100, answer, eps) || near(v * 100, answer, Math.max(eps, Math.abs(answer) * 0.005)))) return "percent";
    if (answer !== 0 && Math.abs(v - answer) <= Math.abs(answer) * 0.1) return "close";
    return "no";
  }
  const SAY = {
    right: "Right.",
    sign: "The size is right, the sign is not. Which direction did you count as positive?",
    thousand: "Off by a factor of 1,000. Check the units (kW or MW, $ or thousand $).",
    percent: "Off by a factor of 100. Is one of your numbers a percentage?",
    close: "Close, within 10%. Look for a small term left out, or rounding too early.",
    no: "Not yet."
  };
  // "1 think, 2 pair, 3 share" -> [{m: 1, name: "think"}, ...]
  function clockParts(s) {
    return String(s || "").split(",").map(p => /^\s*([\d.]+)\s*(.*?)\s*$/.exec(p)).filter(Boolean).map(m => ({ m: +m[1], name: m[2] || m[1] + " min" }));
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { num, judge, clockParts, SAY };
  if (typeof window === "undefined" || !window.LX) return;

  const LX = window.LX, H = LX.H, CX = window.CX = window.CX || {};
  const all = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  const kids = (el, sel) => Array.from(el.children).filter(c => c.matches(sel));
  CX.num = num; CX.judge = judge; CX.all = all; CX.kids = kids;
  // the page a block belongs to: where its state is kept
  CX.page = () => document.body.getAttribute("data-cx-page") || location.pathname.split("/").slice(-2).join("/").replace(/\.html$/, "");
  // set math in text a script wrote (the page's own math is set by MathJax when it loads)
  CX.tex = el => { const M = window.MathJax; if (M && M.typesetPromise) (M.startup && M.startup.promise ? M.startup.promise : Promise.resolve()).then(() => M.typesetPromise([el])).then(() => oneLine(el)).catch(() => {}); };
  // MathJax lets a line end inside any formula. A short one stays whole: "c >= 0" does not end after "c". A formula in a
  // closed solution has no width yet: it is measured as soon as the solution is open, wherever it stands on the page, so that
  // a formula further down never makes the page wider than a phone
  const seen = typeof IntersectionObserver === "function" ? new IntersectionObserver(es => es.forEach(x => { if (x.isIntersecting) { seen.unobserve(x.target); if (x.target.matches(".math")) fits(x.target); else { if (x.target.querySelector("mjx-break")) whole(x.target); slim(x.target); } } }), { rootMargin: "100000px" }) : null;
  function whole(e, wait) {
    const w = Array.from(e.getClientRects()).reduce((s, r) => s + r.width, 0);
    if (w > 0 && w < 170) e.classList.add("cx-one"); else if (!w && wait && seen) seen.observe(e);
  }
  // a browser may end a line between a formula and the full stop after it: the two stand in one span that does not break there
  all("main span.math.inline").forEach(s => {
    const n = s.nextSibling, m = n && n.nodeType === 3 && n.data.match(/^[.,;:!?)\]\u2019\u201d]+/); if (!m) return;
    const k = document.createElement("span"); k.className = "cx-keep"; s.before(k); if (n.data.length > m[0].length) n.splitText(m[0].length); k.append(s, n);
  });
  // paper says where the page is and of which day it is
  (function () {
    const h = document.querySelector(".page-course .cx-head"), at = location.pathname.indexOf("/learn/courses/"), d = new Date(document.lastModified); if (!h || at < 0) return;
    const p = document.createElement("p"); p.className = "cx-paper"; p.setAttribute("aria-hidden", "true");
    p.textContent = "henryutd2021.github.io" + location.pathname.slice(at).replace(/index\.html$/, "") + (isNaN(d) ? "" : ", version of " + d.getDate() + " " + d.toLocaleString("en", { month: "long" }) + " " + d.getFullYear()); h.append(p);
  })();
  // a displayed formula a little wider than a phone is set a little smaller; a much wider one scrolls inside its own block
  function fits(e, wait) {
    e.style.fontSize = ""; const w = e.clientWidth; if (!w) { if (wait && seen) seen.observe(e); return; }
    for (let f = 1, k = 0; k < 3 && e.scrollWidth > w + 1; k++) { f *= 0.995 * w / e.scrollWidth; if (f < 0.78) { e.style.fontSize = ""; return; } e.style.fontSize = f.toFixed(3) + "em"; }
  }
  // on a phone a formula in the text that cannot break and ends outside its column is treated in the same way
  function slim(e, wait) {
    e.style.fontSize = ""; e.classList.remove("cx-wide"); if (innerWidth > 480) return;
    const box = e.closest("p, li, dd, dt, figcaption, label, summary, h2, h3, h4"); if (!box || e.closest("table, .cx-scroll, .lx-interactive, .cx-py")) return;
    if (!e.getClientRects().length) { if (wait && seen) seen.observe(e); return; }
    const s = getComputedStyle(box), edge = box.getBoundingClientRect().right - parseFloat(s.paddingRight) - parseFloat(s.borderRightWidth);
    for (let f = 1, k = 0; k < 3; k++) {
      const g = Math.min(...Array.from(e.getClientRects()).map(r => r.right > edge + 0.5 ? (edge - r.left) / r.width : 1)); if (g >= 1) return;
      f *= 0.995 * g; if (f < 0.78) { e.style.fontSize = ""; e.classList.add("cx-wide"); return; } e.style.fontSize = f.toFixed(3) + "em";
    }
  }
  const oneLine = root => {
    all("mjx-container:not([display])", root).forEach(e => { if (e.querySelector("mjx-break")) whole(e, true); slim(e, true); });
    all("main .math.display", root === document ? root : root.parentElement).forEach(e => fits(e, true));
  };
  if (typeof addEventListener === "function") { let late = 0, wide = 0; addEventListener("resize", () => { if (innerWidth === wide) return; wide = innerWidth; clearTimeout(late); late = setTimeout(() => { all("main .math.display").forEach(e => fits(e, true)); all("main mjx-container:not([display])").forEach(e => slim(e, true)); }, 250); }); }
  // the formulas change the height above the place that a link names: once they are set, go there again, unless the reader has moved
  const place = typeof location === "undefined" ? "" : decodeURIComponent(location.hash.slice(1)); let moved = !place || place === "teach";
  if (!moved) ["wheel", "touchstart", "keydown", "mousedown"].forEach(k => addEventListener(k, () => { moved = true; }, { once: true, passive: true }));
  const settle = () => requestAnimationFrame(() => { const e = moved ? null : document.getElementById(place); if (e) e.scrollIntoView({ block: "start" }); });
  (function wait(n) { const M = window.MathJax; if (M && M.startup && M.startup.promise) M.startup.promise.then(() => { oneLine(document); settle(); }).catch(() => {}); else if (n) setTimeout(() => wait(n - 1), 250); })(80);
  // a number and its unit stay on one line, and so do a word and the number that names the thing: hour 1, bus 3, Theorem 8.2
  (function () {
    const NAME = /\b(hour|bus|line|unit|plant|step|session|week|day|year|region|scenario|round|node|stage|block|cut|row|column|case|type|bid|offer|part|figure|table|example|exercise|problem|definition|theorem|proposition|corollary|lemma|algorithm|remark|chapter|section|page|course) (?=\d)/gi;
    const UNIT = /(\d) (?=(?:MWh?|GWh?|TWh|kWh?|MVA|Mvar|kV|km|kg|t|h|s|\u00B0C)(?![\w-]))/g, main = document.querySelector("main.content"); if (!main) return;
    const w = document.createTreeWalker(main, NodeFilter.SHOW_TEXT), hits = [];
    while (w.nextNode()) if (/\d [MGTkth\u00B0s]|[a-z] \d/.test(w.currentNode.data) && !w.currentNode.parentNode.closest("pre, code, script, style, textarea, svg, mjx-container, .math")) hits.push(w.currentNode);
    hits.forEach(n => { n.data = n.data.replace(UNIT, "$1\u00A0").replace(NAME, "$1\u00A0"); });
  })();
  // the name of a framed block, above its text: what the class is asked to do
  const tag = (box, text) => { const p = H("p", { class: "cx-tag", text }); box.insertBefore(p, box.firstChild); return p; };
  const btn = (text, fn, host, cls) => H("button", { type: "button", class: "cx-btn" + (cls ? " " + cls : ""), text, onclick: fn }, host);
  CX.btn = btn;
  CX.copy = function (text, b) {
    const was = b.cxWas = b.cxWas || b.textContent, say = t => { b.textContent = t; setTimeout(() => { b.textContent = was; }, 1800); };
    const old = () => { const ta = H("textarea", { class: "lx-sr" }, document.body); ta.value = text; ta.select(); const ok = document.execCommand("copy"); ta.remove(); say(ok ? "Copied" : "Select the text and copy it"); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(() => say("Copied"), old); else old();
  };

  // ---------------------------------------------------------------- derivation
  function derive(box) {
    const whys = all(".cx-why", box); if (!whys.length) return;
    const foot = H("div", { class: "cx-derive-foot" }, box);
    const b = btn("Hide the reasons", () => set(!box.classList.contains("is-quiz")), foot);
    function set(on) {
      box.classList.toggle("is-quiz", on);
      all(".cx-whybtn", box).forEach(x => x.remove());
      whys.forEach(w => {
        w.classList.remove("shown");
        if (!on) return;
        const q = H("button", { type: "button", class: "cx-whybtn", text: "Why?" });
        q.onclick = () => { w.classList.add("shown"); q.remove(); };
        w.parentNode.insertBefore(q, w);
      });
      b.textContent = on ? "Show the reasons" : "Hide the reasons";
    }
    const lines = kids(kids(box, "ol")[0] || box, "li"); let at = null;   // classroom mode: one line at a time
    box.cxReset = on => { set(on); at = on ? 0 : null; lines.forEach(l => l.classList.toggle("cx-hid", on)); };
    box.cxNext = () => {   // the line, then its reason: in between the room is asked for it
      if (at == null) return false;
      const w = at ? lines[at - 1].querySelector(".cx-whybtn") : null; if (w) { w.click(); return true; }
      if (at >= lines.length) return false; lines[at++].classList.remove("cx-hid"); return true;
    };
  }

  // ---------------------------------------------------------------- worked example
  function example(box) {
    const ol = kids(box, "ol").pop(); if (!ol) return;
    const steps = kids(ol, "li"), foot = H("div", { class: "cx-ex-foot" }, box);
    let n = 0;
    const next = btn("Show the first step", () => show(n + 1), foot, "main");
    const every = btn("Show all steps", () => show(steps.length), foot);
    function show(k) {
      n = Math.min(k, steps.length);
      steps.forEach((s, i) => s.classList.toggle("cx-hid", i >= n));
      next.textContent = n ? "Next step" : "Show the first step";
      const done = n >= steps.length;
      next.hidden = every.hidden = done; foot.hidden = done;
      LX.emit("layout");
    }
    show(0);
    box.cxReset = () => show(0);
    box.cxNext = () => { if (n >= steps.length) return false; show(n + 1); return true; };
  }

  // ---------------------------------------------------------------- vote, argue, vote again
  function vote(box, i) {
    const list = kids(box, "ol, ul")[0]; if (!list) return;
    tag(box, "Concept question");
    const answer = (box.getAttribute("data-answer") || "").trim().toUpperCase(), argue = kids(box, ".cx-argue")[0];
    const items = kids(list, "li"), letters = items.map((_, k) => String.fromCharCode(65 + k));
    const key = "cx-vote:" + CX.page() + ":" + (box.id || i);
    let first = null, last = null;
    const opts = items.map((li, k) => {
      const b = H("button", { type: "button", class: "cx-opt", "aria-pressed": "false" });
      H("i", { text: letters[k] }, b).after(" ");
      const s = H("span", null, b); while (li.firstChild) s.appendChild(li.firstChild);
      li.appendChild(b); b.onclick = () => pick(letters[k]);
      return b;
    });
    const state = H("p", { class: "cx-vote-state", "aria-live": "polite", text: "Choose an answer before you read on." });
    list.after(state);
    function pick(l) {
      if (last) return;
      if (!first && argue) {
        first = l; box.classList.add("st-argue"); press(l);
        state.textContent = "Your first vote is " + l + ". Discuss it with a neighbor, then vote again. You may change your mind.";
      } else { if (!first) first = l; last = l; done(); }
      LX.emit("layout");
    }
    const press = l => opts.forEach((b, k) => b.setAttribute("aria-pressed", letters[k] === l ? "true" : "false"));
    function done() {
      press(last); box.classList.add("st-done");
      opts.forEach((b, k) => { b.disabled = true; if (letters[k] === answer) b.classList.add("right"); else if (letters[k] === last) b.classList.add("wrong"); });
      const ok = last === answer, moved = first !== last;
      state.innerHTML = "";
      state.append((ok ? (moved ? "Your second vote is right: you moved from " + first + " to " + last + "." : "Right.") : "The answer is " + answer + (moved ? "; you moved from " + first + " to " + last + "." : ".")) + " ");
      H("button", { type: "button", class: "lx-link", text: "Vote again from the start", onclick: reset }, state);
      LX.progress.answer(key, last);
    }
    function reset() {
      first = last = null; box.classList.remove("st-argue", "st-done"); press(null);
      opts.forEach(b => { b.disabled = false; b.classList.remove("right", "wrong"); });
      state.textContent = "Choose an answer before you read on.";
    }
    box.cxReset = reset;
    box.cxNext = () => {   // classroom mode: the vote, the argument, the answer
      if (last) return false;
      if (argue && !box.classList.contains("st-argue")) { box.classList.add("st-argue"); state.textContent = "Discuss it with a neighbor, then vote again."; return true; }
      first = last = answer; done(); press(null); state.textContent = "The answer is " + answer + "."; return true;
    };
  }

  // ---------------------------------------------------------------- a question in the margin folds its answer
  function reply(a) { const d = H("details", { class: "cx-reply" }); H("summary", { text: "Answer" }, d); a.before(d); d.appendChild(a); }

  // ---------------------------------------------------------------- audit: which line is wrong?
  function audit(box) {
    const ol = kids(box, "ol")[0]; if (!ol) return;
    tag(box, "Error analysis");
    const bad = (box.getAttribute("data-bad") || "").split(",").map(Number), lines = kids(ol, "li");
    const state = H("p", { class: "cx-vote-state", "aria-live": "polite" }); ol.after(state);
    const found = new Set(), word = box.getAttribute("data-word") || "line", Word = word[0].toUpperCase() + word.slice(1); let tries = 0;   // data-word="step" where a line is a power line
    const ask = () => bad.length > 1 ? (["", "", "Two", "Three", "Four", "Five", "Six"][bad.length] || bad.length) + " of these " + word + "s are wrong. Select them." : "One of these " + word + "s is wrong. Select it.";
    state.textContent = ask();
    const press = lines.map(li => { const b = H("div", { class: "ln", role: "button", tabindex: "0", "aria-pressed": "false" }); while (li.firstChild) b.appendChild(li.firstChild); li.appendChild(b); return b; });
    lines.forEach((li, k) => {
      const b = press[k], go = () => {
        if (box.classList.contains("st-done")) return;
        const n = k + 1; b.setAttribute("aria-pressed", "true");
        if (bad.includes(n)) { found.add(n); if (found.size === bad.length) return done("Yes, " + word + " " + bad.join(" and ") + "."); state.textContent = Word + " " + n + " is one of them. Keep looking."; li.classList.add("bad"); return; }
        tries++; setTimeout(() => b.setAttribute("aria-pressed", "false"), 700);
        state.textContent = Word + " " + n + " is correct. ";
        if (tries >= 2) H("button", { type: "button", class: "lx-link", text: "Show the wrong " + word, onclick: () => done("It is " + word + " " + bad.join(" and ") + ".") }, state);
      };
      b.onclick = go; b.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } };
    });
    function done(text) {
      box.classList.add("st-done"); lines.forEach((li, k) => { li.classList.toggle("bad", bad.includes(k + 1)); press[k].setAttribute("aria-pressed", "false"); });
      state.textContent = text; LX.emit("layout");
    }
    box.cxReset = () => { box.classList.remove("st-done"); found.clear(); tries = 0; lines.forEach(li => li.classList.remove("bad")); state.textContent = ask(); };
    box.cxNext = () => { if (box.classList.contains("st-done")) return false; done(Word + " " + bad.join(" and ") + (bad.length > 1 ? " are wrong." : " is wrong.")); return true; };
  }

  // ---------------------------------------------------------------- a discussion with a clock
  function discuss(box) {
    tag(box, box.getAttribute("data-label") || "Discussion");
    const parts = clockParts(box.getAttribute("data-clock")); if (!parts.length) return;
    const row = H("div", { class: "cx-clock" }, box), total = parts.reduce((s, p) => s + p.m, 0) * 60;
    const b = btn("Start the clock", () => timer ? pause() : start(), row);
    const ol = H("ol", null, row), bars = parts.map(p => { const li = H("li", { style: "--m:" + p.m }, ol); H("span", { text: p.name }, li); H("span", { class: "c", text: ", " }, li); H("span", { text: p.m + "\u00a0min" }, li); return li; });
    const left = H("span", { class: "left", role: "timer", text: mmss(total) }, row);
    let t = 0, timer = null, at = 0;
    function mmss(s) { s = Math.max(0, Math.ceil(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); }
    function paint() {
      let from = 0;
      parts.forEach((p, k) => { const len = p.m * 60; bars[k].style.setProperty("--p", LX.clamp((t - from) / len, 0, 1)); from += len; });
      left.textContent = mmss(total - t);
    }
    function start() { if (t >= total) t = 0; at = Date.now() - t * 1000; timer = setInterval(() => { t = (Date.now() - at) / 1000; if (t >= total) { t = total; pause(); b.textContent = "Start again"; } paint(); }, 250); b.textContent = "Pause"; }
    function pause() { clearInterval(timer); timer = null; b.textContent = "Resume"; }
  }

  // ---------------------------------------------------------------- practice
  const KIND = { hand: "By hand", formulate: "Formulate", code: "Code", error: "Find the error", proof: "Prove", explain: "Explain", design: "Design" };
  function problem(box, i) {
    const h = kids(box, "h3, h4")[0], kind = box.getAttribute("data-kind"), min = box.getAttribute("data-min"), pts = box.getAttribute("data-points");
    const top = H("div", { class: "cx-prob-top" }); box.insertBefore(top, box.firstChild); if (h) top.appendChild(h);
    if (kind || min || pts) {
      const k = H("span", { class: "cx-kind", text: [KIND[kind] || kind, pts ? pts + " points" : "", min ? "about " + min + " min" : ""].filter(Boolean).join(", ") }, top);
      const level = { grad: "graduate", hard: "advanced" }[box.getAttribute("data-level")];
      if (level) { k.append(", "); H("span", { class: "grad", text: level }, k); }
    }
    const checks = kids(box, ".cx-check"), hints = kids(box, ".cx-hint"), sol = kids(box, ".cx-sol")[0];
    let tried = false, solved = 0, shown = 0;
    checks.forEach(c => {
      const ans = +c.getAttribute("data-answer"), tol = c.getAttribute("data-tol"), unit = c.getAttribute("data-unit") || "", id = LX.uid("chk");
      const label = c.textContent.trim(), row = H("form", { class: "cx-try", novalidate: true, "data-answer": c.getAttribute("data-answer") });
      const lab = H("label", { for: id }, row); while (c.firstChild) lab.appendChild(c.firstChild);
      if (!label) lab.textContent = "Your answer";
      const inp = H("input", { id, type: "text", inputmode: "decimal", autocomplete: "off" }, row);
      if (unit) H("span", { text: unit }, row);
      H("button", { type: "submit", class: "cx-btn", text: "Check" }, row);
      const res = H("span", { class: "res", "aria-live": "polite" }, row);
      let ok = false;
      row.onsubmit = e => {
        e.preventDefault(); const v = num(inp.value);
        if (v == null) { res.className = "res no"; res.textContent = "Type a number."; return; }
        const j = judge(v, ans, tol); tried = true; res.className = "res " + (j === "right" ? "ok" : "no"); res.textContent = SAY[j];
        if (j === "right" && !ok) { ok = true; if (++solved === checks.length) LX.progress.answer("cx-prob:" + CX.page() + ":" + (box.id || i), "ok"); }
        foot();
      };
      c.replaceWith(row);
    });
    const row = H("div", { class: "cx-prob-foot" });
    (hints[0] || sol) && box.insertBefore(row, hints[0] || sol);
    hints.forEach(x => x.classList.add("cx-hid")); if (sol) sol.classList.add("cx-hid");
    const hb = hints.length ? btn("", () => { if (shown < hints.length) hints[shown++].classList.remove("cx-hid"); tried = true; foot(); LX.emit("layout"); }, row) : null;
    const sb = sol ? btn("", () => { sol.classList.toggle("cx-hid"); foot(); LX.emit("layout"); }, row) : null;
    function foot() {
      if (hb) { hb.hidden = shown >= hints.length; hb.textContent = hints.length > 1 ? "Hint " + (shown + 1) + " of " + hints.length : "Hint"; }
      if (sb) {
        const open = !sol.classList.contains("cx-hid");
        sb.textContent = open ? "Hide the solution" : tried ? "Show the solution" : "Show the solution (after an attempt)";
      }
    }
    foot();
    box.cxReset = () => { hints.forEach(x => x.classList.add("cx-hid")); if (sol) sol.classList.add("cx-hid"); shown = 0; foot(); };
    box.cxNext = () => {
      if (shown < hints.length) hints[shown++].classList.remove("cx-hid");
      else if (sol && sol.classList.contains("cx-hid")) { hints.forEach(x => x.classList.add("cx-hid")); sol.classList.remove("cx-hid"); }   // on the screen the solution takes the place of the hints
      else return false;
      foot(); return true;
    };
  }

  // ---------------------------------------------------------------- a line of the course's ledger: say it, then uncover it
  function ledger(box) {
    const cells = all("dd", box), head = document.querySelector(".cx-head[data-ledger]"), name = head ? head.getAttribute("data-ledger") : "";
    const top = H("p", { class: "cx-ledger-h" }); box.insertBefore(top, box.firstChild);
    if (name) { top.append("Entry for the "); H("a", { href: "ledger.html", text: name }, top); H("small", { text: "State each entry, then uncover it." }, top); }
    const terms = all("dt", box).map(t => t.textContent.trim());
    const covers = cells.slice(1).map((d, k) => {
      const t = H("span"); while (d.firstChild) t.appendChild(d.firstChild); d.appendChild(t);
      const b = H("button", { type: "button", class: "cx-cover", text: "Show", "aria-label": "Show: " + terms[k + 1] }); b.onclick = () => open(k); d.appendChild(b); return { t, b };
    });
    function open(k) { covers[k].t.hidden = false; covers[k].b.hidden = true; LX.emit("layout"); }
    function reset() { covers.forEach(c => { c.t.hidden = true; c.b.hidden = false; }); }
    reset(); box.cxReset = reset;
    box.cxNext = () => { const k = covers.findIndex(c => c.t.hidden); if (k < 0) return false; open(k); return true; };
  }

  // ---------------------------------------------------------------- roles: one card for each
  function roles(box) {
    all("dl", box).forEach(dl => {
      let card = null;
      Array.from(dl.children).forEach(n => { if (n.tagName === "DT") { card = H("div", { class: "rl" }); dl.insertBefore(card, n); } if (card) card.appendChild(n); });
    });
  }

  // ---------------------------------------------------------------- questions and answers
  function faq(box) {
    all("dt", box).forEach(dt => {
      const dds = []; for (let n = dt.nextElementSibling; n && n.tagName === "DD"; n = n.nextElementSibling) dds.push(n);
      const b = H("button", { type: "button", "aria-expanded": "false" }), s = H("span", null, b);
      while (dt.firstChild) s.appendChild(dt.firstChild); dt.appendChild(b);
      dds.forEach(d => { d.hidden = true; });
      b.onclick = () => { const on = b.getAttribute("aria-expanded") !== "true"; b.setAttribute("aria-expanded", on); dds.forEach(d => { d.hidden = !on; }); LX.emit("layout"); };
    });
  }

  // ---------------------------------------------------------------- a prompt to hand to an AI assistant
  function prompt(box) {
    const pre = box.querySelector("pre"), pack = box.getAttribute("data-pack"); if (!pre) return;
    const row = H("div", { class: "cx-actions" }); pre.after(row);
    if (pack) {
      const b = btn("Copy the prompt with this session’s text", () => {
        LX_text(pack).then(t => CX.copy(pre.textContent.trim() + "\n\n" + t, b), () => CX.copy(pre.textContent.trim(), b));
      }, row, "main");
    }
    const c = btn(pack ? "Copy the prompt only" : "Copy the prompt", () => CX.copy(pre.textContent.trim(), c), row, pack ? "" : "main");
  }
  const LX_text = url => fetch(url).then(r => { if (!r.ok) throw new Error(url + " " + r.status); return r.text(); });

  // a plain table on a narrow screen: one with sentences becomes a list of rows, with the head's words as labels; one with
  // numbers scrolls sideways
  function table(t) {
    if (t.closest(".cx-scroll, .lx-interactive, .cxl")) return;
    const box = H("div", { class: "cx-scroll" }); t.replaceWith(box); box.appendChild(t);
    // a formula counts as a word: whether MathJax has set it already or not makes no difference
    const words = c => { const k = c.cloneNode(true); all(".math, mjx-container", k).forEach(m => m.replaceWith("formula")); return k.textContent.trim(); };
    const ths = all("thead th", t), head = ths.map(words);
    if (head.length < 2 || ths.some(h => h.querySelector(".math, mjx-container")) || !all("tbody td", t).some(c => words(c).length > 36)) return;
    t.classList.add("cx-stack");
    all("tbody tr", t).forEach(r => Array.from(r.children).forEach((c, i) => { if (i && head[i]) c.setAttribute("data-label", head[i]); }));
  }
  // a table or a drawing wider than the page scrolls sideways; then the keyboard can reach it
  CX.scrollers = function () {
    all(".cx-scroll, .cx-fig, .cx-chart .lx-scroll-x").forEach(b => {
      const wide = b.scrollWidth > b.clientWidth + 1, fig = b.matches(".cx-fig"), t = b.querySelector(fig ? "figcaption .cx-no" : "caption, thead th");
      if (wide === (b.getAttribute("tabindex") === "0")) return;
      if (!wide) { ["tabindex", "role", "aria-label"].forEach(a => b.removeAttribute(a)); return; }
      b.setAttribute("tabindex", "0"); b.setAttribute("role", "region"); b.setAttribute("aria-label", (fig ? "Drawing" : "Table") + ", scrolls sideways" + (t && t.textContent.trim() ? ": " + t.textContent.trim() : ""));
    });
  };

  LX.ready(function () {
    all(".cx-derive").forEach(derive); all(".cx-ex").forEach(example); all(".cx-vote").forEach(vote); all(".cx-audit").forEach(audit); all(".cx-say > .cx-answer").forEach(reply);
    all(".cx-discuss").forEach(discuss); all(".cx-prob").forEach(problem); all(".cx-ledger").forEach(ledger); all(".cx-roles").forEach(roles); all(".cx-faq").forEach(faq); all(".cx-prompt").forEach(prompt);
    all('[data-cx="print"]').forEach(b => { b.hidden = false; b.onclick = () => window.print(); });
    // on paper a fold cannot be opened: print its text, except the solutions of an exam
    let folds = [];
    let night = false;   // paper is white: a page in the dark theme is printed in the light one
    addEventListener("beforeprint", () => { night = LX.isDark() && !!window.quartoToggleColorScheme; if (night) { window.quartoToggleColorScheme(); LX.emit("theme", false); } folds = all("details.cx-more:not([open])").filter(d => !d.closest("#solutions")); folds.forEach(d => { d.open = true; }); });
    addEventListener("afterprint", () => { if (night) { night = false; window.quartoToggleColorScheme(); } folds.forEach(d => { d.open = false; }); folds = []; });
    all("main table").forEach(table); CX.scrollers(); LX.on("layout", CX.scrollers); window.addEventListener("resize", CX.scrollers); document.addEventListener("toggle", CX.scrollers, true);
    LX.emit("layout");
  });
})();
