import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {parseEngineOutput,normalizeRequest} from '../engine-client.mjs';
import {verifyFixture} from './verify.mjs';
const fixtures=JSON.parse(fs.readFileSync(new URL('./fixtures.json',import.meta.url),'utf8'));
const exe=process.argv[2] || fileURLToPath(new URL('../native-test/faerie-web-native',import.meta.url));
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'faerie-test-'));
try {
  const strengthCases=[{mode:"depth",limit:5},...([500,1200,1300,1350,2850].flatMap(elo=>[{mode:"depth",limit:5,elo},{mode:"depth",limit:5}])),{mode:"depth",limit:5,elo:1200,moves:["a1a8"]},{mode:"depth",limit:5}];
  const cases=[...fixtures,...strengthCases,{moves:['a1a8']},{mode:'perft',limit:3},{mode:'nodes',limit:5000},{mode:'movetime',limit:100}];
  const paths=new Map();
  const input=cases.map(f=>{const r=normalizeRequest(f);if(r.ini&&!paths.has(r.ini)){const p=path.join(tmp,`${paths.size}.ini`);fs.writeFileSync(p,r.ini);paths.set(r.ini,p);}return [paths.get(r.ini)||'',r.fen,r.moves,r.elo===null?r.mode:`${r.mode}@${r.elo}`,r.limit].join('\n');}).join('\n')+'\n';
  const proc=spawnSync(exe,[ ],{input,encoding:'utf8',maxBuffer:16*1024*1024,timeout:120000});
  assert.equal(proc.status,0,proc.stderr);const raws=[...proc.stdout.matchAll(/@@BEGIN@@\n([\s\S]*?)\n@@END@@/g)].map(m=>m[1]);
  assert.equal(raws.length,cases.length);
  fixtures.forEach((f,i)=>verifyFixture(f,parseEngineOutput(raws[i],f.mode),i));
  const base=fixtures.length;const baseline=parseEngineOutput(raws[base],'depth');
  strengthCases.forEach((f,i)=>{
    if(f.moves){assert.throws(()=>parseEngineOutput(raws[base+i]),/Illegal move/);return;}
    const r=parseEngineOutput(raws[base+i],'depth');assert.ok(r.legal.includes(r.best));
    if(f.elo==null){assert.equal(r.best,baseline.best);assert.deepEqual(r.score,baseline.score);}
  });
  assert.throws(()=>normalizeRequest({mode:'depth',limit:5,elo:2900}),/Invalid computer strength/);
  assert.throws(()=>parseEngineOutput(raws.at(-4)),/Illegal move/);
  assert.equal(parseEngineOutput(raws.at(-3),'perft').nodes,8902);
  for(const [raw,mode] of [[raws.at(-2),'nodes'],[raws.at(-1),'movetime']]) {const r=parseEngineOutput(raw,mode);assert.ok(r.legal.includes(r.best));assert.ok(r.score);}
  assert.throws(()=>normalizeRequest({moves:['bogus']}));
  console.log(`PASS: JavaScript response parsing on ${fixtures.length} native bridge fixtures; bounded searches, Elo limits, unrestricted restoration and error recovery passed.`);
} finally {fs.rmSync(tmp,{recursive:true,force:true});}
