# Classic+ — research notes (2026-11-02)

Goal: keep arm B's (classic) minimal dark look, add the features only arm A (mascot) has.
Reserve design: no new A/B until the `app_design` read is done (first check ~11-06).

## What arm A has that classic lacks (from `src/redesign/`, `app/index.tsx`, `app/vehicle/[id].tsx`)

- Today / Upcoming / Garage tabs + floating tab bar with a separate "+" (log a service)
- Status line ("the car speaks"), greeting + date header
- One big figure on Today + "Next up" rows (A v2), ring/life bars = share of interval left
- Road on Upcoming (timeline of what's coming)
- Vehicle screen split To-do / Care plan / History, odometer roll, next-service card
- Service stickers in every service row
- Full-screen "logged" moment, celebrate toast, undo window
- Launch intro (curtain + stickers + wordmark), conversational onboarding, paywall benefit timeline
- Mascot moods (happy / heads-up / worried / sleepy / celebrating)

## References studied

| App | Source | What to take |
|---|---|---|
| Eden (before/after redesign video) | `~/Downloads/ssstwitter.com_1791852522106.mp4`, frames in scratchpad | Same monochrome, elevated by: serif display face + tracked mono caps eyebrows (`YOUR DAY AT A GLANCE`), one grayscale photo hero in an arch, weekday strip in caps, a "path" of steps joined by a thin line, dark full-screen moments for focus/completion ("Today is whole."), illustrated monochrome objects (dove, apple) instead of icons, HOLD / RELEASE two-column typographic lists |
| stoic. (1312926037) | `stoic/img/`, `stoic/sheet.png` | Lowercase bold titles with a period (`history.`, `explore.`), grey canvas + white rounded cards, week strip, "+" FAB that fans out stacked black pill actions, bold black line-art heads as the only illustration, dot calendar ("one dot = one day"), tracked caps section eyebrows, check-in as plain Q/A list with thin dividers |
| 5 Minute Journal (1062945251) | `five-minute-journal/img/` | Serif greeting + date eyebrow, week strip, two reflection cards with done state, numbered challenge steps (1–5 circles), calendar insights with streak/record |
| Down Dog (983693694) | `down-dog/img/` | Dark minimal: flat white line-art mascot mark centered at top (character as a stamp, not a 3D figure), big dial numeral with one accent, outlined cards on near-black, number-grid calendar |

## Synthesis — how minimal apps add "character" without colour

1. **Typography carries the personality**: a display serif or bold lowercase + tracked mono caps eyebrows. (A v2 already ships Bricolage Grotesque + DM Mono — mono caps fit classic too.)
2. **One illustration language, monochrome**: line-art or stamp marks (Down Dog dog, Stoic heads, Eden dove). → the car mascot can become a flat white line mark with mood expressed in tiny changes (eyes / brow), not colour.
3. **One hero per screen**: Eden's arch photo, Down Dog's dial. → Today's big figure (miles/days to next service) as the hero.
4. **Paths and dots instead of charts**: Eden path line, Stoic dot calendar. → road/timeline for Upcoming, dot history (one dot = one service).
5. **Dark, full-screen moments for completion**: Eden "Today is whole." → classic's logged moment = black full-screen, line mark + one serif line.
6. **"+" that fans out pills** (Stoic) → log service / log fuel / update odometer.

---

## Round 2 (2026-11-02, after v1 was rejected as gloomy)

New screens (Appllama): `flighty/`, `hevy/`, `gentler/`, `structured/`, `habitkit/`, `car-apps/` (Carly, FIXD, Car Scanner, Everlance, MileIQ). Contact sheets: `sheet-flighty-hevy.png`, `sheet-gentler-structured-habitkit.png`, `sheet-car.png`.

What the good ones share (and v1 lacked):
- **A system before assets.** One page colour, one card style, one radius, one type scale, applied to every screen. Assets live inside that system (Eden's objects sit on the same cream as the text).
- **Eden's look is structure, not mood.** Cream page, one black still-life object, a mono eyebrow, a big headline, one pill. The dark photo screens are its *mood*; the user wanted the structure only.
- **The user's own thing is the hero** (Planta's plant photo, Carly's car photo). For Wrenchy: the user's car, as the only colour in the app.
- **Bold sans titles** (Gentler "Due for a Fresh Reading", Structured "When did you wake up?"), not serif. Big tabular figures.
- **Floating pill tab bar + separate round action** (Flighty, Gentler, Planta, Opal).
- **History as a grid** (HabitKit's year tiles).
- **One illustration per onboarding question + a thin progress bar** (Structured).
- Car-category apps are cluttered and ad-like; the bar to clear there is low, the bar to aim at is the trackers above.

Result: Classic+ v2 "Paper", see `docs/superpowers/specs/2026-11-02-classic-plus-design.md`.
