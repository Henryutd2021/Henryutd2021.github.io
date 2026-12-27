/* 28-project-fair.js — the lab of the project fair: the question that every student answers alone, asked eight times about the sample
   poster (a town that covers 90% of its use hour by hour). One assumption changes; the reader predicts the change of the yearly cost
   from the numbers of the poster, then sees the new run. Four changes are limits or needs: their estimate, price times change, is never
   above the new run. Four are prices: their estimate, amount times change, is never below it. A year of 8,760 hours cannot be solved
   here, so the nine plans are stored; the page's check script solves all of them. The costs are computed from the plans.
   Pure model (Node: _tests/courses/test_c1-28-project-fair.js): POSTER, CASES, cost, change, estimate. */
(function () {
  "use strict";
  // yearly cost of a megawatt, and of a gigawatt-hour bought, in million $
  const PRICE = { wind: 0.138, solar: 0.071, battery: 0.124, bought: 0.06 }, PARTS = ["wind", "solar", "battery", "bought"];
  const PLAN = { wind: 150.466, solar: 92.421, battery: 9.789, bought: 54.8696 };                    // the plan of the poster, MW and GWh
  const POSTER = { cost: 31.8, wind: 20.8, solar: 6.6, battery: 1.2, bought: 3.3, point: 0.76, mwh: 198, line: 0 };   // as printed on it: million $ a year, $
  // kind: a limit (or a need), or a price. price: factors on PRICE. guess: the estimate from the printed numbers. run: the new plan
  const CASES = [
    { key: "share95", kind: "limit", name: "Share 95%", ask: "The council asks for a share of 95% instead of 90%.", run: { wind: 172.670, solar: 116.574, battery: 30.961, bought: 27.4348 },
      guess: 5 * POSTER.point, how: "5\u00a0×\u00a0$0.76\u00a0million", why: "The hours that are still open are harder to cover. At 95% one more point costs at least $1.70\u00a0million." },
    { key: "share85", kind: "limit", name: "Share 85%", ask: "The council is content with a share of 85%.", run: { wind: 134.790, solar: 78.480, battery: 0.204, bought: 82.3044 },
      guess: -5 * POSTER.point, how: "−5\u00a0×\u00a0$0.76\u00a0million", why: "Each point saves less than the one before. At 85% the next one saves at most $0.37\u00a0million." },
    { key: "use", kind: "limit", name: "Use +10%", ask: "The town uses 10% more energy in every hour. The share stays at 90%.", run: { wind: 165.513, solar: 101.663, battery: 10.768, bought: 60.3565 },
      guess: 0.1 * POSTER.cost, how: "10% of $31.8\u00a0million", why: "All needs grow in the same proportion. The same mix, a tenth larger, stays the cheapest, and every price stays the same." },
    { key: "line", kind: "limit", name: "Line 40 MW", ask: "The line to the island carries 40\u00a0MW instead of 100\u00a0MW.", run: { wind: 142.149, solar: 77.130, battery: 55.468, bought: 54.8696 },
      guess: 60 * POSTER.line, how: "60\u00a0×\u00a0$0", why: "The price of $0 holds down to a line of 60\u00a0MW, because the plan never needs more. Below that, batteries have to serve hours in which the town used to buy." },
    { key: "wind", kind: "price", name: "Wind +20%", ask: "Wind costs 20% more.", price: { wind: 1.2 }, run: { wind: 139.150, solar: 102.402, battery: 17.866, bought: 54.8696 },
      guess: 0.2 * POSTER.wind, how: "20% of $20.8\u00a0million", why: "The plan moves a little from wind to solar and batteries, and saves a little of the increase." },
    { key: "dear", kind: "price", name: "Batteries ×2", ask: "Batteries cost twice as much.", price: { battery: 2 }, run: { wind: 164.130, solar: 86.980, battery: 0, bought: 54.8696 },
      guess: POSTER.battery, how: "100% of $1.2\u00a0million", why: "At this price the plan does without a battery and builds more wind. A still higher price would change nothing." },
    { key: "cheap", kind: "price", name: "Batteries ×½", ask: "Batteries cost half as much.", price: { battery: 0.5 }, run: { wind: 122.610, solar: 110.330, battery: 40.450, bought: 54.8696 },
      guess: -0.5 * POSTER.battery, how: "−50% of $1.2\u00a0million", why: "What gets cheaper is also used more: the plan has four times the battery, and less wind." },
    { key: "buy", kind: "price", name: "Purchases +50%", ask: "Energy from the island costs $90 instead of $60 per MWh.", price: { bought: 1.5 }, run: { wind: 150.466, solar: 92.421, battery: 9.789, bought: 54.8696 },
      guess: 0.5 * POSTER.bought, how: "50% of $3.3\u00a0million", why: "The town buys all that the limit allows, at either price. The amount stays the same, and so does the plan." }
  ];
  const cost = (plan, price) => PARTS.reduce((v, k) => v + plan[k] * PRICE[k] * (price && price[k] || 1), 0), change = c => cost(c.run, c.price) - cost(PLAN);
  if (typeof module !== "undefined" && module.exports) module.exports = { PRICE, PARTS, PLAN, POSTER, CASES, cost, change };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, S = window.LX.S, near0 = v => Math.abs(v) < 0.005, sign = v => near0(v) ? "" : v < 0 ? "−\u2060" : "+";   // the sign never stands alone at the end of a line
  const mio = (v, d) => near0(v) ? "$0" : sign(v) + "$" + Math.abs(v).toFixed(d == null ? 2 : d) + "\u00a0million", mw = v => Math.round(v) + " MW", gwh = v => v.toFixed(1) + " GWh";

  CX.lab("c1-28-project-fair", function (L) {
    let now, said = {};                                                    // the change in question; the predictions of the runs made so far
    const ctl = L.side.querySelector(".cxl-ctl"), say = L.side.querySelector(".cxl-say"), pick = L.choice("Change one assumption", CASES.map(c => [c.key, c.name]), k => show(k), "");
    const guess = L.slider({ label: "Your prediction", min: -5, max: 8, step: 0.1, value: 0, fmt: v => mio(v, 1), onChange: () => { delete said[now.key]; paint(); } });
    guess.el.querySelector(".lx-ctl-fill").style.background = "none";      // zero is not at the end of this scale
    const go = L.button("Run the model", () => said[now.key] == null ? run() : next(), true); L.button("Start again", () => { said = {}; show(CASES[0].key); });
    ctl.children[0].after(say); L.stage.append(ctl);                       // question, prediction and picture stand together, also on a phone
    L.reads({ point: "One more point of the share", mwh: "One more MWh to supply while the town buys, same allowance", line: "One more MW of line" });
    L.read("point", "$" + POSTER.point + " million a year"); L.read("mwh", "$" + POSTER.mwh); L.read("line", "$" + POSTER.line);
    const table = L.table(L.side), LEFT = 124;
    const plane = CX.Plane(L.stage, {
      x: [-5, 8], y: [10.1, -0.7], xlabel: "Change of the yearly cost, million $", ratio: 1.15, max: 390, ticks: false, margin: { l: LEFT, t: 34 },
      draw(P) {
        for (let v = -4; v <= 8; v += P.small ? 4 : 2) {
          P.line([[v, -0.7], [v, 10.1]], v ? "soft thin" : "ink thin").style.opacity = v ? 0.3 : 1;
          P.text(v, 10.1, (v < 0 ? "−" : v ? "+" : "") + Math.abs(v), { dy: 17, anchor: v === 8 ? "end" : "middle", dx: v === 8 ? 8 : 0, cls: "soft" }).style.stroke = "none";
        }
        ["Limits, needs", "Prices, costs"].forEach((t, i) => P.text(-5, i * 5.2, t, { dx: -LEFT, dy: 5, cls: "ink b" }).style.stroke = "none");
        CASES.forEach((c, i) => {
          const y = i + 1 + (i > 3 ? 1.2 : 0), on = c === now, done = said[c.key] != null, m = change(c);
          if (on) P.poly([[-5, y - 0.48], [8, y - 0.48], [8, y + 0.48], [-5, y + 0.48]], "cx");
          P.text(-5, y, c.name, { dx: -LEFT, dy: 5, cls: on ? "ink" : "soft" }).style.stroke = "none";
          if (done) P.line([[c.guess, y], [m, y]], "cx");
          if (on || done) P.dot(on ? guess.val() : said[c.key], y, { cls: "ink ring", r: 7.5 });
          if (done) { P.line([[c.guess, y - 0.42], [c.guess, y + 0.42]], "ink thick"); P.dot(m, y, { cls: "cx", r: 5 }); }
        });
        const name = (x, t) => { S("text", { x, y: 19, class: "tx ink" }, P.svg).textContent = t; }, dot = (x, r, cls) => S("circle", { cx: x, cy: 14, r, class: "dt " + cls }, P.svg);   // the key stands above the rows
        dot(9, 7.5, "ink ring"); name(22, "you"); S("path", { d: "M67 4v20", class: "ln ink thick" }, P.svg); name(75, "estimate"); dot(154, 5, "cx"); name(164, "new run");
      }
    });

    function next() { const i = CASES.indexOf(now), after = CASES.map((_, k) => CASES[(i + 1 + k) % CASES.length]); show((after.find(c => said[c.key] == null) || after[0]).key); }
    function show(k) { now = CASES.find(c => c.key === k); pick.set(k, true); guess.set(said[k] == null ? 0 : said[k]); paint(); }
    function run() {
      const p = said[now.key] = guess.val(), m = change(now), off = Math.abs(p - m);
      if (off <= 0.1 * Math.abs(m) + 1e-9) L.win("a");
      if (now.key === "buy" && off <= 0.2) L.win("b");
      if (now.key === "dear") L.win("c");
      if (CASES.every(c => said[c.key] != null)) L.win("d");
      paint();
    }
    function paint() {
      const c = now, done = said[c.key] != null, seen = CASES.filter(x => said[x.key] != null), num = t => ({ t, nr: true });
      L.say(!done ? c.ask + " By how much does the yearly cost change?" : "<b>New run: " + mio(change(c)) + ".</b> Estimate: " + c.how + " =\u00a0" + mio(c.guess) + ". " + c.why + (seen.length === CASES.length ? " <b>All eight:</b> every limit lies at or above its estimate, every price at or below." : ""));
      go.textContent = done ? "Next change" : "Run the model";
      const row = (name, k, f) => [name, num(f(PLAN[k])), num(POSTER[k].toFixed(1)), num(done ? f(c.run[k]) : "?")];
      table.set({ caption: "The parts are rounded and add up to 31.9.", head: ["", num("Poster"), num("Million $"), num("New run")], rows: [row("Wind", "wind", mw), row("Solar", "solar", mw), row("Battery", "battery", mw), row("Bought", "bought", gwh),
        ["A year", "", num(POSTER.cost.toFixed(1)), num(done ? "$" + cost(c.run, c.price).toFixed(1) + " million" : "?")]] });
      table.el.querySelector("caption").style.textAlign = "left";
      plane.aria("One row for each change, in million dollars a year. In question: " + c.name + ". " + seen.map(x => x.name + ": you " + mio(said[x.key], 1) + ", estimate " + mio(x.guess) + ", new run " + mio(change(x))).join("; ") + ".");
      plane.render();
    }
    L.goals([
      ["a", "Predict a new run to within a tenth of its value."],
      ["b", "One price rises by half and the plan stays the same. Find it, and predict its effect to within $0.2 million."],
      ["c", "One change costs less than a quarter of its estimate. Find it. What does the plan do?"],
      ["d", "Answer all eight. For the limits, on which side of the estimate do the new runs lie? And for the prices?"]
    ]);
    L.demo(st => { said = st === "mid" ? { share95: 4.5, share85: -3.8, line: 0.5, dear: 1.2, buy: 1.6 } : {}; show(st === "mid" ? "line" : "share95"); return true; });
    show("share95");
  });
})();
