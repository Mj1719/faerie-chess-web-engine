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
