# Speech metrics decision log

PR #11: accept Copilot Lite finding on contractions. Remove straight and curly apostrophes only between alphabetic characters; other Unicode punctuation remains a word separator to avoid joining adjacent words. Casefold then NFC normalization preserves Indic marks. This intentionally treats dont and don't as equivalent; it is a punctuation-insensitive metric, not a linguistic equivalence claim. Hyphens split words; different scripts count as errors. Use consistent reference script and normalization across models.

Reject non-string transcripts, empty reference tokens, and malformed direct distance inputs. Limits: 20,000 characters per transcript, 2,000 tokens per sequence, 1,000,000 token comparisons. These provisional limits suit short conversation clips, not long recordings. Reject rather than truncate to avoid biased scores. Dynamic programming uses the shorter sequence for memory. No transcript logging in pure scoring functions; callers should log only aggregate metrics and failure categories.

Regression tests cover contractions, punctuation boundaries, canonical Unicode, mixed Hindi/English, invalid types, empty reference and resource limits. Independent review and CI must be repeated on revised head. No model accuracy or security certification is implied. Timing and model execution remain separate future work.

## Word boundaries and supported input

A Chinese sentence without spaces could count as one word, making one changed
character score like a completely different sentence. We reproduced this
failure and chose a narrow input contract for the English, Hindi and Hinglish
benchmark. Both transcripts must have explicit word boundaries. A single
word such as हाँ is valid, so checking for a space would reject real replies.

After case folding and NFC, alphabetic characters must have Unicode names
starting with LATIN or DEVANAGARI. This conservative check can reject uncommon
modifier letters and other scripts even when they use spaces. It cannot detect
missing spaces within supported scripts or identify a language. Combining
marks and digits remain available. An unsupported letter on either side
raises a fixed error without disclosing the text. Count rejected clips separately
and report coverage so model failures cannot silently improve aggregate WER.
Use a validated segmenter before expanding language support.

The character limit also applies after normalization because folding can
expand text. Run python -m unittest test_speech_metrics with synthetic data.
