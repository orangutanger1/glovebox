# Wrenchy

Before proposing product, pricing, paywall, experiment or retention changes, read
`docs/DECISIONS.md`. It records what was decided, what was rejected and why, and
when each live test is read. Don't re-propose anything listed under Rejected
unless its reopen condition has been met. When a decision is made, update that
file in the same commit.

Ship log (what changed when, and how it affects the funnel):
`docs/superpowers/specs/2026-08-26-funnel-comparability-register.md`.

## "What's new" on every feature release

When a version bump or an OTA ships something a user would notice (a new
feature, or a couple of smaller ones), append a release to `RELEASES` in
`src/whatsnew/state.ts` in the same change: id = app version (an OTA between
versions uses `1.3.2.1`, …), `since` = the day it reaches users, and
`whatsnew.<item>.title`/`.body` in every catalog. Existing users then see it
once at launch, followed by the rate screen. A fixes-only version goes in
`NO_RELEASE`; `tests/whatsnew-state.test.ts` fails on a version with neither.
