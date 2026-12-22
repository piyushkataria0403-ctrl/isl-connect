import json
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import speech_benchmark as bench


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.clip(1, "private phrase here")

    def clip(self, number, reference, frames=1600):
        path = self.root / f"{number:03}.wav"
        path.with_suffix(".txt").write_text(reference, encoding="utf-8")
        with wave.open(str(path), "wb") as audio:
            audio.setparams((1, 2, 16000, 0, "NONE", ""))
            audio.writeframes(bytes(frames * 2))

    def run_fake(self, *texts):
        outputs = iter(texts)

        def transcribe(samples, **kwargs):
            self.assertEqual(len(samples), 1600)
            self.assertIsNone(kwargs["language"])
            return iter([SimpleNamespace(text=next(outputs))]), None

        return bench.evaluate(SimpleNamespace(transcribe=transcribe), self.root, "auto")

    def test_weighted_errors_and_privacy(self):
        self.clip(2, "हाँ")
        result = self.run_fake("private phrase here", "")
        self.assertEqual(result["wer"], 0.25)
        self.assertEqual(result["scored"], 2)
        self.assertNotIn("private", json.dumps(result))
        self.assertNotIn(str(self.root), json.dumps(result))

    def test_rejected_output_reduces_coverage(self):
        result = self.run_fake("你好")
        self.assertEqual(result["rejected"], 1)
        self.assertIsNone(result["wer"])

    def test_invalid_reference_skips_inference(self):
        self.clip(1, "!!!")
        self.assertEqual(self.run_fake()["rejected"], 1)

    def test_missing_reference(self):
        (self.root / "001.txt").unlink()
        self.assertEqual(self.run_fake()["rejected"], 1)

    def test_oversize_audio(self):
        self.clip(1, "hello", 480001)
        self.assertEqual(self.run_fake()["rejected"], 1)

    def test_truncated_audio(self):
        path = self.root / "001.wav"
        path.write_bytes(path.read_bytes()[:-2])
        self.assertEqual(self.run_fake()["rejected"], 1)

    def test_partial_model_fails_before_import(self):
        (self.root / "model.bin").touch()
        with self.assertRaises(ValueError):
            bench.load_model(self.root)

    @patch.dict("os.environ")
    def test_model_uses_local_cpu(self):
        for name in ("model.bin", "config.json", "tokenizer.json", "vocabulary.txt"):
            (self.root / name).touch()
        with patch.dict("sys.modules", faster_whisper=SimpleNamespace(WhisperModel=dict)):
            options = bench.load_model(self.root)
        self.assertTrue(options["local_files_only"])
        self.assertEqual(options["compute_type"], "int8")
        self.assertEqual(options["device"], "cpu")

    def test_batch_limit_rejects_before_inference(self):
        for i in range(2, 102):
            (self.root / f"{i:03}.wav").touch()
        with self.assertRaises(ValueError):
            self.run_fake()

    def test_explicit_hindi_and_lazy_timing(self):
        def transcribe(samples, **kwargs):
            self.assertEqual(kwargs["language"], "hi")
            return iter([SimpleNamespace(text="मुझे"), SimpleNamespace(text=" मदद")]), None

        self.clip(1, "मुझे मदद")
        with patch.object(bench, "perf_counter", side_effect=[1, 1.05]):
            result = bench.evaluate(SimpleNamespace(transcribe=transcribe), self.root, "hi")
        self.assertEqual(result["wer"], 0)
        self.assertAlmostEqual(result["real_time_factor"], 0.5)

    @patch.dict("os.environ")
    def test_hindi_json_vocabulary(self):
        for name in ("model.bin", "config.json", "tokenizer.json"):
            (self.root / name).touch()
        with patch.dict("sys.modules", faster_whisper=SimpleNamespace(WhisperModel=dict)):
            with self.assertRaises(ValueError):
                bench.load_model(self.root)
            (self.root / "vocabulary.json").touch()
            self.assertTrue(bench.load_model(self.root)["local_files_only"])
