// The lab of the session on a new line: the numbers of the page from the lab's own model, then the same results by trying every dispatch.
const assert = require("node:assert"), M = require("../../assets/learn/courses/energy-optimization/23-networks.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);

// one hour with 300 MW: output of plant 1 and plant 3, flow on the direct line and on the old path
[[0, 300, 0, null, 300], [100, 150, 150, 100, 50], [120, 180, 120, 120, 60], [150, 225, 75, 150, 75], [200, 300, 0, 200, 100], [250, 300, 0, 200, 100]].forEach(([size, p1, p3, direct, path]) => {
  const h = M.dispatch("line", size, 300); near(h.p1, p1); near(h.p3, p3); near(h.path, path); if (direct === null) assert.equal(h.direct, null); else near(h.direct, direct);
});
// the year: congestion cost and the saving of the next megawatt
[[0, 6, null], [50, 34.14, 262800], [100, 21, 150000], [150, 13.5, 150000], [200, 6, 30000], [250, 4.5, 30000], [300, 3, 30000], [350, 1.5, 30000], [400, 0, 0], [450, 0, 0]].forEach(([size, congestion, next]) => {
  const y = M.year("line", size, 8000); near(y.congestion / 1e6, congestion); if (next === null) assert.equal(y.next, null); else near(y.next, next);
});
[[100, 21.8], [200, 7.6], [300, 5.4], [400, 3.2]].forEach(([size, total]) => near(M.year("line", size, 8000).total / 1e6, total));
near(M.year("path", 300, 8000).total / 1e6, 4.8); near(M.year("path", 300, 10000).total / 1e6, 6); near(M.year("battery", 1, 0).next, 1000 * (30 - 10 / 0.85)); near(M.year("battery", 1, 0).cost, 124000);

// the same by trying every megawatt of plant 1, with the flows from the angles: equal angle differences over both paths
const RUN = [10, 30];
function flows(p1, line) {                       // reactance 1 on every line, angle 0 at bus 3: the angle at bus 1 that sends p1
  if (!line) return [null, p1];
  let low = 0, high = 3 * p1 + 1;                // the old path gives angle / 2, the direct line angle / 1
  for (let k = 0; k < 80; k++) { const mid = (low + high) / 2; if (mid / 2 + mid > p1) high = mid; else low = mid; }
  return [low, low / 2];
}
function hour(kind, size, load) {                // least cost, output of plant 1
  let best = null; const room = kind === "path" ? 300 + size : 300, built = kind === "line" && size > 0;
  for (let p1 = 0; p1 <= load; p1++) {
    const [direct, path] = flows(p1, built); if (path > room + 1e-6 || (built && direct > size + 1e-6)) continue;
    const store = kind === "battery" ? Math.min(size, load - p1) : 0, cost = RUN[0] * p1 + RUN[1] * (load - p1 - store) + RUN[0] / 0.85 * store;
    if (!best || cost < best.cost - 1e-6) best = { cost, p1 };
  }
  return best;
}
const FREE = M.LOADS.reduce((s, d, i) => s + M.HOURS[i] * RUN[0] * d, 0); near(FREE / 1e6, 23.64);
const yearly = (kind, size) => M.LOADS.reduce((s, d, i) => s + M.HOURS[i] * hour(kind, size, d).cost, 0) - FREE;
for (const kind of ["line", "path", "battery"]) for (let size = 0; size <= 500; size += 10) {
  M.LOADS.forEach(d => { const a = M.dispatch(kind, size, d), b = hour(kind, size, d); assert.equal(Math.floor(a.p1 + 1e-6), b.p1, kind + size + "/" + d); near(a.p1 + a.p3 + a.battery, d); assert.ok(a.path <= a.room + 1e-6 && (a.direct === null || a.direct <= size + 1e-6)); });
  near(M.year(kind, size, 0).congestion, yearly(kind, size), 1);
}
// whether the line holds plant 1 back: one more megawatt of it then helps
for (let size = 10; size <= 500; size += 10) near(M.year("line", size, 0).short, M.LOADS.reduce((h, d, i) => h + (hour("line", size + 2, d).p1 > hour("line", size, d).p1 ? M.HOURS[i] : 0), 0));

// every position of the controls: the best plan, and the four tasks
const sizes = Array.from({ length: 50 }, (_, k) => 10 * (k + 1)), none = M.year("line", 0, 0).total; near(none / 1e6, 6);
assert.equal(sizes.find(s => M.year("line", s, 8000).congestion <= none + 1e-6), 200);
for (let price = 2000; price <= 20000; price += 1000) {
  const best = sizes.reduce((a, b) => (M.year("line", b, price).total < M.year("line", a, price).total - 1e-6 ? b : a)), total = M.year("line", best, price).total;
  assert.equal(best, 400); assert.equal(Math.sign(Math.round(none - total)), Math.sign(15000 - price));
  const path = M.year("path", 300, price).total; assert.equal(Math.sign(Math.round(none - path)), Math.sign(10000 - price)); assert.equal(sizes.find(s => M.year("path", s, price).congestion < 1), 300);
}
assert.ok(sizes.every(s => M.year("battery", s, 8000).total > none));
console.log("c1-23-networks: ok");
