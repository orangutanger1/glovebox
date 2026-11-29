# What the funnel numbers mean, and when they stopped meaning it

**2026-08-26.** A register of every change that breaks comparability in PostHog
project 574255, newest last. Read it before any funnel analysis. A rate quoted
across one of these lines is two different measurements averaged together, and
the average describes neither.

This exists because the flow is being changed faster than data accumulates.
Every entry below moved a step, changed a question, or silenced ingestion —
none of them are visible in the event stream itself, which reports the same
event names on both sides of the boundary and so looks continuous when it is
not.

## How to use it

1. **Segment by app version and, past 1.0.2, by update.** `Application Opened`
   carries the version; the OTA id is the only thing that separates two
   populations running the same binary. Two installs both reporting 1.0.2 can
   be running bundles a week and three flow changes apart. From 1.1.0 build 17
   the id is on every event as `ota_update_id`, with `ota_is_embedded`
   distinguishing the bundle inside the binary from a downloaded one; before
   that build the split is not recoverable at all. See the 2026-08-28 entry.
2. **Never quote a rate that spans a boundary.** Compare post-boundary cohorts
   to each other. If the question is "did the change help", that is an
   experiment, not a date filter.
3. **A step count is not a step name.** `onboarding_step_viewed` carries
   `route`, so use the route. Depth-in-flow comparisons are meaningless across
   any entry that added or removed a screen.
4. **Append to this file in the same commit that causes the break.** An entry
   written later is an entry written from memory.

## The register

### 2026-08-24 — instrumentation begins (1.0.2, build 14)

Before this there is nothing. `src/analytics` existed but had emitted one
`wiring_check` event, because the native build carrying PostHog had not
shipped. Any apparent activity before this date is that check, not users.

### 2026-08-25 23:51 UTC — the blackout (OTA, since reverted)

An update published without `--environment` shipped a bundle with no ingestion
key. Every install that took it stopped reporting entirely and crashed on the
paywall button until the corrected republish at 00:54 UTC. See
`2026-08-26-ota-environment-incident.md`.

Two consequences for analysis, both easy to read backwards:

- **The gap is not churn.** Between 00:27 and 00:54 UTC on 26 August, silence
  from a crashing install is indistinguishable from a user who left. Do not
  count those sessions as drop-off; they cannot be counted at all.
- **The paywall was unreachable for that window.** `paywall_shown` with no
  following `paywall_presented` in that range is the crash, not a rejection.

### 2026-08-26 — OTA `01a0416c-8108-76b6-808d-8c11d35e5eaf`

Four commits, one boundary. `c5a1bd2` was the last thing published before it
("dwell before Continue on the symptoms cards"), so everything from `8b5a0a8`
through `d16d6de` reached users in this single update and cannot be told apart
in the data. Confirmed against `eas update:list --branch production`, which is
the only record of what was actually served; the git log is not, because a
commit is not a release.

**The gates came off.** The vehicle step is optional, the odometer can be
deferred, the quiz is answerable with no keystroke, the reviews screen nudges
instead of refusing. Drop-off on those routes before this update was partly the
app arguing with the user, so per-route drop is not comparable across it.

**The reminders question changed.** `plan` now draws the actual notification —
this car, this service, the real date, the scheduler's own strings — above the
ask. `notification_permission` `granted` / `denied` / `deferred` are now
answered by someone who read the message they were agreeing to. That is a
different question from the one the previous bundle asked, and it can move the
rate in either direction: some who would have agreed vaguely now decline
specifically. Old and new opt-in rates share an event name and nothing else.

**A screen was removed.** `features` is gone; its Free/Pro rows moved onto
`help`. So:

- The flow is 15 routes, not 16. Depth-based funnels re-baseline here.
- `help` inherits the drop that used to belong to `features`. It will look
  worse than it did. That is the merge, not a regression.
- `route=features` stops appearing in `onboarding_step_viewed` from this
  update forward. Its absence in a recent cohort is not a tracking failure.
- Completion should rise slightly from removing one tap, independently of
  whether the argument got better.

### 2026-08-26 — OTA `01a0418b-4b87-7ef6-a905-f4ea56d8bd49`

One commit, one boundary, and the smallest of the three so far: no route was
added or removed, so depth-based funnels do not re-baseline here.

**The reminders question changed again, in the same direction.** The still card
on `plan` is now the notification arriving — it drops in, holds, lifts, and
cycles up to three of this car's real reminders, each labelled with when it
would actually arrive ("Tomorrow", "In 9 days") rather than with a date. The
previous entry already made `notification_permission` incomparable across the
`01a0416c` boundary; this makes it incomparable across this one too. Two
consecutive updates have changed what the user knows at the moment they answer,
which means the opt-in rate has no baseline at all yet. The first cohort that
can be quoted is the one that runs this bundle unchanged.

**`help` was rebuilt, not moved.** The six Free/Pro rows are tiles, two to a
row, badge leading, and the screen is roughly half as tall. `help` still
inherits the drop that used to belong to `features`, so it remains
non-comparable to anything before `01a0416c` — but its drop is now also not
comparable to the single update in between, because the price boundary is being
read differently: above the fold instead of after a scroll.

**The symptoms dwell went 1200ms to 800ms.** `c5a1bd2` introduced the dwell and
`01a0416c` shipped it; this shortens it. Time-on-screen for `route=symptoms`
drops by construction and says nothing about attention. Any per-card drop-off
comparison has now crossed three different dwell values in four days.

### 2026-08-27 — a seventh quiz question

`body` was inserted between `vehicle` and `odometer`, asking the body style in
one tap. The quiz went from six questions to seven, so:

- Every `QUESTION n / 6` label became `n / 7`. Any analysis keyed on the
  printed step count is comparing two different denominators.
- Depth-in-flow comparisons across this line are meaningless. Use `route`.
- `vehicle` → `odometer` is no longer an adjacent pair. A funnel defined on
  those two steps silently measures a three-step span after this date and will
  read as a drop-off that did not happen.
- The new step's own drop-off is `route:body` → `route:odometer`. It costs one
  tap and no typing, so a large fall there is a signal that the seven labels
  are not legible, not that the question is unwelcome.

### 2026-08-28 — the update id starts being sent (1.1.0, build 17)

Not a flow break. The opposite: the first build on which rule 1 above can
actually be followed.

Every event now carries five super properties registered at init —
`ota_update_id`, `ota_is_embedded`, `ota_channel`, `ota_runtime_version`,
`ota_created_at`. A native build reports its version and build number, and
PostHog already sent both; an OTA replaces the JavaScript inside that same
binary and changes neither, so nothing in the data distinguished two bundles.
`ota_update_id` reads `"embedded"` rather than null for the bundle shipped
inside the binary, because a null in PostHog cannot be told apart from a
property that was never sent.

What this does not do is fix the past, and the gap is total rather than partial:

- Every install from 2026-08-24 to this build reports exactly `1.0.2` /
  build `15` — 21 people, one row, no variation. Those populations cannot be
  separated retroactively by any means. Every cross-day rate before build 17
  is unfalsifiable and stays that way.
- The specific open contradiction is not resolvable: `route=features` was
  recorded as removed by OTA `01a0416c` on 08-26, and 8 distinct people viewed
  it afterwards, most recently 08-28. Either the removal never reached those
  devices or the entry is wrong, and the field that would settle it did not
  exist yet. Do not resolve it by guessing; treat pre-17 route presence as the
  proxy it always was.
