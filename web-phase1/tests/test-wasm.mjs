import fs from 'node:fs';
import assert from 'node:assert/strict';
import createEngine from '../engine/faerie-engine.mjs';
import {runEngine} from '../engine-client.mjs';
import {verifyFixture} from './verify.mjs';
const engine=await createEngine();
assert.match(engine.identify(),/Faerie-Lab-Bent-0\.3/);
const fixtures=JSON.parse(fs.readFileSync(new URL('./fixtures.json',import.meta.url),'utf8'));
fixtures.forEach((f,i)=>verifyFixture(f,runEngine(engine,f),i));
assert.throws(()=>runEngine(engine,{moves:['a1a8']}),/Illegal move/);
assert.equal(runEngine(engine,{mode:'perft',limit:3}).nodes,8902);
for (const [mode,limit] of [['nodes',5000],['movetime',100]]) {
  const r=runEngine(engine,{mode,limit});assert.ok(r.legal.includes(r.best));assert.ok(r.score);
}
console.log(`PASS: ${fixtures.length} WASM fixtures; recovery and bounded searches passed.`);

// A reused engine must not retain handicap options, including after errors.
assert.equal(typeof engine.runWithStrength,'function');
const fixed={mode:'depth',limit:5};
const baseline=runEngine(engine,fixed);
for(const elo of [500,1200,1300,1350,2850]){
  const weak=runEngine(engine,{...fixed,elo});
  assert.ok(weak.legal.includes(weak.best),`legal move at ${elo}`);
  const restored=runEngine(engine,fixed);
  assert.equal(restored.best,baseline.best);assert.deepEqual(restored.score,baseline.score);
}
assert.throws(()=>runEngine(engine,{...fixed,elo:1200,moves:['a1a8']}),/Illegal move/);
assert.throws(()=>runEngine(engine,{...fixed,elo:2900}),/Invalid computer strength/);
assert.throws(()=>runEngine(engine,{mode:'position',elo:1200}),/Invalid computer strength/);
assert.equal(runEngine(engine,fixed).best,baseline.best);
const mix=fixtures.find(f=>f.ini&&f.best&&f.moves?.length===0&&Object.keys(f.perft).length>=4) || fixtures.find(f=>f.ini&&f.best&&Object.keys(f.perft).length>=4);
assert.ok(mix);const weakMix=runEngine(engine,{...mix,elo:1200});assert.ok(weakMix.legal.includes(weakMix.best));
console.log('PASS: native Elo controls in WASM, Faerie legal moves, invalid strength rejection and unrestricted search restoration.');
