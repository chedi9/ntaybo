# Cost Policy and Spending Register

**Hard constraint: $0 spending.** This rule remains active until the project owner explicitly changes it.

No developer or coding agent may purchase a service, attach a payment method, enable billing, activate a paid tier, or introduce a dependency with unavoidable charges without explicit owner approval.

## Rules

1. Prefer local, open-source tools and free tiers with controllable usage.
2. Check current terms, quotas, payment-card requirements, overage behavior, and shutdown controls before adopting an external service.
3. Do not assume a product's advertised free tier is permanently free or has no billing risk.
4. Never store secrets in source control or client-side code.
5. If a service's cost exposure cannot be controlled, do not use it.
6. Keep a working local development path even if a hosted free tier changes.

## Current tools and services

| Tool/service | Role | Cost posture | Required controls |
| --- | --- | --- | --- |
| Python, FastAPI, Uvicorn | Local API and data tooling | Open source; local use | Pin/review dependencies; no paid hosted API |
| PostgreSQL | Local relational database and schema reference | Open source; local use | No paid managed database required for local development |
| React, TypeScript, Vite | Web client | Open source | Avoid paid add-ons |
| Git | Version control | Open source | Local repository remains usable |
| GitHub | Source hosting | Free plan currently used | Do not assume paid features are available or required |
| Cloudflare Workers + D1 | Current web deployment | Deployed on an owner-controlled account; **not a blanket guarantee of zero cost** | Owner must verify account billing state, current free quotas, usage, and spending controls; do not enable paid billing without approval |
| YouTube links/official embeds | Optional recipe demonstrations | No project purchase planned | Follow platform terms; do not download/rehost videos |
| React Native + Expo | Planned Android client | Local/open-source workflow preferred | Do not rely on paid EAS builds or paid store distribution |

## Deferred or excluded

- Ingredient photo recognition and hosted vision APIs: excluded from the pilot.
- Paid AI inference, paid datasets, paid recipe libraries, paid stock assets, and paid hosting: prohibited unless the owner changes the rule.
- Google Play registration or any paid developer account: not approved; assess a no-cost distribution route first.
- Supabase or other managed databases: not approved by default; evaluate payment-card and overage risks before use.

## Change control

Before adding a service, update this document with its purpose, current free limits, payment-card requirement, overage/billing behavior, date checked, approval status, and local alternative. The owner must explicitly approve any change that could create spending.

