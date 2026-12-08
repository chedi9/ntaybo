# Decision Register

This file records confirmed project decisions. A status of **Active** means the decision remains in force. Open questions are listed separately and must not be treated as approved scope.

## Confirmed decisions

| ID | Date | Decision | Rationale | Status |
| --- | --- | --- | --- | --- |
| D-001 | 2026-12-05 | Strict $0 spending rule across all phases | Core project constraint | Active |
| D-002 | 2026-12-05 | Defer ingredient photo recognition until after pilot evaluation and owner approval | Validate manual and text workflows first | Active |
| D-003 | 2026-12-05 | Use FastAPI/Python for the reference API and data factory | Shared language and existing implementation | Active |
| D-004 | 2026-12-05 | Use canonical ingredient IDs across manual and text input | Consistent matching and future extensibility | Active |
| D-005 | 2026-12-05 | Retain JSON-backed source data and migration material; use D1 for the current deployed web path | Supports local development and incremental deployment | Active |
| D-006 | 2026-12-05 | Enforce allergen exclusions before recipe ranking | Food-safety requirement | Active |
| D-007 | 2026-12-08 | Run archive importer experiments in versioned staging only; preserve v1/v2/v3 outputs | Protect existing data and reproducibility | Active |
| D-008 | 2026-12-08 | Preserve compounds, alternatives, purpose phrases, and generic terms as distinct semantic structures | Prevent meaning-changing flattening | Active |
| D-009 | 2026-12-08 | Report validated coverage separately from pending review and unresolved coverage | Prevent inflated coverage claims | Active |
| D-010 | 2026-12-08 | Do not switch the v3 importer default to the expanded catalogue solely because it is larger | Collision and compatibility risks remain | Active |
| D-011 | 2026-12-08 | Treat 90% validated structured coverage as a target, not a mandate | Accuracy and traceability take priority | Active |
| D-012 | 2026-12-08 | Quarantine cross-ingredient alias collisions rather than silently choosing the first record | Prevent incorrect canonical IDs | Active |
| D-013 | 2026-12-08 | Develop the web pilot before implementing the Android client | Web implementation is the current product delivery path | Active |

## Open decisions

- Whether any pilot feature will require account creation; guest-first remains the default.
- Final recipe catalogue size and content sourcing/licensing workflow.
- Whether favorites or shopping lists are required for the pilot.
- No-cost pilot distribution approach for Android, when mobile development is approved.
- Whether and how to add a meal planner after core discovery is stable.
- Long-term price-data collection and update policy.

Update this register when a decision changes. Do not infer approval from a proposal or an unfinished roadmap item.