- `runtimeVersion` policy is `appVersion`, so 1.1.0 is a new OTA train. No
  1.0.2 install can take a 1.1.0 update, which is itself a population boundary.

Also recorded late, in breach of rule 4: `welcome` first appears 08-27 and
`notify` on 08-28, and no entry named either. They are onboarding routes that
landed without a boundary being written down. The dates are from event data,
not from a commit, which is exactly the memory-written entry rule 4 exists to
prevent — treat both as approximate.

### 2026-08-28 — correction to the entry above, and OTA `01a04bcc-4588-7cae-aa54-ee610e2da666`

Two things in the entry above were wrong or premature.

**The update id was not actually being sent.** It was registered as PostHog
super properties in the client's constructor tick. `register` writes through the
persisted `props` key, and the SDK fills that same key from disk when its
storage preload resolves, merging per key — so on every launch but the very
first, the previous session's copy overwrites the fresh one, and
`Application Opened`, which the SDK captures after that preload, reports the
bundle the phone was running *last* launch. It now goes through
`customAppProperties`, which the client reads for every event with no storage
in the path. Treat any `ota_*` value from before this OTA as lagging by one
launch; there are none, because of the next paragraph.

**Build 17 never ran.** It crashes on launch: a JavaScript fatal inside the
launch window makes `expo-updates` wait for a remote update, find none for
runtime 1.1.0, and call `ErrorRecovery.crash()` — the process aborts ~470ms in
and the iOS report names only expo-updates. Zero events of any kind exist for
`1.1.0` / build `17`. Native config is byte-identical to the working build 15
(same frameworks, same `Expo.plist`, every embedded manifest asset present,
both `EXPO_PUBLIC_` keys inlined), so the fault is in JavaScript and this OTA
can carry the fix.

This update is the diagnostic: the analytics client and the fatal handler now
install before anything else in the boot effect, each boot step reports
`boot_failed` with its own name instead of killing the launch, a render throw
lands in an expo-router `ErrorBoundary` as `render_error`, and fatals flush
immediately rather than waiting for a next launch that never comes.

For the register's purpose: **1.1.0 is a two-bundle train already**. The
embedded build-17 bundle is not a population — nobody completed a launch on it.
Any 1.1.0 data begins with `ota_update_id = 01a04bcc-…`.

### 2026-08-29 — correction: build 17 did reach analytics, and the fatal is after first paint

Two corrections to the entry above, from the full crash log and the event data.

**The crashing launch did reach `initAnalytics`.** `Application Updated` and
`Application Opened` exist for `$app_version 1.1.0` / `$app_build 17`, captured
2026-08-29T04:05:44Z (21:05:44 PT), `$sent_at` 04:34:58Z — flushed by one more
open at roughly 21:34:50 PT, seconds before the entry above was committed. That
is why it recorded zero events for 1.1.0; it lost a race with ingestion.
`Application Opened` carries fresh `ota_*`: `ota_update_id
18ec39bf-4fce-401a-bb0f-b3b4e8677bf1`, `ota_is_embedded true`,
`ota_runtime_version 1.1.0`. Two consequences: the inlined keys worked, and
`getDb()` with the v6 migration plus `initPurchases` — both ahead of
`initAnalytics` in the boot effect — did not throw. Also note for every query
that segments on bundle identity: on a device, the embedded launch reports its
own manifest UUID in `ota_update_id`; `updateId` is never null there, so the
`"embedded"` sentinel does not fire and `ota_is_embedded` is the real signal.

**The stack says after first paint.** The submitted report aborts through
`ErrorRecovery.notify → runNextTask → crash` with the `launchCached` task
already removed, which only happens when the launched update's
`successfulLaunchCount > 0` — some open of the embedded bundle rendered content
first. So on a first open the boot effect ran to completion, content appeared,
and the fatal hit inside the 10-second recovery window; a later open died
pre-paint at 472ms. Every sync step after `initAnalytics` is guarded or pure
(`recordReviewEvent` catches, `shouldOfferWinback` is null-safe, the rest are
async), which points at a render or effect throw in the first screen on real
device data. `body_style` is not it: the garage never reads the column, and
only `app/onboarding/body.tsx` does — never mounted on an onboarded device.

Next datum is one device open. The diagnostic OTA (`01a04bcc…`) is live for
runtime 1.1.0, and `expo-updates`' recovery starts a real check and waits five
seconds for it — with an update on the server it relaunches into the
instrumented bundle, and a download that outlives the wait persists on disk for
the launch after. The first open that gets far enough reports `boot_failed`
with the step, `render_error`, or `js_error` with the stack.

### 2026-08-29 — build 21, and a gate that was never being counted

**Build 21 is the crash fix in the binary.** Builds 17-20 aborted on launch
(`app/_layout.tsx` returned `null` until `useFonts` resolved; see
`2026-08-29-launch-crash-handoff.md`), and build 20 only survived because
`updates.fallbackToCacheTimeout: 10000` made it pull OTA `01a04e95` before
starting JS. Build 21 drops that config and embeds the fix instead. Its
`main.jsbundle` was checked directly rather than assumed: the new vehicle
screen's keys are present and all nine of the old validation keys
(`vehicle.yearMissing`, `vehicle.yearDigits`, `vehicle.yearMin`,
`vehicle.yearMax`, `vehicle.required`, `vehicle.makeNone`,
`vehicle.makeSearch`, `vehicle.makeOther`, `vehicle.yearOlder`) are absent.

For analysis this means **1.1.0 build 21 is the first bundle on which a
first-launch cohort exists at all.** Everything on builds 17-20 is a crashed or
OTA-rescued launch and is not a population.

**`onboarding_step_blocked` is new, and its absence before now is not zero.**
Five quiz screens — `odometer`, `drive`, `service`, `tracking`, `worry` — plus
the `symptoms` dwell and the `reviews` scroll gate grey out Continue until
their question is answered. React Native's `Pressable` does not fire `onPress`
when `disabled`, so every one of those refusals emitted nothing: a user who
tapped a dead Continue and quit produced a lone `onboarding_step_viewed`, which
is the same row a user who read the question and lost interest produces.

That blind spot is the reason the funnel reads as bimodal rather than leaky.
The early deaths at `vehicle` and `odometer` were the only ones with a receipt,
and only because the old vehicle screen happened to emit `year:invalid` on
every refused tap — one device left forty of them in 112 seconds. The other
gates had no equivalent.

Consequences, all in the "do not compare" direction:

- The event does not exist before this bundle. A query returning no
  `onboarding_step_blocked` rows for an earlier cohort means the event was not
  being sent, **not** that nobody was blocked. There is no way to recover the
  earlier counts.
- `reason` is a fixed per-screen vocabulary: `unanswered` (drive, tracking,
  worry), `empty` / `unparseable` (odometer), `type_unanswered` /
  `when_unanswered` (service), `dwell` (symptoms), `scroll` (reviews).
- Repeats are deliberately not collapsed. The count on one device in one
  session is the signal, exactly as it was for the vehicle field, so this event
  must be read per-person-per-session and never as a raw total.
- One dead code path was removed with it: `odometer`'s
  `trackVehicleEntry("odometer", "invalid")` sat behind `if (!valid) return`
  inside an `onPress` that a disabled button never called. It has never fired
  on a device. Any analysis that treated its absence as "nobody mis-typed a
  reading" was reading a bug.

