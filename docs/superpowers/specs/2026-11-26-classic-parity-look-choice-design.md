# End `app_design`: Classic by default, Classic gets Mascot's features, a one-time look choice

Date: 2026-11-26. Status: design, approved approach A (user's call).

## Why

The user is about to hire a designer to redesign the app and the App Store
screenshots, and judges Classic the better base for that work than the mascot
look. The `app_design` read is weeks away (gate: the TikTok direct-post audit
and installs above ~22/day) and the numbers so far don't argue either way:

- 1.3.1+ installs, no switchers: main-paywall buy taps A (Mascot) 20/180
  (11.1%) vs B (Classic) 26/187 (13.9%), Fisher p ≈ 0.44; paid 10/263 vs
  13/246, p ≈ 0.52. No `theme_changed` events yet.
- All 26 buyers since 10-13 (RevenueCat status on 11-26): Mascot 2 refunds
  (both $39.99 yearly, 1–15 days in), 2 auto-renew off, 9 renewing (4/13 lost or
  leaving); Classic 0 refunds, 1 monthly lapsed after a month, 2 auto-renew off,
  10 renewing (3/13). Noise (2 vs 0, p ≈ 0.5).

So the test ends now, Classic becomes the default, and Classic is brought up to
feature parity so the designer starts from one complete feature set. Classic+
goes on hold (not cancelled).

## Goals

1. `app_design` stops assigning. Every new install is Classic: Classic
   onboarding, no launch intro, no mascot.
2. Classic gets Mascot's features (list below), in Classic's own look and
   screen shape. **Features, not structure** (user's call): Classic keeps its
   single garage screen and its vehicle screen; it does not gain Mascot's tab
   bar or layout.
3. A one-time popup ("pick your look", Mascot or Classic) on the next app open
   for:
   - every subscriber (Pro), whichever look they are on, and
   - every install currently on Mascot (assigned arm A or switched to it),
     free or paid.
   Free users already on Classic never see it.
4. Both looks run the same feature logic, so they can't drift apart.

## Non-goals

- No push notifications. The app has local notifications only (no push token,
  no server); the user chose "popup on next open, no notification".
- No change to Mascot's screens beyond what sharing the logic needs.
- No Classic+ work; the `CAR_PICTURES` flag stays off.
- No change to onboarding steps, paywalls, prices, plans, the exit offer or
  timers.
- No App Store screenshot or icon change (the designer's job).
- No native change: this ships by OTA.

## Anti-goals (failure even if it works)

- The popup reaching a free Classic user, or showing more than once.
- The popup stacking on top of "What's new", the walled offer or the win-back
  in the same launch.
- A subscriber's app changing look without them choosing it.
- Classic looking like Mascot with the colours changed (the user ruled out
  copying the structure).
- Mascot-only things leaking into Classic: the mascot, stickers, the road
  artwork, the launch intro, conversation onboarding.

## Constraints

- OTA-safe only (JS and bundled images). Classic's tokens and components
  (`src/design/`, `Card`, `Gauge`, `Badge`, `Button`, `Screen`, etc.).
- The look is read at render time (`isRedesign()` in `src/design/theme.ts`);
  applying a change needs a reload (`Updates.reloadAsync`), as the Settings
  switch already does.
- `experiment.app_design` rows are never rewritten. A choice is stored in the
  existing override row `design.theme`.
- Every user-visible string goes in every catalog (`src/i18n/catalog/*`).
- CLAUDE.md: a release in `RELEASES` (`src/whatsnew/state.ts`) for an OTA a user
  would notice; `docs/DECISIONS.md` and the ship log
  (`docs/superpowers/specs/2026-08-26-funnel-comparability-register.md`) updated
  in the same change.
- The OTA itself is published only when the user says so.

## Approaches considered

- **A. Add the features to Classic's own screens (picked by the user).**
  Classic's garage (`app/index.tsx` `Garage`) and vehicle screen
  (`app/vehicle/[id].tsx` `VehicleDetail`) gain sections built from
  `src/redesign/model.ts`, the same logic Mascot uses. Keeps Classic's look and
  shape; one logic layer for both looks; one feature set for the designer.
- B. Put Classic's colours on Mascot's screens. Less new code, but Classic
  takes Mascot's tab layout, which the user ruled out.
- C. Only the cross-car lists and the "+" log button. Fastest, but the looks
  wouldn't be equal.

## The features Classic gains

Logic comes from `src/redesign/model.ts` (`vehicleView`, `todayTasks`,
`heroFigure`, `nextUpRows`, `roads`, `garageMood`). If a piece of logic Classic
needs sits inside a Mascot component, move it into `model.ts` (or a sibling
module outside `src/redesign/`) and import it from both. Don't duplicate it.

**Garage (home):**
1. **Status line** under the title: all good / N overdue / N due soon /
   nothing logged yet (`garageMood`, the `redesign.status.*` meanings, Classic
   copy without the car "speaking").
2. **Next up:** one big figure (days or distance to the next service, from
   `heroFigure`) plus the next few rows (`nextUpRows`), as a Classic card.
3. **Today across every car:** overdue and due-soon services, each row naming
   its car when there are several, with a check button that logs that service
   for that car (same `logHref(vehicleId, type)` and `trackLogStart` source
   as Mascot's).
4. **Upcoming across every car:** Mascot's road shown as a plain dated list or
   timeline in Classic's look (no road artwork). Replaces today's single-car
   "coming up" list.
5. **Log button for any number of cars:** one car goes straight to the form;
   several cars get the same car picker as Mascot's "+" (`ActionSheetIOS` /
   `Alert`); none goes to add a car. Same `trackLogStart("plus")` source.
6. The car cards, swipe-to-delete, add-vehicle, settings and insights entry
   stay.

**Vehicle screen:**
7. **To-do / Care plan / History split** (Classic segmented control).
   To-do = due items, warnings (`WarningItems`), the check-in prompt; Care
   plan = every service with its interval, a **health bar** (share of the
   user's own interval left; not a score), the "% complete" line and the
   **gap prompts** ("no service logged" / "set your mileage", which open the
   check-in or log); History = the existing history list with swipe-to-delete
   and undo.
8. **Next-service card:** next service, when, and when it was last done.
9. Everything Classic's vehicle screen already has stays: tread, fuel,
   documents, recalls, the warning entry, edit, delete.

**After a log:**
10. **Full-screen logged moment** in Classic's style: a check mark instead of
    the celebrating car, the same trigger and timing as Mascot's
    (`useLoggedMoment`), and the still under Reduce Motion.

Mascot-only, unchanged: the mascot, stickers, the road artwork, the launch
intro (`LaunchCurtain`, `WelcomeIntro`), conversation onboarding.

## Ending the test

- `app_design` no longer assigns: no new `experiment_assigned` rows for it,
  and an install with no row is Classic (already the fallback).
- Existing rows stay as they are. An arm-A install that never opens the app
  again simply stays Mascot until it does, then sees the popup.
- Analytics keeps sending `theme` / `theme_override`. `exp_app_design` keeps
  reporting the assigned arm for old installs and `unassigned` for new ones.
- `EXPO_PUBLIC_APP_DESIGN` pin and the `redesign-check` profile keep working
  for device checks of Mascot.

## The popup

- **Who:** onboarded, not yet asked (`design.look_asked` state row absent),
  never picked a look in Settings (`design.theme` override absent; *builder's
  call: they already chose*), and either Pro (`isPro() === true`) or currently
  on Mascot (`isRedesign()`). Pro unknown (no network, `null`): Mascot users
  still see it; Classic users wait for a launch where the store answers.
- **Walled users (user's call, 2026-11-26, option a):** a free install that
  isn't grandfathered hits the walled offer on every launch (`isLocked`), and
  that covers nearly all free arm-A installs. They keep Mascot's walled offer
  as it is, and the popup shows on their first launch as a subscriber. In
  practice the free Mascot users the popup reaches are the grandfathered ones.
  Rejected: popup before the wall (a look choice for an app they can't use
  yet, plus a screen in front of the paywall), and quietly moving walled users
  to Classic.
- **Installs mid-onboarding in arm A** (*builder's call*): they finish Mascot's
  onboarding unchanged and get the popup on a later launch. No mid-flow switch,
  and `isRedesign()` needs no new logic.
- **When:** at launch, through `launchRoute` (`src/launch.ts`), after the
  wall and the menu/notification check, **before** What's new and the win-back.
  On a launch where it shows, What's new and win-back wait for a later launch
  (What's new stays due until shown). Opened from a notification or a
  home-screen menu tap: not shown on that launch.
- **What:** a full-screen sheet with a still of each look (Mascot's happy car
  on the light page; a Classic garage card on dark), the current one marked,
  one line of copy ("Pick your look. You can change it any time in
  Settings."), and one button per look. No close-without-choosing: the
  current look is one of the two buttons, so "keep" is a choice.
- **Once means once** (*builder's call*): `design.look_asked` is written when
  the popup **appears**, so a kill or backgrounding mid-popup never brings it
  back. That user keeps their current look, and Settings is the way to change it.
- **On choose:** write the override (`design.theme`)
  for the chosen look, and track `theme_changed {from, to, source: "prompt"}`
  when it changes (and `look_prompt_answered {current, chosen, pro}` always).
  Reload only if the look changed; otherwise close to the garage.
  `look_prompt_shown {current, pro}` on show.
- Settings' existing "Look: Classic / Mascot" row stays for everyone.

## Release and records

- `RELEASES`: an OTA release `1.3.2.x` (the next free id), items describing the
  Classic garage and vehicle-screen features; `since` = the day it reaches
  users; titles and bodies in every catalog. (On the launch the popup shows,
  What's new waits a launch.) **Classic only** (*builder's call*): a Mascot
  install has every one of these features already, so it gets this release
  marked as seen instead of shown. That needs a look check where the due
  release is picked (`getDueRelease` or its caller).
- `docs/DECISIONS.md`: `app_design` ended 2026-11-26 (user's call, with the
  numbers above and why), Classic default for new installs, the popup and who
  sees it, Classic gaining Mascot's features, Classic+ on hold, the read
  calendar entry closed. Rejected: push notification for the 260 free Mascot
  users (no push infrastructure; a token only exists after an open).
- Ship log: the OTA, and that from it on there is no A/B arm on new installs.

## Left to the builder

- Exact Classic layout of each new section, within Classic's tokens and
  components.
- Where shared logic moves if it currently sits inside a Mascot component.
- Catalog wording beyond the lines given here.
- Tests: `launchRoute` cases for the popup (who, order vs What's new,
  notification launches), the eligibility rule, the shared model functions
  Classic now calls, and the existing whatsnew/experiment tests updated for the
  ended test.
