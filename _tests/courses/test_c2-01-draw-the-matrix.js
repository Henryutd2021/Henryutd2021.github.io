// The first lab of the course: the size of the matrix against its formula, the independent parts against a search of its own for every choice of
// what is taken out, and the claims of the page and of the lab about the two borders.
const assert = require("node:assert"), K = require("../../assets/learn/courses/large-scale-optimization/01-draw-the-matrix.js");
const groups = Object.keys(K.GROUPS), subsets = []; for (let s = 0; s < 1 << groups.length; s++) subsets.push(groups.filter((_, i) => s >> i & 1));
const off = list => Object.fromEntries(list.map(g => [g, true])), key = list => list.join("");

// a second method: breadth-first search from row to column to row, without the rows and columns that are taken out; it returns the parts as sets of rows
function search(M, rowOut, colOut) {
  const inRow = M.rows.map(() => []), inCol = M.cols.map(() => []), seen = new Set(), found = [];
  M.nz.forEach(([i, j]) => { if (!rowOut(i) && !colOut(j)) { inRow[i].push(j); inCol[j].push(i); } });
  M.rows.forEach((_, i) => {
    if (seen.has(i) || !inRow[i].length) return;
    const part = [i]; seen.add(i);
    for (let q = 0; q < part.length; q++) for (const j of inRow[part[q]]) for (const r of inCol[j]) if (!seen.has(r)) { seen.add(r); part.push(r); }
    found.push(part.sort((a, b) => a - b).join(" "));
  });
  return found;
}

