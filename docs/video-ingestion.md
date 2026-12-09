# Video ingestion

Use only verified, licensed clips in an isolated local environment. Do not commit participant videos, signer metadata or extracted features. Store them under ignored local_data/.

Manifest: JSON array, each row has path (relative POSIX path), label, signer (pseudonymous stable identifier), split (train/validation/test), source, licence, sha256 (hex digest of actual file). Signers must not overlap splits. Metadata validation cannot establish actual consent, rights or signer identity.

Run with the audited Python environment and verified holistic model:

    python isl_ingest.py local_data/manifest.json local_data/videos local_data/features.npz

Output is a NumPy archive with float32 features of shape N x 32 x 300 and JSON metadata stored as a Unicode array. Load with allow_pickle=False. Existing output is never overwritten. Failed writes may leave an incomplete output; do not use it.

Limits: 2000 clips per batch, 256 MiB per clip, 1800 decoded frames, 60 seconds, 120 fps and 3840x2160 pixel count. These are application limits, not a decoder sandbox. Do not decode untrusted files on the host. Face cues are not included yet. Video frame timing uses nominal FPS, not variable frame timestamps. No authentic clips have been processed or accuracy measured.

Validation gates: synthetic mapping tests, real decoder/model integration smoke test, licensed dataset review, isolated ingestion, signer-independent evaluation. Do not claim full video validation until all gates pass.
