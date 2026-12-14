import unittest

from speech_metrics import score


class SpeechMetricsTests(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(score("Hello, WORLD!", "hello world")["wer"], 0)

    def test_hindi(self):
        self.assertEqual(score("मुझे मदद चाहिए।", "मुझे मदद चाहिए")["wer"], 0)

    def test_substitution(self):
        self.assertEqual(score("I need help", "I need water")["errors"], 1)

    def test_deletion(self):
        self.assertEqual(score("I need help", "")["wer"], 1)

    def test_insertions(self):
        self.assertEqual(score("hello", "hello a b")["wer"], 2)

    def test_empty_reference(self):
        with self.assertRaises(ValueError):
            score("", "hello")

    def test_script_difference(self):
        self.assertEqual(score("नमस्ते", "namaste")["wer"], 1)


if __name__ == "__main__":
    unittest.main()