for (let T = 2; T <= 8; T++) {
  const M = K.matrix(T), R = 2, G = 3, L = 1, rows = T * (R + R * G + 2 * L) + 1, cols = R * G + L + T * (R * G + R + 2 * L);
  assert.equal(M.rows.length, rows); assert.equal(M.cols.length, cols); assert.equal(M.nz.length, 30 * T);
  assert.equal(new Set(M.nz.map(String)).size, M.nz.length); M.nz.forEach(([i, j]) => assert.ok(M.rows[i] && M.cols[j]));
  if (T === 4) assert.deepEqual([rows, cols, M.nz.length], [41, 47, 120]);
  const kinds = {};
  for (const s of subsets) {
    const P = K.parts(M, off(s)), out = s.map(g => K.GROUPS[g]);
    const found = search(M, i => out.includes(M.rows[i].kind), j => out.includes(M.cols[j].kind));
    assert.equal(P.n, found.length);
    assert.deepEqual(P.size.map((_, k) => M.rows.map((_, i) => i).filter(i => P.row[i] === k).join(" ")).sort(), found.sort());
    P.size.forEach(([r, c], k) => { assert.equal(P.row.filter(x => x === k).length, r); assert.equal(P.col.filter(x => x === k).length, c); });
    M.nz.forEach(([i, j]) => { const gone = out.includes(M.rows[i].kind) || out.includes(M.cols[j].kind); if (!gone) assert.equal(P.row[i], P.col[j]); });
    M.rows.forEach((o, i) => { if (out.includes(o.kind)) assert.equal(P.row[i], -1); }); M.cols.forEach((o, j) => { if (out.includes(o.kind)) assert.equal(P.col[j], -1); });
    (kinds[K.kindOf(M, P)] = kinds[K.kindOf(M, P)] || []).push(key(s));
  }
  // what the lab says about every choice: one choice separates the periods, one the regions; without a fixed variable only the plants come apart
  assert.deepEqual(kinds, { one: ["", "K", "X", "KX", "XF", "KXF", "E", "KE", "XE"], period: ["KXE"], region: ["XFE"], both: ["KXFE"], plants: ["EB", "XEB", "FEB", "XFEB"],
    outputs: ["KEB", "KXEB", "KFEB", "KXFEB"], mixed: ["F", "KF", "FE", "KFE", "B", "KB", "XB", "KXB", "FB", "KFB", "XFB", "KXFB"] });

  // the table on the page, for every number of periods; its counts of columns and rows for 4 periods
  const n = s => K.parts(M, off(s)).n, count = (s, list) => M[list].filter(o => s.map(g => K.GROUPS[g]).includes(o.kind)).length;
  assert.deepEqual([[], ["K", "X"], ["E"], ["K", "X", "E"], ["X", "F", "E"], ["E", "B"]].map(n), [1, 1, 1, T, 2, 7]);
  assert.deepEqual([n(["K", "E"]), n(["X", "E"]), n(["X", "F"])], [1, 1, 1]);
  // the note after the lab: no single choice separates the periods or the regions; pricing the balances alone gives six parts, fixing the flows alone two
  assert.deepEqual(groups.map(g => [g, n([g])]), [["K", 1], ["X", 1], ["F", 2], ["E", 1], ["B", 6]]);
  groups.forEach(g => assert.ok(!["period", "region", "both"].includes(K.kindOf(M, K.parts(M, off([g]))))));
  assert.equal(count(["K", "X"], "cols"), 7); assert.equal(count(["X", "F"], "cols"), 2 * T + 1); assert.equal(count(["E", "B"], "rows"), 2 * T + 1);
  if (T === 4) assert.deepEqual([count(["X", "F"], "cols"), count(["E", "B"], "rows")], [9, 9]);

  // the border of the periods is as small as possible: with any one of its columns or its row back in place, the periods are tied again
  const border = M.cols.map((o, j) => j).filter(j => ["capacity", "linkcap"].includes(M.cols[j].kind)), cap = M.rows.findIndex(o => o.kind === "cap");
  assert.equal(search(M, i => i === cap, j => border.includes(j)).length, T);
  assert.equal(search(M, () => false, j => border.includes(j)).length, 1);
  border.forEach(b => assert.equal(search(M, i => i === cap, j => j !== b && border.includes(j)).length, 1));
  // the same for the regions: every flow and the capacity of the link are needed
  const link = M.cols.map((o, j) => j).filter(j => ["flow", "linkcap"].includes(M.cols[j].kind));
  assert.equal(search(M, i => i === cap, j => link.includes(j)).length, 2);
  link.filter(j => M.cols[j].kind === "flow").forEach(b => assert.equal(search(M, i => i === cap, j => j !== b && link.includes(j)).length, 1));

  // the four orders: permutations; the spans cover everything; sorted by period (region, plant), the parts stand on the diagonal
  for (const by of Object.keys(K.ORDERS)) {
    const A = K.arrange(M, by);
    for (const [S, len] of [[A.row, rows], [A.col, cols]]) {
      assert.deepEqual([...S.at].sort((a, b) => a - b), [...Array(len).keys()]); S.idx.forEach((i, pos) => assert.equal(S.at[i], pos));
      assert.equal(S.spans[0].from, 0); assert.equal(S.spans[S.spans.length - 1].to, len); S.spans.forEach((s, i) => { assert.ok(s.name && s.to > s.from); if (i) assert.equal(s.from, S.spans[i - 1].to); });
    }
  }
  const diagonal = (by, s) => {
    const A = K.arrange(M, by), P = K.parts(M, off(s)); let r = -1, c = -1;
    const place = (of, at, k) => at.filter((_, i) => of[i] === k).sort((a, b) => a - b);
    P.size.map((_, k) => [place(P.row, A.row.at, k), place(P.col, A.col.at, k)]).sort((a, b) => a[0][0] - b[0][0]).forEach(([x, y]) => {
      assert.equal(x[x.length - 1] - x[0], x.length - 1); assert.equal(y[y.length - 1] - y[0], y.length - 1); assert.ok(x[0] > r && y[0] > c); r = x[x.length - 1]; c = y[y.length - 1];
    });
  };
  diagonal("period", ["K", "X", "E"]); diagonal("region", ["X", "F", "E"]); diagonal("plant", ["E", "B"]);
}
console.log("c2-01-draw-the-matrix: ok");
