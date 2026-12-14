# Local experiment safety

Personal safety, privacy, laptop security and existing work take precedence over project speed. No administrator access, weakened security settings, unreviewed executable model artifacts or spending without approval.

Keep personal recordings and datasets outside coding-agent workspaces. Ignore rules are defense in depth, not access controls; they do not remove tracked files or prevent forced additions. Review staged paths before every commit. Never upload personal recordings or datasets to cloud services without explicit consent and a rights review.

Before model use, review publisher, exact revision, licence, artifact hashes, configuration and dependencies. Prefer non-executable weight formats, isolated environments and offline inference. Audit dependencies and benchmark CPU, memory, accuracy and latency. No remote custom code without review. Use synthetic inputs in CI. Cloud experiments require verified free quotas and billing safeguards.

Copilot is optional; do not grant unrestricted terminal or file access. Preserve protected main and review pull requests before merge.
