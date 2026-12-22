"use strict";
const el=id=>document.getElementById(id);
const status=s=>{el("status").textContent=s;};
let draftLanguage="en-IN",generation=0,stream=null,recognition=null,context=null,frame=0,mode="idle",draftSource="Typed",last=null;
const bars=Array.from({length:17},()=>{const b=document.createElement("i");el("wave").append(b);return b;});
function paint(){el("cameraStatus").textContent=mode==="camera"?"Camera on":mode==="camera-pending"?"Requesting camera":"Camera off";el("micStatus").textContent=mode==="mic"?"Microphone on":mode==="mic-pending"?"Requesting microphone":"Microphone off";el("ready").hidden=mode==="camera";el("video").hidden=mode!=="camera";el("cameraStop").hidden=mode!=="camera";el("camera").textContent=mode==="camera-pending"?"Cancel camera":"Start camera";el("mic").textContent=mode.startsWith("mic")?"Stop microphone":"Start microphone";el("mic").className=mode.startsWith("mic")?"stop":"";}
const draftLimit = el("draft").maxLength;
let pendingSpeech = "";
let stopTimer;
function stop() {
  clearTimeout(stopTimer);
  el("mic").disabled = false;
  generation++;
  mode = "idle";
  if (recognition) {
    const r = recognition;
    recognition = null;
    r.onend = r.onresult = r.onerror = null;
    try { r.abort(); } catch {}
    // Interruptions can bypass onend. Keep the last visible result for review.
    if (pendingSpeech) {
      draft(pendingSpeech, "Speech", r.lang);
      pendingSpeech = "";
    }
    status("Listening stopped.");
  }
  if (stream) stream.getTracks().forEach(track => track.stop());
  stream = null;
  el("video").srcObject = null;
  cancelAnimationFrame(frame);
  if (context) {
    context.close().catch(() => {});
    context = null;
  }
  for (const bar of bars) {
    bar.style.transform = "scaleY(0.05357)";
    bar.style.background = "";
  }
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  paint();
}

function requestFinalResult() {
  el("mic").disabled = true;
  const token = generation;
  // Allow a final correction, but release devices if the browser never ends.
  stopTimer = setTimeout(() => {
    if (token === generation) stop();
  }, 3000);
  try { recognition.stop(); } catch { stop(); }
}

