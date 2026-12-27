/* 21-robust-counterparts.js — the lab of the session on robust counterparts: orders against an adversary with a budget.
   Three suppliers sell power at 10, 12 and 15 dollars per megawatt, at most 60 MW each. Each may deliver up to 50, 30 and 10
   percent less than its order; 100 MW must arrive when at most G of them fall short. Left: the orders, with the part that can
   be lost and the part that the adversary takes. Right: the possible losses and the price z of the budget. For every z the
   number G z + sum of the parts above z is at least what the adversary can take; the smallest such number equals it.
   Pure model (Node: _tests/courses/test_c2-21-robust-counterparts.js): losses, taken, worst, certificate, cost, BEST. */
(function () {
  "use strict";
  const PRICE = [10, 12, 15], SHARE = [0.5, 0.3, 0.1], CAP = 60, NEED = 100;
  const BEST = [[60, 40, 0], [36, 60, 22], [12, 340 / 7, 60], [8, 60, 60]];        // the cheapest orders for the budgets 0 to 3
  const sum = v => v.reduce((a, b) => a + b, 0);
  const losses = x => x.map((v, i) => SHARE[i] * v);
  const cost = x => sum(x.map((v, i) => PRICE[i] * v));
  // the suppliers that the adversary picks: the G largest losses, at a tie the first
  const taken = (x, G) => losses(x).map((l, i) => [l, i]).filter(p => p[0] > 1e-9).sort((a, b) => b[0] - a[0] || a[1] - b[1]).slice(0, G).map(p => p[1]);
  const worst = (x, G) => { const l = losses(x); return sum(taken(x, G).map(i => l[i])); };
  const certificate = (x, G, z) => G * z + sum(losses(x).map(l => Math.max(0, l - z)));
  if (typeof module !== "undefined" && module.exports) module.exports = { PRICE, SHARE, CAP, NEED, BEST, losses, taken, worst, certificate, cost };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, near = (a, b) => Math.abs(a - b) < 0.05;
  CX.lab("c2-21-robust-counterparts", function (L) {
    let x = BEST[0].slice(), G = 1, z = 6, all = false, sel = 0, fresh = false; const seen = {};
    const f1 = v => (Math.abs(v) < 0.05 ? 0 : v).toFixed(1);
    const flat = () => L.stage.clientWidth < 640 ? 0.85 : 0.6;
    L.wide(); L.stage.style.gridTemplateColumns = "repeat(auto-fit, minmax(min(100%, 300px), 1fr))";

    const names = (P, top, step, under) => {      // the axes by hand: suppliers have names, not numbers
      for (let v = 0; v <= top; v += step) { P.text(P.x[0], v, String(v), { dx: -8, dy: 5, anchor: "end", cls: "soft" }); if (v) P.line([[P.x[0], v], [P.x[1], v]], "paper thin"); }
      [0, 1, 2].forEach(i => { P.text(i + 1, 0, (P.small ? "Sup. " : "Supplier ") + (i + 1), { dy: 19, anchor: "middle" }); P.text(i + 1, 0, under(i), { dy: 37, anchor: "middle", cls: "soft" }); });
    };
    const box = (i, a, b) => [[i + 0.7, a], [i + 1.3, a], [i + 1.3, b], [i + 0.7, b]], ring = (i, a, b) => box(i, a, b).concat([[i + 0.7, a]]);

    const left = CX.Plane(L.stage, {
      x: [0.5, 3.8], y: [0, 68], ticks: false, ylabel: "Order, MW", margin: { l: 58, b: 48 }, get ratio() { return flat(); },
      draw(P) {
        const l = losses(x), hit = all ? [0, 1, 2] : taken(x, G); names(P, 60, 20, i => "$" + PRICE[i] + (P.small ? "" : " per MW"));
        P.line([[0.5, CAP], [3.8, CAP]], "soft thin dash"); P.text(3.8, CAP, "limit", { dx: -5, dy: -8, anchor: "end", cls: "soft" });
        x.forEach((v, i) => {
          if (v > 0) {
            P.poly(box(i, 0, v - l[i]), "cx"); P.line(ring(i, 0, v - l[i]), "cx thin");
            if (l[i] > 0) { if (hit.includes(i)) P.poly(box(i, v - l[i], v), "bad solid"); P.line(ring(i, v - l[i], v), hit.includes(i) ? "bad" : "cx thin dash"); }
          }
          P.dot(i + 1, v, { r: i === sel ? 8 : 6 });
          P.text(i + 1, v, f1(v), { dy: -14, anchor: "middle" });
        });
      }
    });
    left.svg.addEventListener("pointerdown", () => { fresh = true; }, true);      // a drag keeps the bar on which it started
    left.drag({
      at: () => [sel + 1, x[sel]], step: [1, 1],
      set: (u, v, key) => {
        const i = Math.min(2, Math.max(0, Math.round(u) - 1));
        if (key ? i !== sel : fresh) { sel = i; fresh = false; if (key) return paint(); }
        x[sel] = Math.min(CAP, Math.max(0, key ? Math.round(5 * v) / 5 : Math.round(v))); paint();
      }
    });

    const right = CX.Plane(L.stage, {
      x: [0.5, 4.25], y: [0, 44], ticks: false, ylabel: "Possible loss, MW", margin: { l: 58, b: 48 }, get ratio() { return flat(); },
      draw(P) {
        names(P, 30, 10, i => (P.small ? "" : "up to ") + 100 * SHARE[i] + "%");
        losses(x).forEach((l, i) => {
          if (l <= 0) return;
          P.poly(box(i, 0, Math.min(l, z)), "soft"); if (l > z) P.poly(box(i, z, l), "cx solid"); P.line(ring(i, 0, l), "soft thin");
          P.text(i + 1, l, f1(l), { dy: -7, anchor: "middle" });
        });
        P.line([[0.5, z], [4.25, z]], "ink dash"); P.dot(4.12, z, { r: 8 });
        P.text(4.12, z, "z = " + f1(z), { dx: 4, dy: -14, anchor: "end" });
        P.text(4.25, 44, [G + " \u00d7 " + f1(z)].concat(losses(x).filter(l => l > z + 0.05).map(l => f1(l - z))).join(" + ") + " = " + f1(certificate(x, G, z)), { dx: -7, dy: 18, anchor: "end" });
      }
    });
    right.drag({ at: () => [2, z], step: [1, 0.5], set: (u, v) => { z = Math.min(32, Math.max(0, Math.round(2 * v) / 2)); paint(); } });

    L.reads({ sum: "Ordered, MW", taken: ["The adversary takes, MW", "bad"], cert: ["Bound from z, MW", "cx"], left: "Arrives, MW", cost: "Cost, $", best: "Cheapest for this budget, $" });
    const budget = L.slider({ label: "Budget \u0393: how many may fail", min: 0, max: 3, step: 1, value: G, unit: "", fmt: String, onChange: v => { G = v; paint(); } });
    const who = L.choice("Who falls short", [[0, "the worst \u0393"], [1, "all three"]], v => { all = !!v; paint(); }, 0);
    L.button("Cheapest plan for this budget", () => { x = BEST[G].slice(); paint(); }, true);
    L.side.querySelector(".cxl-ctl").style.display = "contents"; L.side.querySelector(".cxl-readbox").style.gridRow = "span 3";

    function says(l, out, got) {
      const hit = taken(x, G), rest = l.map((v, i) => i).filter(i => !hit.includes(i)), tie = hit.length && rest.some(i => near(l[i], l[hit[hit.length - 1]]));
      if (all) return "All three fall short, and " + f1(got) + " MW arrive. " + (G < 3 ? "A budget of " + G + " promises nothing about this case." : "A budget of 3 covers this case.");
      const who = !hit.length ? "Nobody falls short" : "The adversary takes " + f1(out) + " MW" + (G === 1 ? " from supplier " + (hit[0] + 1) + (tie ? ", and another choice would do the same harm" : "") : "");
      return who + ". " + f1(got) + " MW arrive" + (got > NEED - 0.05 ? "." : ", " + f1(NEED - got) + " MW too few.");
    }
    function paint() {
      const l = losses(x), out = all ? sum(l) : worst(x, G), got = sum(x) - out, cert = certificate(x, G, z), w = worst(x, G), c = cost(x), low = cost(BEST[G]);
      const at = b => x.every((v, i) => near(v, b[i])), safe = sum(x) - w > NEED - 0.05;
      L.read("sum", f1(sum(x))); L.read("taken", f1(out)); L.read("cert", f1(cert), near(cert, w) ? "ok" : ""); L.read("left", f1(got), got > NEED - 0.05 ? "ok" : "no");
      L.read("cost", Math.round(c), safe && c < low + 0.5 ? "ok" : ""); L.read("best", Math.round(low));
      L.say(says(l, out, got), got > NEED - 0.05 ? "ok" : "no");
      if (G === 1 && w > 1 && near(cert, w)) L.win("a");
      if (G === 1 && safe && c <= 1450.5) L.win("b");
      if (G === 1 && at([36, 60, 32])) seen.c = 1; if (G === 1 && at([46, 60, 22])) seen.a = 1; if (seen.a && seen.c) L.win("c");
      if (G === 1 && all && at(BEST[1])) L.win("d");
      left.aria("Orders of " + x.map(f1).join(", ") + " megawatts from the three suppliers. " + f1(got) + " megawatts arrive. Left and right arrow keys choose a supplier, up and down change its order. Chosen: supplier " + (sel + 1) + ".");
      right.aria("Possible losses of " + l.map(f1).join(", ") + " megawatts. The line z is at " + f1(z) + " and gives a bound of " + f1(cert) + " megawatts. Up and down arrow keys move the line.");
      left.render(); right.render();
    }
    L.goals([["a", "Budget 1: move the line z until the bound equals what the adversary takes."],
      ["b", "Budget 1: find orders from which 100 MW arrive after any one failure, for at most $1,450."],
      ["c", "Cheapest plan for budget 1: raise supplier 3 to 32 MW. Go back, and raise supplier 1 to 46 MW instead. How much more arrives each time?"],
      ["d", "Cheapest plan for budget 1: let all three fall short. How much arrives?"]]);
    paint();
    L.demo(st => {
      const put = (o, g, h, a) => { x = o.slice(); G = g; z = h; all = a; budget.set(g, true); who.set(a ? 1 : 0, true); paint(); return true; };
      if (st === "mid") return put(BEST[1], 1, 18, false);
      if (st === "first") return put(BEST[0], 1, 6, false);
      if (st === "two") return put(BEST[2], 2, 6, false);
      if (st === "three") return put(BEST[3], 3, 2, false);
      if (st === "all") return put(BEST[1], 1, 18, true);
      if (st === "none") return put(BEST[0], 0, 32, false);
    });
  });
})();
