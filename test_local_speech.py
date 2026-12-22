import unittest
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np

from local_speech import Backend, inspect_text


class SpeechTests(unittest.TestCase):
    def test_preserve(self):
        for text in ("नहीं नहीं, मुझे दो tickets चाहिए।", "I need help", "Please sign here"):
            self.assertEqual(inspect_text(text), {"draft": text, "warnings": []})

    def test_loops(self):
        for text in ("लगे " * 6, "बात कर सकें" + "गें" * 12, "help me " * 5):
            result = inspect_text(text)
            self.assertIn("repetition", result["warnings"])
            self.assertEqual(result["draft"], text.strip())

    def test_unexpected_script(self):
        self.assertIn("check_script", inspect_text("hello مدد")["warnings"])

    def test_empty_and_excess(self):
        self.assertEqual(inspect_text("...")["warnings"], ["no_speech"])
        with self.assertRaises(ValueError):
            inspect_text("a" * 4001)

    def setUp(self):
        self.model = Mock()
        self.model.transcribe.return_value = ([SimpleNamespace(text=" hello")], None)
        self.load = Mock(return_value=self.model)
        self.backend = Backend({"hi":"Hindi", "en":"Small"}, self.load)
        self.audio = np.ones(16000, dtype=np.float32) * 0.1

    def test_routes_and_cache(self):
        for mode, lang in (("hi","hi"), ("hinglish",None), ("en","en")):
            self.assertEqual(self.backend.recognize(mode, self.audio)["draft"], "hello")
            options = self.model.transcribe.call_args.kwargs
            self.assertEqual(options["language"], lang)
            self.assertTrue(options["vad_filter"])
            self.assertNotIn("hotwords", options)
        self.assertEqual([c.args[0] for c in self.load.call_args_list], ["Hindi","Small"])

    def test_bad_inputs_before_load(self):
        for bad in (self.audio[:0], self.audio[:,None], np.full(16000,np.nan),
                    np.ones(480001), self.audio*20):
            with self.assertRaises(ValueError):
                self.backend.recognize("en",bad)
        with self.assertRaises(ValueError):
            self.backend.recognize("invalid",self.audio)
        self.load.assert_not_called()

    def test_auto_switch(self):
        def output(text, lang):
            return [SimpleNamespace(text=text)], SimpleNamespace(language=lang, language_probability=.92)

        self.model.transcribe.side_effect = [
            output("hello","en"), output("unused","hi"), output("मुझे help चाहिए","hi"),
            output("unused","ur"), output("नमस्ते","hi"), output("yes","en")]
        results = [self.backend.recognize("auto", self.audio) for _ in range(4)]
        self.assertEqual([r["draft"] for r in results], ["hello","मुझे help चाहिए","नमस्ते","yes"])
        self.assertIn("uncertain", results[2]["warnings"])
        self.assertEqual(self.load.call_count, 2)

    def test_empty_segments(self):
        self.model.transcribe.return_value = (iter([]), None)
        self.assertEqual(self.backend.recognize("hi",self.audio)["draft"], "")


class LocalRequests(unittest.TestCase):
    def test_origin_and_limits(self):
        from http.client import HTTPConnection
        from threading import Thread
        from local_speech import LocalServer
        model = Mock()
        model.recognize.return_value = {"draft": "ok", "warnings": []}
        with LocalServer(model) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                origin = "http://" + server.host
                for host, source, body, code in (
                    ("other", origin, b"xx", 403),
                    (server.host, "https://other.example", b"xx", 403),
                    (server.host, origin, b"x", 413),
                    (server.host, origin, b"xx", 200),
                ):
                    client = HTTPConnection(server.host, timeout=3)
                    client.request("POST", "/speech/hi", body, {
                        "Origin": source, "Host": host, "Content-Type": "application/octet-stream"})
                    response = client.getresponse()
                    self.assertEqual(response.status, code)
                    self.assertEqual(response.getheader("Cache-Control"), "no-store")
                    client.close()
                model.recognize.assert_called_once()
            finally:
                server.shutdown()
                worker.join()
