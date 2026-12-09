# Independent isolated-sign baseline

No external checkpoint or new dependency is required by isl_features.py or isl_baseline.py. Features use 33 pose and 42 hand landmarks, 32 sampled frames, shoulder-relative xyz and missing-point masks. Face landmarks are not yet represented; this is not a complete ISL representation.

Use only licensed, consented, accurately labeled clips. Record source, licence, signer group and split; prevent signer overlap between train, validation and test. Extract with verified Tasks models. Calibrate rejection thresholds on validation data including non-signs, and report held-out macro F1, accuracy, rejection and latency. Do not use test data for tuning. Compare with a temporal learned model after baseline evaluation.

Current status: feature encoder and nearest-example baseline only. No real ISL dataset ingested, no trained model, no accuracy measured. Original checkpoint integration remains on hold. Face/nonmanual cues, video ingestion, manifest validation, training and evaluation remain pending.
