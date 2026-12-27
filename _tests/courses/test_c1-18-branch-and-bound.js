// The labs of the session on branch and bound: relaxations against enumeration, the rules, every tree and every order that a reader can build.
const assert = require("node:assert"), M = require("../../assets/learn/courses/energy-optimization/18-branch-and-bound.js");
const near = (a, b, t) => assert.ok(a === b || Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const { THREE, FIVE, relax, Search, whole, fractional, halving, turns } = M;
const states = n => Array.from({ length: 2 ** n }, (_, k) => Array.from({ length: n }, (_, i) => (k >> i) & 1));

// a second way to price a relaxation: fill the load in steps of 2.5 MW, always from the cheapest unit that has room
function steps(S, fix) {
  const p = S.c.map(() => 0); let z = fix.reduce((s, f, i) => s + (f === 1 ? S.on[i] : 0), 0);
  for (let q = 0; q < S.D; q += 2.5) {
    const i = S.c.map((c, i) => [fix[i] === 0 || p[i] >= S.cap[i] ? Infinity : fix[i] === 1 ? c : c + S.on[i] / S.cap[i], i]).sort((a, b) => a[0] - b[0])[0];
    if (i[0] === Infinity) return Infinity; p[i[1]] += 2.5; z += 2.5 * i[0];
  }
  return z;
}
const plans = S => states(S.c.length).map(u => ({ u, z: relax(S, u).z })), best = S => Math.min(...plans(S).map(p => p.z));
// every node: value by the second method; no plan of the node is cheaper; an integer solution is its cheapest plan; at most one value is fractional
for (const S of [THREE, FIVE]) {
  const n = S.c.length, all = plans(S);
  (function walk(fix, i) {
    if (i < n) return [null, 0, 1].forEach(v => walk(fix.concat([v]), i + 1));
    const r = relax(S, fix), inside = all.filter(p => fix.every((f, k) => f === null || f === p.u[k])).map(p => p.z), low = Math.min(...inside);
    near(r.z, steps(S, fix)); assert.ok(r.z <= low + 1e-6); if (whole(r)) near(r.z, low); if (r.z === Infinity) assert.equal(low, Infinity);
    if (r.u) { assert.ok(r.u.filter(x => x > 1e-9 && x < 1 - 1e-9).length <= 1); r.u.forEach(x => assert.ok(x >= 0 && x <= 1 + 1e-9)); }
  })([], 0);
}
// the numbers of the page
const at = (S, fix, z, u) => { const r = relax(S, fix); near(r.z, z); if (u) r.u.forEach((x, i) => near(x, u[i], 5e-4)); }, _ = null;
at(THREE, [_, _, _], 3512.5, [1, 0.375, 0]); at(THREE, [_, 1, _], 3700, [1, 1, 0]); at(THREE, [_, 0, _], 3910, [1, 0, 0.6]); at(THREE, [_, _, 0], 3512.5); at(THREE, [_, _, 1], 3612.5); at(THREE, [0, _, _], 5050, [0, 1, 1]);
assert.deepEqual(plans(THREE).map(p => p.z).filter(isFinite).sort((a, b) => a - b), [3700, 3800, 3950, 5050]); near(best(FIVE), 4000);
assert.equal(plans(FIVE).filter(p => isFinite(p.z)).length, 23); at(FIVE, [_, _, _, _, _], 3850); at(FIVE, [_, _, _, _, 0], 3950); at(FIVE, [_, _, _, _, 1], 4030);

// play a search by hand: choose(T) gives the node and the unit; after every step the two bounds enclose the optimum and the best bound does not fall
function play(S, choose) {
  const T = Search(S), z = best(S); let low = -Infinity; T.sweep();
  while (T.open().length) { const [n, j] = choose(T); T.split(n, j); T.sweep(); const b = T.low(); assert.ok(b >= low - 1e-9 && b <= z + 1e-9 && (!T.best || T.best.z >= z - 1e-9)); low = b; }
  near(T.best.z, z); near(T.low(), z); near(T.gap(), 0); assert.equal(T.settled(), 2 ** S.c.length); assert.equal(T.waste, 0); return T;
}
// every sequence of choices: play one to its end, and put the choices that it did not make on the pile
function every(S, options, seen) {
  const pile = [[]]; let n = 0;
  while (pile.length) {
    const w = pile.pop(); let k = 0; n++;
    seen(play(S, T => { const o = options(T); if (k === w.length) { for (let i = 1; i < o.length; i++) pile.push(w.concat([i])); w.push(0); } return o[w[k++]]; }));
  }
  return n;
}
const sorted = s => Array.from(s).sort((a, b) => a - b);
// three units: every node and every unit that is still free. Relaxations by the first unit, as on the page
const sizes = {}, three = every(THREE, T => T.open().flatMap(n => n.fix.map((f, j) => [n, j]).filter(c => c[0].fix[c[1]] === null)), T => { const j = T.nodes[0].by; (sizes[j] = sizes[j] || new Set()).add(T.nodes.length); });
assert.deepEqual([0, 1, 2].map(j => sorted(sizes[j])), [[5, 9], [3], [7, 9, 11]]);
// five units, always split by the unit with a fractional value: relaxations until the proof and until the first plan
const proof = new Set(), first = new Set(), five = every(FIVE, T => T.open().map(n => [n, fractional(n)]), T => { proof.add(T.nodes.length); first.add(T.first); });
assert.deepEqual(sorted(proof), [7, 9, 11, 13, 15, 17]); assert.deepEqual(sorted(first), [5, 7]);
// the three orders of the groups
const lowest = T => T.open().sort((a, b) => a.z - b.z)[0], newest = T => T.open().slice(-1)[0], off = T => { const o = T.open(), up = o[o.length - 1].up; return o.find(n => n.up === up); };
[[lowest, 7, 7], [newest, 15, 5], [off, 9, 7]].forEach(([next, p, f]) => { const T = play(FIVE, T => { const n = next(T); return [n, fractional(n)]; }); assert.deepEqual([T.nodes.length, T.first], [p, f]); });

// places: the parent stands between its children, no two nodes of one tree share a place, and all stay inside the frame
const spots = (T, place) => { const x = T.nodes.map(place); x.forEach(v => assert.ok(v > 0 && v < 1)); T.nodes.forEach((n, i) => { if (n.kids) assert.ok(place(n.kids[0]) < x[i] && x[i] < place(n.kids[1])); }); assert.equal(new Set(x.map(v => v.toFixed(6))).size, x.length); };
const turn = turns(FIVE); every(FIVE, T => T.open().map(n => [n, fractional(n)]), T => spots(T, turn)); play(THREE, T => { const n = T.open()[0]; return [n, n.fix.lastIndexOf(null)]; }) && every(THREE, T => [[T.open()[0], T.open()[0].fix.lastIndexOf(null)]], T => spots(T, halving));
console.log("c1-18-branch-and-bound: ok, " + three + " ways through the tree of three units, " + five + " through the tree of five");
