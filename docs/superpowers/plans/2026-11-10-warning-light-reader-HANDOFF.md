# Handoff: warning light reader (paste into a fresh session)

Continue building the Wrenchy warning light reader in ~/glovebox on branch
`feat/warning-lights` (branched from `master`, which now holds all current
work; master is local-only ahead of origin, not pushed).

Read first, in order:
1. `docs/superpowers/specs/2026-11-10-warning-light-reader-design.md` (the spec, approved by the user 2026-11-10)
2. `docs/superpowers/plans/2026-11-10-warning-light-reader.md` (15 tasks, approved; execution = subagent-driven)
3. `docs/DECISIONS.md` → "Warning light reader"

Execute the plan with the superpowers:subagent-driven-development skill, task by task from Task 1. A fresh subagent implements each task, a fresh reviewer checks it before the next starts, whole-branch review at the end.

Standing rules from the user:
- Ships to both `app_design` arms as a feature, not a test; never touch onboarding, paywall, Today, widget, garage card.
- Native 1.3.2 build. No OTA publish, no App Store build or submission, no store-copy change without the user's explicit go. "Proceed" approves only the named next step.
- Training on vast.ai, not locally. Key: `~/.config/vastai/vast_api_key` (CLI `vastai`). Credit was $1.61 on 11-10. Rank offers by **full cost** (GPU + storage + bandwidth; some hosts are cheap per hour but expensive on internet/disk), per Task 6. Smoke-test first, print the cost estimate, destroy the instance right after. Stop and ask for a top-up if the estimate exceeds the credit.
- Roboflow key: `~/.config/roboflow/api_key` (or `ROBOFLOW_API_KEY`). Never print or commit either key.
- Data from online sources only; licences recorded per image; CC BY attribution in the app.
- Severity copy is Claude's to sign off (two owner's manuals per symbol, more urgent wins).
- Update `docs/DECISIONS.md` in the same commit as any decision; log the release in `docs/superpowers/specs/2026-08-26-funnel-comparability-register.md`.
- After Task 15, stop and report: gate result, runtime chosen, model size, on-device timing. The user's iPhone is needed for Task 7's spike and Task 15's device check; ask when you get there.
