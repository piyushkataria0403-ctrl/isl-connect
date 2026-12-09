# Dataset candidates

- AI4Bharat INCLUDE: https://huggingface.co/datasets/ai4bharat/INCLUDE ; paper https://doi.org/10.1145/3394171.3413528 . Isolated sign videos with train/test splits. Verify exact license and downstream model permissions before use. Regional coverage is limited.
- ISL-CSLTR, Elakkiya R and Natarajan B (2021): https://doi.org/10.17632/kcmpdxky7p.1 . Publisher lists 700 videos and CC BY 4.0. Sentence-level data; not directly compatible with the static one-hand classifier.

Neither dataset has been downloaded or used for training. Do not redistribute participant recordings in this repository. Validate signer-independent performance and consult fluent ISL users.

## Local experimental capture
Install numpy<2, opencv-contrib-python<4.12 and mediapipe==0.10.21 in a compatible Python environment. Run `python sign_lab.py collect --data local_samples.json --label shape_a` and press Space to capture distinct poses. Repeat for shape_b, then run `python sign_lab.py recognize --data local_samples.json`. Q exits. Use only your own or consented samples; do not commit them. This is a static one-hand engineering test, not an ISL translator. Thresholds are uncalibrated.
