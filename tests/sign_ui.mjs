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
await import('data:text/javascript,'+encodeURIComponent(source));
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
