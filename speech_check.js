"use strict";
const get = id => document.getElementById(id);
const button = get("record"), draft = get("draft"), mode = get("mode");
const say = message => { get("status").textContent = message; };
let recorder, stream, timer, cancelled;
function release() {
  clearTimeout(timer);
  stream?.getTracks().forEach(track => track.stop());
  stream = null;
}
function reset() {
  release();
  recorder = null;
  mode.disabled = draft.disabled = get("clear").disabled = false;
  button.disabled = Boolean(draft.value);
  button.textContent = "Start recording";
}
function stop() {
  button.disabled = true;
  if (recorder?.state === "recording") recorder.stop();
  release();
}
async function finish(chunks) {
  release();
  try {
    if (cancelled) throw Error();
    say("Transcribing locally…");
    const context = new OfflineAudioContext(1, 1, 16000);
    const audio = await context.decodeAudioData(await new Blob(chunks).arrayBuffer());
    const pcm = Int16Array.from(audio.getChannelData(0),
      x => Math.round(32767 * Math.max(-1, Math.min(1, x))));
    if (cancelled) throw Error();
    const response = await fetch("/speech/" + mode.value, {
      method: "POST", headers: {"Content-Type": "application/octet-stream"},
      body: pcm, signal: AbortSignal.timeout(90000)
    });
    if (!response.ok || cancelled) throw Error();
    const result = await response.json();
    draft.value = result.draft;
    const messages = {
      repetition: "Possible repetition. Check the wording.",
      check_script: "Check the writing system and language.",
      no_speech: "No speech detected. Try again."
    };
    say(result.warnings.map(w => messages[w]).join(" ") ||
        "Review the wording. Clear the draft before recording again.");
  } catch {
    say(cancelled ? "Recording cancelled." : "Check local model files and try a shorter recording.");
  } finally { reset(); }
}
button.onclick = async () => {
  if (recorder) return stop();
  if (draft.value) return;
  cancelled = false;
  button.disabled = mode.disabled = draft.disabled = get("clear").disabled = true;
  say("Waiting for microphone permission…");
  try {
    stream = await navigator.mediaDevices.getUserMedia({audio:true, video:false});
    if (document.hidden || cancelled) throw Error();
    const chunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = event => chunks.push(event.data);
    recorder.onstop = () => finish(chunks);
    recorder.onerror = () => { cancelled = true; release(); };
    recorder.start();
    button.textContent = "Stop recording";
    button.disabled = false;
    say("Recording… Stop after the final word.");
    timer = setTimeout(stop, 20000);
  } catch {
    reset();
    say("Recording unavailable. Check microphone permission.");
  }
};
get("clear").onclick = () => { draft.value = ""; reset(); say("Draft cleared."); };
draft.oninput = () => { button.disabled = Boolean(draft.value); };
function cancelCapture() {
  if (stream || (mode.disabled && !recorder)) {
    cancelled = true;
    stop();
  }
}
document.onvisibilitychange = () => { if (document.hidden) cancelCapture(); };
window.onpagehide = cancelCapture;
reset();
