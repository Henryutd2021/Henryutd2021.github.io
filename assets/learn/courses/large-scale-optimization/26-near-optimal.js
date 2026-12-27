/* 26-near-optimal.js — the lab of session 26: all plans of the small system whose cost stays within a slack of the least cost, in the
   plane of wind and solar; gas is what is missing to 100 units. The reader moves a plan and the slack. The bars show the range of
   each number over the near-optimal set, the readouts what the slack pays for: gas in place of solar, and wind left unused. A plan
   can lie inside all three ranges and outside the set. Wind costs 40 a unit, solar 50, gas 60; at most 60 units of wind and of solar.
   Pure model (Node: _tests/courses/test_c2-26-near-optimal.js): plan, cost, spent, slack, rows, corners, ranges, inside. */
(function () {
  "use strict";
  const COST = [40, 50, 60], MOST = 60, NEED = 100, LEAST = 4400, E = 1e-6;
  const plan = (w, s) => [w, s, NEED - w - s], cost = p => p.reduce((t, v, i) => t + v * COST[i], 0), slack = e => LEAST * e;
  // what a plan costs more than the optimum: 60 - 50 for each unit of gas, 50 - 40 for each unit of wind left unused
  const spent = p => [(COST[2] - COST[1]) * p[2], (COST[1] - COST[0]) * (MOST - p[0])];
  // rows a w + b s <= c: no negative number, the two limits, no negative gas, and with a slack the cost limit
  const rows = e => [[-1, 0, 0], [0, -1, 0], [1, 0, MOST], [0, 1, MOST], [1, 1, NEED]].concat(e == null ? [] : [[COST[0] - COST[2], COST[1] - COST[2], LEAST + slack(e) - COST[2] * NEED]]);
  // the corners of the near-optimal set, in order around it: where two rows bind and no row is violated
  function corners(e) {
    const R = rows(e), out = [];
    R.forEach((p, i) => R.slice(i + 1).forEach(q => {
      const d = p[0] * q[1] - p[1] * q[0]; if (Math.abs(d) < 1e-12) return;
      const x = (p[2] * q[1] - p[1] * q[2]) / d, y = (p[0] * q[2] - p[2] * q[0]) / d;
      if (R.every(r => r[0] * x + r[1] * y <= r[2] + E) && !out.some(c => Math.hypot(c[0] - x, c[1] - y) < 1e-4)) out.push([x, y]);
    }));
    const m = [0, 1].map(k => out.reduce((t, c) => t + c[k], 0) / out.length);
    return out.sort((a, b) => Math.atan2(a[1] - m[1], a[0] - m[0]) - Math.atan2(b[1] - m[1], b[0] - m[0]));
  }
  // smallest and largest wind, solar and gas: a linear quantity takes them at corners
  const ranges = e => { const c = corners(e).map(q => plan(q[0], q[1])); return [0, 1, 2].map(i => [Math.min(...c.map(p => p[i])), Math.max(...c.map(p => p[i]))]); };
  const inside = (p, r) => p.every((v, i) => v >= r[i][0] - 1e-4 && v <= r[i][1] + 1e-4);
  if (typeof module !== "undefined" && module.exports) module.exports = { COST, MOST, NEED, LEAST, plan, cost, slack, spent, rows, corners, ranges, inside };
  if (typeof window === "undefined" || !window.CX) return;

  const CX = window.CX, NAME = ["wind", "solar", "gas"], HUE = ["wind", "solar", "mid"];
  const one = v => { const r = Math.round(v * 10) / 10; return (Math.abs(r) < 0.05 ? 0 : r).toLocaleString("en-US", { maximumFractionDigits: 1 }); };
  const usd = v => (Math.round(v) < 0 ? "\u2212" : "") + "$" + Math.abs(Math.round(v)).toLocaleString("en-US"), pct = v => (100 * v).toFixed(1) + "%";
  CX.lab("c2-26-near-optimal", function (L) {
    let e = 0.05, p = plan(60, 40), outline = false, next = 0, set, r;
    const tall = (a, b) => L.stage.clientWidth < 480 ? b : a, extra = () => cost(p) - LEAST, left = () => slack(e) - extra();
    const box = (a, b, c, d) => [[a, c], [b, c], [b, d], [a, d]];

    const plane = CX.Plane(L.stage, {
      x: [20, 66], y: [0, 66], xlabel: "Wind, units", ylabel: "Solar, units", get ratio() { return tall(0.66, 0.95); }, max: 440,
      draw(P) {
        P.half(rows(), "soft faint");
        const slope = (a, b) => Math.atan2(P.py(0) - P.py(a), P.px(b) - P.px(0)) * 180 / Math.PI;
        [20, 40].forEach(g => { P.wall(1, 1, NEED - g, "soft thin"); P.text(g === 20 ? 24 : 22, NEED - g - (g === 20 ? 24 : 22), "gas " + g, { dx: 4, dy: -4, rot: slope(1, 1) }); });
        P.wall(1, 1, NEED, "soft"); P.text(44, 56, "no gas", { dx: 5, dy: -5, rot: slope(1, 1) });
        if (set.length > 2) P.poly(set, "cx");
        const c = rows(e)[5]; P.wall(c[0], c[1], c[2], "warn");
        if (outline) { const q = CX.polygon([[-1, 0, -r[0][0]], [1, 0, r[0][1]], [0, -1, -r[1][0]], [0, 1, r[1][1]], [1, 1, NEED - r[2][0]], [-1, -1, r[2][1] - NEED]], { x: P.x, y: P.y }); if (q.length > 2) P.line(q.concat([q[0]]), "ink dash"); }
        set.forEach(q => P.dot(q[0], q[1], { r: 5, cls: "ring cx" }));
        P.dot(p[0], p[1], { r: 8, cls: left() < -0.5 ? "bad" : extra() < 0.5 ? "good" : "ink" });
      }
    });
    const bars = CX.Plane(L.stage, {
      x: [0, 60], y: [0, 3], ticks: false, get ratio() { return tall(0.22, 0.36); }, margin: { l: 58, r: 88, t: 4, b: 4 },
      draw(P) {
        [0, 1, 2].forEach(i => {
          const y = 2.5 - i;
          P.poly(box(0, 60, y - 0.2, y + 0.2), "soft faint"); P.poly(box(r[i][0] - 0.25, r[i][1] + 0.25, y - 0.2, y + 0.2), HUE[i] + " solid");
          P.text(0, y, NAME[i], { anchor: "end", dx: -10, dy: 5 }); P.text(60, y, r[i][1] - r[i][0] < 0.05 ? one(r[i][0]) : one(r[i][0]) + " to " + one(r[i][1]), { dx: 10, dy: 5 });
          P.dot(Math.min(60, p[i]), y, { r: 6, cls: p[i] < r[i][0] - 1e-4 || p[i] > r[i][1] + 1e-4 ? "bad" : "ink" });
        });
      }
    });

    L.reads({ mix: "Wind, solar, gas", cost: "Cost of the plan", limit: ["Cost limit", "warn"], over: "Above the least cost", gas: ["Spent on gas", "mid"], wind: ["Spent on unused wind", "wind"], left: "Left of the slack" });
    function words() {
      const x = extra(), d = left(), in3 = inside(p, r);
      if (x < 0.5) return ["The least-cost plan. " + (e ? "Nothing of the slack is spent." : "Without a slack it is the only plan."), "ok"];
      if (d < -0.5 && in3) return ["Each of the three numbers lies within its range, and the plan is too expensive. Its deviations cost " + usd(x) + ", and the slack is " + usd(slack(e)) + ".", "no"];
      if (d < -0.5) {
        const i = [0, 1, 2].find(k => p[k] < r[k][0] - 1e-4 || p[k] > r[k][1] + 1e-4), few = p[i] < r[i][0];
        return ["Outside the near-optimal set. No plan within the slack has so " + (few ? "little " : "much ") + NAME[i] + ".", "no"];
      }
      if (d < 0.5) return ["The slack is spent. " + (p[2] >= r[2][1] - 1e-4 ? "No plan within it has more gas." : p[0] <= r[0][0] + 1e-4 ? "No plan within it has less wind." : p[1] < 1e-4 ? "The plan has no solar." : "Another unit of gas needs another unit of wind."), "ok"];
      return ["Within the slack. The deviations from the optimum cost " + usd(x) + ", and " + usd(d) + " are left for others."];
    }
    function paint() {
      const s = spent(p); L.say(...words());
      L.read("mix", p.map(one).join(", ")); L.read("cost", usd(cost(p))); L.read("limit", usd(LEAST + slack(e))); L.read("over", pct(extra() / LEAST), left() < -0.5 ? "no" : "");
      L.read("gas", usd(s[0])); L.read("wind", usd(s[1])); L.read("left", usd(left()), left() < -0.5 ? "no" : "ok");
      plane.aria("Plane of wind and solar. The plan has " + p.map((v, i) => one(v) + " units of " + NAME[i]).join(", ") + " and costs " + pct(extra() / LEAST) + " more than the least cost; the slack is " + pct(e) + ". Arrow keys move the plan.");
      bars.aria("Ranges within the slack: " + r.map((q, i) => NAME[i] + " " + one(q[0]) + " to " + one(q[1])).join(", ") + ".");
      plane.render(); bars.render();
      const five = Math.abs(e - 0.05) < 1e-9;
      if (five && left() > -0.5 && p[2] >= 20 - 1e-6) L.win("gas");
      if (five && left() < -0.5 && inside(p, r)) L.win("both");
      if (left() > -0.5 && p[1] < 1e-6 && e < 0.0915) L.win("sun");
    }
    const refresh = () => { set = corners(e); r = ranges(e); next = 0; };
    // the plan stays feasible; the pointer goes to whole units and to corners of the near-optimal set, the keys go step by step
    function move(x, y, key) {
      const near = key ? null : set.find(q => Math.hypot(q[0] - x, q[1] - y) < 1.3);
      let w = Math.min(MOST, x), s = Math.min(MOST, y);
      if (near) [w, s] = near;
      else {
        if (!key) { w = Math.round(w); s = Math.round(s); }
        if (w + s > NEED) { if (key && Math.abs(s - p[1]) > 1e-9) w = NEED - s; else if (key) s = NEED - w; else { w = Math.min(MOST, Math.max(NEED - MOST, Math.round((w - s + NEED) / 2))); s = NEED - w; } }
      }
      p = plan(w, s); paint();
    }
    plane.drag({ at: () => [p[0], p[1]], set: move, step: [1, 1] });
    const how = L.slider({ label: "Cost slack", min: 0, max: 12, step: 0.1, value: 5, fmt: v => v.toFixed(1) + "%", onChange: v => { e = Math.round(v * 10) / 1000; refresh(); paint(); } });
    const show = L.check("Outline of all plans with each number within its range", v => { outline = v; paint(); }, false);
    L.button("Next corner", () => { const q = set[next % set.length]; next = (next + 1) % set.length; p = plan(q[0], q[1]); paint(); }, true);
    L.button("Least cost", () => { p = plan(60, 40); paint(); });
    L.goals([["gas", "Slack 5%: find a plan within the slack that has at least 20 units of gas."],
      ["both", "Slack 5%: find a plan that costs too much although each of its three numbers lies within its range."],
      ["sun", "Find the smallest slack that allows a plan without solar, and move the plan there."]]);
    refresh(); paint();
    L.demo(st => {
      const put = (v, w, s, o) => { e = v; how.set(100 * v); outline = o; show.set(o, true); refresh(); p = plan(w, s); paint(); return true; };
      if (st === "mid") return put(0.05, 60, 25, false);
      if (st === "start") return put(0.05, 60, 40, false);
      if (st === "both") return put(0.05, 44, 40, true);
      if (st === "sun") return put(0.091, 60, 0, true);
      if (st === "zero") return put(0, 60, 40, true);
      if (st === "far") return put(0.12, 25, 60, false);
    });
  });
})();
