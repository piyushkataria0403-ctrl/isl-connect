const {test} = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
function setup(extra={}) {
  const nodes = {};
  const document = {getElementById(id) {
    return nodes[id] ||= {value:"",textContent:"",disabled:false,click(){return this.onclick?.();}};
  }};
  for (const id of ['message','output','status','language','video']) document.getElementById(id);
  const events = {};
  const window = {addEventListener(n,f){events[n]=f;},...extra.window};
  vm.runInNewContext(fs.readFileSync("web/app.js","utf8"), {document,window,navigator:extra.navigator||{},confirm:extra.confirm||(()=>false)});
  return {nodes,events};
}
test("typed markup remains text",()=>{
  const {nodes}=setup();
  nodes.message.value="<img src=x onerror=alert(1)>";
  nodes.show.click();
  assert.equal(nodes.output.textContent,nodes.message.value);
});
test("unsupported camera is handled",async()=>{
  const {nodes}=setup();
  await nodes.camera.click();
  assert.match(nodes.status.textContent,/secure context/);
});
test("late camera stream is stopped after cancellation",async()=>{
  let resolve,stopped=0;
  const {nodes}=setup({navigator:{mediaDevices:{getUserMedia:()=>new Promise(r=>resolve=r)}}});
  const pending=nodes.camera.click();
  nodes.off.click();
  resolve({getTracks:()=>[{stop(){stopped++;}}]});
  await pending;
  assert.equal(stopped,1);
  assert.equal(nodes.video.srcObject,null);
});
test("speech requires consent",()=>{
  let started=0;
  const {nodes}=setup({window:{SpeechRecognition:class{constructor(){started++;}}}});
  nodes.listen.click();
  assert.equal(started,0);
});
