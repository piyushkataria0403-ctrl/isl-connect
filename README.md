# ISL Connect

For the browser-based development build, follow [V5 setup and checks](runtime/v5/README.md). The instructions below are for the original desktop prototype.

An early-stage open-source accessibility project exploring two-way communication between Indian Sign Language (ISL) and spoken language.

## Current prototype

- Webcam hand landmark visualization using MediaPipe and OpenCV.
- Microphone speech transcription using an online Google recognition service, with explicit opt-in.
- Command-line interface and basic automated CLI tests.

These are experimental building blocks, not an ISL translator. The maintainer reported 31 passing manual recognition checks on Windows 11 with Python 3.12. These are functional checks, not measured recognition accuracy. No adoption or accuracy claims are made.

## Getting started

Use Python 3.12 and a webcam or microphone. In a terminal from the repository directory:

```sh
python -m venv .venv
```

On Windows activate with `.venv\Scripts\activate`; on macOS/Linux use `source .venv/bin/activate`.

```sh
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create a `models` directory and obtain the version 1 float16 [hand model](https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task) and [holistic model](https://storage.googleapis.com/mediapipe-models/holistic_landmarker/holistic_landmarker/float16/1/holistic_landmarker.task) from Google. Save them as `models/hand_landmarker.task` and `models/holistic_landmarker.task`. Model checksums have not yet been independently verified.

```sh
python main.py hands
python main.py holistic
# After collecting local samples:
python main.py shapes
python main.py motion recognize
python main.py speech --language en-IN
```

Press Q to exit hand tracking. Speech mode requires internet access and may require platform-specific PortAudio installation. Camera frames are processed locally by the prototype; speech mode sends audio to an external service only after confirmation.

## Tests

```sh
python -m unittest discover -s tests -v
```

## Vision

Explore accessible tablet and kiosk interfaces, validated ISL recognition and speech-to-sign representation with input from ISL users and language specialists. This project is not intended to replace qualified interpreters, especially in high-stakes settings.

See [ROADMAP.md](ROADMAP.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT.

## Browser communication demo

A responsive text/speech interface and local camera preview are available in [web/](web/README.md). It is not a sign translator. See the [ISL validation plan](docs/isl-validation.md) for remaining research and evaluation.
