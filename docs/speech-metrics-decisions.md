# Speech metrics decision log

PR #11: accept Copilot Lite finding on contractions. Remove straight and curly apostrophes only between alphabetic characters; other Unicode punctuation remains a word separator to avoid joining adjacent words. Casefold then NFC normalization preserves Indic marks. This intentionally treats dont and don't as equivalent; it is a punctuation-insensitive metric, not a linguistic equivalence claim. Hyphens split words; different scripts count as errors. Use consistent reference script and normalization across models.

Reject non-string transcripts, empty reference tokens, and malformed direct distance inputs. Limits: 20,000 characters per transcript, 2,000 tokens per sequence, 1,000,000 token comparisons. These provisional limits suit short conversation clips, not long recordings. Reject rather than truncate to avoid biased scores. Dynamic programming uses the shorter sequence for memory. No transcript logging in pure scoring functions; callers should log only aggregate metrics and failure categories.

Regression tests cover contractions, punctuation boundaries, canonical Unicode, mixed Hindi/English, invalid types, empty reference and resource limits. Independent review and CI must be repeated on revised head. No model accuracy or security certification is implied. Timing and model execution remain separate future work.
