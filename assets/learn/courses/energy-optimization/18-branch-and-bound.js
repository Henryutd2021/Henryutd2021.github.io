/* 18-branch-and-bound.js — the two labs of the session on branch and bound. Both draw the search as a tree that grows upward: the height of a
   node is the value of its relaxation, a line marks the incumbent, a second one the best bound, and the tinted band between them is the gap.
   "c1-18-branch-and-bound": three units, eight combinations. The reader marks an open node, splits it by a unit, or closes it and names the rule.
   "c1-18-order": five units, 32 combinations. The rules close nodes by themselves; the reader chooses which open node is split next.
   Pure model (Node: _tests/courses/test_c1-18-branch-and-bound.js): THREE, FIVE, relax, Search, whole, fractional, halving, turns. */
(function () {
  "use strict";
  // load and capacities in MW, cost when on in $, running cost in $/MWh; axis: the bounds that the picture shows to scale
  const THREE = { D: 130, cap: [100, 80, 50], on: [500, 300, 100], c: [20, 30, 45], axis: [3440, 4040] };
  const FIVE = { D: 150, cap: [100, 80, 50, 60, 140], on: [500, 300, 100, 300, 700], c: [20, 30, 45, 24, 22], axis: [3800, 4440] };
  const EPS = 1e-7, broken = x => Math.abs(x - Math.round(x)) > EPS;
  // the relaxation of a node: fix[i] is 0, 1 or null. A megawatt-hour costs c + on / cap from a free unit and c from a unit that is on
  function relax(S, fix) {
    const u = fix.map(f => f || 0); let left = S.D, z = 0;
    fix.forEach((f, i) => { if (f === 1) z += S.on[i]; });
    S.c.map((c, i) => ({ i, c: fix[i] === 1 ? c : c + S.on[i] / S.cap[i] })).filter(x => fix[x.i] !== 0).sort((a, b) => a.c - b.c)
      .forEach(x => { const p = Math.min(left, S.cap[x.i]); left -= p; z += p * x.c; if (fix[x.i] === null) u[x.i] = p / S.cap[x.i]; });
    return left > EPS ? { z: Infinity, u: null } : { z, u };
  }
  const whole = n => !!n.u && !n.u.some(broken), fractional = n => (n.u ? n.u.findIndex(broken) : -1);
  function Search(S) {
    const T = { S, nodes: [], best: null, first: null, waste: 0 };
    const add = (fix, up, side) => { const n = Object.assign({ fix, up, side, state: "open", by: null, kids: null }, relax(S, fix)); T.nodes.push(n); return n; };
    T.open = () => T.nodes.filter(n => n.state === "open");
    // the first rule that closes a node; null if the node has to be split
    T.rule = n => (n.z === Infinity ? "a" : T.best && n.z >= T.best.z - EPS ? "b" : whole(n) ? "c" : null);
    T.close = (n, r) => {
      if (r === "c" && (!T.best || n.z < T.best.z - EPS)) { T.best = n; if (!T.first) T.first = T.nodes.length; }
      n.state = "closed"; n.by = r;
    };
    T.split = (n, j) => {
      if (T.rule(n)) T.waste++;
      n.state = "split"; n.by = j; n.kids = [0, 1].map(v => { const f = n.fix.slice(); f[j] = v; return add(f, n, v); });
    };
    // close whatever a rule closes; plans first, so that the bounds are compared with the new incumbent
    T.sweep = () => ["a", "c", "b"].reduce((done, r) => { T.open().forEach(n => { if (T.rule(n) === r) { T.close(n, r); done.push(n); } }); return done; }, []);
    T.low = () => Math.min(T.best ? T.best.z : Infinity, ...T.open().map(n => n.z));
    T.gap = () => (T.best ? (T.best.z - T.low()) / Math.abs(T.best.z) : null);
    T.settled = () => T.nodes.reduce((s, n) => s + (n.state === "closed" ? 2 ** n.fix.filter(f => f === null).length : 0), 0);
    add(S.c.map(() => null), null, null);
    return T;
  }
  const path = n => (n.up ? path(n.up).concat([n]) : []);
  // the place of a node from left to right, between 0 and 1. Three units: half of the parent's interval. Five units: the turn in the whole tree
  const halving = n => path(n).reduce((x, k, i) => x + (k.side ? 1 : -1) / 2 ** (i + 2), 0.5);
  function turns(S) {
    const seq = [], key = f => f.map(v => (v === null ? "." : v)).join("");
    (function walk(fix) {
      const j = fractional(relax(S, fix)), kid = v => { const f = fix.slice(); f[j] = v; walk(f); };
      if (j >= 0) kid(0); seq.push(key(fix)); if (j >= 0) kid(1);
    })(S.c.map(() => null));
    return n => (seq.indexOf(key(n.fix)) + 0.5) / seq.length;
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { THREE, FIVE, relax, Search, whole, fractional, halving, turns };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, LX = window.LX, phone = L => L.stage.clientWidth < 480;
  const digits = z => z.toLocaleString("en-US", { minimumFractionDigits: z % 1 ? 2 : 0, maximumFractionDigits: 2 }), $ = z => "$" + digits(z), num = x => String(+x.toFixed(3));
  const unit = j => "U" + (j + 1), u = j => "<i>u</i><sub>" + (j + 1) + "</sub>", side = v => (v ? "on" : "off"), cap = s => s.charAt(0).toUpperCase() + s.slice(1);
  const name = n => path(n).map(k => unit(k.up.by) + " " + side(k.side)).join(", ") || "the root";
  const units = n => n.u.map((x, i) => (x > 0.5 ? unit(i) : "")).filter(Boolean).join(" and ");

  // ---------------------------------------------------------------- the tree; V.T is the search, V.mark the marked node, V.pick() is called after a new one was marked
  function Tree(L, S, place) {
    const V = { T: Search(S) }; V.mark = V.T.nodes[0];
    const [lo, hi] = S.axis, over = hi + 0.05 * (hi - lo), Y = z => (z > hi ? over : z), at = n => [place(n), Y(n.z)];
    V.plane = CX.Plane(L.stage, {
      x: [0, 1], y: [lo, hi + 0.09 * (hi - lo)], ticks: false, ylabel: "Bound, $", xlabel: "Each split: off to the left, on to the right",
      get margin() { return { l: 72, r: phone(L) ? 6 : 86, t: 10, b: 34 }; }, get ratio() { return phone(L) ? 1.12 : 0.76; },
      draw(P) {
        const T = V.T, low = T.low(), best = T.best ? T.best.z : null;
        for (let v = Math.ceil(lo / 100) * 100; v <= hi; v += 100) P.text(0, v, CX.fmt(v), { dx: -8, dy: 5, anchor: "end", cls: "soft" });
        P.text(0, over, "more", { dx: -8, dy: 5, anchor: "end", cls: "soft" });
        if (best !== null && low < best - EPS) P.poly([[0, Y(low)], [1, Y(low)], [1, Y(best)], [0, Y(best)]], "cx faint");
        P.line([[0, Y(low)], [1, Y(low)]], "cx"); if (best !== null) P.line([[0, Y(best)], [1, Y(best)]], "ink");
        if (!phone(L)) {
          const near = best !== null && Math.abs(P.py(Y(best)) - P.py(Y(low))) < 18, done = near && low > best - EPS;
          P.text(1, Y(low), done ? "optimum" : "best bound", { dx: 7, dy: near && !done ? 14 : 5, cls: done ? "ink" : "cx" }); if (best !== null && !done) P.text(1, Y(best), "incumbent", { dx: 7, dy: near ? -3 : 5 });
        }
        T.nodes.forEach(n => { if (n.kids) n.kids.forEach(k => P.line([at(n), at(k)], "soft")); });
        const px = n => [P.px(at(n)[0]), P.py(at(n)[1])], full = T.nodes.map(n => { const [x, y] = px(n), r = n === V.mark ? 16 : 9; return [x - r, y - r, x + r, y + r]; });
        T.nodes.forEach(n => {
          const [x, y] = at(n), [X, Z] = px(n); if (n === V.mark) P.dot(x, y, { r: 15, cls: "soft ring" });
          if (n.state === "open") P.dot(x, y, { r: 8, cls: "cx ring" }); else if (n.state === "split") P.dot(x, y, { r: 5, cls: "cx" }); else if (n.by === "c") P.dot(x, y, { r: 8, cls: "ink" });
          else LX.S("path", { d: "M" + (X - 6) + " " + (Z - 6) + "l12 12m0 -12l-12 12", class: "ln ink" }, P.svg);
        });
        // a label stands at the first of nine places around its node that no line, edge, node or other label crosses, or not at all; `lax`: an edge may cross it
        const level = [low].concat(best === null ? [] : [best]).map(z => P.py(Y(z))), edges = T.nodes.filter(n => n.up).map(n => [px(n.up), px(n)]);
        const cut = (b, [p, q]) => { for (let k = 0; k <= 60; k++) { const x = p[0] + k / 60 * (q[0] - p[0]), y = p[1] + k / 60 * (q[1] - p[1]); if (x > b[0] && x < b[2] && y > b[1] && y < b[3]) return true; } return false; };
        const label = (n, t, w, cls, lax) => {
          const [X, Z] = px(n), d = n === V.mark ? 19 : 13, o = n.side ? 1 : -1, i = T.nodes.indexOf(n);
          const side = [[o, 0], [-o, 0]], spots = (n.up ? side : []).concat([[0, 1], [0, -1], [0, 2], [o, 1], [-o, 1], [o, -1], [-o, -1]], side).map(([h, v]) => {
            const dx = h * (v ? 9 : d), dy = v > 0 ? d - 4 + 15 * v : v < 0 ? -d : 5, x0 = X + dx - (h < 0 ? w : h ? 0 : w / 2), b = [x0, Z + dy - 12, x0 + w, Z + dy + 3];
            return { dx, dy, anchor: h < 0 ? "end" : h ? "start" : "middle", b, in: x0 > P.px(0) - 2 && b[2] < P.px(1) + (phone(L) ? 6 : 2) && b[1] > 8 && b[3] < P.py(lo) + 4 };
          });
          const room = spots.filter(q => q.in && !full.some((f, k) => k !== i && f[0] < q.b[2] && f[2] > q.b[0] && f[1] < q.b[3] && f[3] > q.b[1]) && !level.some(y => y > q.b[1] && y < q.b[3]));
          const c = room.find(q => !edges.some(e => cut(q.b, e))) || (lax ? room[0] : null);
          if (c) { full.push([c.b[0] - 5, c.b[1], c.b[2] + 5, c.b[3]]); P.text(...at(n), t, { dx: c.dx, dy: c.dy, anchor: c.anchor, cls }); }
        };
        const rank = n => (n === V.mark ? 0 : n === T.best ? 1 : n.state === "open" ? 2 : 3), row = T.nodes.slice().sort((p, q) => rank(p) - rank(q));
        const bound = n => { const t = (n.z === Infinity ? "no plan" : digits(n.z)) + (n.state === "closed" ? " (" + n.by + ")" : ""); label(n, t, (n.z === Infinity ? 6.6 : 7.6) * t.length, rank(n) < 3 ? "ink" : "soft"); };
        row.filter(n => rank(n) < 3).forEach(bound); row.filter(n => n.state === "split").forEach(n => label(n, unit(n.by), 18, "ink", true)); row.filter(n => rank(n) === 3).forEach(bound);
      }
    });
    const go = n => { if (n && n !== V.mark) { V.mark = n; V.pick(); } };
    // a tap marks the nearest node; the arrow keys go to the next node on the left or right, up and down to the next open one
    V.plane.drag({ at: () => at(V.mark), step: [0.01, 1], set(x, y, key) {
      const P = V.plane, [a, b] = at(V.mark);
      if (!key) { const d = n => Math.hypot(P.px(at(n)[0]) - P.px(x), P.py(at(n)[1]) - P.py(y)), n = V.T.nodes.slice().sort((p, q) => d(p) - d(q))[0]; if (d(n) < 40) go(n); return; }
      const all = (Math.abs(x - a) > 1e-9 ? V.T.nodes : V.T.open()).slice().sort((p, q) => at(p)[0] - at(q)[0] || at(p)[1] - at(q)[1]), s = Math.sign(x - a || b - y), k = all.indexOf(V.mark);
      go(k < 0 ? all[s > 0 ? 0 : all.length - 1] : all[(k + s + all.length) % all.length]);
    } });
    V.aria = () => V.plane.aria("Search tree, height is the bound. " + V.T.nodes.map(n => cap(name(n)) + ": " + (n.z === Infinity ? "no plan" : $(n.z)) + ", " + (n.state === "split" ? "split by " + unit(n.by) : n.state === "closed" ? "closed by rule " + n.by : "open") + (n === V.mark ? ", marked" : "") + ".").join(" ") + " Left and right arrow keys mark the next node, up and down the next open one.");
    V.legend = () => { const t = [{ t: "○\u00a0open", cls: "new" }, { t: "●\u00a0split", cls: "new" }, "●\u00a0plan", "×\u00a0closed"]; L.table().set({ rowhead: false, rows: [t] }); };
    V.reads = first => L.reads(Object.assign({ node: "Marked node", z: "Its bound", u: first, best: ["Incumbent", "ink"], low: ["Best bound", "cx"], gap: "Gap", count: "Relaxations solved", done: "Combinations settled" }));
    V.paint = () => {
      const T = V.T, n = V.mark, g = T.gap(), over = !T.open().length;
      L.read("node", cap(name(n))); L.read("z", n.z === Infinity ? "no plan" : $(n.z)); L.read("u", n.u ? n.u.map(num).join(", ") : "none");
      L.read("best", T.best ? $(T.best.z) : "none yet", over ? "ok" : ""); L.read("low", $(T.low()), over ? "ok" : ""); L.read("gap", g === null ? "no plan yet" : (100 * g).toFixed(1) + "%", over ? "ok" : "");
      L.read("count", T.nodes.length); L.read("done", T.settled() + " of " + 2 ** S.c.length); V.plane.render(); V.aria();
    };
    // what the two children of a node say
    V.kids = n => n.kids.map(k => unit(n.by) + " " + side(k.side) + ": " + (k.z === Infinity ? "no plan" : k.z - n.z < EPS ? "still " + $(k.z) : $(k.z))).join(". ") + ".";
    return V;
  }

  // ---------------------------------------------------------------- lab 1: three units, every step by hand
  CX.lab("c1-18-branch-and-bound", function (L) {
    const S = THREE, V = Tree(L, S, halving); V.legend(); V.reads("Values of u₁ to u₃");
    function about(n) {
      const T = V.T, w = 2 ** n.fix.filter(f => f === null).length;
      if (n.state === "split") return [cap(name(n)) + " was split by " + unit(n.by) + ". " + V.kids(n)];
      if (n.state === "closed") return [cap(name(n)) + ": closed by rule (" + n.by + "). " + (w > 1 ? w + " combinations are settled." : "One combination is settled.")];
      if (n.z === Infinity) return [cap(name(n)) + ": the units that are left cannot serve " + S.D + " MW."];
      if (whole(n)) return [cap(name(n)) + ": the solution is integer, a plan for " + $(n.z) + "."];
      return [cap(name(n)) + ": no plan costs less than " + $(n.z) + ". The value " + u(fractional(n)) + " = " + num(n.u[fractional(n)]) + " is not an integer." + (T.nodes.length === 1 ? " Split the node." : "")];
    }
    function paint(said) {
      const n = V.mark, T = V.T, open = n.state === "open"; V.paint(); L.say(...(said || about(n)));
      cut.forEach((b, j) => { b.disabled = !open || n.fix[j] !== null; }); shut.forEach(b => { b.disabled = !open; });
      if (!T.open().length) { if (T.nodes.length === 3) L.win("three"); if (T.nodes.length > 8 && !T.waste) L.win("large"); }
    }
    function split(j) {
      const T = V.T, n = V.mark, r = T.rule(n), was = n.u && !broken(n.u[j]) ? Math.round(n.u[j]) : null; T.split(n, j);
      if (!r && was !== null) L.win("repeat");
      paint([(r ? "Rule (" + r + ") closes this node, so the split was not needed. " : "") + V.kids(n) + (!r && was !== null ? " " + cap(u(j)) + " was " + was + " already, so one child repeats the bound." : !r ? " Mark one of them." : ""), r ? "no" : ""]);
    }
    function close(r) {
      const T = V.T, n = V.mark, old = T.best, right = T.rule(n), money = n.z === Infinity ? "" : $(n.z);
      const ok = r === right || (r === "c" && whole(n));
      if (!ok) return paint([r === "a" ? "The relaxation has a solution, for " + money + ". This node may contain plans." : n.z === Infinity ? "The relaxation has no solution at all. That is rule (a)." :
        r === "c" ? "The value " + u(fractional(n)) + " = " + num(n.u[fractional(n)]) + " is not an integer, so this solution is not a plan." :
          !old ? "No plan is known yet, so there is no cost with which to compare " + money + "." : money + " is less than the " + $(old.z) + " of the incumbent. A cheaper plan may be here.", "no"]);
      T.close(n, r); const N = T.nodes.length;
      if (!T.open().length) return paint(["No node is open. The plan for " + $(T.best.z) + " (" + units(T.best) + ") is optimal, proved after " + N + " relaxations." + (N > 8 ? " The list has 8 cases." : ""), "ok"]);
      paint([r === "a" ? "No plan has " + name(n) + "." : r === "b" ? "Every plan with " + name(n) + " costs at least " + money + ", no less than the incumbent." : T.best === n ? "This plan is the " + (old ? "new " : "first ") + "incumbent. It costs " + money + "." : "This plan costs " + money + ". The incumbent stays.", "ok"]);
    }
    const ctl = L.side.querySelector(".cxl-ctl"); ctl.hidden = false;
    const actions = (label, opts, fn) => { const f = LX.H("fieldset", { class: "cxl-choice" }, ctl); LX.H("legend", { text: label }, f); const r = LX.H("div", { class: "cxl-opts" }, f); return opts.map(o => CX.btn(o[1], () => fn(o[0]), r)); };
    const cut = actions("Split the marked node by", S.c.map((_, j) => [j, unit(j)]), split);
    const shut = actions("Close it, because", [["a", "(a) no plan"], ["b", "(b) its bound"], ["c", "(c) integer"]], close);
    const fresh = () => { V.T = Search(S); V.mark = V.T.nodes[0]; };
    L.button("Start again", () => { fresh(); paint(); });
    L.goals([["three", "Prove the optimum with three relaxations."],
      ["repeat", "Split a node by a unit that is already 0 or 1. What does one of the children tell you?"],
      ["large", "Build a tree with more than eight relaxations without splitting a node that a rule closes."]]);
    V.pick = () => paint(); paint();
    L.demo(st => {
      const run = steps => { fresh(); steps.forEach(([k, what]) => { V.mark = V.T.nodes[k]; if (typeof what === "number") split(what); else close(what); }); return true; };
      const show = k => { V.mark = V.T.nodes[k]; paint(); return true; };
      if (st === "start") { fresh(); paint(); return true; }
      if (st === "mid") return run([[0, 1], [2, "c"]]) && show(1);
      if (st === "wrong") return run([[0, 1], [1, "b"]]);
      if (st === "done") return run([[0, 1], [2, "c"], [1, "b"]]);
      if (st === "repeat") return run([[0, 0]]);
      if (st === "large") return run([[0, 2], [1, 0], [2, 0], [3, "a"], [5, "b"], [4, 1], [6, 1]]);
      if (st === "waste") return run([[0, 1], [2, "c"], [1, 2]]);
    });
  });

  // ---------------------------------------------------------------- lab 2: five units, the order of the nodes
  CX.lab("c1-18-order", function (L) {
    const S = FIVE, V = Tree(L, S, turns(S)), runs = []; V.legend(); V.reads("Values of u₁ to u₅");
    const board = L.table();
    function about(n) {
      if (n.state === "open") return [cap(name(n)) + ": no plan costs less than " + $(n.z) + ". The value " + u(fractional(n)) + " = " + num(n.u[fractional(n)]) + " is not an integer."];
      if (n.state === "split") return [cap(name(n)) + " was split by " + unit(n.by) + ". " + V.kids(n)];
      return [cap(name(n)) + (n.by === "a" ? ": the units that are left cannot serve " + S.D + " MW." : n.by === "b" ? ": no plan costs less than " + $(n.z) + ", so rule (b) closed the node." : ": a plan for " + $(n.z) + ".")];
    }
    function paint(said) {
      const T = V.T, n = V.mark, open = n.state === "open"; V.paint(); L.say(...(said || about(n)));
      cut.disabled = !open; cut.textContent = open ? "Split by " + unit(fractional(n)) : T.open().length ? "Mark an open node" : "Search finished";
      const rows = runs.concat(T.open().length ? [[T.first || "", ""]] : []); board.set({ head: ["Run", "First plan after", "Proof after"], rows: rows.slice(-3).map((r, i) => [String(rows.length - Math.min(3, rows.length) + i + 1)].concat(r.map(v => ({ t: v, nr: true })))) });
    }
    function split() {
      const T = V.T, n = V.mark, old = T.best; T.split(n, fractional(n)); const shut = T.sweep().filter(k => k.by === "b").length, N = T.nodes.length, more = T.open().length;
      if (!more) { runs.push([T.first, N]); if (N === 7) L.win("few"); if (N >= 15) L.win("long"); }
      if (T.first === 5) L.win("early");
      paint(more ? [V.kids(n) + (T.best !== old ? " The " + (old ? "new" : "first") + " incumbent leaves a gap of " + (100 * T.gap()).toFixed(1) + "%." : "") + (shut ? " Rule (b) closes " + (shut === 1 ? "one node." : shut + " nodes.") : "")]
        : ["No node is open. The plan for " + $(T.best.z) + " (" + units(T.best) + ") is optimal, proved after " + N + " relaxations. The first plan came after " + T.first + ".", "ok"]);
    }
    const cut = L.button("Split by U5", split, true), fresh = () => { V.T = Search(S); V.mark = V.T.nodes[0]; };
    L.button("Start again", () => { fresh(); paint(); });
    L.goals([["few", "Always split the node with the lowest bound. When is the proof complete?"],
      ["early", "Find a plan after five relaxations. How large is the gap at that moment?"],
      ["long", "Find an order that needs at least 15 relaxations. Which were not needed?"]]);
    V.pick = () => paint(); paint();
    L.demo(st => {
      const lowest = T => T.open().sort((a, b) => a.z - b.z)[0], newest = T => T.open().slice(-1)[0], off = T => { const o = T.open(), up = o[o.length - 1].up; return o.find(n => n.up === up); };
      const run = (next, stop) => { fresh(); while (V.T.open().length && V.T.nodes.length < (stop || 99)) { V.mark = next(V.T); split(); } return true; };
      if (st === "start") { fresh(); runs.length = 0; paint(); return true; }
      if (st === "mid") { run(newest, 5); V.mark = V.T.open()[0]; paint(); return true; }
      if (st === "few") return run(lowest);
      if (st === "long") return run(newest);
      if (st === "off") return run(off);
    });
  });
})();
