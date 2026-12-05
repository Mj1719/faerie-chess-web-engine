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
  const cases=[...fixtures,{moves:['a1a8']},{mode:'perft',limit:3},{mode:'nodes',limit:5000},{mode:'movetime',limit:100}];
  const paths=new Map();
  const input=cases.map(f=>{const r=normalizeRequest(f);if(r.ini&&!paths.has(r.ini)){const p=path.join(tmp,`${paths.size}.ini`);fs.writeFileSync(p,r.ini);paths.set(r.ini,p);}return [paths.get(r.ini)||'',r.fen,r.moves,r.mode,r.limit].join('\n');}).join('\n')+'\n';
  const proc=spawnSync(exe,[ ],{input,encoding:'utf8',maxBuffer:16*1024*1024,timeout:120000});
  assert.equal(proc.status,0,proc.stderr);const raws=[...proc.stdout.matchAll(/@@BEGIN@@\n([\s\S]*?)\n@@END@@/g)].map(m=>m[1]);
  assert.equal(raws.length,cases.length);
  fixtures.forEach((f,i)=>verifyFixture(f,parseEngineOutput(raws[i],f.mode),i));
  assert.throws(()=>parseEngineOutput(raws.at(-4)),/Illegal move/);
  assert.equal(parseEngineOutput(raws.at(-3),'perft').nodes,8902);
  for(const [raw,mode] of [[raws.at(-2),'nodes'],[raws.at(-1),'movetime']]) {const r=parseEngineOutput(raw,mode);assert.ok(r.legal.includes(r.best));assert.ok(r.score);}
  assert.throws(()=>normalizeRequest({moves:['bogus']}));
  console.log(`PASS: JavaScript response parsing on ${fixtures.length} native bridge fixtures; bounded searches and error recovery passed.`);
} finally {fs.rmSync(tmp,{recursive:true,force:true});}
