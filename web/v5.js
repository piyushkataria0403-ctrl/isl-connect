"use strict";
const el=id=>document.getElementById(id);
const status=s=>{el("status").textContent=s;};
let draftLanguage="en-IN",generation=0,stream=null,context=null,frame=0,mode="idle",draftSource="Typed",last=null;
const bars=Array.from({length:17},()=>{const b=document.createElement("i");el("wave").append(b);return b;});
const draftLimit = el("draft").maxLength = 120000;

let recorder, timer, request, retryAudio;
function paint() {
  const busy = mode === "processing" || mode.startsWith("mic");
  el("cameraStatus").textContent = mode === "camera" ? "Camera on" :
    mode === "camera-pending" ? "Requesting camera" : "Camera off";
  el("ready").hidden = mode === "camera";
  el("video").hidden = mode !== "camera";
  el("cameraStop").hidden = mode !== "camera";
  el("camera").textContent = mode === "camera-pending" ? "Cancel camera" : "Start camera";
  el("micStatus").textContent = ({"mic-pending":"Requesting microphone", mic:"Microphone on",
    processing:"Transcribing locally…"})[mode] || "Microphone off";
  el("mic").textContent = ({"mic-pending":"Cancel", mic:"Stop microphone",
    processing:"Cancel transcription"})[mode] || "Start microphone";
  el("mic").className = busy ? "stop" : "";
  el("retry").hidden = el("drop").hidden = !retryAudio;
  for (const name of ["camera","type"]) el(name).disabled = busy || !!retryAudio;
  el("read").disabled = busy || !!retryAudio || !last;
  el("mic").disabled = !!retryAudio;
}
function release() {
  el("hands").dispatchEvent(new Event("shutdown"));
  el("perf").textContent="";
  el("samples").dispatchEvent(new Event("reset"));
  clearInterval(timer);
  stream?.getTracks().forEach(t => t.stop());
  stream = null;
  el("hands").hidden=true;
  el("hands").width=1;
  el("video").srcObject = null;
  cancelAnimationFrame(frame);
  if (context) context.close().catch(()=>{});
  context = null;
  for (const b of bars) {
    b.style.transform = "scaleY(0.05357)";
    b.style.background = "";
  }
}
function stop() {
  generation++;
  request?.abort();
  request = retryAudio = null;
  if (recorder?.state === "recording") recorder.stop();
  recorder = null;
  release();
  window.speechSynthesis?.cancel();
  mode = "idle";
  paint();
}
function processing() {
  mode = "processing";
  paint();
  status("Detecting language and transcribing locally…");
}
// Partition 16 kHz audio at quiet 120 ms windows, without dropping samples.
function partition(pcm) {
  const parts = [];
  let start = 0;
  while (pcm.length - start > 20 * 16000) {
    let cut, best = Infinity;
    for (let i = start + 18 * 16000; i >= start + 10 * 16000; i -= 640) {
      let energy = 0;
      for (let j = i - 960; j < i + 960; j++) energy += pcm[j] ** 2;
      if (energy < best) { best = energy; cut = i; }
    }
    parts.push(pcm.subarray(start, cut));
    start = cut;
  }
  parts.push(pcm.subarray(start));
  return {parts, results:[]};
}
async function recognizePart(pcm) {
  const controller = new AbortController();
  request = controller;
  const timeout = setTimeout(()=>controller.abort(), 90000);
  try {
    const response = await fetch("/speech/auto", {
      method:"POST", headers:{"Content-Type":"application/octet-stream"},
      body:pcm, signal:controller.signal, redirect:"error", mode:"same-origin"
    });
    if (!response.ok) throw Error();
    const result = await response.json();
    if (typeof result.draft !== "string" || result.draft.length > 4000 ||
        !Array.isArray(result.warnings)) throw Error();
    return result;
  } finally { clearTimeout(timeout); }
}
async function submit(job, token) {
  retryAudio = null;
  processing();
  const {parts, results} = job;
  try {
    while (results.length < parts.length) {
      status("Transcribing locally · " + (results.length+1) + " of " + parts.length);
      const part = await recognizePart(parts[results.length]);
      if (token !== generation) return;
      results.push(part);
    }
    stop();
    const text = results.map(r=>r.draft.trim()).filter(Boolean).join(" ");
    if (!text) return status("No speech detected. Try again or type.");
    draft(text, "Speech");
    const flags = [...new Set(results.flatMap(r=>r.warnings))];
    const warnings = {no_speech:"A section returned no speech. Check for omissions.", repetition:"Possible repetition. Check the wording.",
      uncertain:"Language uncertain. Check the wording.", check_script:"Check the language and script."};
    status(flags.map(w=>warnings[w]).filter(Boolean).join(" ") ||
      "Review your draft before confirming.");
  } catch {
    if (token !== generation) return;
    request = null;
    mode = "idle";
    retryAudio = job;
    paint();
    status("Transcription failed. Retry this clip or discard it to record again.");
  }
}
el("retry").onclick = () => {
  if (retryAudio) submit(retryAudio, generation);
};
el("drop").onclick = () => { stop(); status("Audio discarded."); };
function finishCapture() {
  if (mode !== "mic") return;
  processing();
  if (recorder.state === "recording") recorder.stop();
  release();
  timer = setTimeout(()=>{stop(); status("Recording interrupted. Please retry.");}, 60000);
}
async function decode(chunks, token) {
  if (token !== generation) return;
  if (mode === "mic") finishCapture();
  try {
    const decoder = new OfflineAudioContext(1, 1, 16000);
    const audio = await decoder.decodeAudioData(await new Blob(chunks).arrayBuffer());
    if (token !== generation) return;
    clearInterval(timer);
    recorder = null;
    if (!audio.length || audio.length > 310 * 16000) throw Error();
    const pcm = Int16Array.from(audio.getChannelData(0),
      x => Math.round(32767 * Math.max(-1, Math.min(1, x))));
    await submit(partition(pcm), token);
  } catch {
    if (token === generation) {stop(); status("Could not read audio. Try a shorter recording.");}
  }
}
async function acquire(kind){stop();const token=generation;mode=kind+"-pending";paint();try{const next=await navigator.mediaDevices.getUserMedia(kind==="camera"?{video:{width:{ideal:1280},height:{ideal:720}},audio:false}:{audio:true,video:false});if(token!==generation){next.getTracks().forEach(t=>t.stop());return null;}stream=next;for(const t of next.getTracks())t.addEventListener("ended",()=>{if(token===generation){if(mode==="mic")return finishCapture();stop();status("Device disconnected. Try again or type a message.");}});return token;}catch{if(token===generation){stop();status("Device unavailable or permission denied. Try again or type a message.");}return null;}}
el("camera").onclick=async()=>{
  if(mode==="camera-pending"){stop();return}
  if(!el("draftBox").hidden)return status("Confirm or clear your draft first.");
  const token=await acquire("camera");
  if(token===null||token!==generation)return;
  const active=()=>generation===token&&mode==="camera";
  const fail=()=>{if(active()){stop();status("Tracking unavailable. Check local files and restart.")}};
  el("video").srcObject=stream;
  mode="camera";
  paint();
  el("cameraStop").focus();
  status("Loading local tracking…");
  try{
    const response=await fetch("/capabilities");
    if(!response.ok)throw Error();
    const capabilities=await response.json();
    if(!active())return;
    if(!capabilities.vision)return status("Camera preview only. Local tracker unavailable.");
    const [hands,sign]=await Promise.all([import("/hands.mjs"),import("/sign.mjs")]);
    if(!active())return;
    await hands.start(el("video"),el("hands"),el("cameraStatus"),active,fail,
      capabilities.sign ? sign.listen(el("hands"),active,status,label=>{
        stop();
        draft(label,"Sign");
        status("Experimental match. Check the sign before confirming.");
      }) : undefined);
    if(active())status(capabilities.sign ? "Experimental 11-sign mode. Pause after one sign." :
      "Tracking only. Experimental sign suggestions are off.");
  }catch{fail()}
};
el("cameraStop").onclick=()=>{stop();status("Camera stopped.");el("camera").focus();};
function draft(value,source,language="en-IN"){draftSource=source;draftLanguage=language;el("draftLabel").textContent=source+" · review message";el("draft").value=value.slice(0,draftLimit);el("draftBox").hidden=false;el("draft").focus();}
function waveform(token) {
  const analyser=context.createAnalyser();analyser.fftSize=512;context.createMediaStreamSource(stream).connect(analyser);const levels=new Float32Array(17);let previous=0;const samples=new Float32Array(analyser.fftSize);function draw(now){if(token!==generation)return;const dt=previous?Math.min(50,now-previous):16;previous=now;analyser.getFloatTimeDomainData(samples);bars.forEach((bar,i)=>{const start=Math.floor(i*samples.length/17),end=Math.floor((i+1)*samples.length/17);let power=0;for(let j=start;j<end;j++)power+=samples[j]*samples[j];const rms=Math.sqrt(power/(end-start));const target=53*Math.min(1,Math.max(0,rms-.008)*9);levels[i]+=(target-levels[i])*(1-Math.exp(-dt/(target>levels[i]?85:230)));bar.style.transform="scaleY("+((3+levels[i])/56).toFixed(3)+")";bar.style.background="#3046c5";});frame=requestAnimationFrame(draw);}
  frame=requestAnimationFrame(draw);
}
el("mic").onclick = async () => {
  if (mode === "mic") return finishCapture();
  if (mode === "mic-pending" || mode === "processing") {
    stop(); status("Cancelled. No draft added."); return;
  }
  if (!el("draftBox").hidden) return status("Confirm or clear your current draft first.");
  if (location.hostname !== "127.0.0.1" || !window.MediaRecorder || !window.OfflineAudioContext)
    return status("Open the local server address in Chrome or Edge, or type a message.");

  const token = await acquire("mic");
  if (token === null || token !== generation) return;
  try {
    context = new AudioContext();
    await context.resume();
    if (token !== generation) return;
    waveform(token);
    recorder = new MediaRecorder(stream);
    const chunks = [];
    recorder.ondataavailable = e => { if (token === generation) chunks.push(e.data); };
    recorder.onstop = () => decode(chunks, token);
    recorder.onerror = () => {
      if (token === generation) {stop(); status("Recording failed. Try again or type.");}
    };
    recorder.start();
    mode = "mic";
    paint();
    const started = performance.now();
    status("Listening locally. Press Stop when finished. Limit: 5 minutes.");
    timer = setInterval(() => {
      const left = 300 - Math.floor((performance.now() - started) / 1000);
      if (left <= 0) return finishCapture();
      el("micStatus").textContent = "Listening · " + Math.floor(left/60) + ":" +
        String(left%60).padStart(2,"0") + " left";
      if (left === 30) status("30 seconds left. Finish this turn, then start another.");
    }, 1000);
  } catch {
    if (token === generation) {stop(); status("Microphone unavailable. Retry or type.");}
  }
};
el("type").onclick=()=>{stop();if(el("draftBox").hidden)draft("","Typed");else el("draft").focus();};
el("discard").onclick=()=>{el("draft").value="";el("draftBox").hidden=true;el("type").focus();};
el("confirm").onclick=()=>{const value=el("draft").value.trim();if(!value){status("Enter a message first.");return;}const item=document.createElement("article");item.className="message "+(draftSource==="Speech"?"speech":"typed");const label=document.createElement("small");label.textContent=draftSource;const p=document.createElement("p");p.textContent=value;item.append(label,p);el("empty").hidden=true;el("history").append(item);el("history").scrollTop=el("history").scrollHeight;last={value,lang:draftLanguage};el("read").disabled=false;el("discard").click();status("Message confirmed.");};
el("read").onclick = () => {
  if (!last) return;
  const lang = /[\u0900-\u097f]/.test(last.value) ? "hi-IN" : "en-IN";
  const voice = window.speechSynthesis?.getVoices().find(v =>
    v.localService && v.lang.toLowerCase().replace("_","-") === lang.toLowerCase());
  if (!voice) return status("No local voice for this language. Playback unavailable.");
  stop();
  const utterance = new SpeechSynthesisUtterance(last.value);
  utterance.voice = voice;
  utterance.lang = lang;
  utterance.onerror = () => status("Local playback interrupted.");
  window.speechSynthesis.speak(utterance);
};
el("size").onclick=()=>{const large=document.body.classList.toggle("large");el("size").setAttribute("aria-pressed",String(large));};

el("end").onclick=()=>{if(!window.confirm("End conversation and clear all messages?"))return;stop();el("history").querySelectorAll(".message").forEach(n=>n.remove());el("empty").hidden=false;el("discard").click();last=null;el("read").disabled=true;status("Conversation ended. All messages cleared.");};
window.addEventListener("pagehide",stop);document.addEventListener("visibilitychange",()=>{if(document.hidden){stop();status("Devices stopped. Unfinished audio discarded.");}});paint();
