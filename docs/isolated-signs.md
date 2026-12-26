# V5 experimental isolated ISL recognition

This branch uses the V5 worker tracker and the OpenHands INCLUDE bidirectional LSTM. The LSTM was chosen for the first integration because its exact tensor layout is available for a small NumPy implementation. SL-GCN needs a separate decoder. This is a research prototype. Do not treat its output as a translation or rely on it for critical communication.

## Local inputs

Reuse the existing V5 Worker assets directory and holistic.task beside local_speech.py. Startup verifies their hashes. Without those assets the camera provides preview only. Keep the two original [OpenHands release](https://github.com/AI4Bharat/OpenHands/releases/tag/checkpoints_v1) archives include_lstm.zip and include_metadata.zip in models/ without extracting them. No runtime downloads. Check distribution rights before packaging. Digests in sign_model.py pin the bytes inspected in development, and do not authenticate the publisher. Never unpickle these checkpoints. The loader only reads named raw float buffers from the pinned archive. Missing or unrecognized archives leave sign recognition off.

Use the normal local speech launcher. Only raw unmirrored Holistic results are compatible. Stored 67-point normalized samples omit the required pose anchors. Select seven body points and ten points from each hand. Center and scale per clip using shoulders before flattening X then Y. Missing hands use zero padding before normalization, a convention to verify against real data. Face overlays remain available but the LSTM does not use the expression mesh.

## Capture and abstention

Three moving transitions start a candidate with up to 300 ms of lead-in. A visible pause of 420 ms ends it. Lost tracking beyond 230 ms resets it. At most 160 frames or 5.5 seconds are retained. The model receives only 2D coordinates via same-origin loopback. Avoid overlapping capture with manual sample export. A candidate that passes the motion, coverage, softmax and margin checks stops the camera and opens a draft. Confirmation is mandatory. The 0.85 score and 0.75 margin are provisional. Unfamiliar movements can still score highly. Static signs, long holds, hand loss and slow motion can be missed.

## Verification

Run python -m unittest test_local_speech test_sign and node on each tests/*.mjs file. The real-weight test needs Node and the two local archives. The UI test simulates DOM and model responses. It checks editing, confirmation and all 17 waveform elements. Browser checks require Playwright and Chromium.

Run python benchmark_signs.py manifest.csv in a separate evaluation environment with Playwright and a local Chromium executable (CHROME_BIN). Use a UTF-8 CSV with file,label headers, relative clip paths under the manifest directory, exact test metadata labels without numeric prefixes, and ? for verified out-of-vocabulary controls. Use consented, reviewed clips only. Keep duplicates and signers separate across calibration and final evaluation. Each clip should contain a single isolated sign. Inspect known, correct, rejected_known, unknown and false_accept counts. Divide correct by all known and false_accept by all unknown when denominators are nonzero. Failed decoding stops the run. Insufficient tracked frames count as rejection. This measures pre-cut clip classification with missing frames omitted. Evaluate live boundaries separately on continuous recordings including transitions and idle movements. No authentic accuracy or signer independence has been established.
