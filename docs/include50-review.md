# INCLUDE-50 research intake (2026-12-09)

Status: NOT APPROVED for runtime integration. Preserve .venv-security and local sample files. No external checkpoint has been downloaded or executed.

Source: https://github.com/AI4Bharat/INCLUDE (reviewed tree df348f4a640060d4d39f02556d9f96851e8c46c7). Paper DOI 10.1145/3394171.3413528. Source code MIT; dataset and checkpoint rights must be independently confirmed before use or redistribution.

## Verified source findings
- models/transformer.py and configs.py: small model has 256 hidden dimensions, 4 attention heads, 2 layers, 50 outputs for INCLUDE-50.
- dataset.py and train_nn.py: 169 frames padded with zeros, 134 features per frame (25 pose points and 21 points per hand, x/y). Interpolation and 1920x1080 coordinate scaling. Position embedding capacity 256.
- Legacy extractor uses mp.solutions and upper_body_only. Modern 33-point pose output is not automatically equivalent. Hand ordering must be validated.
- Transformer uses F.dropout(x, p=0.2) without training=self.training; dropout remains active during evaluation. Compare deterministic correction with published baseline.
- Original evaluation deletes a directory recursively and loads checkpoints without explicit weights_only. Do not run unchanged.
- Official label map contains 50 classes, including hello (22), thankyou (42), goodmorning (19). No continuous translation claim.
- Candidate checkpoint URL from pretrained_links.json: https://api.wandb.ai/files/abdur-ai4bharat/include50-no-cnn/11d20bb9/augs_transformer.pth. Availability, digest, contents and licence unverified.

## Mandatory gates
1. Confirm data and checkpoint rights and provenance; no redistribution until confirmed.
2. Download only in disposable restricted sandbox, no credentials, bounded file size/time, HTTPS, record digest; do not treat self-computed digest as publisher authentication.
3. Inspect archive and pickle globals without executing. Use patched audited PyTorch with explicit weights_only=True and map_location=cpu, no custom allowlisting or unsafe fallback. Restrict memory and network; virtualenv alone is not a security boundary.
4. Validate tensor keys, shapes, dtypes and finite values; strict state dict loading; convert to safetensors if suitable.
5. Reproduce preprocessing and benchmark held-out data, unknown-sign rejection and signer-independent evaluation. Check deterministic inference, latency and memory.
6. Only integrate after gates pass and regression tests succeed. Keep research dependencies separate. No claims of actual recognition accuracy until measured.

Outstanding: checkpoint access and licence, dependency audit, architecture runtime compatibility, landmark mapping, real browser and extended stability testing.