No screen was added, removed or reordered, so depth-based funnels do not
re-baseline here — but see the point above about `route=odometer`'s
`vehicle_entry` rows, which change meaning.

## The standing caveat that outlives every entry

As of this date the paywall has converted a sample of one. Nothing in this
register is a reason to act on a rate; it is a reason not to believe one. No
A/B test, no price move, and no further flow surgery justified by "the numbers"
until a real cohort has reached the paywall on a single unchanged bundle.

### 2026-08-29 (second entry) — the quiz is six questions, and the copy is shorter

**A screen was removed, so depth-based funnels re-baseline here.** `body` is
gone from `FLOW` and from `QUIZ`. Consequences for anything that reads the
event stream:

- The quiz counter is now `QUESTION n / 6`, not `n / 7`. Any chart keyed on
  that string splits at this build.
- `route=body` stops appearing. A cohort spanning this change has two different
  step-index-to-screen mappings, so index-based funnels must be segmented, not
  pooled. Route-name funnels survive it; `vehicle → odometer` is now one hop
  where it was two.
- `quiz_answer` with `body_style` stops being emitted. The `body_style` column,
  its migration and `setBodyStyle` all stay — the data is not dropped, it is
  simply no longer written by onboarding.

It was cut rather than restyled because nothing downstream read the answer: the
garage never queried the column and only that screen wrote it. This is trigger
item 3 from `2026-08-29-onboarding-screen-audit.md`, executed on the owner's
call ahead of the cohort rather than from blocked-press data. That is a
decision, not a measurement, and it should be recorded as one.

**Onboarding body copy was shortened across all sixteen locales.** Every
`pain.*.body` and `pain.*.fix` went from a sentence pair to one line, and the
three `offer.paywall.impact.*` bullets were cut to a clause each. No key was
added or removed, so nothing about the event stream changes — but the screens
named in any before/after read of `symptoms` dwell, `help` time-on-screen or
paywall conversion are not the same screens they were, and a dwell comparison
across this build is comparing different amounts of text.

**Chip layout changed on `worry` and `tracking`.** Both wrapped, and with
labels of unequal width a five-option list wrapped 3 + 2 with the fourth option
sitting beside the third — a list with no reading order. Both now stack one
chip per line. Presentation only; the options, their order and their events are
unchanged.

**Fuel logging shipped (2026-09-01), adding two events.** `fuel_logged`
carries `full` (whether the tank was filled) and `priced` (whether a cost was
entered); `fuel_card_paywall` fires when a free user taps the locked fuel card
on the costs screen. Neither renames nor replaces an existing event, so every
onboarding funnel is unaffected and nothing here needs segmenting.

What does change is the population behind the retention numbers from this build
on. Fuel is logged weekly where a service is logged yearly, so sessions per
user and log-writes per user are both expected to rise for reasons that have
nothing to do with the flow that precedes them. A retention or engagement read
spanning this build is comparing an app with one weekly reason to open it
against an app with none.

`fuel_card_paywall` is also the app's third paywall entry point, alongside the
add-vehicle and intervals gates. Any paywall-conversion figure pooled across
entry points is now pooled across three, and the fuel one reaches users who
have already entered data of their own — a different intent from the other two,
and worth segmenting rather than averaging.

### 2026-09-04 — the watchdog guard, the odometer error, and the cohort clock restarting

**Two onboarding-adjacent changes shipped together (`4d37965`, `752180e`,
merged as `4828261`), so the cohort clock restarts here.** Anything reading
`paywall_stalled` or `onboarding_step_blocked` on `odometer` must segment at
this bundle, not pool across it.

**`paywall_stalled` changed meaning.** Before this build the event fired on a
bare 8-second timer with no knowledge of whether the app was still in the
foreground. StoreKit will not present a sheet over a backgrounded app, so a
user who switched away mid-wait produced a `paywall_stalled` and then a
perfectly normal `paywall_presented` on their return. The watchdog now samples
`AppState` at the tap and suppresses the report if the app leaves the
foreground before the timer fires.

Consequences:

- **Every `paywall_stalled` before this build is an upper bound, not a count.**
  Pre-boundary and post-boundary stall rates are not the same measurement and
  must never be divided into one another.
- The correct pre-boundary reconstruction is to pair each `paywall_shown` with
  the `paywall_presented` that follows it for the same distinct id, and ignore
  the stall event entirely. Done that way, OTA `01a05fab` (02 Sep) presents for
  4 of 4 tappers through 04 Sep 18:12Z, and `01a05f4b` for 1 of 1. The last
  build on which the bug is real is `c8bc1771`, at 2 of 4.

**This is the second time an instrument, not the product, produced the
finding.** The 08-29 entry records seven controls that could refuse a user
while emitting nothing; this one records an event that fired when nothing was
wrong. Both were read as product failures first. The budget freeze of 31 Aug
(`faae312`) was held three days past the fix on the strength of a single false
positive, which is the cost of the error and is worth stating as one.

**`odometer` gained an inline error message.** A refused Continue now renders
"Enter the reading to continue." (and its equivalent in all eleven catalog
languages) where it previously gave a haptic and nothing else. The screen is
still mandatory and the gate is unchanged — what changed is what the user reads
at the moment of refusal, so `onboarding_step_blocked` counts on `odometer`
are not comparable across this build. Expect the refused-tap count per user to
fall without the drop-off changing, and do not read that fall as a funnel
improvement.

**A recorded finding, not a break: there is no odometer parser bug.** Across
31 Aug – 4 Sep the screen produced 22 refusals from 8 users and **every one
carried `reason=empty`; `unparseable` did not fire once.** Trigger item 2 in
`2026-08-29-onboarding-screen-audit.md` — "fix `parseNumber` immediately, at
any volume" — has therefore been checked and has nothing to act on. It is
resolved by measurement rather than by a fix, and is marked so in that file.

**The symptoms screen's 82 blocked presses are not 82 impatient users.** They
come from 3 distinct ids against an 800ms dwell timer, which counts its own
ticks. Trigger item 1 (ungate any route refusing more than ~30% of its viewers)
must be evaluated on distinct users per route, never on raw event counts, or
`symptoms` will fail it every time on three devices.

### 2026-09-04 — the onboarding freeze, and what it is waiting for

Not a break. Recorded here so the absence of changes is as legible as the
changes, and so the next session does not re-derive it.

**Onboarding structure is frozen from this build until the trigger in
`2026-08-29-onboarding-screen-audit.md` is met.** The trigger is ~40 installs
reaching `route=vehicle` on one unchanged bundle, segmented by
`ota_update_id`. The state as of today:

| | |
| --- | --- |
| Unique users at `route=vehicle`, 31 Aug – 4 Sep | 19, pooled across 3 OTA builds |
| Largest single-bundle paywall cohort | 4, on `01a05fab` |
| Arrival rate at `vehicle` | ~3.8/day |
| Paid installs | ~1.4/day |
| Subscriptions, per Apple and per RevenueCat | **0** — 0 active trials, 0 active subs, $0.00 over 28 days against 71 new customers |

At the observed rate the trigger is roughly ten days out from this bundle, and
only if nothing ships into onboarding in the meantime. The two deferred devices
from `research/onboarding-competitive/patterns.md` — the pre-paywall completion
checklist (Pattern 10) and trial-first vs trial-on-dismissal (Pattern 8) — are
precisely the changes that would destroy the baseline they are meant to be
measured against, so neither ships before the trigger.

