/* 19-sddp.js — the lab of the session on multistage problems: the reservoir of the page, three stages and a dry or a wet season before
   the second and the third. Above: the scenario tree with the water kept and released at every node and the cost of every path. Below:
   the later cost as a function of the water kept, after stage 1 and after stage 2, true and as estimated by the cuts. The reader sets
   the releases by hand, or lets forward and backward passes do it: a forward pass takes the releases that are best for the present cuts,
   a backward pass adds one cut to each estimate, at the water kept now on the sampled path. The expected cost is computed over all four
   paths; the lower bound is the value of the first-stage problem with its cuts.
   Pure model (Node: _tests/courses/test_c2-19-sddp.js): SIZE, TURB, NEED, fuel, height, best, cut, exact2, exact3, release, paths, cost. */
(function () {
  "use strict";
  const SIZE = 9, TURB = 8, NEED = 10, CHEAP = 5, HAIR = 1e-3;                    // MWh; the first CHEAP MWh of thermal energy cost $20 each, the rest $100
  const fuel = g => g <= CHEAP ? 20 * g : 20 * CHEAP + 100 * (g - CHEAP);
  const height = (cuts, k) => cuts.reduce((m, c) => Math.max(m, c.at - c.worth * k), 0);        // the estimate at k MWh kept: the highest cut, or zero
  // the least cost of a stage with v MWh at hand, estimate included: a piecewise linear problem in the water kept, solved at its kinks
  function best(v, cuts) {
    const lo = Math.max(0, v - TURB), all = [{ worth: 0, at: 0 }, ...cuts], ks = [lo, v, v - (NEED - CHEAP)];
    all.forEach((a, i) => all.slice(i + 1).forEach(b => { if (a.worth !== b.worth) ks.push((a.at - b.at) / (a.worth - b.worth)); }));
    return Math.min(...ks.filter(k => k >= lo && k <= v).map(k => fuel(NEED - (v - k)) + height(cuts, k)));
  }
  // the cut from k MWh kept, with the chance p of a wet season: the mean over both seasons of the cost and of the saving from more water;
  // `cuts` estimate what follows the stage, so stage 3 has none
  function cut(p, k, cuts) {
    const dry = best(k, cuts), wet = best(SIZE, cuts), more = best(Math.min(SIZE, k + HAIR), cuts), worth = +((1 - p) * (dry - more) / HAIR).toFixed(6);
    const value = (1 - p) * dry + p * wet;
    return { worth, at: +(value + worth * k).toFixed(6), k, value, dry, wet };
  }
  const exact3 = p => [0, 5, 8].map(k => cut(p, k, []));                          // Q3 has kinks at 5 and 8 MWh
  const exact2 = p => { const c = exact3(p); return Array.from({ length: SIZE + 1 }, (_, k) => cut(p, k, c)); };
  // the best release in whole MWh for the present cuts; between two equal ones the larger, as if water were free
  function release(v, cuts) { let r = 0, least = Infinity; for (let i = 0; i <= Math.min(TURB, v); i++) { const c = fuel(NEED - i) + height(cuts, v - i); if (c <= least + 1e-9) { least = c; r = i; } } return r; }
  const last = v => fuel(NEED - Math.min(TURB, v));                               // stage 3 has no later cost and releases all it can
  // the cost of the paths dry-dry, dry-wet, wet-dry, wet-wet for the releases x = {one, dry, wet}, and their mean
  const paths = x => [[SIZE - x.one, x.dry], [SIZE, x.wet]].flatMap(([v, r]) => [last(v - r), last(SIZE)].map(c => fuel(NEED - x.one) + fuel(NEED - r) + c));
  const cost = (p, x) => paths(x).reduce((s, c, i) => s + c * [(1 - p) ** 2, (1 - p) * p, p * (1 - p), p * p][i], 0);
  if (typeof module !== "undefined" && module.exports) module.exports = { SIZE, TURB, NEED, fuel, height, best, cut, exact2, exact3, release, paths, cost };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, H = window.LX.H, NAMES = ["Stage 1", "Stage 2 after a dry season", "Stage 2 after a wet season"], KEYS = ["one", "dry", "wet"];
  CX.lab("c2-19-sddp", function (L) {
    let p = 0.5, way = "wet", x = {}, c2 = [], c3 = [], hand = false, own = false, news = "";        // hand: the releases now are the reader's; own: the reader has set one since the start
    const usd = v => "$" + v.toLocaleString("en-US", { maximumFractionDigits: 2 }), mwh = v => v + " MWh", num = v => v.toLocaleString("en-US", { maximumFractionDigits: 2 });
    const narrow = () => L.stage.clientWidth < 480, held = i => i === 1 ? SIZE - x.one : SIZE, kept = i => held(i) - x[KEYS[i]], on = () => way === "dry" ? 1 : 2;
    const bound = () => best(SIZE, c2), row = (n, c) => '<span style="white-space:nowrap">θ<sub>' + n + "</sub> ≥ " + num(c.at) + (c.worth ? " − " + num(c.worth) + " E<sub>" + (n - 1) + "</sub>" : "") + "</span>";

    // ---- the tree: a tank for every node, full height = 9 MWh; strong: kept, light: released
    const tree = CX.Plane(H("div", null, L.stage), {
      x: [0, 1], y: [0, 1], ticks: false, margin: { l: 0, r: 0, t: 0, b: 0 }, get ratio() { return narrow() ? 1.02 : 0.4; }, max: 320,
      draw(P) {
        const s = P.small, W = P.w, T = P.h, w = s ? 30 : 42, h = s ? 36 : 40, X = s ? [30, 122, 206] : [58, 252, 432], top = 26, step = (T - top) / 4;
        const u = (a, b) => [a / W, 1 - b / T], box = (a, b, c, d) => [u(a, b), u(c, b), u(c, d), u(a, d)], say = (a, b, t, cls, anchor) => P.text(...u(a, b), t, { cls, anchor: anchor || "middle" });
        const y3 = [0, 1, 2, 3].map(i => top + step * (i + 0.5)), y2 = [top + step * 0.78, top + step * 2.78], y1 = top + step * 1.78, cost4 = paths(x);
        const edge = (a, b, c, d, name, sure) => { const rise = Math.abs((d - b) / (c - a)) * (s ? 13 : 28); P.line([u(a, b), u(c, d)], sure ? "cx thick" : "soft thin"); say((a + c) / 2, (b + d) / 2 + (d < b ? -rise - 4 : rise + 15), name + (s ? "" : " " + Math.round(100 * (name === "dry" ? 1 - p : p)) + "%"), sure ? "cx b" : "ink"); };
        const tank = (cx, cy, v, r) => {
          const x0 = cx - w / 2, y0 = cy + h / 2, at = q => y0 - q / SIZE * h;
          P.poly(box(x0, y0, x0 + w, y0 - h), "paper"); if (v > r) P.poly(box(x0, y0, x0 + w, at(v - r)), "s1 solid"); if (r) P.poly(box(x0, at(v - r), x0 + w, at(v)), "s1");
          P.line([u(x0, y0 - h), u(x0, y0), u(x0 + w, y0), u(x0 + w, y0 - h)], "ink");
        };
        X.forEach((a, i) => say(a, 17, "Stage " + (i + 1), "ink b")); say(W - 8, 17, s ? "Path" : "Whole path", "ink b", "end");
        [1, 2].forEach((i, j) => {
          edge(X[0] + w / 2 + 6, y1, X[1] - w / 2 - 6, y2[j], KEYS[i], on() === i);
          [0, 1].forEach(e => edge(X[1] + w / 2 + 6, y2[j], X[2] - w / 2 - 6, y3[2 * j + e], e ? "wet" : "dry", false));
        });
        const words = (a, b, i) => { const r = x[KEYS[i]], t = [usd(fuel(NEED - r))]; if (s) t.unshift(r + " out", kept(i) + " kept"); else t.unshift(r + " out, " + kept(i) + " kept"); t.forEach((v, j) => say(a, b + h / 2 + 16 * (j + 1), v, "ink")); };
        tank(X[0], y1, SIZE, x.one); words(X[0], y1, 0);
        [1, 2].forEach((i, j) => {
          tank(X[1], y2[j], held(i), x[KEYS[i]]); words(X[1], y2[j], i);
          [kept(i), SIZE].forEach((v, e) => { const y = y3[2 * j + e], r = Math.min(TURB, v); tank(X[2], y, v, r); if (s) say(X[2], y + h / 2 + 16, usd(last(v)), "ink"); else say(X[2] + w / 2 + 8, y + 5, r + " out, " + usd(last(v)), "ink", "start"); say(W - 8, y + 5, usd(cost4[2 * j + e]), "ink b", "end"); });
        });
      }
    });

    // ---- the later cost after stage 1 and after stage 2
    const pair = H("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:6px 18px" }, L.stage);
    const later = [2, 3].map(n => CX.Plane(H("div", null, pair), {
      x: [0, SIZE], y: [0, 600], ticks: false, xlabel: "Kept after stage " + (n - 1) + ", MWh", ylabel: "Later cost, $", ratio: 0.72, max: 218, margin: { l: 71 },
      draw(P) {
        for (let k = 0; k <= SIZE; k++) P.text(k, 0, String(k), { dy: 18, dx: k === SIZE ? -3 : 0, anchor: "middle", cls: "soft" });
        [0, 1, 2, 3].forEach(i => P.text(0, i * P.y[1] / 3, num(i * P.y[1] / 3), { dx: -8, dy: 5, anchor: "end", cls: "soft" }));
        const cuts = n === 2 ? c2 : c3, truth = n === 2 ? exact2(p) : exact3(p), at = n === 2 ? [[0, true]] : [[1, on() === 1], [2, on() === 2]];
        P.fn(k => height(cuts, k), "cx", 450).style.strokeWidth = 8; P.fn(k => height(truth, k), "ink", 450);
        cuts.forEach(c => P.dot(c.k, height(cuts, c.k), { cls: "cx", r: 4 }));
        at.sort((a, b) => a[1] - b[1]).forEach(([i, sure]) => { const k = kept(i), y = height(truth, k); P.line([[k, 0], [k, y]], sure ? "ink dash" : "soft dash"); P.dot(k, y, { cls: sure ? "ink" : "ink ring", r: 5.5 }); });
      }
    }));
    H("p", { class: "lx-hint", style: "margin:0", text: "Tanks: strong kept, light released. Curves: thin true, wide highest cut. Dots: water kept now." }, L.stage);

    L.reads({ mean: "Expected cost of these releases", low: ["Lower bound", "cx"], gap: "Gap" });
    const S = KEYS.map((k, i) => L.slider({ label: "Release, " + (i ? "stage 2 " + k : "stage 1"), min: 0, max: TURB, step: 1, value: 0, fmt: mwh, onChange: v => { x[k] = v; if (!i) trim(); hand = own = true; news = tell(i); paint(); } }));
    const pick = L.choice("Sampled season before stage 2", [["dry", "dry"], ["wet", "wet"]], v => { way = v; news = "The next backward pass starts from " + mwh(kept(0)) + " after stage 1 and " + mwh(kept(on())) + " after a " + v + " stage 2."; paint(); }, way);
    L.button("Forward pass", () => { forward(); paint(); }, true); L.button("Backward pass", () => { backward(); paint(); }); L.button("Start again", () => { start(); paint(); });
    const wet = L.slider({ label: "Chance of a wet season", min: 0.1, max: 0.9, step: 0.1, value: p, fmt: v => Math.round(100 * v) + "%", onChange: v => { p = v; c2 = []; c3 = []; news = "With another chance the old cuts can be wrong, so all are removed. The releases stay as they are."; paint(); } });
    L.goals([["hand", "At 50%, set the three releases by hand and bring the expected cost below $500."],
      ["close", "Start again and close the gap with forward and backward passes alone."],
      ["weak", "Start again. Find releases from which one backward pass gives a lower bound below $300."],
      ["wet", "Make a wet season so likely that 8 MWh in stage 1 is best, and close the gap."]]);

    const trim = () => { const v = Math.min(TURB, SIZE - x.one); x.dry = Math.min(x.dry, v); };
    const closed = () => cost(p, x) - bound() < 1e-6;
    // one MWh more or less in node i: what it costs now and what it saves later, with the true later cost
    function tell(i) {
      const r = x[KEYS[i]], k = kept(i), Q = v => height(i ? exact3(p) : exact2(p), v), near = v => Math.round(v * 100) / 100;
      const now = near(fuel(NEED - r + 1) - fuel(NEED - r)), save = near(Q(k) - Q(k + 1)), back = near(fuel(NEED - r) - fuel(NEED - r - 1)), lose = near(Q(k - 1) - Q(k));
      const head = NAMES[i] + " keeps " + mwh(k) + ". ", price = v => v ? usd(v) : "nothing", when = i ? " later" : " later, with the best releases in stage 2";
      if (r > 0 && save > now) return head + "One more MWh kept would cost " + usd(now) + " now and save " + usd(save) + when + ".";
      if (r < TURB && k > 0 && back > lose) return head + "One MWh less would save " + usd(back) + " now and cost " + price(lose) + when + ".";
      if (r > 0 && save === now) return head + "One more MWh kept would cost " + usd(now) + " now and save " + usd(save) + when + ": both plans are equally good.";
      return head + (r > 0 ? "One more MWh kept would cost " + usd(now) + " now and save " + (save ? "only " : "") + price(save) + when + ". " : "") + (r < TURB && k > 0 ? "One MWh less would save " + usd(back) + " now and cost " + price(lose) + (r > 0 ? " later" : when) + "." : "Less is not possible.");
    }
    function forward() { x = { one: release(SIZE, c2) }; x.dry = release(SIZE - x.one, c3); x.wet = release(SIZE, c3); hand = false; news = "Forward pass: with " + (c2.length ? "these cuts" : "no cuts water seems free, so") + " stage 1 releases " + mwh(x.one) + " and keeps " + mwh(kept(0)) + ". "; }
    function backward() {
      const old = bound(), k1 = kept(0), k2 = kept(on()), a = cut(p, k2, []); c3 = [...c3, a]; const b = cut(p, k1, c3); c2 = [...c2, b]; hand = false;
      news = "Backward pass from " + mwh(k1) + " after stage 1 and " + mwh(k2) + " after stage 2: " + row(3, a) + " and " + row(2, b) + ". " + (bound() > old + 1e-6 ? "The bound rises to " + usd(bound()) + "." : "The bound does not rise.") + (closed() ? "" : " The releases are still the old ones.");
      if (p === 0.5 && c2.length === 1 && bound() < 300) L.win("weak");
    }
    function start() { c2 = []; c3 = []; own = false; way = "wet"; pick.set(way, true); forward(); }
    function paint() {
      const mean = cost(p, x), low = bound(), done = closed(), k2 = kept(on());
      S[1].range(0, TURB); S.forEach((s, i) => s.set(x[KEYS[i]])); S[1].range(0, Math.min(TURB, SIZE - x.one)); wet.set(p);
      L.say(news + (done ? " Expected cost and bound are equal, so no plan is better." : best(SIZE, exact2(p)) > mean - 1e-6 ? " These releases are the best ones, but the bound does not prove it yet." : ""), done ? "ok" : "");
      L.read("mean", usd(mean)); L.read("low", usd(low)); L.read("gap", usd(Math.max(0, mean - low)), done ? "ok" : "");
      if (hand && p === 0.5 && mean < 500) L.win("hand");
      if (done && c2.length && !own) L.win("close");
      if (done && p > 0.5 && x.one === TURB) L.win("wet");
      tree.aria("Scenario tree. Stage 1 releases " + x.one + " and keeps " + kept(0) + " MWh. Stage 2 releases " + x.dry + " and keeps " + kept(1) + " MWh if dry, releases " + x.wet + " and keeps " + kept(2) + " MWh if wet. The four paths cost " + paths(x).map(usd).join(", ") + "."); tree.render();
      const top = [300, 600, 900, 1200].find(v => v >= height(exact2(p), 0)) || 1200;
      later.forEach((P, i) => { const cuts = i ? c3 : c2, k = i ? k2 : kept(0), t = i ? exact3(p) : exact2(p); P.y = [0, top]; P.aria("Later cost after stage " + (i + 1) + ". With " + k + " MWh kept it is " + usd(height(t, k)) + ", and the highest cut gives " + usd(height(cuts, k)) + "."); P.render(); });
    }
    start(); paint();
    L.demo(st => {
      p = 0.5; start();
      const set = (a, b, c) => { x = { one: a, dry: b, wet: c }; hand = true; news = tell(0); };
      if (st === "mid") backward();
      else if (st === "done") { backward(); forward(); }
      else if (st === "hand") set(5, 4, 5);
      else if (st === "weak") { set(4, 5, 4); backward(); }
      else if (st === "wet") { p = 0.9; forward(); backward(); forward(); }
      else return;
      paint(); return true;
    });
  });
})();
