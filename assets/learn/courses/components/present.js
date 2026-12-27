/* present.js — classroom mode: the session page itself, full screen, one block at a time. There is no second file to keep in
   step: what the class sees is the page's boards, votes, labs and code; what the page says beside them becomes the speaker's
   notes. A button with data-cx="present" starts it (also: the address ends in #teach).
     next: right arrow, space, page down      back: left arrow, page up      N notes   B blank the screen   Esc leave
     the list in the strip goes straight to a part of the class; the browser's Back leaves the mode and not the page
     a reference on a slide goes to its slide, or opens the other page in a new tab
     in a code cell the keys belong to the code, except Page Up and Page Down (a remote); there Esc only leaves the cell
   A block with steps (a derivation, a worked example, a vote) uses "next" for its steps first. The strip at the bottom is the
   session's 75 minutes to scale, with a clock that says how far ahead or behind the plan the class is.
   A slide = a block that is a direct child of a part of the class (BLOCKS below); plain paragraphs and .cx-say are the notes
   of the block they stand next to. What follows the class (practice, questions, reading) is left out.
   Pure (Node): plan(segments, seconds). */
(function () {
  "use strict";
  // where a class is after `sec` seconds, in a plan of minutes: {over: minutes past the end of segment i (negative: left)}
  function plan(mins, i, sec) {
    let end = 0; for (let k = 0; k <= i; k++) end += mins[k];
    return { start: end - mins[i], end, over: sec / 60 - end };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { plan };
  if (typeof window === "undefined" || !window.LX) return;

  const LX = window.LX, H = LX.H, CX = window.CX = window.CX || {};
  const BLOCKS = ".cx-board, .cx-thm, .cx-derive, .cx-ex, .cx-vote, .cx-audit, .cx-discuss, .cx-roles, .cx-ledger, .cx-prob, .cx-py, .cx-lab, .cx-slide, .cx-key, .lx-interactive, figure";
  let scale = 1, tall = 0, slides = [], segs = [], at = 0, ui = null, on = false, notes = false, t0 = 0, tick = null, wasY = 0, late = 0, away = 0;
  // a lab or an exercise that grows while it is used is fitted to the screen again
  const grown = typeof ResizeObserver === "function" ? new ResizeObserver(() => { const s = slides[at]; if (on && s && Math.abs(s.el.scrollHeight - tall) > 14) { clearTimeout(late); late = setTimeout(fit, 150); } }) : null;

  function collect() {
    segs = CX.all("main .cx-seg:not(.cx-after)"); slides = [];
    segs.forEach((seg, si) => {
      let before = [], home = false;
      Array.from(seg.children).forEach(el => {
        if (el.matches("h2")) return;
        if (el.matches(".cx-home")) { home = true; return; }                       // for after class: neither it nor the note under it is shown
        if (home && el.matches(".cx-say")) return;
        home = false;
        if (el.matches(BLOCKS)) { slides.push({ el, seg, si, notes: before }); before = []; }
        else if (el.matches(".cx-say") && slides.length && slides[slides.length - 1].si === si && !before.length) slides[slides.length - 1].notes.push(el);
        else before.push(el);
      });
      if (before.length && slides.length && slides[slides.length - 1].si === si) slides[slides.length - 1].notes.push(...before);
    });
  }

  function build() {
    const mins = segs.map(s => +s.getAttribute("data-min") || 5);
    const bar = H("div", { class: "cx-stage-bar" }, document.body);
    const row = H("div", { class: "cx-stage-row" }, bar);
    const b = (t, f, l) => H("button", { type: "button", class: "cx-btn", text: t, "aria-label": l || null, onclick: f }, row);
    b("Back", () => go(-1)); b("Next", () => go(1)).classList.add("main"); b("Notes", toggleNotes);
    const jump = H("select", { class: "cx-stage-go", "aria-label": "Go to a part of the class" }, row);
    segs.forEach((s, i) => { const h = s.querySelector(":scope > h2"); H("option", { value: i, text: s.getAttribute("data-short") || (h ? h.textContent.trim() : "Part " + (i + 1)) }, jump); });
    jump.onchange = () => { const k = slides.findIndex(s => s.si === +jump.value); if (k >= 0) show(k); row.querySelector(".main").focus({ preventScroll: true }); };
    const where = H("span", { class: "cx-stage-where" }, row), clock = H("span", { class: "cx-stage-clock", role: "timer" }, row);
    b("Leave", stop);
    const line = H("div", { class: "cx-stage-line", "aria-hidden": "true" }, bar), parts = mins.map(m => H("i", { style: "--m:" + m }, line)), now = H("b", null, line);
    const side = H("aside", { class: "cx-stage-notes", "aria-label": "Speaker's notes" }, document.body);
    const total = mins.reduce((a, c) => a + c, 0);
    ui = { bar, jump, where, clock, parts, now, side, mins, total };
  }
  const mmss = s => Math.floor(s / 60) + ":" + String(Math.floor(s % 60)).padStart(2, "0");
  function time() {
    const s = (Date.now() - t0) / 1000, p = plan(ui.mins, slides[at].si, s), o = Math.round(p.over);
    ui.clock.textContent = mmss(s) + (o >= 1 ? ", " + o + " min over this part" : "");
    ui.clock.classList.toggle("late", o >= 1);
    ui.now.style.left = Math.min(100, s / 60 / ui.total * 100) + "%";
  }

  function show(k, back) {
    const old = slides[at]; if (old) { if (grown) grown.unobserve(old.el); old.el.classList.remove("cx-cur"); old.seg.classList.remove("cx-on"); old.el.style.zoom = old.el.style.width = ""; }
    at = LX.clamp(k, 0, slides.length - 1);
    const s = slides[at]; s.el.classList.add("cx-cur"); s.seg.classList.add("cx-on");
    if (s.el.cxReset) { s.el.cxReset(true); if (back) while (s.el.cxNext()); }
    ui.parts.forEach((p, i) => { p.className = i < s.si ? "past" : i === s.si ? "now" : ""; });
    ui.where.textContent = (at + 1) + " of " + slides.length; ui.jump.value = s.si;
    ui.side.innerHTML = ""; s.notes.forEach(n => { const c = n.cloneNode(true); c.removeAttribute("id"); c.querySelectorAll("details").forEach(d => { d.open = true; }); ui.side.appendChild(c); });
    if (!s.notes.length) H("p", { text: "No notes for this part." }, ui.side);
    LX.emit("layout"); fit(); time(); if (grown) grown.observe(s.el);
  }
  // lay the block out at a comfortable width, then enlarge it to fill the screen
  function fit() {
    if (!on) return;
    const s = slides[at], el = s.el, widths = el.matches(".lx-interactive, .cx-lab, .cx-wide, figure") ? [1040] : [840, 960, 1080];
    const h2 = s.seg.querySelector(":scope > h2"), room = { w: innerWidth - (notes ? ui.side.offsetWidth : 0) - 80, h: innerHeight - ui.bar.offsetHeight - (h2 ? h2.offsetHeight : 0) - 76 };
    el.style.zoom = 1; scale = 0; let best = 0;
    el.classList.toggle("cx-all", !el.matches(".cx-prob"));   // measured with every step open, so that the type keeps its size while the steps appear
    const set = w => { el.style.width = w + "px"; LX.emit("layout"); };   // a lab draws itself anew for the width
    widths.forEach(v => { const w = Math.min(v, room.w); set(w); const z = Math.min(room.w / w, room.h / (el.scrollHeight || 1)); if (z > scale + 0.01) { scale = z; best = w; } });
    el.classList.remove("cx-all"); set(best);
    el.style.zoom = LX.clamp(scale, 0.75, 2.3).toFixed(3);
    s.seg.scrollTop = 0; tall = el.scrollHeight;
  }
  function go(d) {
    const s = slides[at];
    if (d > 0) { if (s.el.cxNext && s.el.cxNext()) { fit(); return; } if (at < slides.length - 1) show(at + 1); }
    else if (at > 0) show(at - 1, true);
  }
  function toggleNotes() { notes = !notes; document.body.classList.toggle("cx-notes", notes); fit(); }

  function start() {
    if (on) return; collect(); if (!slides.length) return;
    on = true; wasY = scrollY; t0 = Date.now();
    history.scrollRestoration = "manual"; history.pushState({ cx: 1 }, "");
    if (!ui) build();
    document.body.classList.add("cx-present"); ui.bar.hidden = ui.side.hidden = false;
    const near = slides.findIndex(s => s.el.getBoundingClientRect().bottom > 80);
    show(wasY > 500 && near > 0 ? near : 0);
    tick = setInterval(time, 1000);
    const d = document.documentElement; if (d.requestFullscreen) d.requestFullscreen().then(() => setTimeout(fit, 120), () => {});
    ui.bar.querySelector(".main").focus({ preventScroll: true });
  }
  function stop() {
    if (!on) return; on = false; clearInterval(tick); clearTimeout(late); if (grown) grown.disconnect();
    const s = slides[at]; s.el.classList.remove("cx-cur"); s.seg.classList.remove("cx-on"); s.el.style.zoom = s.el.style.width = "";
    slides.forEach(x => { if (x.el.cxReset) x.el.cxReset(false); });
    document.body.classList.remove("cx-present", "cx-notes", "cx-blank"); notes = false; ui.bar.hidden = ui.side.hidden = true;
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    s.el.scrollIntoView({ block: "center" }); LX.emit("layout");
    if (history.state && history.state.cx) history.back();
  }
  document.addEventListener("keydown", e => {
    if (!on || e.metaKey || e.ctrlKey || e.altKey) return;
    const t = e.target, typing = t.matches && t.matches("input:not([type=range]), textarea, select"), slide = t.matches && t.matches("input[type=range], .lx-plot[tabindex]"), press = t.matches && t.matches("button, a, summary, [role=button]");
    const k = e.key;
    if (k === "Escape") { if (typing) t.blur(); else stop(); return; }
    if (typing) { if (k !== "PageDown" && k !== "PageUp") return; t.blur(); }
    if (k === "PageDown" || (k === "ArrowRight" && !slide) || (k === " " && !press)) { e.preventDefault(); go(1); }
    else if (k === "PageUp" || (k === "ArrowLeft" && !slide)) { e.preventDefault(); go(-1); }
    else if (k === "n" || k === "N") toggleNotes();
    else if (k === "b" || k === "B") document.body.classList.toggle("cx-blank");
  });
  document.addEventListener("click", e => {
    const a = on && e.target.closest("main a[href]"); if (!a) return;
    if (a.pathname !== location.pathname) { away = Date.now(); a.target = "_blank"; setTimeout(() => a.removeAttribute("target"), 0); return; }
    const to = document.getElementById(decodeURIComponent(a.hash.slice(1))), k = to ? slides.findIndex(s => s.el.contains(to) || to.contains(s.el)) : -1;
    e.preventDefault(); if (k >= 0) show(k);
  });
  // full screen ends with Leave, and by the browser with Esc; from a code cell Esc only leaves the cell, and a new tab does not end the class
  document.addEventListener("fullscreenchange", () => {
    const t = document.activeElement, out = on && !document.fullscreenElement, typing = out && t && t.matches("textarea, input:not([type=range])");
    if (typing) t.blur();
    if (out && !typing && Date.now() - away > 3000) stop(); else fit();
  });
  addEventListener("resize", () => fit());
  addEventListener("popstate", () => { if (on) stop(); setTimeout(() => { history.scrollRestoration = "auto"; }, 0); });
  LX.ready(() => { CX.all('[data-cx="present"]').forEach(b => { b.hidden = false; b.onclick = start; }); if (location.hash === "#teach") setTimeout(start, 300); });
  CX.present = { start, stop, go, show, count: () => slides.length, scale: () => scale };   // scale below 1: the block is too long for this screen
})();
