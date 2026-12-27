/* lab.js — the frame that every lab of the courses shares, so that a student learns it once: a picture on the left; on the
   right one sentence about what it shows now, readouts, controls, and two to four tasks that tick themselves off.

   CX.lab("<slug>", function (L, data) { ... })      fills <div class="lx-interactive cx-wide" data-learn="<slug>" data-src="">
     L.stage                 the place for the picture: CX.Plane, CX.chart, LX.Plot, LX.Network ... (L.side: the panel)
     L.wide()                picture over the full width, the panel below it (hourly charts, networks, tables)
     L.say(text, "ok"|"no")  what the reader sees now and what it means, in one or two sentences; HTML allowed
     L.reads({key: label})   the readouts; then L.read(key, value [, "ok"|"no"]); [label, "cx"] adds the color a reader meets
                             in the picture, so that the readouts are its legend
     L.slider({label, min, max, step, value, unit, fmt, onChange})   an LX.Slider; its .set(v) moves it silently, .set(v, true)
                             also calls onChange; numbers from 1,000 on need fmt: v => CX.fmt(v) + " MW"
     L.check(label, fn, on)  a checkbox: fn(on)          L.button(text, fn, main)   a button
     L.choice(label, [[value, text], ...], fn, value)    one of a few: fn(value); returns {value, set(v)}
     L.steps({step, reset, next, run, again, every})     an algorithm: step() does one iteration and returns false when it
                             has finished; reset() starts over. Buttons "Next step", "Run to the end", "Start again"
     L.table(host)           a table for a log or a tableau: .set({head, rows, cls}); a cell is text, a number or
                             {t: text, cls: "on|new|dim"}; numbers are set flush right
     L.goals([[key, text], ...])   the tasks; L.win(key) ticks one off (kept in this browser)
     L.demo(fn)              fn(state) puts the lab into a named state for screenshots: "mid" always, others by name

   CX.Plane(host, {x: [0, 240], y: [0, 240], xlabel, ylabel, ratio: 0.85, max: 560, equal, aria, draw})   a plane in data units
     equal: true gives both axes the same scale (needed whenever an angle or a normal vector is shown)
     draw(P) paints everything; it runs again at every P.render(), after a resize and in classroom mode. In it:
     P.half([[a, b, c], ...], cls)      the region a x + b y <= c of all rows (the feasible set of an LP)
     P.region(f, cls)                   the region f(x, y) <= 0          P.contour(f, [levels], cls)   its curves f = level
     P.poly(pts, cls)  P.line(pts, cls)  P.fn(f, cls)  P.wall(a, b, c, cls)  the line a x + b y = c
     P.dot(x, y, {cls, r, label, dx, dy, anchor})  P.arrow([x, y], [dx, dy], cls)  P.text(x, y, text, {dx, dy, anchor, cls, rot})
     P.drag({at, set, step})            the reader moves a point: at() gives it, set(x, y, key) takes it (key: moved with the
                                        arrow keys, in steps of `step`; with Shift a fifth of it, so round in set() when a slider
                                        shows the same number); then call P.render()
     cls: a color (ink, soft, cx, s1 to s5, good, warn, bad; the plants: base, mid, peak, wind, solar, bat) and a form (thin,
          thick, dash, solid, faint), e.g. "cx dash"
   Pure (Node): clipHalf(poly, a, b, c), polygon(rows, box), cellsOf(f, box, n) for contours and regions. */
