import unittest

from speech_metrics import score, tokens, edit_distance, MAX_CHARACTERS, MAX_WORDS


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

    def test_contractions(self):
        for text in ("don't", "don’t", "dont"):
            self.assertEqual(score("dont", text)["wer"], 0)

    def test_word_boundaries(self):
        self.assertEqual(tokens("hello,world"), ["hello", "world"])
        self.assertEqual(tokens("'hello'"), ["hello"])

    def test_unicode_equivalence(self):
        self.assertEqual(score("café", "cafe\u0301")["wer"], 0)

    def test_mixed_language(self):
        self.assertEqual(score("मुझे help चाहिए।", "मुझे HELP चाहिए")["wer"], 0)

    def test_unsupported_letters_on_either_side(self):
        for text in ("你好世界", "こんにちは", "ภาษาไทย", "hello世界", "abc 𠀀"):
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError, "Unsupported script"):
                    score(text, "hello")
                with self.assertRaisesRegex(ValueError, "Unsupported script"):
                    score("hello", text)

    def test_single_word_and_mixed_scripts(self):
        for text in ("yes", "हाँ", "नमस्ते", "call १२३", "please रुकिए"):
            with self.subTest(text=text):
                self.assertEqual(score(text, text)["wer"], 0)

    def test_error_does_not_echo_transcript(self):
        with self.assertRaises(ValueError) as caught:
            score("private こんにちは", "")
        self.assertNotIn("private", str(caught.exception))

    def test_normalization_expansion_limit(self):
        with self.assertRaisesRegex(ValueError, "character limit"):
            tokens("ß" * (MAX_CHARACTERS // 2 + 1))

    def test_punctuation_only(self):
        with self.assertRaises(ValueError):
            score("!!!", "hello")

    def test_invalid_types(self):
        for value in (None, 42, ["hello"]):
            with self.assertRaises(TypeError):
                score(value, "hello")
            with self.assertRaises(TypeError):
                score("hello", value)

    def test_character_limit(self):
        with self.assertRaises(ValueError):
            tokens("a" * (MAX_CHARACTERS + 1))

    def test_word_limit(self):
        with self.assertRaises(ValueError):
            tokens("a " * (MAX_WORDS + 1))

    def test_work_limit(self):
        with self.assertRaises(ValueError):
            score("a " * 1001, "b " * 1000)

    def test_direct_distance_validation(self):
        with self.assertRaises(TypeError):
            edit_distance("abc", ["a"])
        with self.assertRaises(TypeError):
            edit_distance([1], ["a"])

    def test_distance_symmetry(self):
        self.assertEqual(edit_distance(["a"], ["a", "b"]), 1)
        self.assertEqual(edit_distance(["a", "b"], ["a"]), 1)


if __name__ == "__main__":
    unittest.main()
