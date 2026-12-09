"use strict";
const el = id => document.getElementById(id);
const status = message => { el("status").textContent = message; };
let stream = null, recognition = null, cameraRequest = 0;
el("show").onclick = () => { el("output").textContent = el("message").value; };
el("speak").onclick = () => {
  if (!("speechSynthesis" in window)) return status("Speech playback unavailable.");
  speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(el("message").value);
  utterance.lang = el("language").value;
  speechSynthesis.speak(utterance);
};
el("listen").onclick = () => {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) return status("Speech recognition unavailable. Try Chrome, or type your message instead.");
  if (recognition) return;
  if (!confirm("Your browser may send audio to an external speech service. Continue?")) return;
  try { recognition = new Recognition(); } catch (error) { return status("Speech recognition unavailable: " + error.message); }
  recognition.lang = el("language").value;
  recognition.continuous = false;
  recognition.interimResults = false;
  el("listen").disabled = true;
  recognition.onresult = event => { el("message").value = event.results[0][0].transcript; el("show").click(); status("Transcription received. Review it before sharing."); };
  recognition.onerror = event => {
    const errors = {"not-allowed":"Allow microphone access in browser settings.", "audio-capture":"No microphone available.", "network":"Speech service unavailable. Check your internet connection.", "no-speech":"No speech detected. Try again.", "aborted":"Listening stopped.", "service-not-allowed":"Speech service blocked. Try Chrome or typed messages."};
    status(errors[event.error] || ("Speech recognition: " + event.error));
  };
  recognition.onend = () => { recognition = null; el("listen").disabled = false; if (el("status").textContent === "Listening…") status("Listening ended. Try again if needed."); };
  try { recognition.start(); status("Listening…"); } catch (error) { recognition = null; el("listen").disabled = false; status(error.message); }
};
el("stop").onclick = () => { if (recognition) { try { recognition.abort(); } catch (_) { status("Listening already stopped."); } } if ("speechSynthesis" in window) speechSynthesis.cancel(); };
el("off").onclick = () => { cameraRequest++; if (stream) stream.getTracks().forEach(track => track.stop()); stream = null; el("video").srcObject = null; };
el("camera").onclick = async () => {
  if (!navigator.mediaDevices?.getUserMedia) return status("Camera requires a supported browser and secure context.");
  el("off").click();
  const request = cameraRequest;
  try {
    const next = await navigator.mediaDevices.getUserMedia({video:true,audio:false});
    if (request !== cameraRequest) { next.getTracks().forEach(track => track.stop()); return; }
    stream = next; el("video").srcObject = stream;
  } catch (error) { if (request === cameraRequest) status("Camera unavailable: " + error.message); }
};
window.addEventListener("pagehide", () => { el("off").click(); el("stop").click(); });
