# Privacy and Data Handling Baseline

This document describes the product's intended privacy baseline. It is not a legal privacy notice and does not claim that every listed safeguard has already been implemented.

## Product principles

1. **Guest-first:** Core ingredient search, text parsing, and recipe browsing should not require account creation.
2. **Data minimization:** Collect only information needed for a feature the user chooses to use.
3. **No unnecessary tracking:** Do not add third-party advertising SDKs, behavioral trackers, or analytics without explicit review.
4. **User-controlled filters:** Allergy and dietary selections are used to shape results. Do not send them to unrelated third parties.
5. **Secrets stay server-side:** Never put database credentials, private tokens, or server environment values in browser/mobile bundles.
6. **Transport security:** Use HTTPS for deployed API traffic.
7. **Clear disclosure:** Explain data collection before introducing accounts, remote personalization, analytics, or other features that process personal data.

## Current limitations and review items

- The current web deployment uses Cloudflare Workers and D1. Review provider-side logs, retention, and account settings before pilot release.
- The current guest-first flow does not by itself establish a complete data-retention or deletion policy.
- Do not claim that allergy selections are never stored or transmitted until the actual client/API behavior and provider configuration have been audited.
- If accounts, favorites synchronization, feedback, or analytics are introduced, document the data fields, purpose, retention period, deletion path, and access controls first.

## Before public pilot

- Publish a user-facing privacy notice.
- Review Worker/D1 logs and retention settings.
- Confirm that no secrets are exposed in client assets or repository history.
- Test guest flows without unnecessary personal data.
- Define retention and deletion behavior for any stored user-submitted data.

