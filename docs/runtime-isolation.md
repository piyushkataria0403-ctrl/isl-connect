# Runtime boundaries

Run local_speech.py with a separate Python environment containing only
environments/speech/requirements.txt and its dependencies. The camera in V5
is a browser preview. It requires no Python vision libraries. Do not install
the root requirements into the speech environment.

Use environments/vision/requirements.txt in a different environment for
MediaPipe processing. Keep vision data and model loading out of the speech
process. Separate environments prevent accidental dependency mixing.
They do not isolate processes from user files. No vision worker is connected yet.

The root requirements preserve the existing combined prototype.
The original full checks are retained. Speech and vision are audited
independently. Keep every advisory visible, including Pillow through
MediaPipe and Matplotlib. Recheck the resolved version after an upstream fix.
A clean speech job is not clearance for a vision release.

Dependabot checks Python manifests and pinned Actions weekly after merge
to the default branch. Review proposed changes and CI before merging.
Security update settings are managed separately by repository administrators.
