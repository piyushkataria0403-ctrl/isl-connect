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
  if (!Recognition) return status("Speech recognition unavailable in this browser.");
  if (recognition) return;
  if (!confirm("Your browser may send audio to an external speech service. Continue?")) return;
  recognition = new Recognition();
  recognition.lang = el("language").value;
  recognition.onresult = event => { el("message").value = event.results[0][0].transcript; el("show").click(); };
  recognition.onerror = event => status("Speech recognition: " + event.error);
  recognition.onend = () => { recognition = null; };
  try { recognition.start(); status("Listening…"); } catch (error) { recognition = null; status(error.message); }
};
el("stop").onclick = () => { if (recognition) recognition.abort(); if ("speechSynthesis" in window) speechSynthesis.cancel(); };
el("off").onclick = () => { cameraRequest++; if (stream) stream.getTracks().forEach(track => track.stop()); stream = null; el("video").srcObject = null; };
el("camera").onclick = async () => {
  el("off").click();
  const request = cameraRequest;
  try {
    const next = await navigator.mediaDevices.getUserMedia({video:true,audio:false});
    if (request !== cameraRequest) { next.getTracks().forEach(track => track.stop()); return; }
    stream = next; el("video").srcObject = stream;
  } catch (error) { status("Camera unavailable: " + error.message); }
};
window.addEventListener("pagehide", () => { el("off").click(); el("stop").click(); });
