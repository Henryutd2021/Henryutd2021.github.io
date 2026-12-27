/* 02-money-over-time.js — the lab of the second session: a yearly payment of $100, discounted at the rate that belongs to it or at the
   other one. The payment is the same number of dollars every year (nominal) or rises with prices (real); the rate in the analysis
   is real or nominal. Gray bars: what each payment buys, in today's dollars. Solid bars: its present value in the analysis. The reader
   commits to the direction of the error first; only then do the right values and the size of the error appear.
   Pure model (Node: _tests/courses/test_c1-02-money-over-time.js): PAY, crf, nominal, buys, today, judge. */
(function () {
  "use strict";
  const PAY = 100;
  const crf = (r, n) => Math.abs(r) < 1e-12 ? 1 / n : r / (1 - Math.pow(1 + r, -n));
  const nominal = (r, g) => (1 + r) * (1 + g) - 1;
  // what the payment of year t buys, in today's dollars, and its present value at a rate
  const buys = (pay, g, t) => pay === "rising" ? PAY : PAY / Math.pow(1 + g, t);
  const today = (rate, t) => PAY / Math.pow(1 + rate, t);
  // r: real rate, g: inflation, n: years; pay: "same" or "rising"; rate: "real" or "nominal", the one that the analysis uses
  function judge(r, g, n, pay, rate) {
    const nom = nominal(r, g), used = rate === "real" ? r : nom, right = pay === "rising" ? r : nom;
    const value = PAY / crf(used, n), truth = PAY / crf(right, n), error = value / truth - 1;
    return { nom, used, right, value, truth, error, is: Math.abs(error) < 1e-9 ? "right" : error > 0 ? "high" : "low" };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { PAY, crf, nominal, buys, today, judge };
  if (typeof window === "undefined" || !window.CX) return;

  const LX = window.LX, CX = window.CX;
  CX.lab("c1-02-money-over-time", function (L) {
    const s = { r: 4, g: 2.5, n: 20, pay: "same", rate: "real" };                 // rates in percent, as on the sliders
    let guess = null, year = 20, last = 20;                                        // the commitment, the marked year, the last year
    const now = () => judge(s.r / 100, s.g / 100, s.n, s.pay, s.rate);
    const pc = v => +(+v).toFixed(3) + "%", usd = v => "$" + v.toFixed(2), off = j => Math.round(100 * Math.abs(j.error)) + "%";
    const mixed = () => (s.pay === "same") === (s.rate === "real");

    const plane = CX.Plane(L.stage, {
      x: [0.4, 20.6], y: [0, 110], xlabel: "End of year", ylabel: "Today's dollars", ratio: 0.72, max: 400, margin: { t: 36 },
      draw(P) {
        const j = now(), h = 0.36, bar = (t, a, b, cls) => P.poly([[t - h, a], [t + h, a], [t + h, b], [t - h, b]], cls), top = [], right = [];
        for (let t = 1; t <= s.n; t++) {
          const v = today(j.used, t), w = today(j.right, t), b = buys(s.pay, s.g / 100, t);
          bar(t, 0, b, "soft"); bar(t, 0, guess ? Math.min(v, w) : v, "cx solid");
          if (guess && j.is !== "right") bar(t, Math.min(v, w), Math.max(v, w), j.is === "high" ? "bad solid" : "bad");
          top.push([t - 0.5, b], [t + 0.5, b]); right.push([t - 0.5, w], [t + 0.5, w]);
        }
        P.line(top, "soft thin"); if (guess) P.line(right, "ink");
        P.line([[year - 0.5, 0], [year - 0.5, P.y[1]], [year + 0.5, P.y[1]], [year + 0.5, 0]], "ink thin");
        const v = today(j.used, year), w = today(j.right, year), X = P.px(year), left = X < P.w / 2;
        P.text(year, P.y[1], "Year " + year + ": " + usd(v) + (P.small ? "" : " in the analysis") + (guess ? ", right " + usd(w) : ""), { dy: -12, dx: left ? -8 : 8, anchor: left ? "start" : "end", cls: "ink b" });
        // the name of the upper line stands on the side where the line runs away from it
        const k = Math.ceil(s.n / 2), up = s.pay === "same" && s.g < 0;
        P.text(k + (up ? 0.5 : -0.5), buys(s.pay, s.g / 100, k), P.small ? "what it buys" : "what the payment buys", { dy: -8, dx: up ? -4 : 4, anchor: up ? "end" : "start" });
      }
    });

    L.reads({ nom: "Nominal rate", val: ["Value in the analysis, $", "cx"], right: ["Right value, $", "ink"], err: ["Error", "bad"] });
    // why the value is too high, right or too low in the present state
    function reason() {
      if (!mixed()) return s.pay === "same" ? "The payments are nominal, and so is the rate." : "The payments are real, and so is the rate.";
      if (s.g === 0) return "Without inflation the real and the nominal rate are equal, and mixing them does no harm.";
      if (s.pay === "same") return s.g > 0 ? "Prices rise, so each payment buys less than the one before. The real rate leaves this out." : "Prices fall, so each payment buys more than the one before, and the nominal rate lies below the real one.";
      return s.g > 0 ? "The payments keep what they buy. The nominal rate deducts inflation that does not affect them." : "The payments keep what they buy. With falling prices the nominal rate lies below the real one and discounts them too little.";
    }
    function sentence(j) {
      if (!guess) return [(s.pay === "same" ? "The payment is $100 in every year. " : "The payment is $100 in today's dollars and rises with prices. ") +
        "The analysis discounts $100 a year at the " + s.rate + " rate, " + pc(100 * j.used) + ". Is its value too high, right or too low?", ""];
      const what = j.is === "right" ? "the value is right" : "the value is " + off(j) + (j.is === "high" ? " too high" : " too low");
      return [(guess === j.is ? "Yes, " : "No, ") + what + ". " + reason(), guess === j.is ? "ok" : "no"];
    }
    function paint() {
      const j = now(), said = sentence(j);
      L.read("nom", pc(100 * j.nom)); L.read("val", CX.fmt(Math.round(j.value)));
      L.read("right", guess ? CX.fmt(Math.round(j.truth)) : "?"); L.read("err", !guess ? "?" : j.is === "right" ? "none" : off(j) + (j.is === "high" ? " too high" : " too low"));
      L.say(said[0], said[1]);
      if (guess && guess === j.is) {
        const memo = s.r === 7 && s.g === 2.5, A = s.pay === "same" && s.rate === "real", B = s.pay === "rising" && s.rate === "nominal";
        if (A && memo && s.n === 15) L.win("a"); if (B && memo && s.n === 25) L.win("b");
        if (B && s.g === 0) L.win("c"); if (A && s.g < 0) L.win("d");
      }
      plane.x = [0.4, s.n + 0.6]; plane.y = [0, s.g < 0 && s.pay === "same" ? 140 : 130];
      plane.aria("Bars for " + s.n + " yearly payments: what each one buys and its present value in the analysis. Marked: year " + year + ". Left and right arrow keys move the mark.");
      plane.render();
    }
    // every change of the case hides the answer again; the mark stays on the last year if it was there
    const change = (k, v) => { s[k] = v; year = year === last ? s.n : Math.min(year, s.n); last = s.n; guess = null; commit.set("none", true); paint(); };
    plane.drag({ at: () => [year, 0], set: x => { year = LX.clamp(Math.round(x), 1, s.n); paint(); }, step: 1 });
    const commit = L.choice("The value in the analysis is", [["high", "too high"], ["right", "right"], ["low", "too low"]], v => { guess = v; paint(); }, "none");
    const cp = L.choice("Payment", [["same", "same dollars every year"], ["rising", "rises with prices"]], v => change("pay", v), s.pay);
    const cr = L.choice("Rate in the analysis", [["real", "real"], ["nominal", "nominal"]], v => change("rate", v), s.rate);
    const sr = L.slider({ label: "Real rate", min: 1, max: 10, step: 0.5, value: s.r, fmt: pc, onChange: v => change("r", v) });
    const sg = L.slider({ label: "Inflation", min: -1, max: 8, step: 0.5, value: s.g, fmt: pc, onChange: v => change("g", v) });
    const sn = L.slider({ label: "Years", min: 5, max: 30, step: 1, value: s.n, fmt: v => v + " years", onChange: v => change("n", v) });
    L.goals([["a", "Memo A: the same dollars every year, a real rate of 7%, inflation of 2.5%, 15 years. Commit to the direction of the error, then compare its size with your correction."],
      ["b", "Memo B: choose its payment and its rate, 25 years. Commit again."],
      ["c", "Keep the payment and the rate of memo B. Move one slider so that the value is right anyway, and commit to it."],
      ["d", "Keep the payment and the rate of memo A. Find an inflation rate at which the value is too low, and commit to it."]]);
    paint();
    L.demo(st => {
      const put = (r, g, n, pay, rate, v) => { Object.assign(s, { r, g, n, pay, rate }); last = year = n; guess = v; cp.set(pay, true); cr.set(rate, true); sr.set(r); sg.set(g); sn.set(n); commit.set(v || "none", true); paint(); return true; };
      if (st === "mid") return put(4, 2.5, 20, "same", "real", "high");
      if (st === "start") return put(4, 2.5, 20, "same", "real", null);
      if (st === "memoa") return put(7, 2.5, 15, "same", "real", "high");
      if (st === "memob") return put(7, 2.5, 25, "rising", "nominal", "low");
      if (st === "zero") return put(7, 0, 25, "rising", "nominal", "right");
      if (st === "falling") return put(7, -1, 30, "same", "real", "low");
      if (st === "wrong") return put(4, 2.5, 20, "rising", "real", "high");
    });
  });
})();