**The two `subscription_success` events in PostHog are not sales.** They belong
to one device in Anaheim on builds 22 and 23, the same geography as the
`entry-bootstrap` crash reports, and both stores report zero. Treat
install→paid as 0 and do not let the event count contradict the ledger.

### 2026-09-17 — `subscription_success` moved to the transaction

**`subscription_success` before this build is not a count of sales, and the
two series do not join.** RevenueCat reports 2 subscribers ever (both on the
trial paywall; the default paywall is 0 for 168 viewers). PostHog reported 7
persons and 13 events. Two inflators, both in `app/subscribed.tsx`:

1. The event was a mount effect on `/subscribed`, and `useFinish("paid")` was
   also the restore path from both onboarding paywalls. Every successful
   restore — a reinstall, a family share, a sandbox tester — booked a sale.
   53 persons attempted a restore in the 14 days to today.
2. The effect's deps were `[plan.dueNow, plan.items.length, vehicle]`, so one
   arrival fired again whenever the plan recomputed.

From this build:

| event | fires from | meaning |
| --- | --- | --- |
| `subscription_success` | `buy()` in `src/purchases/plans.ts`, after StoreKit honours the purchase | one sale; carries `offering`, `plan`, `pro` |
| `subscription_restored` | `restore()` in `src/purchases/index.ts`, when the receipt holds Pro | an entitlement handed back; not a sale |
| `subscribed_screen_viewed` | `/subscribed`, once per mount | the denominator for `first_core_action`; the old props ride here |
| `onboarding_completed {exit:"restored"}` | `useFinish` | was `exit:"paid"` for a restore; `paid` now means paid |

Read `subscription_success` from `ota_update_id` of this build onward only, and
treat the ledger as the count for everything before it. `paywall_purchase_started`
is unchanged and was honest throughout: 3 persons tapped Buy against 153
paywall viewers, and 2 of the 3 paid. The loss is at the tap, not at checkout.

### 2026-09-17 — the payoff pair becomes one page, under a second experiment

**`route=results` and `route=outlook` end with this build; `route=schedule`
begins.** On a fresh install the two screens read "12 services have no record
yet" and then projected twelve months from that nothing. They are folded into
one page — what the app watches from today, what it has on file, and where the
odometer lands in a year at the stated rate — and the page itself is under
test:

| `exp_onboarding_payoff` | flow after `analyzing` |
| --- | --- |
| `condensed` | `schedule` → `symptoms` … |
| `none` | `symptoms` … (no payoff screen) |
| `unassigned` (mid-flow when this build arrived) | `schedule`, behaves as `condensed` |

Assigned independently of `exp_onboarding_symptoms`, by the same
fresh-install rule. Read each on its own margin; the 2×2 is too thin at ~40
installs/day. Installs parked on `results` or `outlook` resume on `schedule`.

**The offer screen's price is stated once per fact.** Card: the standard price
struck, the intro price as the figure. Footer: `paywall.legal.week`, the
renewal. Gone: the subtitle with both prices, the card's "then {price} per
week" line, `paywall.legal.intro`. `paywall_shown`/`paywall_closed` on
`offering=discount` are unchanged in meaning.

**`default/$rc_weekly` moves to `pro_weekly_standard`, no intro.** It sold
`pro_weekly`, the product the $0.99 intro is attached to, so StoreKit applied
the intro on the first paywall and the second had nothing left to offer.
`paywall_plan_selected {plan:"$rc_weekly", offering:"current"}` before the
switch is a different price than after it.

### 2026-09-17 — the exit offer is a cheaper yearly, not a cheaper week

**`offering=discount` sells a different product from this build.** It was
`$rc_weekly` → `pro_weekly` with a $0.99 introductory week; it is now
`$rc_annual` → `pro_annual_discount` at $29.99/yr flat (US base, equalised),
renewing at that price. The weekly package is off the offering. `paywall_shown`,
`paywall_closed`, `paywall_purchase_started` and `subscription_success` on
`offering=discount` keep their names and change their meaning: `plan` goes from
`$rc_weekly` to `$rc_annual`, and a sale is worth $29.99 rather than $0.99.

Copy: `offer.trial.title` → `offer.deal.title` ("The same Pro, for less."),
the how-it-runs panel is gone, the winback caption and the Try Pro quick action
no longer name a week. `INTRO_DAYS` is gone from the code.

The comparison the screen draws — the standard yearly struck through, the
saving beside it — is `compareAt`, read off the `default` offering at fetch
time. A store that returns `discount` without `default` shows a plain price and
the plain title.

**`onboarding_completed {exit:"trial"}` is retired; the discount sale is
`exit:"paid"`.** The offer screen kept reporting `trial` after the product it
sold stopped trialling, so from the 2026-09-17 build until this fix a $29.99
yearly bought on the exit screen was filed as a trial start. Read `trial`
before this as "bought from the exit offer", and after it as impossible. The
offering is on `subscription_success {offering:"discount"}`, which is the
event to count sales by anyway.

**`paywall_presented {offering:"discount"}` was over-counted on the same
build.** The screen re-emitted it on every re-render — every tap, every buy
attempt — so one view produced several rows with a rising `ms`. Count distinct
viewers, not events, for `offering=discount` between the 2026-09-17 build and
this fix; `paywall_shown` on the same offering was never affected.

**"Other" no longer schedules.** It shipped with a twelve-month interval, so a
"Something else" answered in onboarding put a reminder titled "Other" in the
notification queue and on the garage card a year out. It has no interval now
unless the owner sets one. Reminder counts (`reminderStatus`, the Settings
row) drop by one for every install that had logged an Other.

### 2026-09-17 — the fuel form no longer submits the previous fill's reading

**`fuel_logged` per view drops, and the fills behind it change shape.** The
form's odometer field was prefilled with the vehicle's reading, which after
any fill is exactly the previous fill's odometer — the one value that yields
no efficiency figure and folds the volume into the next tank. The field now
starts empty with that reading as its placeholder, and a save whose odometer
equals the latest live fill's is refused with a message
(`fuel.form.sameOdometer`). Expect a lower `fuel_logged` count per form open
from this build, and treat a pair of fills at one odometer before it as one
tank, not two. No new event: a refused save is not counted, the same as the
missing-volume refusal.

**The odometer estimate is gone, not just unreachable.** Nothing could write
one since the odometer question became required (2026-09-04), and the flag's
readers went with it in this build. Migration 8 sets any reading still marked
as an estimate to "not set" rather than promoting it to a reading. No event
moves; the garage and vehicle gauges lose the "(est.)" legend, and a car whose
reading was cleared shows "Not set" until the owner types one on the edit
screen (which now carries an odometer field beside the name).

### 2026-09-22 — a source question before the loader, and an objection sheet on the offer

**One more screen in the flow: `source`, between `worry` and `analyzing`.**
"How did you hear about us?" — TikTok, Instagram, YouTube, App Store search,
a friend, somewhere else — answered like a quiz question but not counted as
one (no "QUESTION n / 6"). Step counts from `analyzing` on lose whatever this
screen drops; compare `worry → analyzing` before this build with
`worry → source → analyzing` after it. Back from `analyzing`, `schedule` and
(with the page hidden) `compare` now lands on `source`, not `worry`.

