# Decision Register (DECISIONS.md)

## Recorded Decisions

| ID | Date | Decision | Rationale | Status |
| :--- | :--- | :--- | :--- | :--- |
| D-001 | 2026-12-05 | Strict $0 spending rule across all phases | Core project constraint (`SDD.md` §18) | Active |
| D-002 | 2026-12-05 | Defer ingredient photo recognition to post-pilot (R7) | Validate manual + text ingredient matching first | Active |
| D-003 | 2026-12-05 | Use FastAPI + Python for backend API and data factory | Shared language for API, validation scripts, and parsing | Active |
| D-004 | 2026-12-05 | Use canonical ingredient IDs (`ing_*`) across manual & text input | Ensures future photo recognition plugs into the same matcher | Active |
| D-005 | 2026-12-05 | Start vertical slice with local JSON-backed store + PostgreSQL migration SQL | Allows immediate local testing on Windows without blocking on DB setup | Active |
| D-006 | 2026-12-05 | Enforce strict allergy exclusion before recipe ranking | Safety requirement (`SDD.md` §9 & §15.1) | Active |

## Open Decisions (from SDD §21)

- [x] Product name: Ntaybo. Visual identity remains tracked separately.
- [ ] Whether account creation is needed for any pilot feature (guest-first by default).
- [ ] Exact recipe catalogue size for the pilot (planning target: ~150).
- [ ] Recipe sourcing and content licensing strategy.
- [ ] Whether meal planner is in the pilot or first post-pilot update.
- [ ] Pilot distribution method (no-cost Android APK distribution vs. Play Store).


## DQ1 — Ingredient resolution decisions (2026-12-08)

| ID | Date | Decision | Rationale | Status |
| :--- | :--- | :--- | :--- | :--- |
| D-007 | 2026-12-08 | Run archive importer improvements in versioned staging only; preserve v1/v2/v3 outputs | Prevent experimental mappings from changing existing data or production | Active |
| D-008 | 2026-12-08 | Preserve compounds, alternatives, purpose phrases, and generic terms as distinct semantic structures | A string match must not change recipe meaning | Active |
| D-009 | 2026-12-08 | Report validated mapping coverage separately from pending review and unresolved coverage | Prevent inflated coverage from low-confidence guesses | Active |
| D-010 | 2026-12-08 | Do not switch the importer default to the expanded catalogue solely because it is larger | The exact-normalized audit found zero hits among the current unmatched rows; schema compatibility, alias collisions, and measured benefit must be addressed first | Active |
| D-011 | 2026-12-08 | Treat 90% validated structured coverage as a target, not a mandate to force mappings | Accuracy and traceability take priority over headline coverage | Active |
| D-012 | 2026-12-08 | Ingredient catalogue lookup must detect cross-ingredient alias collisions rather than silently choosing the first record | Prevent incorrect canonical IDs from order-dependent alias resolution | Active |
