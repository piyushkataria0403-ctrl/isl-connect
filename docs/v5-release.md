# V5 release gate

Frontend remains a draft. Exact Figma camera asset download blocked by DNS in the execution environment. Do not substitute an unverified asset or claim pixel fidelity. Physical device checks remain required.

## Manual checks
Serve the repository locally using python -m http.server 8000 --bind 127.0.0.1, open http://localhost:8000/web/v5.html in Chrome. Verify camera permission grant/deny, stop and sensor switching, microphone consent, actual waveform during speech and silence, English/Hindi transcription, editable draft, chronological messages, text size, long messages, keyboard focus, reset, and device indicators off after stop/end. Test 1440x900 and 1280x800. Browser speech may use remote processing. No ISL recognition is available. No persistent storage intended. Record results before merge.

## Speech interruption checks

Run `node --test tests/v5.test.cjs` from the repository root with Node 22+
and no extra packages. The tests simulate browser events without recording audio.

On a device, speak a short sentence and switch to typing or change the
language. The last visible text should remain editable with its original
playback language. It may still be provisional. Only confirmation adds it
to history. Ending the conversation deliberately clears it.

Stop allows up to three seconds for browser corrections before cleanup
when the page timer is running. Check that the device indicator turns off
and the button becomes usable again. A full draft stops capture with a
warning because a longer result would otherwise be silently truncated.
These checks do not measure recognition accuracy.
