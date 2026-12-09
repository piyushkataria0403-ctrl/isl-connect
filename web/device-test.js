"use strict";
const el = id => document.getElementById(id);
let camera = null, mic = null, audio = null, frame = 0, generation = 0;
function stop() {
  generation++;
  cancelAnimationFrame(frame);
  for (const stream of [camera, mic]) if (stream) stream.getTracks().forEach(t => t.stop());
  camera = mic = null;
  if (audio) audio.close().catch(() => {});
  audio = null;
  el("preview").srcObject = null;
  el("level").value = 0;
  if ("speechSynthesis" in window) speechSynthesis.cancel();
  el("cs").textContent = el("ms").textContent = el("ss").textContent = "Stopped";
}
el("camera").onclick = async () => {
  if (camera) return;
  const g = generation;
  el("camera").disabled = true;
  try {
    const s = await navigator.mediaDevices.getUserMedia({video:true,audio:false});
    if (g !== generation) { s.getTracks().forEach(t => t.stop()); return; }
    camera = s; el("preview").srcObject = s;
    el("cs").textContent = "Camera connected. Confirm that you can see yourself.";
  } catch (e) { el("cs").textContent = e.message; }
  finally { el("camera").disabled = false; }
};
el("mic").onclick = async () => {
  if (mic) return;
  const g = generation;
  el("mic").disabled = true;
  try {
    const s = await navigator.mediaDevices.getUserMedia({audio:true,video:false});
    if (g !== generation) { s.getTracks().forEach(t => t.stop()); return; }
    mic = s;
    audio = new AudioContext();
    const analyser = audio.createAnalyser();
    audio.createMediaStreamSource(s).connect(analyser);
    const data = new Float32Array(analyser.fftSize);
    function tick() {
      if (!mic) return;
      analyser.getFloatTimeDomainData(data);
      el("level").value = Math.min(1, Math.sqrt(data.reduce((sum,v)=>sum+v*v,0)/data.length)*5);
      frame = requestAnimationFrame(tick);
    }
    tick();
    el("ms").textContent = "Speak and check whether the meter moves.";
  } catch (e) { if (mic) mic.getTracks().forEach(t=>t.stop()); mic=null; if(audio) audio.close().catch(()=>{}); audio=null; el("ms").textContent = e.message; }
  finally { el("mic").disabled = false; }
};
el("speaker").onclick = () => {
  if (!("speechSynthesis" in window)) { el("ss").textContent = "Speech playback unsupported."; return; }
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance("Welcome to ISL Connect. Your speaker test is running.");
  u.onend = () => { el("ss").textContent = "Playback ended. Confirm you heard the phrase."; };
  u.onerror = () => { el("ss").textContent = "Playback failed."; };
  speechSynthesis.speak(u);
};
el("stop").onclick = stop;
window.addEventListener("pagehide", stop);
