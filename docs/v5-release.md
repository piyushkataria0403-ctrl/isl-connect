# V5 release gate

Frontend remains a draft. Exact Figma camera asset download blocked by DNS in the execution environment. Do not substitute an unverified asset or claim pixel fidelity. Physical device checks remain required.

## Manual checks
Serve the repository locally using python -m http.server 8000 --bind 127.0.0.1, open http://localhost:8000/web/v5.html in Chrome. Verify camera permission grant/deny, stop and sensor switching, microphone consent, actual waveform during speech and silence, English/Hindi transcription, editable draft, chronological messages, text size, long messages, keyboard focus, reset, and device indicators off after stop/end. Test 1440x900 and 1280x800. Browser speech may use remote processing. No ISL recognition is available. No persistent storage intended. Record results before merge.
