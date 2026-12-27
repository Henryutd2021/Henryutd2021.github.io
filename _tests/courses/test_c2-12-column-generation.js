// The column generation session's lab: the numbers of the page from the lab's own model, and that model against the dual of every master it can meet.
const assert = require("node:assert"), M = require("../../assets/learn/courses/large-scale-optimization/12-column-generation.js");
const near = (a, b, t) => assert.ok(a === b || Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const key = p => p.key, plans = (...k) => M.ALL.filter(p => k.includes(p.key)), caps = [];
for (let c = M.CAP[0]; c <= M.CAP[1]; c += M.CAP[2]) caps.push(c);
assert.ok(caps.length > 10 && caps.includes(164) && caps.includes(128) && ![80, 140, 200].some(c => caps.includes(c)));
assert.deepEqual(M.ALL.map(p => [p.key, p.c, p.t]), [["A-coal", 2000, 100], ["A-gas", 5000, 40], ["B-coal", 2500, 100], ["B-gas", 4300, 40]]);

// the two rounds of the page at 164 tonnes
let m = M.master(M.START, 164); assert.deepEqual(M.START.map(key), ["A-coal", "B-gas"]);
near(m.value, 6300); near(m.price, 0); near(m.t, 140); near(m.beat.A, 2000); near(m.beat.B, 4300); near(M.bound(0, 164), 4500);
assert.deepEqual(M.ask(M.START, 0).map(x => [x.p.key, x.gain]), [["B-coal", 1800]]);
m = M.master(plans("A-coal", "B-gas", "B-coal"), 164);
near(m.value, 5580); near(m.price, 30); near(m.t, 164); near(m.weight["B-coal"], 0.4); near(m.weight["B-gas"], 0.6); near(m.weight["A-coal"], 1); near(m.beat.A, 5000); near(m.beat.B, 5500);
near(M.bound(30, 164), 5580); assert.equal(M.ask(plans("A-coal", "B-gas", "B-coal"), 30).length, 0);
// at 128 tonnes the first two plans fit no mix, and the cleanest plan of region A repairs it
assert.deepEqual(M.master(M.START, 128), { ok: false, least: 140 }); assert.deepEqual(M.ask(M.START, null).map(x => x.p.key), ["A-gas"]);
m = M.master(plans("A-coal", "A-gas", "B-gas"), 128); near(m.value, 6900); near(m.price, 50); near(m.weight["A-coal"], 0.8); near(M.bound(50, 128), 6900); assert.equal(M.ask(plans("A-coal", "A-gas", "B-gas"), 50).length, 0);

// a second method: the value of a master is the maximum of -cap price + sum of the least charged costs, which lies at 0 or where two plans of a region tie
function dual(set, cap) {
  const at = [0]; set.forEach(p => set.forEach(q => { if (p.r === q.r && p.t > q.t) at.push((q.c - p.c) / (p.t - q.t)); }));
  const g = x => ["A", "B"].reduce((s, r) => s + Math.min(...set.filter(p => p.r === r).map(p => p.c + x * p.t)), 0) - cap * x;
  const v = at.filter(x => x >= 0).map(x => [g(x), x]).sort((a, b) => b[0] - a[0])[0]; return { value: v[0], price: v[1], g };
}
const some = list => list.map(p => [p]).concat([list]), sets = some(plans("A-coal", "A-gas")).flatMap(a => some(plans("B-coal", "B-gas")).map(b => a.concat(b)));
assert.equal(sets.length, 9); let met = 0, none = 0;
for (const set of sets) for (const cap of caps) {
  const s = M.master(set, cap), least = ["A", "B"].reduce((t, r) => t + Math.min(...set.filter(p => p.r === r).map(p => p.t)), 0);
  assert.equal(s.ok, least <= cap); if (!s.ok) { none++; near(s.least, least); continue; }
  const d = dual(set, cap); met++; near(s.value, d.value); near(s.price, d.price);
  for (const r of ["A", "B"]) near(set.filter(p => p.r === r).reduce((t, p) => t + s.weight[p.key], 0), 1);           // convexity rows
  near(set.reduce((t, p) => t + s.weight[p.key] * p.c, 0), s.value); near(set.reduce((t, p) => t + s.weight[p.key] * p.t, 0), s.t); assert.ok(s.t <= cap + 1e-9);
  assert.ok(set.filter(p => s.weight[p.key] > 1e-9).length <= 3);                                                      // at most one region mixes
  near(s.value + M.ask(set, s.price).reduce((t, x) => t - x.gain, 0), M.bound(s.price, cap));                           // the bound of the round, both ways
}
assert.deepEqual([met, none], [76, 41]);                                                                                // 9 sets of plans, 13 caps

// every price the lab can send proves a true bound; only 30 dollars proves the least cost at 164 tonnes
for (const cap of caps) for (let x = 0; x <= M.TOP; x++) { near(M.bound(x, cap), dual(M.ALL, cap).g(x)); assert.ok(M.bound(x, cap) <= M.least(cap) + 1e-9); }
assert.deepEqual(Array.from({ length: M.TOP + 1 }, (_, x) => x).filter(x => M.bound(x, 164) > M.least(164) - 0.5), [30]);
near(M.master(M.START.concat(M.ask(M.START, 30).map(x => x.p)), 164).value, 6300);                                      // and leaves the mix as it was

// the rounds of the lab at every cap: they end, and bound, least cost and mix stay in this order
function rounds(cap, set, sent) {
  set = set || M.START.slice(); sent = sent || [];
  for (let k = 1; k < 9; k++) {
    const s = M.master(set, cap), low = Math.max(-Infinity, ...sent.map(x => M.bound(x, cap)));
    assert.ok(low <= M.least(cap) + 1e-9 && (!s.ok || s.value >= M.least(cap) - 1e-9));
    if (s.ok && s.value - low < 0.5) return { set, sent, k };
    if (s.ok) sent.push(s.price); set = set.concat(M.ask(set, s.ok ? s.price : null).map(x => x.p));
  }
  throw new Error("no end at " + cap);
}
for (const cap of caps) { const r = rounds(cap); assert.ok(r.k <= 5); near(M.master(r.set, cap).value, M.least(cap)); }
const end = rounds(164), closed = caps.filter(c => { const s = M.master(end.set, c); return s.ok && s.value - Math.max(...end.sent.map(x => M.bound(x, c))) < 0.5; });
assert.deepEqual(end.sent, [0, 30]); assert.deepEqual(closed, caps.filter(c => c > 140));                               // goal c: from 146 tonnes up
const low = rounds(128); assert.ok(M.master(low.set, 128).weight["A-coal"] > 0.79 && M.master(low.set, 128).weight["A-coal"] < 0.81);   // goal d
console.log("c2-12-column-generation: ok");
