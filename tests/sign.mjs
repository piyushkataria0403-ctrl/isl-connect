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

// Lost visibility must not turn interrupted motion into a completed sign.
assert.equal(frame({}),null);
assert.equal(frame({...pose(1),leftHandLandmarks:[[null]]}),null);
segment.reset();
for(let i=0;i<=10;i++)segment.push(pose(i),i*40);
for(let i=11;i<=16;i++)segment.push(pose(10),i*40);
segment.push({},680);
segment.push({},720);
for(let i=19;i<29;i++)assert.equal(segment.push(pose(10),i*40),undefined);
assert.ok(segment.push(pose(10),1160) instanceof Float32Array);
segment.push(pose(0),NaN);
assert.equal(segment.frames.length,0);
for(let i=0;i<400;i++)segment.push(pose(0),i/2);
assert.ok(segment.frames.length<=160);

// Even if the response wins a race against abort, never reopen a stopped session.
active=true;
globalThis.fetch=async (_,options)=>{
  assert.equal(options.mode,'same-origin');
  assert.equal(options.redirect,'error');
  canvas.dispatchEvent(new Event('shutdown'));
  assert.ok(options.signal.aborted);
  return {ok:true,json:async()=>({label:'late'})};
};
for(let i=0;i<30;i++)await feed(pose(i),4000+40*i);
assert.deepEqual(posted,['Friend']);

// A missing model should announce the fallback once and stop requesting.
let checks=0;
const notes=[];
const unavailable=listen(new EventTarget(),()=>true,n=>notes.push(n),()=>assert.fail());
globalThis.fetch=async()=>{checks++;return {ok:false,status:503}};
for(let n=0;n<2;n++){
  for(let i=0;i<30;i++)await unavailable(pose(i),n*2000+i*40);
}
assert.equal(checks,1);
assert.match(notes.at(-1),/Tracking only/);
