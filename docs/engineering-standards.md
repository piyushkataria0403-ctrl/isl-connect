# Engineering standards

Owner requirement: working code alone is insufficient. Security, correctness, logical structure, maintainability and verifiable evidence take priority over speed.

## Implementation
- Define requirements, invariants, data flow, failure modes and risks before implementation.
- Separate responsibilities; use meaningful names, clear interfaces and minimal dependencies. Avoid needless abstraction, duplication, hidden workarounds and fabricated outputs.
- Validate inputs, bound resource use, handle errors explicitly and preserve privacy. Do not weaken existing security controls.
- Document the rationale for non-obvious decisions and maintain a decision log. Runtime logs should explain relevant state transitions, failures and reasons using appropriate levels; never log credentials, private transcripts, recordings or personal identifiers by default. Pure functions need not emit logs.
- Test normal behavior, boundary conditions and failure paths. Distinguish measured results from assumptions.

## Review gate
1. Author performs an initial correctness, architecture and security review.
2. Request GitHub Copilot review for code changes and verify that a review actually arrives.
3. Independently reverify each finding against requirements, source and tests; do not blindly apply suggestions. Record accepted/rejected findings and rationale.
4. Run automated tests, lint and applicable security checks. Repeat reviews and tests after material changes.
5. Merge only after satisfactory checks and review. If Copilot is unavailable or quota is uncertain, disclose the blocker and obtain owner approval before bypassing the review gate. Never incur unapproved costs.

Use protected branches and pull requests. Keep private data out of repositories and coding-agent workspaces. Record test evidence, outstanding limitations and decisions in PR descriptions or review comments.
