const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const source = fs.readFileSync(require.resolve("../web/v5.js"), "utf8");

async function listen() {
  const nodes = new Map();
  function get(id) {
    if (!nodes.has(id)) nodes.set(id, {
      hidden: true, style: {}, value: "", append() {}, focus() {},
      click() { this.onclick(); }, querySelectorAll() { return []; }
    });
    return nodes.get(id);
  }
  get("draft").maxLength = 4000;
  get("language").value = "en-IN";
  const track = {
    stop() { this.stopped = true; },
    addEventListener(name, fn) { this[name] = fn; }
  };
  const speech = { start() {}, stop() {}, abort() {} };
  const document = {
    getElementById: get, createElement: () => ({style: {}}),
    addEventListener(name, fn) { this[name] = fn; }
  };
  let timeout;
  const window = {
    confirm: () => true, addEventListener() {},
    SpeechRecognition: class { constructor() { return speech; } },
    AudioContext: class {
      async resume() {}
      async close() {}
      createAnalyser() { return {}; }
      createMediaStreamSource() { return {connect() {}}; }
    }
  };
  vm.runInNewContext(source, {
    document, window, navigator: {mediaDevices: {
      getUserMedia: async () => ({getTracks: () => [track]})
    }},
    requestAnimationFrame() {}, cancelAnimationFrame() {},
    setTimeout(fn) { timeout = fn; }, clearTimeout() { timeout = undefined; }
  });
  await get("mic").onclick();
  const result = transcript => speech.onresult({results: [[{transcript}]]});
  result("मुझे help चाहिए");
  return {get, track, speech, document, result, expire: () => timeout?.()};
}

for (const action of ["type", "language", "disconnect", "hide", "timeout", "exception"]) {
  test("retain speech on " + action, async () => {
    const {get, track, speech, document, expire} = await listen();
    const late = speech.onresult;
    if (action === "type") get("type").click();
    if (action === "language") {
      get("language").value = "hi-IN";
      get("language").onchange();
    }
    if (action === "disconnect") track.ended();
    if (action === "hide") {
      document.hidden = true;
      document.visibilitychange();
    }
    if (action === "exception") speech.stop = () => { throw Error(); };
    if (action === "timeout" || action === "exception") {
      await get("mic").onclick();
      expire();
    }
    late({results: [[{transcript: "late"}]]});
    assert.equal(track.stopped, true);
    assert.equal(get("draft").value, "मुझे help चाहिए");
    assert.equal(get("draftBox").hidden, false);
    assert.equal(get("mic").disabled, false);
    assert.doesNotMatch(get("status").textContent, /Listening:/);
  });
}

test("normal stop accepts the final correction", async () => {
  const {get, speech, result, expire} = await listen();
  await get("mic").onclick();
  result("मुझे पानी चाहिए");
  speech.onend();
  expire();
  assert.equal(get("draft").value, "मुझे पानी चाहिए");
});

test("ending clears speech and ignores delayed results", async () => {
  const {get, speech} = await listen();
  const late = speech.onresult;
  get("end").click();
  late({results: [[{transcript: "late"}]]});
  assert.equal(get("draft").value, "");
  assert.equal(get("draftBox").hidden, true);
});

test("long speech stops at the draft limit with a warning", async () => {
  const {get, track, result} = await listen();
  result("a".repeat(3999) + "😀");
  assert.equal(track.stopped, true);
  assert.equal(get("draft").value, "a".repeat(3999));
  assert.match(get("status").textContent, /limit/);
});
