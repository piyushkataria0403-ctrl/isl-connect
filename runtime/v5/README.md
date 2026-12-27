# V5 local runtime

The browser worker handles vision. The loopback Python service handles speech and optional NumPy sign inference. The root requirements.txt remains necessary for the separate desktop prototype. Never install it into the V5 environment. The original checks job continues to audit it.

Use Python 3.12, Node 22 or newer and a fresh environment outside the checkout. Run from the repository root on Windows.

```powershell
py -3.12 -m venv ..\isl-v5
$py = (Resolve-Path ..\isl-v5\Scripts\python.exe).Path
& $py -m pip install --upgrade --only-binary=:all: "pip>=26.3"
& $py -m pip install --only-binary=:all: -r runtime/v5/requirements.txt
& $py runtime/v5/check.py
```

Stop on failure. The checks use synthetic inputs and loopback requests. Two checkpoint tests skip when local weights are absent. The workflow audits the installed Python environment in a separate job. A successful V5 audit does not cover desktop dependencies, browser assets or checkpoint provenance. Dependabot reads configuration from the default branch, so the new directory entry is only a proposal here.

Reuse trusted local assets as described in [isolated sign setup](../../docs/isolated-signs.md). Without them the camera offers preview only. Keep the existing local Hindi and multilingual Small speech model directories. Start with `& $py -I -B local_speech.py` and open the printed loopback address. Use --english and --hindi for non-default paths. Sign suggestions stay off by default. End the conversation, close the page and stop the process with Ctrl+C. No camera, voice or private model files belong in commits.
