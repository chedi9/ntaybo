# Android App — Planned

**Status:** Not implemented yet. This directory is currently a placeholder.

The planned client is React Native + Expo + TypeScript. It should reuse the existing API contracts and business rules rather than duplicating ingredient parsing, recipe matching, or allergen filtering.

## Requirements

- Arabic RTL and French LTR.
- Guest-first access to core recipe discovery.
- Manual ingredient selection and confirmable text parsing.
- Recipe results, details, and step-by-step cooking mode.
- Strict allergen exclusions consistent with the API.
- No ingredient-photo recognition in the pilot.
- No paid Expo/EAS services or other paid dependencies.

## Start criteria

Do not initialize the mobile app until the web pilot's core flows, API contracts, and localization behavior are stable enough to serve as a reference.

When approved, initialize from this directory using the current Expo-supported TypeScript template, then record the exact command and tested tool versions in [the build log](../../docs/BUILD_LOG.md).

