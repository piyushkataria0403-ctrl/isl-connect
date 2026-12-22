# ISL Connect V5 local pilot

Extract ISL-V5-Auto.zip to Downloads\ISL-V5-Auto. Keep the web folder beside local_speech.py.
Use the existing speech environment. In PowerShell run

    $python = "$HOME\Downloads\isl-connect-main (3)\isl-connect-main\.venv-speech\Scripts\python.exe"
    & $python -I -B "$HOME\Downloads\ISL-V5-Auto\local_speech.py"

Open the printed http://127.0.0.1 address in Chrome or Edge. Do not double-click the HTML.
The port changes on restart. Stop the server with Ctrl+C. The old test page remains at /check.

The design and waveform come from V5 revision f348393. The backend comes from
937880f. Only the loopback origin receives audio. No browser recognition fallback.
Use a trusted laptop and existing trusted model files. This is a local prototype,
not a network service. Other local software is trusted. For a fully offline test
disconnect the internet and disable extensions with page access.

V5 uses automatic language detection on every turn. Whisper Small detects
the dominant language. English uses Small. Hindi and Urdu detections route
to Collabora Hindi because the pilot sometimes labelled Hindi as Urdu.
This assumes Hindi or English speakers and is unsuitable for Urdu transcription.
Other languages stay with Small and trigger review. Confidence below 0.65
also triggers review. This is a provisional threshold. Mixed speech may use
either model. Detection does not classify each word. Both models can remain
in RAM until shutdown. The diagnostic page at /check retains manual controls.
Read aloud requires an installed local en-IN or hi-IN voice. Hinglish uses hi-IN.

Record a short turn and stop. Automatic stop is scheduled at 20 seconds.
The mic releases before inference. Camera and typing
wait for the current turn so they cannot overwrite a draft. Cancel ignores
late results but an already submitted inference may finish. Retry audio stays
in tab memory after a request failure until retry, discard, tab hiding or reset.
Hiding the tab drops unfinished audio. Review the text before confirming.
No transcript or recording files are written by this application.

Device checks before release

- Check camera start and stop, hand framing and all 17 bars during speech.
- Try all three languages, silence and a repeated phrase. Edit and confirm.
- Check mixed typed and spoken history. End conversation and check the reset.
- Test permission denial, tab hiding, cancellation and local voice availability.
- Check long turns. There is no automatic continuation or live interim text.
- Camera preview only. No sign recognition model is connected yet.

Optional developer test with Playwright and Chromium already installed
    python tests/v5_local_smoke.py
This uses synthetic browser devices and mock recognition. No personal recordings.
