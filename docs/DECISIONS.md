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

- [ ] Final product name and visual identity.
- [ ] Whether account creation is needed for any pilot feature (guest-first by default).
- [ ] Exact recipe catalogue size for the pilot (planning target: ~150).
- [ ] Recipe sourcing and content licensing strategy.
- [ ] Whether meal planner is in the pilot or first post-pilot update.
- [ ] Pilot distribution method (no-cost Android APK distribution vs. Play Store).
