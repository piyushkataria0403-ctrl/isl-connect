import assert from 'node:assert/strict';
import {Segment,frame,listen} from '../web/sign.mjs';
function pose(n){
  const points=Array.from({length:33},(_,i)=>({x:i===11?.4:i===12?.6:.5,y:.5}));
  const hand=Array.from({length:21},(_,i)=>({x:.2+.02*Math.min(n,10),y:.3+.001*i}));
  return {poseLandmarks:[points],leftHandLandmarks:[hand],rightHandLandmarks:[]};
}
const f=frame(pose(0));
assert.equal(f.xy.length,54);
assert.equal(f.xy[17],.304);
assert(f.xy.slice(34).every(x=>x===0));
assert.equal(frame({...pose(0),poseLandmarks:[]}),null);
let segment=new Segment();
for(let i=0;i<40;i++)assert.equal(segment.push(pose(0),i*40),undefined);
segment.reset();
const clips=Array.from({length:50},(_,i)=>segment.push(pose(i),40*i)).filter(Boolean);
assert.equal(clips.length,1);
assert.equal(clips[0].length,22*54);
if(process.argv.includes('--clip'))process.stdout.write(Buffer.from(clips[0].buffer));
segment.reset();
for(let i=0;i<10;i++)segment.push(pose(i),40*i);
for(let i=0;i<20;i++)assert.equal(segment.push(pose(10),900+40*i),undefined);
globalThis.document={getElementById:id=>({hidden:id==='draftBox'})};
let active=true, posted=[], requests=0;
const canvas=new EventTarget();
const feed=listen(canvas,()=>active,()=>{},v=>posted.push(v));
globalThis.fetch=async (url,options)=>{
  requests++;
  assert.equal(url,'/sign');
  assert.deepEqual(options.body,clips[0]);
  return {ok:true,json:async()=>({label:'Friend'})};
};
for(let i=0;i<30;i++)await feed(pose(i),40*i);
assert.equal(requests,1);
assert.deepEqual(posted,['Friend']);
globalThis.fetch=async()=>{active=false;return {ok:true,json:async()=>({label:'stale'})}};
for(let i=0;i<30;i++)await feed(pose(i),2000+40*i);
assert.deepEqual(posted,['Friend']);
