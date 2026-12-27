/* 01-draw-the-matrix.js — the lab of the first session: the nonzero entries of a small Meridia model as a picture.
   Two regions with three plants each, one link, a cap on CO2 and a few periods; the pattern is that of
   meridia.whole(meridia.mini(regions=2, weeks=2, step=84), cap=...), which the page's number check compares entry by entry.
   The reader sorts the rows and columns, then takes groups out: a fixed column has become a number, a priced row has moved into the
   cost. What is left falls into independent parts: rows that share a column, directly or through other rows. Each part gets a color.
   Pure model (Node: _tests/courses/test_c2-01-draw-the-matrix.js): matrix, parts, kindOf, ORDERS, GROUPS. */
(function () {
  "use strict";
  const REGIONS = ["Capital", "Plains"], TECHS = ["gas", "wind", "solar"];
  const PLANTS = REGIONS.flatMap((_, r) => TECHS.map((_, g) => ({ r, g })));
  // rows, columns and the positions [row, column] of the nonzero entries, for T periods, in the order of meridia.whole
  function matrix(T) {
    const rows = [], cols = [], nz = [], add = (list, o) => list.push(o) - 1, gas = [];
    const build = PLANTS.map((p, i) => add(cols, { kind: "capacity", r: p.r, p: i })), link = add(cols, { kind: "linkcap" });
    for (let t = 0; t < T; t++) {
      const out = PLANTS.map((p, i) => add(cols, { kind: "output", r: p.r, p: i, t })), un = REGIONS.map((_, r) => add(cols, { kind: "unserved", r, t }));
      const flow = [0, 1].map(d => add(cols, { kind: "flow", d, t }));
      REGIONS.forEach((_, r) => { const i = add(rows, { kind: "balance", r, t }); PLANTS.forEach((p, k) => { if (p.r === r) nz.push([i, out[k]]); }); nz.push([i, un[r]], [i, flow[0]], [i, flow[1]]); });
      PLANTS.forEach((p, k) => { nz.push([add(rows, { kind: "limit", r: p.r, p: k, t }), build[k]], [rows.length - 1, out[k]]); if (p.g === 0) gas.push(out[k]); });
      [0, 1].forEach(d => nz.push([add(rows, { kind: "linklimit", d, t }), link], [rows.length - 1, flow[d]]));
    }
    const cap = add(rows, { kind: "cap" }); gas.forEach(j => nz.push([cap, j]));
    return { T, rows, cols, nz };
  }
  // the groups that can be taken out: variables are fixed, constraints are priced
  const GROUPS = { K: "capacity", X: "linkcap", F: "flow", E: "cap", B: "balance" };
  // the independent parts of what is left: their number, and the part of every row and column (-1: taken out, or without an entry)
  function parts(M, off) {
    const out = new Set(Object.keys(GROUPS).filter(g => off[g]).map(g => GROUPS[g])), n = M.rows.length, up = M.rows.concat(M.cols).map((_, i) => i);
    const find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
    const live = M.nz.filter(([i, j]) => !out.has(M.rows[i].kind) && !out.has(M.cols[j].kind)), row = M.rows.map(() => -1), col = M.cols.map(() => -1), size = [], name = new Map();
    live.forEach(([i, j]) => { up[find(i)] = find(n + j); });
    live.forEach(([i, j]) => {
      const f = find(i); if (!name.has(f)) { name.set(f, size.length); size.push([0, 0]); }
      const k = name.get(f); if (row[i] < 0) { row[i] = k; size[k][0]++; } if (col[j] < 0) { col[j] = k; size[k][1]++; }
    });
    return { n: size.length, row, col, size, out, live: live.length };
  }
  // what the parts are: "one" part; one for each "period", "region", or "both" (a region in a period); a part for each of the "plants" (and pieces of
  // the link), or for each plant in each period ("outputs"); "mixed" is everything else
  function kindOf(M, P) {
    const s = P.size.map(() => ({ t: new Set(), r: new Set(), p: new Set() }));
    [[M.rows, P.row], [M.cols, P.col]].forEach(([list, of]) => list.forEach((o, i) => { if (of[i] >= 0) ["t", "r", "p"].forEach(k => { if (o[k] != null) s[of[i]][k].add(o[k]); }); }));
    const one = k => s.every(x => x[k].size === 1), plants = s.filter(x => x.p.size);
    if (P.n < 2) return "one";
    if (one("t") && P.n === M.T) return "period";
    if (one("r") && P.n === REGIONS.length) return "region";
    if (one("t") && one("r") && P.n === M.T * REGIONS.length) return "both";
    if (plants.every(x => x.p.size === 1)) return plants.length === PLANTS.length ? "plants" : "outputs";
    return "mixed";
  }
  // the four orders: for each row and column the group in which it stands, and the names of the groups
  const PNAME = i => TECHS[i % 3], TYPE = ["capacity", "linkcap", "output", "unserved", "flow"], RTYPE = ["balance", "limit", "linklimit", "cap"];
  const ORDERS = {
    type: { col: o => [Math.max(0, TYPE.indexOf(o.kind) - 1), TYPE.indexOf(o.kind), o.p || 0, o.r || 0, o.d || 0, o.t || 0], row: o => [RTYPE.indexOf(o.kind), o.p || 0, o.r || 0, o.d || 0, o.t || 0], cols: ["capacity", "output", "unserved", "flow"], rows: ["balance", "limit", "link", "cap"] },
    period: { col: o => [o.t == null ? 0 : 1 + o.t], row: o => [o.t == null ? 1e6 : o.t], cols: T => ["capacity"].concat(Array.from({ length: T }, (_, t) => "period " + (t + 1))), rows: T => Array.from({ length: T }, (_, t) => "period " + (t + 1)).concat("cap") },
    region: { col: o => [o.r == null ? 0 : 1 + o.r, TYPE.indexOf(o.kind), o.p || 0, o.d || 0, o.t || 0], row: o => [o.r != null ? o.r : o.kind === "cap" ? 3 : 2, RTYPE.indexOf(o.kind), o.p || 0, o.d || 0, o.t || 0], cols: ["link"].concat(REGIONS), rows: REGIONS.concat("link", "cap") },
    plant: { col: o => [o.p != null ? o.p : o.kind === "unserved" ? 7 : 6, TYPE.indexOf(o.kind), o.r || 0, o.d || 0, o.t || 0], row: o => [o.p != null ? o.p : o.kind === "linklimit" ? 6 : o.kind === "balance" ? 7 : 8, o.r || 0, o.d || 0, o.t || 0], cols: PLANTS.map((_, i) => PNAME(i)).concat("link", "unserved"), rows: PLANTS.map((_, i) => PNAME(i)).concat("link", "balance", "cap") }
  };
  // positions after sorting: at[i] is the place of row (or column) i; spans are the groups [name, from, to]
  function sorted(list, key, names) {
    const k = list.map(key), idx = list.map((_, i) => i).sort((a, b) => { for (let q = 0; q < k[a].length; q++) if (k[a][q] !== k[b][q]) return k[a][q] - k[b][q]; return a - b; });
    const at = []; idx.forEach((i, pos) => { at[i] = pos; });
    const spans = []; idx.forEach((i, pos) => { const g = k[i][0]; if (!spans.length || spans[spans.length - 1].g !== g) spans.push({ g, from: pos }); spans[spans.length - 1].to = pos + 1; });
    spans.forEach((s, i) => { s.name = names[i]; });
    return { at, idx, spans };
  }
  function arrange(M, order) {
    const o = ORDERS[order], of = v => typeof v === "function" ? v(M.T) : v;
    return { row: sorted(M.rows, o.row, of(o.rows)), col: sorted(M.cols, o.col, of(o.cols)) };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { matrix, parts, kindOf, arrange, GROUPS, ORDERS, PLANTS };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, TONE = ["s1", "s3", "s5", "s2", "s4"], WORD = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];
  const word = n => WORD[n] || String(n), Word = n => word(n)[0].toUpperCase() + word(n).slice(1);
  CX.lab("c2-01-draw-the-matrix", function (L) {
    const o = { T: 4, order: "type", off: {} }, margin = { l: 66, r: 6, t: 26, b: 6 }; let M, P, A;
    const groupOf = kind => Object.keys(GROUPS).find(g => GROUPS[g] === kind);
    const plane = CX.Plane(L.stage, {
      x: [0, 1], y: [0, 1], equal: true, ticks: false, max: 640, margin,
      draw(Q) {
        const R = M.rows.length, C = M.cols.length, box = (a, b, c, d, cls) => Q.poly([[a, R - b], [c, R - b], [c, R - d], [a, R - d]], cls);      // columns a to c, rows b to d from the top
        // a part whose rows and columns stand together is shaded as a block
        if (P.n > 1) P.size.forEach((s, k) => {
          const ext = (of, at) => { let a = 1e9, b = -1; of.forEach((q, i) => { if (q === k) { a = Math.min(a, at[i]); b = Math.max(b, at[i]); } }); return [a, b + 1]; }, r = ext(P.row, A.row.at), c = ext(P.col, A.col.at);
          if (r[1] - r[0] === s[0] && c[1] - c[0] === s[1]) box(c[0], r[0], c[1], r[1], TONE[k % 5]);
        });
        M.cols.forEach((v, j) => { if (P.out.has(v.kind)) box(A.col.at[j], 0, A.col.at[j] + 1, R, "soft"); });
        M.rows.forEach((v, i) => { if (P.out.has(v.kind)) box(0, A.row.at[i], C, A.row.at[i] + 1, "soft"); });
        A.col.spans.slice(1).forEach(s => Q.line([[s.from, 0], [s.from, R]], "soft thin")); A.row.spans.slice(1).forEach(s => Q.line([[0, R - s.from], [C, R - s.from]], "soft thin"));
        M.nz.forEach(([i, j]) => {
          const x = A.col.at[j], y = A.row.at[i], gone = P.out.has(M.rows[i].kind) || P.out.has(M.cols[j].kind);
          box(x + 0.12, y + 0.12, x + 0.88, y + 0.88, gone ? "soft" : (P.n > 1 ? TONE[P.row[i] % 5] : "ink") + " solid");
        });
        // names of the groups; a period that does not fit keeps its number, and on a phone the plants are named at the rows only
        const px = 7.4 * (Q.small ? 0.86 : 1), text = (x, y, s, a) => { const e = Q.text(x, y, s, a); if (Q.small) e.style.fontSize = "12px"; };
        let next = Q.px(C) + margin.r + 6;                                                                       // from the right: a name ends 6 px before the next one starts
        A.col.spans.map((s, i) => [s, i]).reverse().forEach(([s, i]) => {
          if (Q.small && o.order === "plant" && i < PLANTS.length) return;
          const w = Q.px(s.to) - Q.px(s.from), n = px * s.name.length <= w + 4 || !/\d$/.test(s.name) ? s.name : s.name.split(" ")[1], len = px * n.length;
          const shift = i ? Math.min(0, next - 6 - len / 2 - Q.px(s.from) - w / 2) : 0; next = Q.px(s.from) + w / 2 + shift - len / 2;
          text(i ? (s.from + s.to) / 2 : s.to, R, n, { dx: i ? shift : len < w ? -w / 2 : -2, dy: -8, anchor: i || len < w ? "middle" : "end" });
        });
        A.row.spans.forEach(s => text(0, R - (s.from + s.to) / 2, s.name, { dx: -7, dy: 5, anchor: "end" }));
      }
    });
    // a click on a column or a row takes its group out or puts it back; a click on a name does the same
    const under = e => {
      const r = plane.svg.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * plane.w, y = (e.clientY - r.top) / r.height * plane.h;
      const c = Math.floor((x - plane.px(0)) / (plane.px(1) - plane.px(0))), i = Math.floor((y - plane.py(M.rows.length)) / (plane.py(0) - plane.py(1)));
      return (M.cols[A.col.idx[c]] && groupOf(M.cols[A.col.idx[c]].kind)) || (M.rows[A.row.idx[i]] && groupOf(M.rows[A.row.idx[i]].kind));
    };
    plane.svg.addEventListener("click", e => { const g = under(e); if (g) { o.off[g] = !o.off[g]; box[g].set(o.off[g], true); paint(); } });
    plane.svg.addEventListener("pointermove", e => { plane.svg.style.cursor = under(e) ? "pointer" : ""; });

    L.reads({ size: "Rows and columns", out: "Taken out", n: "Independent parts", each: "Largest part" });
    function say(kind) {
      const off = Object.keys(GROUPS).filter(g => o.off[g]).join(""), n = P.n;
      if (!off) return [{ type: "The order in which a model is written: all balances, then all limits. No blocks are visible.",
        period: "One block for each period stands on the diagonal. The capacities on the left and the cap at the bottom stand outside.",
        region: "One block for each region stands on the diagonal. The link with its flows on the left and the cap at the bottom stand outside.",
        plant: "Each plant has a block of its own, and so has the link. All balances and the cap stand below them." }[o.order]];
      const some = Word(n) + " parts";
      if (kind === "one") return [o.off.E ? "Still one part. " + (o.off.K ? "The capacity of the link appears" : o.off.X ? "The plant capacities appear" : "The capacities appear") + " in the limits of every period." : "Still one part. The cap contains the gas output of both regions in every period."];
      if (kind === "period") return [some + ", one for each period. With the capacities fixed and the cap priced, no period depends on another.", "ok"];
      if (kind === "region") return [some + ", one for each region. This border has " + (2 * o.T + 1) + " columns, and every further period adds two.", "ok"];
      if (kind === "both") return [some + ": with the flows fixed too, each period falls into its two regions.", "ok"];
      if (kind === "plants") return [some + (n === 6 ? ", one for each plant" : n === 7 ? ": six plants and the link" : ": six plants, and each flow in each period") + ". With given prices of energy and CO\u2082, each plant can be planned alone.", "ok"];
      if (kind === "outputs") return [some + ". With the capacities fixed as well, each plant decides in each period by itself.", "ok"];
      if (o.off.B) return [some + ". The cap still ties the two gas plants in all periods."];
      if (!o.off.E) return ["The capacity of the link stands alone. The rest is still one part, tied by the cap."];
      return [some + ": " + (o.off.K ? "each region in each period" : "the two regions") + ", and the capacity of the link by itself."];
    }
    function paint() {
      M = matrix(o.T); P = parts(M, o.off); A = arrange(M, o.order); plane.x = [0, M.cols.length]; plane.y = [0, M.rows.length];
      const kind = kindOf(M, P), off = Object.keys(GROUPS).filter(g => o.off[g]).join(""), cnt = (l, one) => { const c = l.filter(v => P.out.has(v.kind)).length; return c + " " + one + (c === 1 ? "" : "s"); };
      const big = P.size.reduce((a, b) => a[0] * a[1] >= b[0] * b[1] ? a : b, [0, 0]);
      L.read("size", M.rows.length + " \u00d7 " + M.cols.length); L.read("out", cnt(M.cols, "column") + ", " + cnt(M.rows, "row")); L.read("n", P.n); L.read("each", big.join(" \u00d7 "));
      const [t, tone] = say(kind); L.say(t, tone);
      if (off === "KXE") L.win("time"); if (off === "XFE") L.win("space"); if (off === "EB") L.win("price");
      margin.l = L.stage.clientWidth < 480 ? 56 : 66;
      plane.aria("Matrix with " + M.rows.length + " rows and " + M.cols.length + " columns, sorted by " + o.order + ". " + Word(P.n) + " independent part" + (P.n === 1 ? "." : "s."));
      plane.render();
    }
    const order = L.choice("Sort rows and columns by", [["type", "type"], ["period", "period"], ["region", "region"], ["plant", "plant"]], v => { o.order = v; paint(); }, o.order);
    const box = {}; [["K", "Fix the plant capacities"], ["X", "Fix the capacity of the link"], ["F", "Fix the flows"], ["E", "Price the cap"], ["B", "Price the balances"]].forEach(([g, t]) => { box[g] = L.check(t, v => { o.off[g] = v; paint(); }); });
    const periods = L.slider({ label: "Periods", min: 2, max: 8, step: 1, value: o.T, fmt: v => String(v), onChange: v => { o.T = v; paint(); } });
    L.goals([["time", "Separate the periods. Take out as few columns and rows as you can."],
      ["space", "Separate the two regions instead. Which of the two borders grows with the number of periods?"],
      ["price", "Fix no variable. Separate every plant from the others with prices alone."]]);
    paint();
    L.demo(st => {
      const put = (by, off, T) => { o.order = by; o.T = T || 4; o.off = {}; [...off].forEach(g => { o.off[g] = true; }); order.set(by, true); Object.keys(box).forEach(g => box[g].set(!!o.off[g], true)); periods.set(o.T); paint(); return true; };
      if (st === "mid") return put("period", "KXE");
      if (st === "start") return put("type", "");
      if (st === "blocks") return put("period", "");
      if (st === "tied") return put("period", "KX");
      if (st === "scattered") return put("type", "KXE");
      if (st === "region") return put("region", "XFE");
      if (st === "market") return put("plant", "EB");
      if (st === "long") return put("period", "KXE", 8);
    });
  });
})();
