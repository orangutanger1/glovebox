# Classic parity + look choice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** End `app_design` (new installs get Classic), give Classic Mascot's features in Classic's own look and shape, and show subscribers and Mascot users a one-time "pick your look" screen.

**Architecture:** Classic's garage (`app/index.tsx` `Garage`) and vehicle screen (`app/vehicle/[id].tsx` `VehicleDetail`) gain sections driven by `src/redesign/model.ts` and `src/redesign/copy.ts`, the same logic Mascot uses. Classic-styled parts live in `src/classic/`. The look prompt is a route (`/look`) chosen by `launchRoute`, its eligibility a pure function. What's new gains an optional per-look filter.

**Tech Stack:** Expo / React Native, expo-router, Jest + @testing-library/react-native, SQLite `app_state` rows.

**Spec:** `docs/superpowers/specs/2026-11-26-classic-parity-look-choice-design.md`

## Global Constraints

- OTA-safe: JS and bundled images only, no native module, no new font.
- Classic shape stays: one garage screen (no tab bar, no floating "+"), Classic's vehicle screen. No mascot, stickers (`ServiceSticker`), road artwork, launch intro in Classic.
- Look read at render time via `isRedesign()`; `experiment.app_design` rows never rewritten; choice stored with `setThemeOverride`.
- Every new string in every catalog: `src/i18n/catalog/en/*.ts` plus `de es esMX fr frCA it ja ko nl pl ptBR sv` (`enAU`/`enCA`/`enGB` only if they override the key's English). Reuse existing `redesign.*` keys where the wording has no "I"/car voice.
- Events: `look_prompt_shown {current, pro}`, `look_prompt_answered {current, chosen, pro}`, `theme_changed {from, to, source: "prompt"}` when the look changes.
- No OTA publish in this plan.

## Review Focus

1. **Multi-car garage with one car fully logged and one with nothing logged:** Today shows the logged car's tasks with car names; status line isn't "nothing logged". Test in Task 5.
2. **Pro is `null` (no network) on a Classic install:** no prompt that launch, asked row not written. Test in Task 2.
3. **Launch opened from a notification while the prompt is due:** no prompt, and it stays due. Test in Task 2.
4. **Choosing the look already on screen:** no reload, no `theme_changed`, lands on the garage. Test in Task 3.
5. **Mascot install on the launch What's new `1.3.2.1` is due:** the release is marked seen and never shown; after switching to Classic it isn't shown either, since it's already seen. That's accepted: the prompt itself tells them. Test in Task 6.

---

### Task 1: End `app_design` assignment

**Files:**
- Modify: `src/experiments/index.ts`
- Test: `tests/experiments.test.ts`

**Interfaces:**
- Produces: `ENDED: readonly ExperimentName[]` (exported), containing `"app_design"`.

- [ ] **Step 1: Failing test** `"an ended experiment is not assigned to a fresh install"`: `assignExperiments(true, () => 0.9)` returns `{}` and `getState("experiment.app_design")` stays `null`; `getVariant("app_design")` still returns `"redesign"` for a pre-set row.
- [ ] **Step 2:** `npx jest tests/experiments.test.ts`. Expect FAIL.
- [ ] **Step 3:** Add `ENDED` and skip its names in `assignExperiments`. Update the header comment: `app_design` ran 2026-10-13 → 2026-11-26, ended by the user, Classic default (see DECISIONS).
- [ ] **Step 4:** Run the tests again. Expect PASS; fix any existing test that expected app_design assignment.
- [ ] **Step 5:** Commit `feat(experiments): end app_design; fresh installs are Classic`.

### Task 2: Look-prompt eligibility and launch order

**Files:**
- Create: `src/design/lookPrompt.ts`
- Modify: `src/launch.ts`, `src/routes.ts` (add `LOOK_HREF = "/look"`), `app/_layout.tsx` (pass the flag; register `look` screen, `headerShown: false, gestureEnabled: false`)
- Test: `tests/look-prompt.test.ts`, `tests/launch-route.test.ts`

**Interfaces:**
- Produces:
  - `shouldAskLook(input: { asked: boolean; override: Theme | null; pro: boolean | null; mascot: boolean }): boolean`. True when `!asked && override === null && (pro === true || mascot)`.
  - `isLookAsked(): boolean`, `markLookAsked(): void`. State key `"design.look_asked"`.
  - `LaunchInput.lookPrompt: boolean`; `launchRoute` returns `LOOK_HREF` after the wall and the menu/notification check, before What's new.

- [ ] **Step 1: Failing tests.**
  - `shouldAskLook`: Pro Classic → true; free Mascot → true; free Classic → false; `pro: null` Classic → false; `pro: null` Mascot → true; asked → false; override set → false.
  - `launchRoute`: `lookPrompt: true` + `whatsNew: "1.3.2.1"` → `"/look"`. Locked → walled offer. `fromMenuOrNotification` → null.
- [ ] **Step 2:** Run both test files. Expect FAIL.
- [ ] **Step 3:** Implement. In `_layout.tsx`'s `Promise.all(...).then`, compute `lookPrompt: shouldAskLook({ asked: isLookAsked(), override: getThemeOverride(), pro, mascot: isRedesign() })` inside `boot`-style try (a throw = false).
- [ ] **Step 4:** Run the tests again. Expect PASS. Run `tests/root-layout.test.tsx` too.
- [ ] **Step 5:** Commit `feat(look): who gets the one-time look prompt, routed before What's new`.

### Task 3: The look screen

**Files:**
- Create: `app/look.tsx`
- Modify: `src/i18n/catalog/en/settings.ts` + every locale (keys below), `src/analytics` event typing if events are typed
- Test: `tests/look-screen.test.tsx`

**Interfaces:**
- Consumes: `markLookAsked`, `isRedesign`, `setThemeOverride`, `useIsPro` (or `isPro`), `Updates.reloadAsync`.
- New keys: `look.title` "Pick your look", `look.body` "You can change it any time in Settings.", `look.current` "Current", `look.mascot.caption` "Light, with the car mascot", `look.classic.caption` "Dark and minimal". Button labels reuse `settings.theme.mascot` / `settings.theme.classic`.

- [ ] **Step 1: Failing tests.**
  - The screen renders both looks with the current one marked.
  - On mount, `markLookAsked()` is called and `look_prompt_shown` is tracked.
  - Tapping the current look tracks `look_prompt_answered` and no `theme_changed`, doesn't reload, and replaces to `/`.
  - Tapping the other look calls `setThemeOverride(other)`, tracks `theme_changed {source: "prompt"}`, and calls `reloadAsync`.
- [ ] **Step 2:** `npx jest tests/look-screen.test.tsx`. Expect FAIL.
- [ ] **Step 3:** Build the screen in the current look's tokens. Two cards side by side (stacked under 360 pt): Mascot's card shows the `happy` still (`Mascot mood="happy" animate={false}`) on `#F6F3EE`; Classic's card shows a small dark garage-card mock (`#131518`, a `Gauge`-style line). Write the override for both choices, keeping included: it pins the look the user chose, and with the test over, `theme_override` no longer feeds a read. Reload fallback same as `app/settings.tsx` `onTheme`.
- [ ] **Step 4:** Run the tests and `tests/i18n.test.ts`. Expect PASS.
- [ ] **Step 5:** Commit `feat(look): one-time look screen for subscribers and Mascot users`.

### Task 4: Classic logged moment

**Files:**
- Modify: `src/redesign/LoggedMoment.tsx` (move to `src/design/LoggedMoment.tsx`, re-export from the old path)
- Test: `tests/logged-moment.test.tsx`

**Interfaces:**
- Produces: `LoggedMoment` props unchanged. It picks its look via `isRedesign()`: Mascot = the current screen; Classic = `tokens.color.housing` page, a 96 pt green check disc (`tokens.color.green` or the status "ok" mark), title `redesign.logged.title`, the same next line, a white pill "Done". Fonts: `v2` in Mascot only; `tokens.text` in Classic.

- [ ] **Step 1: Failing test:** in Classic (`resetDesignCache`, no row), `visible` renders the title and Done and no `Mascot`. In Mascot it renders `Mascot`.
- [ ] **Step 2:** Run it. Expect FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run it plus `tests/redesign-home.test.tsx` and `tests/redesign-vehicle.test.tsx`. Expect PASS.
- [ ] **Step 5:** Commit `feat(classic): full-screen logged moment without the mascot`.

### Task 5: Classic garage features

**Files:**
- Create: `src/classic/GarageSections.tsx` (`StatusLine`, `NextUpCard`, `TodayList`, `UpcomingList`), `src/vehicles/logPicker.ts`
- Modify: `app/index.tsx` (`Garage`), `src/redesign/Home.tsx` (use `logPicker`)
- Strings: `classic.status.sleepy` "Log your first service to start your schedule." (every locale)
- Test: `tests/classic-garage.test.tsx`

**Interfaces:**
- Produces: `pickVehicleToLog(vehicles: Vehicle[], onPick: (vehicleId: string) => void, onNone: () => void): void`. None → `onNone`; one → `onPick(id)`; several → ActionSheetIOS / Alert with names (cancel = `vehicle.delete.cancel`, Android title `redesign.plus`). Mascot's `onPlus` switches to it.
- Consumes from `src/redesign/model.ts`: `vehicleView`, `todayTasks`, `garageMood`, `heroFigure`, `nextUpRows`, `upcomingItems`, `taskLogType`, `nextFor`. From `copy.ts`: `whenLabel`, `statusHeading`, `taskTitle`, `taskDetail`. From `ui.tsx`: `CheckButton`, `LifeBar` (token-based, no stickers).

Garage order, top to bottom:
1. Title.
2. `StatusLine`: `garageMood` → `classic.status.sleepy` / `redesign.status.worried|headsUp|happy` with counts.
3. `NextUpCard`: a Classic `Card` with the `heroFigure` (eyebrow `serviceName · statusHeading`, the big figure in `tokens.text.readout`, the unit line). The car name shows when there are several cars. Tap = log that service.
4. `TodayList` under legend `redesign.todayTasks`: `ListRow`s with title `taskTitle`, subtitle `taskDetail` (or `redesign.task.on` with several cars), and a `CheckButton` on the right that logs `taskLogType`. The row tap opens the car. Empty with services logged: `redesign.allDone.title` / `.body`.
5. `UpcomingList` under legend `redesign.segment.upcoming`: `upcomingItems(views)` as `ListRow`s with title `serviceName` (+ car name with several cars), subtitle `formatDueIn(dueAt)`; tap = log. Replaces the single-car `upcomingDueDates` block.
6. The existing car cards, quick log chips, insights row, msg.
7. Footer: `garage.logService` button always when there's ≥1 car, through `pickVehicleToLog` (`trackLogStart("garage")`); add vehicle stays.
8. `LoggedMoment` (Task 4) with `useLoggedMoment().take` on focus.

- [ ] **Step 1: Failing tests** (render `Garage` in Classic with seeded DB, the pattern of `tests/redesign-home.test.tsx`):
  - With one car with an overdue oil change: status line shows the worried copy, Next up shows Oil Change, Today lists it, and tapping its check pushes `logHref(id, "Oil Change")`.
  - Two cars, one with records and one without: Today rows carry the car name, and the status isn't sleepy.
  - Two cars: the log button opens the picker (mock `ActionSheetIOS.showActionSheetWithOptions`) with both names.
  - No cars: no Next up, Today or Upcoming.
  - `pickVehicleToLog` unit cases (0 / 1 / 2 cars).
- [ ] **Step 2:** Run it. Expect FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run it plus `tests/garage-card.test.tsx`, `tests/glovebox-screens.test.tsx` and `tests/redesign-home.test.tsx`. Expect PASS.
- [ ] **Step 5:** Commit `feat(classic): Next up, Today and Upcoming across cars, log any car`.

### Task 6: Classic vehicle screen features

**Files:**
- Create: `src/classic/VehicleSections.tsx` (`NextServiceCard`, `CarePlan`)
- Modify: `app/vehicle/[id].tsx` (`VehicleDetail`)
- Test: `tests/classic-vehicle.test.tsx`

**Interfaces:**
- Consumes: `vehicleView`, `todayTasks`, `planCompleteness`, `PLAN_BASIS`, `byUrgency`, `nextFor`, `whenLabel`, `statusHeading`, `Segmented` and `LifeBar` from `src/redesign/ui.tsx`, `LoggedMoment`.

Layout: the cluster `Panel` (odometer, last service, spec, update) stays at the top, then `NextServiceCard` (`statusHeading`, `redesign.car.next`, `redesign.car.last`; tap = log it; nothing logged = `redesign.car.firstLog`), then the `Segmented` To-do / Care plan / History (`redesign.car.tab.*`).
- **To-do:** the existing Due list (warnings, due rows, tread), then `WarningEntry`, recalls and documents, each as today.
- **Care plan:** a `Panel` with the `planCompleteness` percent (`redesign.car.complete`, `redesign.car.basedOn`) and the gap prompt (odometer → `checkinHref(id, "plan")`, service → log). Then legend `redesign.car.health` with an `Edit intervals` link to `/intervals`. One row per tracked state, `byUrgency` first: name, `whenLabel`, `LifeBar`; tap = explainer when `hasExplainer`. Untracked `PLAN_BASIS` rows show `redesign.car.notLogged`; tap = log.
- **History:** fuel section then the service history list (FlatList data only in History), with swipe-delete and undo; delete vehicle footer.
- Bottom bar unchanged. Add `LoggedMoment`.

- [ ] **Step 1: Failing tests:**
  - Defaults to To-do showing the due row.
  - Care plan shows `Plan N% complete` and an interval row with a bar.
  - Care plan on a car without an odometer shows the odometer gap, and its tap pushes `checkinHref(id,"plan")`.
  - History shows the records, and swipe-delete still works through `useUndoableDelete`.
  - The logged moment shows after `markLogged` + focus.
- [ ] **Step 2:** Run it. Expect FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run it plus `tests/vehicle-actions.test.tsx`, `tests/vehicle-fuel.test.tsx`, `tests/vehicle-rename.test.tsx` and `tests/warning-section.test.tsx`. Expect PASS.
- [ ] **Step 5:** Commit `feat(classic): vehicle screen split into To-do, Care plan and History`.

### Task 7: What's new `1.3.2.1`, Classic only

**Files:**
- Modify: `src/whatsnew/state.ts` (`Release.look?: Theme`), `src/whatsnew/index.ts`, `src/i18n/catalog/*/whatsnew` (every locale)
- Test: `tests/whatsnew-state.test.ts`

**Interfaces:**
- `dueRelease` / `unseenItems` input gains `look: Theme`. A release whose `look` is set and differs is skipped by `unseenItems`. `dueRelease` returns it as-is; `getDueRelease()` marks a look-mismatched latest release seen and returns null.
- Release: `{ id: "1.3.2.1", look: "classic", since: <OTA day ISO, set at ship; use "2026-11-27T00:00:00.000Z" for now>, items: ["classicToday", "classicPlan"] }`.
- Copy: `whatsnew.classicToday.title` "Today, across all your cars", `.body` "Your garage now leads with what's next, what's due today and what's coming up, for every car. Tap the check to log it." `whatsnew.classicPlan.title` "A care plan for each car", `.body` "Open a car for To-do, Care plan and History, with how much of each interval is left."

- [ ] **Step 1: Failing tests:**
  - A `look: "classic"` latest release on a Mascot install: `getDueRelease()` returns null and `whats_new_seen` becomes `1.3.2.1`.
  - On Classic it's due.
  - `unseenItems` skips Classic-only items for Mascot.
- [ ] **Step 2:** Run it. Expect FAIL.
- [ ] **Step 3:** Implement and add the strings.
- [ ] **Step 4:** Run `tests/whatsnew-state.test.ts`, `tests/whatsnew-screens.test.tsx` and `tests/i18n.test.ts`. Expect PASS.
- [ ] **Step 5:** Commit `feat(whatsnew): 1.3.2.1 Classic features, shown on Classic only`.

### Task 8: Records and full check

**Files:** `docs/DECISIONS.md`, `docs/superpowers/specs/2026-08-26-funnel-comparability-register.md`, memory `app-design-v2.md`, `classic-plus-design.md`.

- [ ] **Step 1:** DECISIONS:
  - Update the last-updated line.
  - `app_design` row → ended 2026-11-26 with the numbers from the spec.
  - Close the read-calendar entry and say what it gated (Classic+ is on hold, the rest unblocked).
  - Mark Classic+ on hold.
  - Add a section for the look prompt (who, walled users option a, once).
  - Rejected: push for the free Mascot users.
- [ ] **Step 2:** Ship log entry (pending OTA id).
- [ ] **Step 3:** `npx jest` (whole suite) and `npx tsc --noEmit`. Expect all pass and 0 errors.
- [ ] **Step 4:** Commit `docs: app_design ended, Classic default, look prompt`.
