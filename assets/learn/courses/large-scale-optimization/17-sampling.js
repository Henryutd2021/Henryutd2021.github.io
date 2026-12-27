/* 17-sampling.js — the lab of the session on sample average approximation: a capacity plan for a demand that is uniform between
   80 and 120 MW, chosen on a few sampled demands. Above: the cost of a plan on the present sample and in truth. Below: two
   histograms over all samples so far, the value on the sample upwards and the true cost of the plans downwards, with the true
   optimum as a line through both. The reader changes the size of the sample, the price of a shortfall, and the one thing that
   causes the bias: whether the plan is fitted to each sample or fixed before the draw.
   Pure model (Node: _tests/courses/test_c2-17-sampling.js): stream, draw, onSample, truly, optimum, fitted, expected, quantile, mean. */
(function () {
  "use strict";
  const F = 20, LO = 80, HI = 120;                 // $ per MW of capacity; the range of the demand, MW
  const EXAMPLE = [84, 92, 100, 106, 112, 118];    // the sample of the worked example
  // a small generator of random numbers between 0 and 1, the same for everyone who starts from the same seed
  function stream(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const draw = (next, N) => Array.from({ length: N }, () => LO + (HI - LO) * next()).sort((a, b) => a - b);
  const onSample = (x, D, V) => F * x + V * D.reduce((s, d) => s + Math.max(d - x, 0), 0) / D.length;
  const truly = (x, V) => F * x + V * (HI - x) ** 2 / (2 * (HI - LO));           // the expected cost, for x between LO and HI
  const optimum = V => { const x = HI - (HI - LO) * F / V; return { x, v: truly(x, V) }; };
  // the plan with the least cost on a sample: the first demand with a share of at most F / V above it
  const rank = (N, V) => Math.ceil(N * (1 - F / V) - 1e-9);
  const fitted = (D, V) => D[rank(D.length, V) - 1];
  // expectations over all samples of size N, from the moments of the ordered demands
  function expected(N, V) {
    const k = rank(N, V), a = N + 1 - k, at = j => LO + (HI - LO) * j / (N + 1);
    let above = 0; for (let j = k + 1; j <= N; j++) above += at(j) - at(k);
    return { plan: at(k), value: F * at(k) + V * above / N, cost: F * at(k) + V * (HI - LO) / 2 * a * (a + 1) / ((N + 1) * (N + 2)) };
  }
  // 97.5% quantile of Student's t distribution (expansion around the normal quantile; three digits from 9 degrees of freedom on)
  const quantile = n => { const z = 1.959964; return z + (z ** 3 + z) / (4 * n) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * n * n); };
  function mean(list) {
    const n = list.length, m = list.reduce((s, v) => s + v, 0) / n, s = Math.sqrt(list.reduce((a, v) => a + (v - m) ** 2, 0) / (n - 1));
    return { n, m, s, half: n > 1 ? quantile(n - 1) * s / Math.sqrt(n) : Infinity };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { EXAMPLE, stream, draw, onSample, truly, optimum, fitted, expected, quantile, mean };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX;
  CX.lab("c2-17-sampling", function (L) {
    const o = { N: 6, V: 50, fit: true, x: 100, seed: 1 }, ENOUGH = 10;      // ENOUGH: samples before an interval is shown
    const VIEW = { 50: { cost: [1700, 2800], bins: [1840, 2640, 20], tick: 200 }, 500: { cost: [1800, 4000], bins: [1872, 3600, 32], tick: 400 } };
    let next = stream(o.seed), sample = EXAMPLE, values = [], costs = [];
    const usd = v => "$" + CX.fmt(Math.round(v)), cents = v => usd(Math.floor(v + 1e-9)) + (v % 1 > 0.004 ? (v % 1).toFixed(2).slice(1) : ""), mw = v => CX.fmt(Math.round(v * 10) / 10) + " MW";
    const plan = () => o.fit ? fitted(sample, o.V) : o.x, narrow = () => L.stage.clientWidth < 480;

    const top = CX.Plane(L.stage, {
      x: [LO, HI], y: VIEW[50].cost, get ratio() { return narrow() ? 0.72 : 0.42; }, max: 262, xlabel: "Plan, MW", ylabel: "Cost, $",
      draw(P) {
        const best = optimum(o.V), x = plan(), low = P.y[0], span = P.y[1] - low, keep = v => Math.min(Math.max(v, low), P.y[1]);
        P.line([[LO, best.v], [HI, best.v]], "ink thin dash");
        sample.forEach(d => P.line([[d, low], [d, low + span * 0.05]], "ink"));
        P.fn(v => truly(v, o.V), "s2 thick"); P.fn(v => onSample(v, sample, o.V), "cx thick", 400);
        P.line([[x, onSample(x, sample, o.V)], [x, truly(x, o.V)]], "ink thin");
        P.dot(best.x, best.v, { cls: "ink ring", r: 5 });
        P.dot(x, keep(truly(x, o.V)), { cls: "s2", r: 6 }); P.dot(x, keep(onSample(x, sample, o.V)), { cls: "cx", r: 7 });
        const px = (HI - LO) / (P.w - 80), py = span / (P.h - 58);                                       // one pixel in data units
        [["s2", "in truth"], ["cx", narrow() ? "on sample" : "on this sample"]].forEach(([c, t], i) => { const y = P.y[1] - (16 + 19 * i) * py, l = o.V > 50 ? LO + 12 * px : HI - 134 * px; P.line([[l, y], [l + 18 * px, y]], c + " thick"); P.text(l + 24 * px, y, t, { dy: 5 }); });
        P.text(LO, low, "sampled demands", { dx: 10, dy: -16, cls: "soft" });
      }
    });
    top.drag({ at: () => [plan(), 0], step: [1, 1], set(x) { x = Math.round(x * 5) / 5; if (!o.fit && x === o.x) return; o.x = x; if (o.fit) { o.fit = false; how.set("fix", true); } restart(); } });

    const hist = CX.Plane(L.stage, {
      x: [0, 1], y: [-1.12, 1.12], get ratio() { return narrow() ? 0.86 : 0.47; }, max: 292, margin: { l: 14 }, ticks: false, xlabel: "Cost, $",
      draw(P) {
        const best = optimum(o.V).v, { bins: [a, b, w], tick } = VIEW[o.V], hair = 0.5 * (b - a) / (P.w - 28), slot = v => Math.min(Math.max(Math.floor((v - a) / w), 0), (b - a) / w - 1);
        for (let v = Math.ceil(a / tick) * tick; v < b; v += tick) { P.poly([[v - hair, -1.12], [v + hair, -1.12], [v + hair, 1.12], [v - hair, 1.12]], "soft"); P.text(v, -1.12, CX.fmt(v), { dy: 18, anchor: "middle", cls: "soft" }); }
        const count = list => { const c = Array((b - a) / w).fill(0); list.forEach(v => c[slot(v)]++); return c; };
        const up = count(values), down = count(costs);
        const bars = (c, sign, cls) => { const most = Math.max(...c, 1); c.forEach((n, i) => { if (n) P.poly([[a + i * w, 0], [a + i * w, sign * n / most], [a + (i + 1) * w, sign * n / most], [a + (i + 1) * w, 0]], cls); }); };
        bars(up, 1, "cx"); bars(down, -1, "s2");
        P.line([[a, 0], [b, 0]], "ink"); P.line([[best, -1.12], [best, 1.12]], "ink dash");
        if (values.length) {
          const v = mean(values), c = mean(costs), clip = u => Math.min(Math.max(u, a), b);
          P.line([[v.m, 0], [v.m, 1.06]], "cx thick"); P.line([[clip(c.m), 0], [clip(c.m), -1.06]], "s2 thick");
          if (v.n >= ENOUGH) P.line([[clip(v.m - v.half), 1.06], [clip(v.m + v.half), 1.06]], "cx thick");      // the interval of the mean
        }
        const right = { dx: -8, anchor: "end" };
        P.text(b, 1.12, narrow() ? "cost on the sample" : "cost of the plan on its sample", Object.assign({ dy: 20, cls: "ink" }, right));
        P.text(b, -1.12, narrow() ? "true cost" : "true cost of the same plan", Object.assign({ dy: -10, cls: "ink" }, right));
        P.text(b, -1.12, narrow() ? "optimum: dashed" : "true optimum: dashed", Object.assign({ dy: -30, cls: "soft" }, right));
        [[values, -8], [costs, 18]].forEach(([list, dy]) => { if (list.some(v => v >= b)) P.text(b, 0, CX.fmt(b) + " and more", Object.assign({ dy, cls: "soft" }, right)); });
      }
    });

    L.reads({ opt: "True optimum", value: ["Mean cost on the samples", "cx"], cost: ["Mean true cost of the plans", "s2"], n: "Samples drawn" });
    function paint() {
      const best = optimum(o.V), x = plan(), here = onSample(x, sample, o.V), there = truly(x, o.V), n = values.length;
      const v = n ? mean(values) : null, c = n ? mean(costs) : null, sure = n >= ENOUGH, E = expected(o.N, o.V);
      let say, tone = "";
      if (!n) say = "The sample of the worked example. " + (o.fit ? "Its best plan, " + mw(x) + "," : "The fixed plan of " + mw(x)) + " costs " + usd(here) + " on it and " + cents(there) + " in truth. Draw new samples to see the average.";
      else if (!sure) say = (o.fit ? "The best plan for this sample is " : "The plan is fixed at ") + mw(x) + ". On the sample it costs " + usd(here) + ", in truth " + usd(there) + ". " + (o.fit ? "One sample may err on either side." : "The error is luck, on either side.");
      else if (o.fit) {
        if (v.m + v.half < best.v) say = "The whole interval lies below the optimum: the bias is no accident. Over all samples of " + o.N + " the mean is " + usd(E.value) + ", so more samples narrow the interval and leave the bias.";
        else if (v.m - v.half > best.v) say = "By chance the interval lies above the optimum. Draw more samples.";
        else say = "The interval contains the optimum. After " + CX.fmt(n) + " samples the bias cannot be told from chance.";
        if (c.m > 1.05 * best.v) { say = "On the sample the plans seem cheap, " + usd(v.m) + " on average. In truth they cost " + Math.round((c.m / best.v - 1) * 100) + "% more than the optimum: most samples of " + o.N + " hold no demand near 120 MW."; tone = "no"; }
      } else {
        const right = Math.abs(v.m - there) <= v.half;
        say = right ? "The interval contains the true cost of this plan, " + usd(there) + ". A plan that is not fitted to the sample has no bias." : "The interval misses the true cost of this plan, " + usd(there) + ". With a level of 95% this happens in about one run of twenty.";
      }
      L.say(say, tone);
      L.read("opt", usd(best.v) + " at " + mw(best.x)); L.read("value", !n ? "none yet" : usd(v.m) + (sure ? " ± " + CX.fmt(+v.half.toFixed(v.half < 10 ? 1 : 0)) : "")); L.read("cost", !n ? "none yet" : usd(c.m)); L.read("n", CX.fmt(n));
      if (sure && o.fit && o.N === 6 && o.V === 50 && v.m + v.half < best.v) L.win("bias");
      if (n >= 200 && !o.fit && o.N === 6 && Math.abs(v.m - there) <= v.half) L.win("fixed");
      if (sure && o.fit && v.m - v.half >= best.v - 15 && v.m + v.half <= best.v + 15) L.win("close");
      if (n >= 200 && o.fit && c.m > 1.05 * best.v) L.win("rare");
      top.y = VIEW[o.V].cost; hist.x = VIEW[o.V].bins.slice(0, 2);
      top.aria("Cost of a plan between 80 and 120 megawatts, on the present sample and in truth. The plan of " + mw(x) + " costs " + usd(here) + " on the sample and " + usd(there) + " in truth.");
      hist.aria(n ? "Two histograms of " + n + " samples. Cost on the sample: mean " + usd(v.m) + ". True cost: mean " + usd(c.m) + ". True optimum: " + usd(best.v) + "." : "Empty histogram. The true optimum is " + usd(best.v) + ".");
      top.render(); hist.render();
    }
    function add(times) {
      for (let i = 0; i < times; i++) { sample = draw(next, o.N); const x = plan(); values.push(onSample(x, sample, o.V)); costs.push(truly(x, o.V)); }
      paint();
    }
    function restart(seed) {          // other settings: a new collection from the same stream of numbers
      if (seed) o.seed = seed;
      next = stream(o.seed); values = []; costs = [];
      if (o.N === EXAMPLE.length) { sample = EXAMPLE; paint(); } else add(1);
    }
    const how = L.choice("Plan", [["fit", "Best on each sample"], ["fix", "Fixed before the draw"]], v => { o.fit = v === "fit"; restart(); }, "fit");
    const size = L.choice("Scenarios in a sample", [6, 12, 24, 48].map(n => [n, String(n)]), v => { o.N = v; restart(); }, 6);
    const price = L.choice("A missing megawatt costs", [[50, "$50"], [500, "$500"]], v => { o.V = v; restart(); }, 50);
    L.button("Draw one", () => add(1), true); L.button("Draw 100", () => add(100)); L.button("Start over", () => restart(o.seed + 1));
    L.goals([["bias", "Show the bias for samples of six: bring the whole interval below the optimum."],
      ["fixed", "Keep six scenarios and remove the bias. Confirm it with 200 samples."],
      ["close", "With fitted plans, bring the whole interval within $15 of the optimum."],
      ["rare", "Make the fitted plans cost 5% more than the optimum, on average over 200 samples."]]);
    paint();
    L.demo(st => {
      const put = (fit, N, V, x, n) => { Object.assign(o, { fit, N, V, x, seed: 1 }); how.set(fit ? "fit" : "fix", true); size.set(N, true); price.set(V, true); restart(); if (n) add(n); return true; };
      if (st === "mid") return put(true, 6, 50, 100, 200);
      if (st === "fixed") return put(false, 6, 50, 100, 200);
      if (st === "rare") return put(true, 6, 500, 100, 200);
      if (st === "large") return put(true, 48, 50, 100, 200);
    });
  });
})();