async function acquire(kind){stop();const token=generation;mode=kind+"-pending";paint();try{const next=await navigator.mediaDevices.getUserMedia(kind==="camera"?{video:{width:{ideal:1280},height:{ideal:720}},audio:false}:{audio:true,video:false});if(token!==generation){next.getTracks().forEach(t=>t.stop());return null;}stream=next;for(const t of next.getTracks())t.addEventListener("ended",()=>{if(token===generation){stop();status("Device disconnected. Try again or type a message.");}});return token;}catch{if(token===generation){stop();status("Device unavailable or permission denied. Try again or type a message.");}return null;}}
el("camera").onclick=async()=>{if(mode==="camera-pending"){stop();return;}const token=await acquire("camera");if(token===null||token!==generation)return;el("video").srcObject=stream;mode="camera";paint();status("Local camera preview. ISL recognition is not available yet.");};
el("cameraStop").onclick=()=>{stop();status("Camera stopped.");el("camera").focus();};
function draft(value,source,language=el("language").value){draftSource=source;draftLanguage=language;el("draftLabel").textContent=source+" · review message";el("draft").value=value.slice(0,draftLimit);el("draftBox").hidden=false;el("draft").focus();}
el("mic").onclick=async()=>{if(mode==="mic"&&recognition){return requestFinalResult();}if(mode.startsWith("mic")){stop();return;}if(!el("draftBox").hidden){status("Confirm or clear your current draft first.");return;}const R=window.SpeechRecognition||window.webkitSpeechRecognition;const A=window.AudioContext||window.webkitAudioContext;if(!R||!A){status("Speech capture unavailable. Try a supported browser or type.");return;}if(!window.confirm("Your browser may send audio to an external speech service. Continue?"))return;const token=await acquire("mic");if(token===null||token!==generation)return;try{context=new A();await context.resume();if(token!==generation)return;const analyser=context.createAnalyser();analyser.fftSize=512;context.createMediaStreamSource(stream).connect(analyser);const levels=new Float32Array(17);let previous=0;const samples=new Float32Array(analyser.fftSize);function draw(now){if(token!==generation)return;const dt=previous?Math.min(50,now-previous):16;previous=now;analyser.getFloatTimeDomainData(samples);bars.forEach((bar,i)=>{const start=Math.floor(i*samples.length/17),end=Math.floor((i+1)*samples.length/17);let power=0;for(let j=start;j<end;j++)power+=samples[j]*samples[j];const rms=Math.sqrt(power/(end-start));const target=53*Math.min(1,Math.max(0,rms-.008)*9);levels[i]+=(target-levels[i])*(1-Math.exp(-dt/(target>levels[i]?85:230)));bar.style.transform="scaleY("+((3+levels[i])/56).toFixed(3)+")";bar.style.background="#3046c5";});frame=requestAnimationFrame(draw);}const r=new R();recognition=r;r.lang=el("language").value;r.continuous=true;r.interimResults=true;
  function finish(message) {
    if (token !== generation) return;
    stop();
    status(message);
  }
  r.onresult = event => {
    if (token !== generation) return;
    const text = Array.from(event.results, result => result[0].transcript).join(" ").trim();
    if (text.length >= draftLimit) {
      // Textarea limits count UTF-16 units. Avoid splitting a surrogate pair.
      pendingSpeech = text.slice(0, draftLimit).replace(/[\uD800-\uDBFF]$/, "");
      finish("Draft limit reached. Review the captured portion and continue in a new message.");
      return;
    }
    if (text) pendingSpeech = text;
    status("Listening: " + pendingSpeech);
  };
  r.onerror=()=>finish("Speech service interrupted. Review captured text or try again.");r.onend=()=>finish("Listening ended. Review captured text.");r.start();mode="mic";paint();frame=requestAnimationFrame(draw);status("Listening…");}catch{if(token===generation){stop();status("Microphone or speech service unavailable.");}}};
el("type").onclick=()=>{stop();if(el("draftBox").hidden)draft("","Typed");else el("draft").focus();};
el("discard").onclick=()=>{el("draft").value="";el("draftBox").hidden=true;el("type").focus();};
el("confirm").onclick=()=>{const value=el("draft").value.trim();if(!value){status("Enter a message first.");return;}const item=document.createElement("article");item.className="message "+(draftSource==="Speech"?"speech":"typed");const label=document.createElement("small");label.textContent=draftSource;const p=document.createElement("p");p.textContent=value;item.append(label,p);el("empty").hidden=true;el("history").append(item);el("history").scrollTop=el("history").scrollHeight;last={value,lang:draftLanguage};el("read").disabled=false;el("discard").click();status("Message confirmed.");};
el("read").onclick=()=>{if(!last||!("speechSynthesis" in window)){status("Playback unavailable.");return;}stop();if(!window.confirm("Your device may use a remote voice service to read this message. Continue?"))return;const u=new SpeechSynthesisUtterance(last.value);u.lang=last.lang;window.speechSynthesis.speak(u);};
el("size").onclick=()=>{const large=document.body.classList.toggle("large");el("size").setAttribute("aria-pressed",String(large));};
el("language").onchange=()=>{stop();status("Speech language changed.");};
el("end").onclick=()=>{if(!window.confirm("End conversation and clear all messages?"))return;pendingSpeech="";stop();el("history").querySelectorAll(".message").forEach(n=>n.remove());el("empty").hidden=false;el("discard").click();last=null;el("read").disabled=true;status("Conversation ended. All messages cleared.");};
window.addEventListener("pagehide",stop);document.addEventListener("visibilitychange",()=>{if(document.hidden)stop();});paint();