**New: `source_answered {source}`**, and `heard_from` on every event from then
on ("unanswered" before the answer and on every earlier build). The answer is
also set on the PostHog person (`$set`) and as a RevenueCat attribute
`heard_from`, so revenue can be filtered by it on the RevenueCat side.

**New: `paywall_objection {reason, trigger, offering}`** on the exit offer.
"What stopped you?" — price, try_first, browsing, no_car, other, or `skipped` —
asked once per install, on whichever comes first: the decline button
(`trigger: "declined"`) or backing out of Apple's payment sheet
(`trigger: "sheet_cancelled"`). `offer_declined` still fires at the tap, before
the sheet; the decline then carries on as before. No other event moves.

### 2026-09-24 — the exit offer shows the yearly total, not a weekly figure

**Price line on `offer` (and the discount `PlanPicker` card):** was the standard
weekly struck beside "$0.58 per week" with "86% off"; now the standard yearly
struck beside "$29.99 per year", "Just $0.58 per week" small under it, and the
saving yearly against yearly ("63% off" at $79.99 / $29.99). `compareAt` now
only ever compares plans of the same period. Discount buy-tap → paid before
this build: 5/51 (2026-09-19→24). Compare `paywall_purchase_started` →
`subscription_success` on `offering = discount` across the OTA, and expect
fewer taps: the screen no longer leads with the smaller number.

**New events in the same build** (none moves an existing one): `review_prompt`,
`service_logged`, `vehicle_added`, `data_exported`, `notification_opened`,
`settings_action`, `customer_center_*`, `winback_shown` / `winback_result`,
`quick_action` / `quick_action_result`, `feedback_opened`, and
`restore_attempted` from Settings. See the event taxonomy. `presentPaywall`
sources at the add-vehicle and Settings gates are `add_vehicle`,
`settings_intervals`, `settings_upgrade` (were `gate`).

### 2026-09-25 — a catch-up screen after the receipt, and the subscriber's rating ask moves

**New route `catchup`, after `subscribed`.** "When was each of these last done?"
for up to four common services with nothing on file (oil, tires, brakes, air
filter, inspection — in that order), answers filed as backdated records. Shown
only when there is something to ask. **`first_core_action` from `subscribed` now
reports `action: "catch_up"`** when it routes there (was always `open_vehicle`).
New: `history_catchup {outcome: saved|skipped, asked, answered, filed}`.

**The subscriber's extra rating ask** moved from their first tap on the car to
their first saved service or fill-up. `review_prompt` `trigger` is `first_log`
(the `first_action` value shipped for one day and never again).

### 2026-09-24 — design tidy, a monthly odometer check-in, and the glovebox (OTAs `01a0d61e`, `01a0d640`)

**Design tidy (`ff35e2c`, OTA `01a0d61e`).** `textFaint` 0.38 → 0.50 app-wide,
which includes the onboarding screens in the 2×2 test; both arms get it, so the
arms stay comparable, but a small lift in any onboarding step that day is not
a test effect. The garage's Insights row moved below Coming up / Quick log; the
car screen's gutter went 16 → 24pt. No event changed.

