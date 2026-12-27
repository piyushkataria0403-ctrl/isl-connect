# V5 experimental isolated ISL recognition

This branch uses the V5 worker tracker and an experimental NumPy implementation of the OpenHands INCLUDE SL-GCN. The LSTM remains an offline comparison. Suggestions are disabled by default because cross-dataset accuracy is low. No model here translates continuous sentences.

## Local inputs

Reuse the existing V5 Worker assets directory and holistic.task beside local_speech.py. Startup verifies their hashes. Without those assets the camera provides preview only. Keep the two original [OpenHands release](https://github.com/AI4Bharat/OpenHands/releases/tag/checkpoints_v1) archives include_slgcn.zip and include_metadata.zip in models/ without extracting them. The paired benchmark also needs include_lstm.zip. No runtime downloads. Check distribution rights before packaging. Digests in sign_model.py and slgcn.py pin the bytes inspected in development, and do not authenticate the publisher. Never unpickle these checkpoints. The loader only reads named raw float buffers from the pinned archive. Missing or unrecognized archives leave sign recognition off.

Only the --experimental-signs flag on the local speech launcher enables suggestions. Only raw unmirrored Holistic results are compatible. Stored 67-point normalized samples omit the required pose anchors. Select seven body points and ten points from each hand. Center and scale per clip using shoulders before flattening X then Y. Missing hands use zero padding before normalization, a convention to verify against real data. Face overlays remain available but the classifier does not use the expression mesh.

## Capture and abstention

Three moving transitions start a candidate with up to 300 ms of lead-in. A visible pause of 420 ms ends it. Lost tracking beyond 230 ms resets it. At most 160 frames or 5.5 seconds are retained. The model receives only 2D coordinates via same-origin loopback. Avoid overlapping capture with manual sample export. A candidate that passes the motion, coverage, softmax and margin checks stops the camera and opens a draft. Confirmation is mandatory. The original benchmark uses a 0.85 score and 0.75 margin. The restricted pilot requires the global winner to be in the 11-word list and reach 0.99. No reranking. Scores are uncalibrated. Unfamiliar movements can still score highly. Static signs, long holds, hand loss and slow motion can be missed.

## Verification

Run python -m unittest test_local_speech test_sign and node on each tests/*.mjs file. The real-weight test needs Node and the two local archives. The UI test simulates DOM and model responses. It checks editing, confirmation and all 17 waveform elements. Browser checks require Playwright and Chromium.

Run python benchmark_signs.py manifest.csv in a separate evaluation environment with Playwright and a local Chromium executable (CHROME_BIN). Use a UTF-8 CSV with file,label headers, relative clip paths under the manifest directory, exact test metadata labels without numeric prefixes, and ? for verified out-of-vocabulary controls. Use consented, reviewed clips only. Keep duplicates and signers separate across calibration and final evaluation. Each clip should contain a single isolated sign. Inspect known, correct, rejected_known, unknown and false_accept counts. Divide correct by all known and false_accept by all unknown when denominators are nonzero. Failed decoding stops the run. Insufficient tracked frames count as rejection. This measures pre-cut clip classification with missing frames omitted. Evaluate live boundaries separately on continuous recordings including transitions and idle movements. This browser path is still unverified. See the separate landmark pilot below.

## Cross-dataset landmark pilot

Source is [BSenseLab ISL-Connect](https://huggingface.co/datasets/bsenselab/ISL-Connect-landmarks/tree/8cd8b9c35ddd249130d5b6f60b362d0b1dbadfae), described in [arXiv 2612.32802](https://arxiv.org/abs/2612.32802). No participant files are included. This is an independent dataset with a similar name. Use authorized local copies for evaluation.

For each user and word in benchmark_pose.py, select the lexicographically first matching Mediapipe/userNNN/Word__*.h5 path from the pinned inventory. Use its corresponding Pose/userNNN/Word__*.npy file, replacing slashes with hyphens in the local filename. Run python benchmark_pose.py DIRECTORY from the project root for the development set, then add --group held for separate signers. Set OPENBLAS_NUM_THREADS=1 for comparable CPU measurements. The two sets share vocabulary. The candidate restriction was chosen after inspecting the development set, before scoring held signers.

The benchmark uses MMPose WholeBody, because the MediaPipe files only contain hands. It approximates the eye positions and uses a 16:9 reference frame. A wrist confidence below 0.3 zeros that hand. Idle ends are trimmed before bounded resampling. These choices can introduce domain shift. The 11 labels are English name matches only. No fluent signer checked whether regional forms match the training set. Absent and Zoo are outside the model vocabulary. Six or ten negative clips across only two concepts cannot establish general unknown rejection.

The implementation uses graph adjacency normalization, spatial, temporal and channel attention, and strided temporal convolutions following [OpenHands](https://github.com/AI4Bharat/OpenHands/blob/main/openhands/models/encoder/graph/decoupled_gcn.py). Optimized graph mixing and temporal convolution were checked against direct sums. On 11 prepared real clips and six synthetic inputs, both ports matched the top class of their respective reference layers on all 17 cases. Maximum absolute probability differences were below 0.000008 for LSTM and 0.0000011 for SL-GCN. The graph comparison uses the reference encoder and saved linear classifier. The LSTM comparison uses the upstream time-first RNN with a single clip shaped (1,T,54), so frames are parallel one-step sequences. Earlier results used a different recurrence and are superseded. This comparison covers inference on identical tensors only. These figures describe this exact port and input adapter only.

### Results

104 distinct file digests, one clip per signer per label. Correct, wrong and rejected partition all known-label attempts. Outside matches are errors. Quality failures count as rejections. Agreement requires both original rules to return the same nonempty suggestion.

| Set | Rule | Correct | Wrong | Rejected | Outside matches |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | LSTM | 2 | 43 | 10 | 3/10 |
| Development | SL-GCN | 9 | 21 | 25 | 4/10 |
| Development | Agreement | 0 | 0 | 55 | 0/10 |
| Development | Restricted SL-GCN | 7 | 2 | 46 | 0/10 |
| Held signers | LSTM | 3 | 21 | 9 | 5/6 |
| Held signers | SL-GCN | 2 | 14 | 17 | 3/6 |
| Held signers | Agreement | 0 | 0 | 33 | 0/6 |
| Held signers | Restricted SL-GCN | 1 | 0 | 32 | 0/6 |

One known clip failed quality checks in development. One known and one outside clip failed on held signers. Before score and margin filtering, the graph model ranked the reference first on 9 development and 4 held clips. The restricted system missed 32 of 33 known signs on held signers. Leave suggestions disabled. Next, verify the camera-to-model landmark mapping and validate matched sign variants before changing the model or thresholds.
