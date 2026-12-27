// Run the real V5 controls without a camera. Stub only tracking and HTTP.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {listen} from '../web/sign.mjs';
class Element extends EventTarget {
  children=[];
  style={};
  append(...children){this.children.push(...children)}
  click(){return this.onclick()}
  focus(){}
}
const nodes=new Map();
function el(id){
  if(!nodes.has(id)) nodes.set(id,new Element());
  return nodes.get(id);
}
globalThis.document=Object.assign(new Element(),{getElementById:el,createElement:()=>new Element()});
globalThis.window=new Element();
globalThis.cancelAnimationFrame=()=>{};
Object.defineProperty(globalThis,'navigator',{value:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[]})}}});
el('draftBox').hidden=true;
let push;
globalThis.tracking={start:async (...args)=>{push=args.at(-1)}};
globalThis.signs={listen};
globalThis.fetch=async url=>({ok:true,json:async()=>url==='/capabilities'?
  {vision:true,sign:true}:{label:'Friend'}});
const source=readFileSync(new URL('../web/v5.js',import.meta.url),'utf8')
  .replace('import("/hands.mjs")','globalThis.tracking')
  .replace('import("/sign.mjs")','globalThis.signs');
// Instrument just the in-memory test module, leaving browser globals untouched.
const harness=source+'\nexport {partition,submit,generation};';
const app=await import('data:text/javascript,'+encodeURIComponent(harness));
await el('camera').click();
for(let i=0;i<30;i++){
  const pose=Array.from({length:33},(_,j)=>({x:j===11?.4:.6,y:.6}));
  const hand=Array(21).fill({x:.2+.02*Math.min(i,10),y:.4});
  await push({poseLandmarks:[pose],leftHandLandmarks:[hand],rightHandLandmarks:[]},i*40);
}
assert.equal(el('wave').children.length,17);
assert.equal(el('draft').value,'Friend');
assert.equal(el('history').children.length,0);
el('draft').value='Edited';
el('confirm').click();
assert.deepEqual(el('history').children[0].children.map(c=>c.textContent),['Sign','Edited']);

// A long turn should preserve every PCM sample, even across a retried chunk.
const pcm=Int16Array.from({length:16000*63},(_,i)=>(i%200)-100);
const job=app.partition(pcm);
let offset=0;
for(const part of job.parts){
  assert.ok(part.length>0 && part.length<=20*16000);
  assert.equal(part.buffer,pcm.buffer);
  assert.equal(part.byteOffset,offset);
  offset+=part.byteLength;
}
assert.equal(offset,pcm.byteLength);
const attempts=[];
globalThis.fetch=async(url,options)=>{
  assert.equal(url,'/speech/auto');
  assert.equal(options.mode,'same-origin');
  assert.equal(options.redirect,'error');
  const i=job.parts.indexOf(options.body);
  attempts.push(i);
  if(attempts.length===2)return {ok:false};
  return {ok:true,json:async()=>({draft:'section '+i,warnings:[]})};
};
await app.submit(job,app.generation);
assert.equal(el('retry').hidden,false);
assert.deepEqual(attempts,[0,1]);
await app.submit(job,app.generation);
assert.deepEqual(attempts,[0,1,...job.parts.slice(1).map((_,i)=>i+1)]);
assert.equal(el('draft').value,job.parts.map((_,i)=>'section '+i).join(' '));
assert.equal(el('history').children.length,1);