**Monthly odometer check-in (`e405dc1`, OTA `01a0d640`).** A new scheduled
notification per car (max 5), 10:00 local, 30 days after its last reading
(answered check-in, service with mileage, fill-up, or the car's creation),
stepping a month at a time when ignored. Most existing installs have no reading
in the last 30 days, so **the first wave fires within a day or two of the OTA**:
expect a one-off jump in `notification_opened` and in day-N opens around
2026-09-25/26 that is the backlog, not a trend. New: `odometer_checkin
{source: notification|vehicle, changed, had_reading, moved}`;
`notification_opened` gains `kind: checkin`. A tap routes to `/checkin` and
**skips the win-back on that launch**, so `winback_shown` can dip slightly.

**Glovebox documents (`4c8046d`, same OTA).** New `documents` table (migration
10), a Glovebox section on the car screen above Fuel, `/vehicle/[id]/document`,
and reminders 30 and 7 days before an expiry (`notification_opened` `kind:
document`). Text only; photos need a native build. Not paywalled. New:
`document_saved {kind, is_new, has_expiry, has_issuer, has_number}`,
`document_deleted {kind}`. The CSV export adds a third file when any exist.

**Service reminders now share the 60-slot notification queue** with document
alerts (up to 30) and check-ins (up to 5). Only a garage with dozens of dated
services would lose a service reminder to this.

**Stacking caveat.** This lands one day after the 09-25 retention build
(catch-up, recalls, rating-ask move). Buyer day-2/day-7 return after 09-24
cannot be attributed to any single one of the five changes; per-feature usage
can (`history_catchup`, `recall_check`, `odometer_checkin`, `document_saved`).
Read ~2026-10-02. Decision rule set on ship: if under 10% of buyers save a
document, build the widget before document photos.

### 2026-09-24 — the onboarding paywall previews the car's plan (OTA `01a0d651`, commit 4ff5e67)

- The three benefit rows under the paywall headline are replaced by "Coming up for {car}": one service with its due date and status, two more by name marked "Date and reminder with Pro", and "+N more services". The price list, button, close delay and chips are unchanged.
- Why: "try it first" is the second-largest objection (after price), and 83 of 184 main-paywall closers left 5–8 s in, just after the close appears at 4 s. A free trial was ruled out: monthly (3/6 set to cancel) and the old $0.99 week (2/2 gone) show short commitments churn, while yearly renews 5/6.
- Baseline 09-19 → 09-24: main paywall presented → buy tap 19/264 (7%), tap → paid 8/19.
- `paywall_presented` (offering `current`) now carries `preview` = `dated` | `undated` | `none`. Split by it: "not sure" on the service question gives an undated open row.
- **Overlap with `onboarding_payoff`:** the `none` arm skips the schedule page but now sees a small schedule on the paywall, so the difference between arms is smaller. Treat a narrowed payoff gap after 09-25 as possibly this change.
- It stacks with the exit-offer price change (OTA `01a0d5a2`, same day). Fewer people reaching the offer changes its volume, not its tap → paid rate.
- Read ~10/01: tap rate on the main paywall, and the share of "try_first" answers.

### 2026-09-24 — the paywall preview becomes an A/B test (OTA `01a0d6ca`, commit 5282938)

- New experiment `paywall_preview`: `points` (control, the three benefit rows the paywall had before `01a0d651`) or `preview` (the car's plan). Only fresh installs are assigned; everyone else sees `points`.
- Between OTA `01a0d651` and this one (a few hours on 09-24), every installation saw the preview. Leave those installs out of both arms. They have no `paywall_preview` row, so they fall out of the count automatically.
- Metric: main-paywall `paywall_presented` → `paywall_purchase_started`, per person, by arm. Read ~10-08, split `preview` by `dated` / `undated`.
- `docs/DECISIONS.md` now holds the conclusions (decided, rejected, read dates). This register remains the ship log.

### 2026-09-30 — `paywall_preview` ended; benefit rows for everyone (OTA `01a0f442`, commit 289ff31)

- The `paywall_preview` experiment is removed from the registry. The main paywall always draws the three benefit rows (the old `points` arm). No new `experiment_assigned` rows for it, and events no longer carry `exp_paywall_preview`. Installs that already have an `experiment.paywall_preview` row keep it, but nothing reads it.
- `paywall_presented` (offering `current`) no longer carries `preview`.
- Why: points 16/102 vs preview 6/109 main-paywall buy taps (p≈0.02), with 4 vs 0 sales, ended a week before the planned 10-08 read. See `docs/DECISIONS.md`.
- From this OTA on, the main-paywall tap rate should look like the `points` arm's (~16%), not the blended 09-24 → 09-30 figure (~10%). A jump at this boundary is this change.

### 2026-10-01 — onboarding tests ended; shorter flow for everyone (OTA `01a0f993`, commit 36df343)

- `onboarding_symptoms` and `onboarding_payoff` are removed from the registry, which is now empty. No new `experiment_assigned` rows, and events no longer carry `exp_onboarding_*`. Installs keep their `experiment.*` rows; nothing reads them.
- Every install skips `schedule`, `symptoms` and `help` (`HIDDEN` in `src/onboarding/flow.ts`): `analyzing` → `compare` → `reviews` → `paywall`. Installs parked on a hidden screen resume on the next visible one. This includes older builds' `results`/`outlook`, which now land on `compare`.
- Why: no_symptoms 16/394 vs control 10/394 (p 0.32); payoff none 14/396 vs condensed 10/369 (p 0.54). Not significant, and not going to become significant at this volume. The shorter arms led throughout. See `docs/DECISIONS.md`.
- **Funnel effect:** the flow is three screens shorter for everyone. A small jump in reaching the paywall at this boundary is this change. For the ~25% of earlier installs that were already in the no_symptoms/none cell, nothing changes.

### 2026-10-01 — `exit_offer_plans` test on the exit offer (OTA `01a0f9c8`, commit e29ef99)

- New experiment `exit_offer_plans`: `yearly` (control, the $29.99 yearly alone) or `with_monthly` (the same screen, plus "Or {price} per month, cancel anytime" under the button, which buys the standard monthly plan). Only fresh installs are assigned; everyone else sees `yearly`.
- A monthly sale from the exit offer is `subscription_success` with `offering=discount`, `plan=$rc_monthly`. Before this, every discount sale was `$rc_annual`.
- `paywall_presented` (offering `discount`) now carries `monthly: true|false`.
- Read on exit-offer buy taps → paid and paid per viewer, per arm. See `docs/DECISIONS.md`.

### 2026-10-01 — native build 1.3.0 (44): widget, document photos, tire tread, launch cover (EAS 56293f82; submitted for App Review 10-01 PT, WAITING_FOR_REVIEW)

- Adds the native modules `expo-widgets`, `@expo/ui` and `expo-image-picker`, so it needs an App Store build. OTA updates from this point need the new runtime.
- `NextService` widget (home and lock screen). Document photos (DB migration 11). Tire tread depth on Tire Rotation records (migration 12, `tread_mm`; CSV gains a trailing "Tread (mm)" column).
- New props: `document_saved.photos` (count), `service_logged.has_tread`.
- **Funnel effect:** none before the paywall. Read buyers' day-7 return before vs after this build reaches users.

### 2026-10-13 — `exit_offer_plans` ended; the exit offer is yearly-only (same OTA as `app_design`, below)

- `exit_offer_plans` is removed from the registry. The exit offer never shows "Or {price} per month, cancel anytime"; it sells the $29.99 yearly alone, as the `yearly` arm did. Installs keep their `experiment.exit_offer_plans` row; nothing reads it, and events no longer carry `exp_exit_offer_plans`.
- `paywall_presented` (offering `discount`) no longer carries `monthly`.
- `subscription_success {offering:"discount", plan:"$rc_monthly"}` can no longer happen from the build that carries this.
- Why: since 10-02, yearly 1/99 viewers paid, with_monthly 0/73, and none of the 9 monthly buy taps paid. Ended by the user's call, not on significance (p=1.0).
- **Funnel effect:** the with_monthly half of exit-offer viewers loses the monthly link. Expect no change in exit-offer sales, since that arm made none. Shipped in the same update as `app_design` (below).
- **Correction to the 2026-09-24 entry:** it says "63% off" at $79.99 / $29.99. Live US prices have been $39.99 yearly and $29.99 on the exit offer since 08-26 (App Store Connect, checked 10-13), so users saw "25% off". The $79.99 is `pro_annual_direct`, which was never submitted.

### 2026-10-13 — `app_design` A/B test ships (OTA `01a133f8`, commit 1c61ea8)

- New experiment `app_design`: `classic` (B, control, the app as it was) or `redesign` (A: the light Planta/Opal/Bevel app with the blue car mascot, conversational onboarding, the launch intro). Fresh installs only; every earlier install has no row and stays classic. `experiment_assigned {experiment:"app_design"}` and `exp_app_design` on every event.
- Nothing in the funnel's logic differs between arms: same steps, order, plans, prices, offerings, timers, benefit rows, events. Only surfaces and the arm-A-only conversation lines and intro.
- **Funnel effect:** none expected for B. For A, read main-paywall buy taps per viewer against B (see `docs/DECISIONS.md`); check at ~3 weeks, run to ~11 at current traffic (~9 main-paywall viewers per arm a day).
- Stacks with the end of `exit_offer_plans` in the same update; both arms get the yearly-only exit offer, so the design read is unaffected.


### 2026-10-13 — arm A vehicle header fix (commit on `feat/app-design-v2`, not shipped yet)

- Arm A's first session after a fresh install drew every stack header (vehicle, settings, log) with the classic dark bar and a white chevron, and the light status bar, because the root stack read its colours before the boot effect wrote the `app_design` row and nothing re-rendered it. From the second launch on the arm was cached and the header was light. The vehicle screen showed it worst: its own title is drawn in A's dark text, so a dark title on a dark bar. Fix: `RootLayout` re-renders `Chrome` once the arm is written.
- Post-onboarding only (onboarding and paywalls have no stack header). Does not touch the paywall metric or any event. Arm B unchanged.
- **Funnel effect:** none expected. Possibly a small lift in arm A's first-session `service_logged` (the header was hard to read); too small to read.

### 2026-10-14 — native build 1.3.1 (46): A v2 becomes arm A (EAS build d570d372 in ASC; submitted for App Review 10-14 PT, then withdrawn by the user the same night to add more; **resubmitted unchanged 10-14 PT** after the user decided to add nothing (state WAITING_FOR_REVIEW, release AFTER_APPROVAL); branch `feat/app-design-v2`)

- Arm A (`redesign`) gets v2 on 1.3.1: Bricolage Grotesque and DM Mono, the warm page `#F6F3EE` (onboarding included), one big figure plus "Next up" on Today, service stickers, the road on Upcoming, the full-screen logged moment, the restyled explainer. Arm B unchanged. Also carries the arm A header fix (above) and the service explainers (both arms).
- New native dependencies `@expo-google-fonts/bricolage-grotesque` and `@expo-google-fonts/dm-mono`, so this is a binary, not an OTA. `runtimeVersion` follows the app version: from here OTAs built on this tree reach 1.3.1 installs only; 1.3.0 installs need a separate publish from a 1.3.0 tree.
- No event, step, price, plan, timer or copy under test changes.
- **Funnel effect:** arm A before and after 1.3.1 are two different designs. **Never pool them.** The `app_design` read restarts at 1.3.1: filter both arms to installs whose first `Application Opened` is 1.3.1 or later.

### 2026-10-14 — OTA `01a13e35` (runtime 1.3.1, production): service card no longer blank (commit c1f1b13)

- On TestFlight 1.3.1 (46) every service card opened as a blank white sheet: react-native-screens sizes a formSheet's ScrollView only when it is the screen's root view, and the card wrapped it in a `flex: 1` View. The ScrollView is now the root. Both arms.
- Reaches 1.3.1 installs only (TestFlight and App Review's copy of 46, which was in review when it went out). Live 1.3.0 (44) predates the explainers and is unaffected.
- **Funnel effect:** none on onboarding or paywalls. Explainer events (`explainer_opened` and the rest) from 46 before this update came from a blank card; count explainer engagement from this update on.

### 2026-10-15 — store screenshots unchanged (decision, nothing shipped)

- The v3 screenshot set stays on the App Store page for 1.3.1 and 1.3.2. The v4 and v5 redesigns were built and reviewed but are not uploaded; no Custom Product Page or Product Page Optimization test started. See "Store screenshots" in `docs/DECISIONS.md`.
- **Funnel effect:** none. The page every install arrived through since the v3 set went live is the same page from here on, so store conversion before and after 1.3.1 stays comparable.

### 2026-10-25 — OTA `01a174e3` (runtime 1.3.1, production): service reminders reworked (commit 71caee8)

- Service reminders fire 7 days before the due date (was: on the day). Overdue services get up to 3 reminders a month apart (was: none; a back-dated catch-up answer now gets its first the next morning). Distance due points are dated at the quiz's stated rate and the earlier date wins. One car's same-day reminders share a banner that opens the car. The check-in body leads with the next due service. No service banner in an unfinished setup's first 8 days. Both arms.
- `notification_opened` for reminders gains `alert` (`soon` / `overdue`) and `services` (count). Reminders scheduled before this update report `alert: "due"` when tapped.
- Reaches 1.3.1 installs only, once each has launched on this update (the queue rebuilds on launch). 1.3.0 installs keep the old rule.
- **Funnel effect:** none on onboarding or paywalls (the onboarding preview banner is unchanged). Reminder opens, post-open `service_logged` and buyers' return rates change from this update on: compare buyers on `ota_update_id like '01a174%'` against earlier 1.3.1 buyers, never pooled.

### 2026-10-25 — OTA `01a1751b` (runtime 1.3.1, production): paywall privacy link (commit 2bb9f4c)

- The paywall's Privacy link opens `wrenchyapp.com/privacy/` instead of a revision-pinned gist that still said "Glovebox" and "no analytics SDK". Both arms, both paywalls.
- **Funnel effect:** none. Same link, same place, same label; only the page it opens changed.

### 2026-10-28 — OTA `01a18665` (runtime 1.3.1, production): `subscription_success` gains `sandbox` (commit 6327d7e)

- `buy()` reads `isSandbox` from the `pro` entitlement on the receipt StoreKit returns and adds `sandbox` (`true` / `false`, `null` when the receipt carries no entitlement) to `subscription_success`. Why: by 10-28 three PostHog "sales" had no RevenueCat record (App Review or TestFlight purchases; see `research/retention/`).
- **Funnel effect:** none on what users see. Counting changes once the update is out: filter `properties.sandbox != true`. Sales before the update carry no `sandbox`; for those, RevenueCat stays the source of truth for paid.
- Live from OTA `01a18665` on (published 10-28). Installs pick it up on their next launch, so sales from installs still on `01a1751b` carry no `sandbox`.

### 2026-11-13 — native build 1.3.2 (TestFlight only so far): dashboard warning-light reader (branch `feat/warning-lights`)

- New feature in **both `app_design` arms**, same entry and events: "Dashboard light?" row on the vehicle screen; photo (camera or library, read on the iPhone) or tap-a-symbol picker; warning items at the top of the car's To-do; reminders for them (capped at 8 notification slots); "resolved by this service?" after a matching service is logged; Settings -> About -> credits.
- **No funnel step changed:** nothing on onboarding, the paywall, Today, the widget or the garage card. Camera and photo-library permission text widened (prompts appear only when the user picks a photo).
- **New events:** `warning_scan_started {source, input}`, `warning_scan_result {count, classes, max_severity, ms, fell_back}`, `warning_flashing_answered {answer}`, `warning_added_to_todo {symbol, severity, remind}`, `warning_remind_changed {symbol, remind}`, `warning_resolved {symbol, how}`. Notification opens report `kind: "warning"` with `symbol`.
- **Funnel effect:** none expected on the read's screens. Warning reminders take notification slots before services, so a car with lit warnings may get fewer service reminders scheduled at once (at most 8 of 64).
- Not on the App Store yet; this entry gets the build number and release date when 1.3.2 ships.

### 2026-11-23 — OTA `01a20bb9` (runtime 1.3.2, production): look switch and "What's new" in Settings

- Settings > Preferences: "Look: Classic / Mascot". Picking one stores `design.theme` and reloads the app. The assigned `app_design` row is untouched.
- Settings > About: "What's new" opens the newest release (`2026.11`), then back to Settings; no rate screen from there.
- **New event properties:** every event gains `theme` (`classic`/`redesign`, the look on screen) and `theme_override` (bool). New event `theme_changed {from, to}`. `whats_new_shown`/`whats_new_closed` gain `source` (`launch`/`settings`).
- **Funnel effect:** none on onboarding or the paywalls (Settings is reached after onboarding). `app_design` read: exclude installs with `theme_override = true`, and drop secondary metrics from an install's first `theme_changed` on. Reaches 1.3.2 installs only.

### 2026-11-23 — OTA `01a20be8` (runtime 1.3.2, production): What's new release `1.3.2`

- On their next launch after this update, existing installs whose first car predates 2026-11-23 see "What's new" (warning-light reader; plus the October items if they never saw `2026.11`), then the rate screen unless in cooldown.
- **Funnel effect:** none on onboarding or paywalls (fresh installs never see a release). Expect a bump in `whats_new_shown`, `rate_screen_shown` and App Store ratings from the publish day; compare ratings per day before vs after.


### 2026-11-24 — OTA `01a20fb6` (runtime 1.3.2, production): "Have a code?" on the paywalls

- Onboarding paywall and in-app paywall (not the exit offer): a "Have a code?" link under Terms · Privacy · Restore opens Apple's offer-code sheet. A code that unlocks Pro closes the paywall like a purchase; onboarding ends `onboarding_completed {exit: "redeemed"}`.
- **New events:** `code_redeem_opened {source, shown}`, `code_redeemed {source}`.
- **Funnel effect:** a paywall change in both `app_design` arms equally (overrides the freeze, user's call; see DECISIONS). Split the `app_design` read before/after this OTA and drop `exit: "redeemed"` installs from buy-tap rates. A second way off the paywall; watch buy taps per viewer from 11-24. First offer code: "Designer preview 1 month" (`pro_monthly`, free month, no auto-renew, expires 2026-12-24).

### 2026-11-24 — OTA `01a210b0` (runtime 1.3.2, production): Apple's review prompt replaces the rate screen

- Launch "What's new" → Continue → garage, then StoreKit's review sheet ("Enjoying Wrenchy?") about 1.2 s later, if the 3-a-year budget allows and the install did not tap Rate on the old screen within a year. The app's rate screen (`/rate`), its rating lookup and its feedback link are gone.
- **Events:** `rate_screen_shown` / `rate_screen_action` stop; `review_prompt {trigger: "whats_new", release}` replaces `trigger: "rate_screen"`. `whats_new_closed` loses `rate_screen`.
- **Funnel effect:** none on onboarding or paywalls (fresh installs never see a release). Ratings: compare ratings per day in App Store Connect against the rate-screen period (11-23 → 11-24); `review_prompt` "requested" is an upper bound (iOS may draw nothing).

### 2026-11-26 — OTA `01a21b4f` (runtime 1.3.2, production): `app_design` ended, Classic default, Classic gets Mascot's features, one-time look choice

- **`app_design` ended (user's call, 2026-11-26), before its read.** Fresh installs are no longer assigned (`ENDED` in `src/experiments/index.ts`); no row = Classic: Classic onboarding, no launch intro, no mascot. Installs already assigned keep their row and arm; `exp_app_design` reports `unassigned` for new installs from this OTA on.
- **Classic gains Mascot's features in its own look and shape:** the garage leads with a status line, Next up (one figure), Today's tasks across every car with a check that logs it, and Upcoming across every car (replaces the one-car "Coming up"). "Log a service" works with any number of cars (car picker). The car screen is split into To-do / Care plan / History (fuel moves under History), with a next-service card, interval bars and the odometer/service gap prompts. A full-screen logged moment follows a log.
- **One-time look screen (`/look`)** at launch, after the wall and menu/notification launches, before What's new and the win-back: subscribers and installs currently on Mascot, not yet asked and with no Settings choice. Walled free installs see it after they buy. Stamped as asked when shown.
- **What's new `1.3.2.1`** (Classic only): `classicToday`, `classicPlan`.
- **New events:** `look_prompt_shown {current, pro}`, `look_prompt_answered {current, chosen, pro}`, `theme_changed` gains `source: "prompt"`. `trackLogStart` gains source `upcoming`.
- **Funnel effect:** from this OTA there is no design A/B on new installs; every fresh install's onboarding and paywalls are Classic. Compare main-paywall buy taps per viewer before/after against the Classic arm only (B ran 26/187 on 1.3.1+). Post-onboarding Classic changes (garage, car screen) can move `first_core_action` and `service_logged`; compare Classic installs before vs after. Expect `theme_changed {source: "prompt"}` spikes on publish day.

### 2026-11-26 — OTA `01a21b61` (runtime 1.3.2, production): update log in What's new, look picker with previews

- **Settings → What's new** is now the update log: every release this look was shown, newest first, each under the day it shipped. The launch What's new is unchanged.
- **Settings → Look** opens the `/look` screen (title "Choose a look", a Cancel) instead of the text alert. Both looks are previewed with a picture of their own garage (demo cars, `assets/look/`); the launch prompt uses the same pictures.
- **Events:** `settings_action {action: "look"}` on opening it; a switch from Settings logs `theme_changed {source: "settings"}` (was no `source`). The launch prompt's `look_prompt_*` events don't fire from Settings.
- **Funnel effect:** none expected; post-purchase Settings only. Look switches from Settings may rise now that the previews show the screens.

### 2026-11-27 — OTA `01a2204f` (runtime 1.3.2, production): warning-light scanner fixes (one card per lamp, colour check, 400 px guard)

- **One card per lamp (`lamps` replaces `redPriority`):** overlapping class detections at the same physical lamp merge into one card with its candidate list instead of producing duplicate/conflicting cards or overwriting amber lamps with red look-alikes.
- **Colour verification:** every scanned card shows the photo crop and asks its lit colour (red / yellow or amber / green, blue or white) before revealing meaning, urgency, or To-do; close look-alikes are offered under "Or is it one of these?", and "None of these" dismisses only that card while other cards remain. Fixed real-world `colours` in `classes.yaml` (`airbag`, `parking_brake`, `seat_belt`, `door_open`, `hood_open`, `trunk_open`).
- **Small-photo guard:** photos under `400 px` on the short side fail fast ("Photo too small to read") before running inference.
- **New events:** `warning_scan_checked {detected, shown, colour, matched, changed}`, `warning_scan_switched {detected, to}`, `warning_scan_rejected {detected, colour}`; `warning_scan_result` gains `small: true` on refused small photos.
- **Funnel effect:** none expected (vehicle-screen feature only). Watch `warning_scan_checked` (`changed: true`) and `warning_scan_rejected` for live detector accuracy.

### 2026-11-28 — OTA `01a224a7` (runtime 1.3.2, production): same-day service records, higher odometer is the latest

- **Due math (`dueDates`):** two records of one service on the same day tied on `performed_at` (all stored at noon), so insertion order chose the "last" one. An older 90,000 mi oil change logged after the real 95,454 one on the same date made the car read "454 mi over" straight after the service. Now a later day still wins; on the same day the higher odometer wins. History (`listRecords`) sorts the same way (`performed_at DESC, odometer DESC, rowid DESC`).
- **Affects:** garage card, vehicle screen, widget snapshot, reminders — anything built on `dueStates`/`dueDates`.
- **Events:** none new.
- **Funnel effect:** none expected (post-onboarding bug fix). Fixes-only: when 1.3.2.x / next version ships with only this, it goes in `NO_RELEASE`.
- **Also carried (added 11-28):** exported from `d1ce62d`, one commit past the `6a6680b` in the message: OTA bundles resolve `assets/warnings-testset` to an empty stub (the 42 dev-screen test photos are no longer downloaded with updates) and the dev screen says so instead of scoring 0/0. Nothing user-facing.

### Pending — 1.3.3 native build: app size trim (warning-light test photos and onnxruntime out)

- **What:** the 42 test photos (~11 MB) ship only in bundles made with `WL_TESTSET=1`; the onnxruntime fallback is gone (`onnxruntime-react-native`, `wl.onnx`, `wl-blobs.onnx`, ~9.8 MB of models plus the static library). Core ML (`modules/wl-detector`) was already the engine on every iOS build since 11-13. Build 53 measured 125.6 MB install / 60.4 MB download (ASC, universal / iPhone); 1.3.1 (46) was 72.7 / 27.3. Measured, build 54 (ASC, 2026-11-28): **81.2 MB install / 55.7 MB download universal; 79.0 / 34.7 MB on iPhone** (binary 45 → 22 MiB, JS assets 27 → 7 MiB).
- **Affects:** install size and download size only. Reader behaviour unchanged (same Core ML models, views, thresholds). A phone where Core ML fails to load now gets "unavailable" (the picker) instead of the older ONNX model.
- **Also:** EAS iOS builds no longer pull the `onnxruntime-c` pod (its download host has had a bad certificate since ~11-20).
- **Also in this build — reminder permission events (PR #3, `abc545b`):** `notification_permission` now fires on every path, not only when iOS showed its dialog during onboarding: already granted / hard-denied (no dialog), an OS call that fails (`unavailable`), and every tap on the Settings reminders row. New fields `source` (`onboarding` | `settings`) and `prompted` (whether iOS asked on that tap); one event per tap. Events before 1.3.3 have no `source` and are all onboarding.
- **Events:** `notification_permission` changes as above (more events per install; filter `source = onboarding` to compare with earlier cohorts; `prompted = false` rows did not exist before). Nothing else new. **Funnel effect:** none on behaviour; the reminder-permission step's counts are not comparable across the 1.3.3 line without that filter. A smaller download could only help store conversion on cellular. Fixes-only → `NO_RELEASE` 1.3.3.
