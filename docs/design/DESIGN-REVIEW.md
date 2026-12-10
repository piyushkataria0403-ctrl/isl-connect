# Design review checklist

Record version, reviewer, target device, evidence and date. Mark each item pass, fail, not tested or not applicable. Prioritize P0 blocking safety/accessibility/function, P1 major task failure, P2 usability/consistency, P3 polish.
- [ ] Primary task and next action obvious; no conflicting interaction models.
- [ ] Clear hierarchy, alignment, typography, spacing and semantic color roles.
- [ ] Realistic content, long messages, localization and narrow layouts.
- [ ] Contrast measured; keyboard focus/order, accessible names and status feedback tested.
- [ ] Touch targets, zoom, reduced motion and device sizes checked.
- [ ] Idle, active, loading, error, permission denied and recovery states verified.
- [ ] Sensor lifecycle, consent, privacy and reset behavior verified.
- [ ] No fake recognition, waveform or success claims.
- [ ] Screenshot review and representative user testing documented.
- [ ] Dependencies and licensing reviewed; no new unapproved network/data flows.
- [ ] Required automated checks pass before merge.
Report issue, evidence, severity, proposed fix and retest result. Do not mark untested items passed.