(function () {
  "use strict";
  // ---------------------------------------------------------------- pure geometry
  // the part of a polygon with a x + b y <= c
  function clipHalf(poly, a, b, c) {
    const out = [], v = p => a * p[0] + b * p[1] - c;
    poly.forEach((p, i) => {
      const q = poly[(i + 1) % poly.length], vp = v(p), vq = v(q);
      if (vp <= 1e-9) out.push(p);
      if ((vp < -1e-9 && vq > 1e-9) || (vp > 1e-9 && vq < -1e-9)) { const t = vp / (vp - vq); out.push([p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])]); }
    });
    return out;
  }
  const corners = b => [[b.x[0], b.y[0]], [b.x[1], b.y[0]], [b.x[1], b.y[1]], [b.x[0], b.y[1]]];
  function polygon(rows, box) { return rows.reduce((p, r) => p.length ? clipHalf(p, r[0], r[1], r[2]) : p, corners(box)); }
  // the line a x + b y = c inside the box: two points, or none
  function chord(a, b, c, box) {
    const hit = [], add = (x, y) => { if (x >= box.x[0] - 1e-9 && x <= box.x[1] + 1e-9 && y >= box.y[0] - 1e-9 && y <= box.y[1] + 1e-9 && !hit.some(h => Math.abs(h[0] - x) + Math.abs(h[1] - y) < 1e-9)) hit.push([x, y]); };
    if (Math.abs(b) > 1e-12) box.x.forEach(x => add(x, (c - a * x) / b));
    if (Math.abs(a) > 1e-12) box.y.forEach(y => add((c - b * y) / a, y));
    return hit.slice(0, 2);
  }
  // marching squares on an n by n grid: segments of f = level, and polygons of f <= level
  function cellsOf(f, box, n, level, fill) {
    const dx = (box.x[1] - box.x[0]) / n, dy = (box.y[1] - box.y[0]) / n, v = [], out = [];
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) { const z = f(box.x[0] + i * dx, box.y[0] + j * dy) - level; v.push(isFinite(z) ? z : 1e12); }
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const x = box.x[0] + i * dx, y = box.y[0] + j * dy, k = j * (n + 1) + i;
      const c = [[x, y, v[k]], [x + dx, y, v[k + 1]], [x + dx, y + dy, v[k + n + 2]], [x, y + dy, v[k + n + 1]]];
      const inn = c.map(p => p[2] <= 0), cnt = inn.filter(Boolean).length;
      if (cnt === 0 || (cnt === 4 && !fill)) continue;
      if (cnt === 4) { out.push(c.map(p => [p[0], p[1]])); continue; }
      const poly = [], cut = [];
      c.forEach((p, a) => { const q = c[(a + 1) % 4]; if (inn[a]) poly.push([p[0], p[1]]); if (inn[a] !== inn[(a + 1) % 4]) { const t = p[2] / (p[2] - q[2]), z = [p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])]; poly.push(z); cut.push(z); } });
      if (fill) out.push(poly); else for (let a = 0; a + 1 < cut.length; a += 2) out.push([cut[a], cut[a + 1]]);
    }
    return out;
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { clipHalf, polygon, chord, cellsOf };
  if (typeof window === "undefined" || !window.LX) return;

  const LX = window.LX, H = LX.H, S = LX.S, CX = window.CX = window.CX || {};
  Object.assign(CX, { clipHalf, polygon, chord });
  const cell = (host, tag, c, attrs) => {
    const o = c != null && typeof c === "object" ? c : { t: c }, nr = typeof o.t === "number";
    return H(tag, Object.assign({ text: o.t == null ? "" : nr ? CX.fmt(o.t) : o.t, class: [nr || o.nr ? "nr" : "", o.cls || ""].join(" ").trim() || null }, attrs || {}), host);
  };
  CX.table = function (host, spec) {
    const box = H("div", { class: "cx-scroll" }, host), T = { el: box };
    T.set = s => {
      box.innerHTML = ""; const t = H("table", { class: "cxl-table" + (s.cls ? " " + s.cls : "") }, box);
      if (s.caption) H("caption", { text: s.caption }, t);
      if (s.head) { const tr = H("tr", null, H("thead", null, t)); s.head.forEach((c, i) => { const n = s.rows.length && (r => { const v = r[i]; const w = v != null && typeof v === "object" ? v : { t: v }; return typeof w.t === "number" || w.nr; })(s.rows[s.rows.length - 1]); cell(tr, "th", typeof c === "object" ? c : { t: String(c), nr: n }, { scope: "col" }); }); }
      const tb = H("tbody", null, t); s.rows.forEach(r => { const tr = H("tr", null, tb); r.forEach((c, i) => i === 0 && s.rowhead !== false ? cell(tr, "th", c, { scope: "row" }) : cell(tr, "td", c)); });
      if (s.last) box.scrollTop = box.scrollHeight;
      if (CX.scrollers) CX.scrollers();
    };
    if (spec) T.set(spec);
    return T;
  };

  // ---------------------------------------------------------------- the frame
  CX.lab = function (slug, init) {
    LX.mount(slug, function (host, data, root) {
      const grid = H("div", { class: "cxl" }, host), L = { root, data, stage: H("div", { class: "cxl-stage" }, grid), side: H("div", { class: "cxl-side" }, grid) };
      const slot = (n, to) => H("div", { class: "cxl-" + n, hidden: true }, to || L.side), use = (s, n) => { s.hidden = false; return n; };
      const said = H("p", { class: "cxl-say", "aria-live": "polite", hidden: true }, L.side), readBox = slot("readbox"), ctl = slot("ctl"), tasks = slot("tasks", grid);
      const key = "cxlab:" + slug, won = Object.assign({}, LX.store.get(key, {}));
      let dl = null; const dds = {}, lis = {};
      L.wide = () => { grid.classList.add("is-wide"); return L; };
      L.say = (t, tone) => { said.hidden = !t; if (said.innerHTML !== t) said.innerHTML = t || ""; said.className = "cxl-say" + (tone ? " " + tone : ""); };
      L.reads = o => { dl = dl || H("dl", { class: "cxl-read" }, readBox); readBox.hidden = false; Object.keys(o).forEach(k => { const d = H("div", null, dl), a = [].concat(o[k]), t = H("dt", null, d); if (a[1]) H("i", { class: "sw " + a[1] }, t); t.append(a[0]); dds[k] = H("dd", null, d); }); };
      L.read = (k, v, tone) => { const d = dds[k]; d.innerHTML = typeof v === "number" ? CX.fmt(v) : v == null ? "" : v; d.className = tone || ""; };
      L.slider = o => use(ctl, LX.Slider(ctl, Object.assign({ color: "var(--cx)" }, o)));
      L.check = (label, fn, on) => { const w = H("label", { class: "cxl-check" }, ctl), i = H("input", { type: "checkbox" }, w); i.checked = !!on; i.onchange = () => fn(i.checked); H("span", { text: label }, w); ctl.hidden = false; return { set: (v, quiet) => { i.checked = v; if (!quiet) fn(v); }, get value() { return i.checked; } }; };
      L.button = (text, fn, main) => { let r = ctl.lastElementChild; if (!r || !r.classList.contains("cxl-row")) r = H("div", { class: "cxl-row" }, ctl); ctl.hidden = false; return CX.btn(text, fn, r, main ? "main" : ""); };
      L.choice = (label, opts, fn, value) => {
        const f = H("fieldset", { class: "cxl-choice" }, ctl); H("legend", { text: label }, f); const r = H("div", { class: "cxl-opts" }, f); ctl.hidden = false;
        const C = { value: value == null ? opts[0][0] : value }, bs = opts.map(o => H("button", { type: "button", text: o[1], onclick: () => C.set(o[0]) }, r));
        const paint = () => bs.forEach((b, i) => b.setAttribute("aria-pressed", opts[i][0] === C.value ? "true" : "false"));
        C.set = (v, quiet) => { C.value = v; paint(); if (!quiet) fn(v); }; paint(); return C;
      };
      L.steps = o => {
        const r = H("div", { class: "cxl-row" }, ctl); ctl.hidden = false; let timer = null, over = false;
        const nx = CX.btn(o.next || "Next step", () => { halt(); one(); }, r, "main"), rn = CX.btn(o.run || "Run to the end", () => timer ? halt() : run(), r), ag = CX.btn(o.again || "Start again", () => T.reset(), r);
        const show = () => { nx.disabled = rn.disabled = over; rn.textContent = timer ? "Pause" : o.run || "Run to the end"; };
        const one = () => { if (over) return false; if (o.step() === false) over = true; show(); LX.emit("layout"); return !over; };
        const halt = () => { clearInterval(timer); timer = null; show(); };
        const run = () => { if (LX.reduced()) { for (let i = 0; i < 2000 && one(); i++); return; } timer = setInterval(() => { if (!one()) halt(); }, o.every || 450); show(); };
        const T = { step: one, reset: () => { halt(); over = false; o.reset(); show(); LX.emit("layout"); }, end: () => { halt(); for (let i = 0; i < 2000 && one(); i++); }, get over() { return over; }, finish: () => { over = true; halt(); } };
        T.next = nx; T.again = ag; show(); return T;
      };
      L.table = (h, spec) => CX.table(h || L.stage, spec);
      L.goals = list => {
        tasks.hidden = false; H("h4", { text: "Try this" }, tasks); const ol = H("ol", { class: "cxl-goals" }, tasks);
        list.forEach(([k, t]) => { const li = lis[k] = H("li", null, ol); H("span", { html: t }, li); H("i", { class: "lx-sr" }, li); mark(k); });
      };
      const mark = k => { const li = lis[k]; if (!li) return; li.classList.toggle("won", !!won[k]); li.querySelector("i").textContent = won[k] ? " (done)" : ""; };
      let live = false;   // tasks count only after the reader has done something
      L.win = k => { if (won[k] || !live) return; Object.assign(won, LX.store.get(key, {})); won[k] = 1; LX.store.set(key, won); Object.keys(lis).forEach(mark); };   // another tab may have added its own
      ["pointerdown", "keydown"].forEach(t => host.addEventListener(t, () => { live = true; }, true));
      L.demo = fn => LX.demo(root, st => { live = true; return fn(st) ? { view: st } : null; });
      init(L, data);
    });
  };

  // ---------------------------------------------------------------- the plane
  CX.Plane = function (host, o) {
    const el = H("div", { class: "pl" }, host), svg = S("svg", { role: "img", "aria-label": o.aria || "" }, el);
    const P = { el, svg, x: o.x.slice(), y: o.y.slice() };
    let W = 0, HT = 0, m = {}, g = null, clip = null, dragger = null;
    const cid = LX.uid("plc"), box = () => ({ x: P.x, y: P.y });
    P.px = v => m.l + (v - P.x[0]) / (P.x[1] - P.x[0]) * (W - m.l - m.r);
    P.py = v => HT - m.b - (v - P.y[0]) / (P.y[1] - P.y[0]) * (HT - m.t - m.b);
    const pt = p => P.px(p[0]).toFixed(1) + " " + P.py(p[1]).toFixed(1), path = (pts, z) => pts.length ? "M" + pts.map(pt).join("L") + (z ? "Z" : "") : "";
    const put = (d, cls, extra) => { if (d) return S("path", Object.assign({ d, class: cls }, extra || {}), clip); };
    P.poly = (pts, cls) => put(path(pts, true), "fl " + (cls || "cx"));
    P.line = (pts, cls) => put(path(pts), "ln " + (cls || "ink"));
    P.half = (rows, cls) => { const q = polygon(rows, box()); if (q.length > 2) P.poly(q, cls); return q; };
    P.wall = (a, b, c, cls) => { const q = chord(a, b, c, box()); if (q.length === 2) P.line(q, cls); return q; };
    P.fn = (f, cls, n) => { const N = n || 160; let d = "", up = true; for (let i = 0; i <= N; i++) { const x = P.x[0] + (P.x[1] - P.x[0]) * i / N, y = f(x); if (y == null || !isFinite(y)) { up = true; continue; } const Y = Math.max(-2 * HT, Math.min(3 * HT, P.py(y))); d += (up ? "M" : "L") + P.px(x).toFixed(1) + " " + Y.toFixed(1); up = false; } return put(d, "ln " + (cls || "ink")); };
    P.region = (f, cls, n) => put(cellsOf(f, box(), n || 72, 0, true).map(q => path(q, true)).join(""), "fl " + (cls || "cx"));
    P.contour = (f, levels, cls, n) => levels.forEach(l => put(cellsOf(f, box(), n || 72, l, false).map(q => path(q)).join(""), "ln " + (cls || "soft thin")));
    P.text = (x, y, t, a) => { a = a || {}; const X = P.px(x) + (a.dx || 0), Y = P.py(y) + (a.dy || 0), e = S("text", { x: X, y: Y, "text-anchor": a.anchor || "start", class: "tx " + (a.cls || "ink") }, g); if (a.rot) e.setAttribute("transform", "rotate(" + a.rot + " " + X + " " + Y + ")"); e.textContent = t; return e; };
    P.dot = (x, y, a) => { a = a || {}; const c = S("circle", { cx: P.px(x), cy: P.py(y), r: a.r || 6, class: "dt " + (a.cls || "ink") }, g); if (a.label) P.text(x, y, a.label, { dx: a.dx == null ? 11 : a.dx, dy: a.dy == null ? 5 : a.dy, anchor: a.anchor, cls: a.lcls || "ink" }); return c; };
    P.arrow = (from, v, cls) => {
      const x0 = P.px(from[0]), y0 = P.py(from[1]), x1 = P.px(from[0] + v[0]), y1 = P.py(from[1] + v[1]), L = Math.hypot(x1 - x0, y1 - y0); if (L < 3) return;
      const u = [(x1 - x0) / L, (y1 - y0) / L], h = Math.min(11, L * 0.6), a = S("g", { class: "ar " + (cls || "ink") }, g);
      S("path", { d: "M" + x0 + " " + y0 + "L" + (x1 - u[0] * h) + " " + (y1 - u[1] * h), class: "ln" }, a);
      S("path", { d: "M" + x1 + " " + y1 + "L" + (x1 - u[0] * h - u[1] * h * 0.5) + " " + (y1 - u[1] * h + u[0] * h * 0.5) + "L" + (x1 - u[0] * h + u[1] * h * 0.5) + " " + (y1 - u[1] * h - u[0] * h * 0.5) + "Z", class: "hd" }, a);
    };
    P.drag = d => {
      dragger = d; svg.setAttribute("role", "application"); svg.setAttribute("tabindex", "0"); el.classList.add("can-drag");
      const at = e => { const r = svg.getBoundingClientRect(), X = (e.clientX - r.left) / r.width * W, Y = (e.clientY - r.top) / r.height * HT; return [P.x[0] + (X - m.l) / (W - m.l - m.r) * (P.x[1] - P.x[0]), P.y[0] + (HT - m.b - Y) / (HT - m.t - m.b) * (P.y[1] - P.y[0])]; };
      const to = (p, key) => d.set(LX.clamp(p[0], P.x[0], P.x[1]), LX.clamp(p[1], P.y[0], P.y[1]), !!key);
      let on = false;
      svg.addEventListener("pointerdown", e => { on = true; svg.setPointerCapture(e.pointerId); to(at(e)); svg.focus({ preventScroll: true }); e.preventDefault(); });
      svg.addEventListener("pointermove", e => { if (on) to(at(e)); });
      ["pointerup", "pointercancel"].forEach(t => svg.addEventListener(t, () => { on = false; }));
      svg.addEventListener("keydown", e => {
        const v = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key]; if (!v) return;
        const s = [].concat(d.step || (P.x[1] - P.x[0]) / 50), k = e.shiftKey ? 0.2 : 1, p = d.at().slice(); e.preventDefault(); e.stopPropagation();
        [0, 1].forEach(i => { if (!v[i]) return; const h = (s[i] == null ? s[0] : s[i]) * k; p[i] = +(Math.round((p[i] + v[i] * h) / h) * h).toPrecision(12); });   // on a grid of steps, so that round numbers can be reached
        to(p, true);
      });
    };
    P.aria = t => svg.setAttribute("aria-label", t);
    P.render = () => {
      const w = el.clientWidth; if (!w) return P;
      W = w; const small = W < 480;
      const tick = (r, n) => { const s = CX.axis(r[0], r[1], n).step, t = []; for (let v = Math.ceil(r[0] / s - 1e-9) * s; v <= r[1] + 1e-9 * s; v += s) t.push(+v.toPrecision(12)); return t; };
      const tx = o.ticks === false ? [] : tick(P.x, small ? 4 : 6), ty = o.ticks === false ? [] : tick(P.y, small ? 4 : 6);
      const fx = CX.axisFmt(tx), fy = CX.axisFmt(ty), wide = 7.7 * Math.max(0, ...ty.map(v => fy(v).length));   // the longest number on the vertical axis, in pixels
      m = Object.assign({ l: Math.max(o.ylabel ? 58 : 44, Math.ceil(wide + (o.ylabel ? 32 : 12))), r: 14, t: 12, b: o.xlabel ? 46 : 28 }, o.margin || {});
      HT = Math.round(o.equal ? m.t + m.b + (W - m.l - m.r) * (P.y[1] - P.y[0]) / (P.x[1] - P.x[0]) : Math.min(o.max || 560, W * (o.ratio || 0.85)));
      if (o.equal && HT > (o.max || 620)) { const s = ((o.max || 620) - m.t - m.b) * (P.x[1] - P.x[0]) / (P.y[1] - P.y[0]); m.r = W - m.l - s; HT = o.max || 620; }
      svg.setAttribute("viewBox", "0 0 " + W + " " + HT); svg.setAttribute("width", W); svg.setAttribute("height", HT); svg.innerHTML = "";
      const defs = S("clipPath", { id: cid }, S("defs", null, svg)); S("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: HT - m.t - m.b }, defs);
      S("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: HT - m.t - m.b, class: "bg" }, svg);
      const ax = S("g", { class: "ax", "aria-hidden": "true" }, svg);
      tx.forEach(v => {
        const t = S("text", { x: P.px(v), y: HT - m.b + 17, "text-anchor": "middle" }, ax); t.textContent = fx(v);
        const over = t.getComputedTextLength ? P.px(v) + t.getComputedTextLength() / 2 + 1 - W : 0; if (over > 0) t.setAttribute("x", P.px(v) - over);   // the last number stays inside
      });
      ty.forEach(v => { S("text", { x: m.l - 8, y: P.py(v) + 4, "text-anchor": "end" }, ax).textContent = fy(v); });
      if (o.xlabel) S("text", { x: W - m.r, y: HT - 6, "text-anchor": "end", class: "al" }, ax).textContent = o.xlabel;
      if (o.ylabel) { const t = S("text", { x: 13, y: m.t, "text-anchor": "end", class: "al", transform: "rotate(-90 13 " + m.t + ")" }, ax); t.textContent = o.ylabel; }
      clip = S("g", { "clip-path": "url(#" + cid + ")" }, svg); g = S("g", null, svg);
      P.small = small; P.w = W; P.h = HT; if (o.draw) o.draw(P);
      return P;
    };
    LX.on("layout", () => { if (el.clientWidth && el.clientWidth !== W) P.render(); });
    if (window.ResizeObserver) new ResizeObserver(() => { if (el.clientWidth && Math.abs(el.clientWidth - W) > 1) P.render(); }).observe(el);
    return P;
  };
})();
