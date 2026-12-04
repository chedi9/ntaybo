# Cost Policy & $0 Spending Ledger

**Hard Rule:** **$0 spending, without exception unless the owner explicitly changes this rule.**

No developer or AI agent may add a paid dependency, enable billing, attach a payment card, or purchase a service without explicit owner approval.

## Approved & Audited Tools (R0)

| Service / Tool | Purpose | Free-Tier Limits | Payment Card Required? | Billing / Overage Risk | Date Checked | Status | Local Alternative |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Python 3.11+ | Backend API & data factory | Unlimited (OSS) | No | None | 2026-12-05 | Approved | Local installation |
| FastAPI + Uvicorn | REST API framework | Unlimited (MIT) | No | None | 2026-12-05 | Approved | Local installation |
| PostgreSQL | Primary relational database | Unlimited (OSS) | No | None | 2026-12-05 | Approved | Local PostgreSQL |
| React Native + Expo | Android mobile app | Unlimited local builds (MIT) | No | None (avoid paid EAS tiers) | 2026-12-05 | Approved | Local Android Studio / APK |
| Git + GitHub | Version control | Free public/private repos | No | None for standard Git | 2026-12-05 | Approved | Local Git repo |
| YouTube Links / Official Embed | Recipe video demonstrations | Standard YouTube ToS | No | None (do not use paid quotas) | 2026-12-05 | Approved | Text instructions |

## Deferred / Under Review

- **Cloud Hosting / Supabase PostgreSQL:** Deferred until pilot distribution requires remote hosting; must verify zero-overage / no-card-required guarantees first.
- **Google Play Store Registration:** Deferred; investigate current registration fee ($25 one-time historically) vs. no-cost pilot APK/sideloading before release.
- **Photo Recognition / Cloud Vision APIs:** Explicitly excluded from pilot (R7 post-pilot only).
