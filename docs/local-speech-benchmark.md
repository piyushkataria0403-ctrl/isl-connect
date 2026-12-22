# Compare multilingual Base and Small locally

Use an existing trusted Python environment with NumPy and Faster-Whisper.
Keep recordings, references and model files outside the repository and
outside synced folders. Use consented clips only. Disconnect networking
for sensitive runs. The runner requests local files only and sets
HF_HUB_OFFLINE before importing Faster-Whisper. This is not an OS sandbox.

Use trusted, already downloaded multilingual Systran Base and Small directories
or the Collabora faster-whisper-small-hindi directory for Hindi.
Keep model.bin, config.json, tokenizer.json and the supplied vocabulary
(vocabulary.txt or vocabulary.json) together. Preserve preprocessor_config.json
when provided. Use the same Hindi clips and --language hi for all three models.
Each evaluation folder should contain 1 to 100 matching pairs such as
001.wav and 001.txt. Use mono 16 kHz signed 16-bit PCM WAV up to 30 seconds
and a manually verified UTF-8 reference in the expected script. M4A files
are ignored. Use separate English, Hindi and Hinglish sets.

Run from the repository root, substituting your local paths.

```powershell
python speech_benchmark.py "D:\Models\base" "D:\Clips\Hinglish" --language auto
python speech_benchmark.py "D:\Models\small" "D:\Clips\Hinglish" --language auto
```

Use en for English and hi for Hindi. Auto selects a language per clip and
does not guarantee correct handling of switches within a sentence.
Use identical clips and settings for both models. Four CPU threads, INT8
and a beam of one keep the comparison consistent. Run one model at a time.

WER divides total edits by total reference words. Lower is better. Blank
recognition counts as deletions. A rejected pair makes the exit code nonzero.
Fix data problems or report unsupported outputs separately before ranking
models. Null means no measurement. Timing covers all transcribed audio,
including unscorable outputs and first inference, excluding model loading
and WAV parsing. A real-time factor below one means inference finished
faster than playback. This does not measure live microphone latency.

The runner prints aggregate JSON only. It does not start a microphone,
change the frontend, install packages or save transcripts. Test without
model weights using python -m unittest test_speech_benchmark.
