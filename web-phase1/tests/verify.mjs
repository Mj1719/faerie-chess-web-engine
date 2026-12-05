import assert from 'node:assert/strict';
export function verifyFixture(f, result, i) {
  const label = `${i}: ${f.name}`;
  assert.deepEqual(result.perft, f.perft, `${label} legal moves / perft`);
  assert.equal(result.nodes,Object.values(f.perft).reduce((a,b)=>a+b,0),`${label} node count`);
  assert.deepEqual([...result.checkers].sort(),f.checkers,`${label} checkers`);
  if (f.currentFen) assert.equal(result.fen,f.currentFen,`${label} FEN`);
  if (f.best) {
    assert.ok(result.legal.includes(result.best),`${label} legal best move`);
    assert.equal(result.best,f.best,`${label} native best move`);
    assert.deepEqual(result.score,f.score,`${label} native score`);
  }
}
