# Warning light reader — design

**2026-11-10.** Status: approved by the user 11-10 (with the augmentation pipeline added at their request). Nothing built.

## Intent

A driver sees a light on the dashboard and doesn't know what it means. Two
moments (user's words): *in the car, a light just came on*, or *a symbol has
been on for a while and they're curious*. Wrenchy reads the symbol(s) from a
photo, says in plain words what each one means, and says how soon to see a
mechanic. Like FIXD's check-engine reader, but software only: no OBD-II
dongle.

The answer doesn't end at the screen: anything that needs a mechanic becomes
an item on that car's To-do with a reminder the user can keep or switch off.

## Decided (user's calls, 2026-11-10)

- **Ships now, to everyone, as a feature, not a test.** It does not change the
  `app_design` A/B: both arms get the same reader, the same entry point, the
  same events. Recorded in `docs/DECISIONS.md` and the funnel register in the
  commit that ships it.
- **Reads the symbol, not the car.** Output per symbol: what it is, what it
  means, a severity (how soon to see a mechanic).
- **Pro feature.** The app is behind a hard paywall, so there is no extra
  gate; the reader is simply part of the app.
- **Adds to the car's To-do and reminders**, with the user choosing whether
  that item keeps notifying them.
- **On-device, lightweight model** (the user asked for a mobile-friendly
  vision model; asked about PaddlePaddle).
- "Whatever is best for us and the user" for the remaining choices; those are
  marked *my call* below.

## Non-goals

- **No error codes in this feature.** A phone can't reach the OBD-II port
  without hardware. Software-only routes (carmaker connected-car APIs such as
  Smartcar: 2018+ modem cars, per-car fees, OEM login; or the user typing a
  code read free at a parts store) are a separate later feature. The reader's
  check-engine answer may say "any auto parts store reads the code free".
- **No "safe to drive" verdict, no diagnosis of the cause.** The wording is
  how soon to see a mechanic, never "you're fine".
- **No cloud vision.** Photos never leave the iPhone (matches the app's
  existing privacy line and policy).
- **Nothing on the screens the `app_design` read measures:** onboarding,
  paywall, the onboarding reminder preview, the garage card's due-date line.

## Anti-goals (failure even if it "works")

- A confident wrong answer that downplays a red light. When unsure, the app
  says so and falls back to the manual picker; it never guesses low.
- Treating a steady and a flashing check-engine light the same.
- Reminders the user can't turn off, or that keep firing after they've logged
  the fix.

## How it works for the user

1. **Entry point (my call):** a "Dashboard light?" row on the vehicle screen,
   beside the recalls section, drawn in both arms as a shared component (same
   pattern as `src/recalls/RecallsSection.tsx`, rendered from both
   `app/vehicle/[id].tsx` and `src/redesign/VehicleScreen.tsx`). **No
   home-screen quick action:** that menu deliberately holds two rows as a churn
   catch next to Delete App (`src/quickactions/index.ts`), and a third would
   undo that. No entry on Today or the "+" menu either: those exist in arm A
   only, and the entry must be the same in both arms.
2. **Capture:** take a photo, or pick one from the library (`expo-image-picker`,
   already in the app). Tip line: "Ignition on, lights showing, hold steady."
3. **Result:** each detected symbol as a card: crop of the photo, name,
   one-line meaning, severity chip, what to do. Sorted most urgent first.
4. **Check engine:** the app asks "Is it flashing?" (Yes / No / Not sure).
   Flashing or Not sure → treated as red. Steady → amber.
5. **Unsure or nothing found:** "Didn't recognise that one" plus a grid of all
   supported symbols to tap by eye. Same result card follows. The picker is
   also reachable directly ("Pick from a list") for anyone who'd rather not
   use the camera.
6. **Add to To-do:** cards that need a mechanic have "Add to To-do" (pre-ticked
   for red and amber, my call), with a **Remind me** switch on the item (on by
   default for red and amber, my call; the user can switch it off on the
   result screen or later on the To-do item).

## Severity

Three levels, from the standard dashboard colour convention (ISO 2575) plus a
per-symbol table, never from the model alone:

| Level | Meaning to user | Examples | To-do due |
|---|---|---|---|
| **Stop** (red) | Pull over safely / don't drive far; get it seen today | oil pressure, coolant temperature, brake system, charging, flashing check engine, power steering failure, tire pressure (stop: VW/GM/Toyota manuals say stop or do not drive on; more urgent wins, 11-10) | today |
| **Soon** (amber) | Get it checked within about a week | steady check engine, ABS, airbag/SRS, traction fault, low fuel (no To-do), service due | +7 days |
| **Info** (green/blue/grey) | Nothing wrong; just a status | headlights, high beam, fog lights, cruise, eco, seat belt reminder (safety note, no To-do) | none |

The table is content, written per symbol and reviewed against owner's-manual
wording before shipping. **Sign-off is Claude's (user's call, 11-10):** each
symbol's meaning and level checked against at least two owner's manuals
from different makes; where they disagree, the more urgent level wins. The
English table is then translated into all 18 catalogs the way other strings
are. Some symbols change level by colour (e.g. a brake
symbol in amber vs red on some makes): where the colour decides, the result
card asks "What colour is it?" the same way check engine asks about flashing.

## Symbol set (my call)

About 40 classes covering the lights most cars share: check engine, oil
pressure, coolant temperature, battery/charging, brake system, ABS, tire
pressure (TPMS), airbag/SRS, traction/stability control (on and off),
power steering (EPS), low fuel, washer fluid, door open, seat belt, glow plug,
DPF, AdBlue/DEF, transmission temperature, engine oil level, service due/
wrench, key/immobiliser, high beam, low beam, fog front/rear, turn signals,
cruise, lane assist, forward collision warning off, parking brake, hood/trunk
open, eco mode, hill descent, auto start-stop, frost/ice warning. Final list
is the builder's, kept to symbols with a clear meaning across makes.
Brand-specific lights fall through to "Didn't recognise".

## Model (my call)

- **Detector: PP-PicoDet** (PaddlePaddle, Apache 2.0, ~1–4 MB), not
  Ultralytics YOLO (AGPL-3.0: a paid closed app would need a commercial
  licence). Backup: NanoDet-Plus (Apache 2.0). A detector, not a classifier,
  because a dashboard photo usually holds several lights.
- **Runtime:** train in Paddle, export via `paddle2onnx`; run on device with
  `onnxruntime-react-native` or as Core ML through a small Expo module. The
  spike picks one on a real iPhone by: inference time (target < 150 ms on an
  iPhone 12-class phone), app size added (target < 10 MB including runtime),
  Expo build friction. Paddle Lite itself is not used (weak iOS/RN support).
- **Training data:**
  - Public labelled sets on Roboflow Universe, mostly CC BY 4.0, 10–14 classes,
    a few hundred images each (e.g. "Car Dashboard Icons", "teletale",
    "warning light"). Check each project's licence page; CC BY needs an
    attribution line (Settings → About / acknowledgements).
  - Synthetic: vector symbols composited on real dashboard backgrounds, in the
    lit colours, with glare, blur, perspective, low light, partial occlusion,
    LCD and analogue clusters.
  - Vector symbols for the synthetic set: Wikimedia Commons
    "Category:Dashboard icons" (SVG and JPG subcategories; check each file's
    licence) plus redrawn ISO 2575 shapes.
  - **Held-out real-photo test set, from online sources only (user's call,
    11-10: no photos taken by hand).** Target ~150 photos, 15+ makes, ≥ 40 red
    symbols. Sources: (a) **whole Roboflow projects kept out of training**
    (hold out entire datasets, not random splits, so the test photos come from
    different people, phones and cars than the training photos; e.g. train on
    "Car Dashboard Icons" + "teletale", test on "Dashboard icons" (18 classes)
    + "warning light"); (b) freely licensed instrument-cluster photos on
    Wikimedia Commons and Flickr (CC BY / CC BY-SA / CC0), especially
    ignition bulb-check shots where every light is lit, labelled by hand by
    the builder. Near-duplicate check (perceptual hash) between train and test.
    Licences and attributions recorded per image in the dataset folder. If the
    online sources can't reach ≥ 40 red examples, the bar is checked on what
    exists and the shortfall is written in the result; it is not lowered
    silently.
- **Confidence:** a per-class threshold tuned on the held-out set so that
  red-class precision is high; below threshold → "Didn't recognise" + picker.
- **Acceptance bar (my call):** on the held-out real-photo set, ≥ 90% of red
  symbols found, and no red symbol labelled as an info/amber one. Below that,
  the feature ships picker-only, with the camera hidden behind a flag until the
  model passes.

## Data and augmentation pipeline (user asked for a good one, 11-10)

Goal: a model that works on a real phone photo of a real dashboard, judged
only on the held-out real-photo set. Synthetic data earns its place by
improving that score; if it doesn't, it's cut.

**Where it lives:** `ml/warning-lights/` (Python, seeded, one YAML config,
runs end to end with one command). Dataset versions written to
`ml/warning-lights/data/vN/` with a `manifest.csv` (image, source, licence,
attribution, split, classes). Raw downloads in their own folder, read with
`python -I` (untrusted files).

### 1. Real data intake

- Pull the CC BY 4.0 Roboflow projects; remap their class names onto our
  ~40-class list (`classes.yaml`, one entry per symbol: id, names seen in the
  wild, severity, allowed lit colours, flip-safe yes/no). Classes we don't
  support → dropped box, not a wrong label.
- Dedupe across all sources by perceptual hash; drop near-duplicates across
  train and test (test wins).
- Label QA: contact sheets of 200 random boxes per source, checked by eye;
  sources with > 5% bad boxes are relabelled or dropped.

### 2. Synthetic composites (the main augmentation)

Each synthetic image is a dashboard with 1–8 lit symbols, built like this:

- **Symbol art:** SVG per class (Commons "Dashboard icons" where the licence
  allows, otherwise redrawn ISO 2575 shapes), 2–4 style variants per class
  (outline weight, filled vs outline, maker-style tweaks) so the model learns
  the shape, not one drawing.
- **Lit look:** symbols are drawn as light, not paint: the class's real lit
  colour (only colours that class actually uses: brake red or amber, TPMS
  amber, high beam blue), additive glow (blurred copy, random radius), and a
  **blown-out core** (LED centres clip toward white on phone cameras), plus
  slight colour fringing.
- **Backgrounds:** freely licensed instrument-cluster photos with no lit
  symbols where we place them, plus procedurally drawn clusters (dials,
  needles, numerals, LCD panels, P R N D, odometer text), day and night.
  No AI-generated dashboards: they draw invented symbols that become wrong
  labels.
- **Placement:** in rows and strips like real clusters (tell-tale bars inside
  and between dials, LCD icon rows), realistic spacing, 2–12% of image width.
- **Hard negatives:** unlit symbols as dark grey "ghosts" (an off light must
  not be reported), plus look-alike shapes: fuel-pump vs gas-station signs,
  gear letters, turn arrows, menu icons, reflections of lit symbols.
- **Occluders:** steering-wheel rim arcs and spokes, hands, glare streaks
  covering 0–30% of a symbol (the box keeps the class if ≥ 60% visible,
  otherwise it's dropped).

### 3. Camera realism (applied to synthetic and real training images)

Albumentations (MIT), probabilities in the config:

- **Geometry:** perspective warp (phone held at up to ~35°), rotation ±15°,
  scale jitter, random crop keeping ≥ 60% of each box, letterbox to model
  input. **Horizontal flip only for classes marked flip-safe** (a mirrored
  symbol can be a different or nonsense symbol).
- **Optics:** motion blur, defocus blur, slight lens distortion, vignetting,
  chromatic aberration.
- **Light:** exposure ±1.5 EV, contrast, gamma, white-balance shift (warm
  cabin light, cold daylight), windshield-glare overlays, sun streaks.
- **Sensor and file:** low-light noise (ISO-style, worse in dark images),
  JPEG quality 40–95, downscale-then-upscale, LCD moiré on screen clusters.
- **Colour is protected:** hue shift capped at ±5° and no grayscale or
  channel swaps, because the lit colour carries severity (an amber brake
  light vs a red one). Saturation jitter is mild.
- **Online, in training:** mosaic (4 images) and mixup at low rate, through
  PaddleDetection's own transforms, with its colour-distort hue range set to
  the same cap.

### 4. Balance and mix

- At least ~1,500 synthetic instances per class; red classes oversampled 2×
  (the costly mistakes are there).
- Train stage 1 on real + synthetic (start ~70% synthetic), stage 2 fine-tune
  on real-heavy data at a lower learning rate.

### 5. Proving it helps

- Training runs on a rented vast.ai GPU (user's call, 11-10), cheapest reliable offer at rent time, destroyed right after; cost logged in `RESULTS.md`.
- Three runs, same model and schedule: real only, real + synthetic, real +
  synthetic + full camera realism. Each scored on the held-out real set
  (mAP@0.5, red-symbol recall, red → non-red confusions). Keep the best;
  write the table into `ml/warning-lights/RESULTS.md`.
- Per-augmentation ablation only if a run is worse than real-only (find
  which step hurts).
- Confusion matrix and the 20 worst misses saved as a contact sheet each run.

## Data and reminders

- New table `warning_lights` (id, vehicle_id, symbol, severity, flashing,
  colour, photo_path, found_at, due_at, remind, resolved_at), migration in
  `src/db/schema.ts` following the existing migrations. Photo saved in the
  app's documents like glovebox photos (`src/documents/photos.ts`).
- **Where open items show (my call):** on the vehicle screen only. Arm A: in
  the To-do pane, above due services. Arm B (classic, no To-do pane): as rows
  at the top of the existing "Due" list (`vehicle.due` section), same
  `ListRow` + severity badge. Not on Today, Upcoming, the widget or the garage
  card: those feed the screens the `app_design` read measures, and keeping
  them fixed also keeps the arms identical. Notifications are the reach
  outside the vehicle screen.
- Each item shows the severity chip; "Mark fixed"
  resolves it, and logging a matching service (e.g. a brake service for a
  brake light, builder's mapping) offers to resolve it.
- Reminders: a new collector next to `collectDocumentAlerts` in
  `src/notify/collect.ts`, scheduled through `rescheduleAll()`. Remind = on:
  red → a nudge the next morning and then every 2 days; amber → on the due
  date and then weekly; stops on resolve or when the switch is turned off.
  **Slots (my call):** warning reminders are scheduled before service and
  document reminders but capped at 8 of the 60 pending notifications, so a
  red light can't crowd out the rest.

## Analytics

Events (same in both arms, no change to existing events): `warning_scan_started`
(source: vehicle, input: camera/library/picker),
`warning_scan_result` (count, classes, max_severity, ms, fell_back),
`warning_flashing_answered`, `warning_added_to_todo` (remind), `warning_remind_changed`,
`warning_resolved` (how). Classes and severity only; no photo, no location.

## Shipping

- **Native build 1.3.2**, not OTA (my call: the reader can share 1.3.2 with
  the already-staged privacy URL metadata change; What's new, Classic+ and the
  car pictures stay out, still gated on the `app_design` read): a new native runtime/module, and the camera
  permission string (`app.json`, currently "only when you photograph a
  glovebox document") must widen to dashboard photos. Privacy policy: one line
  that dashboard photos are read on the iPhone and kept there.
- Strings in every catalog under `src/i18n/catalog` (18 locales).
- Entries in `docs/DECISIONS.md` and the funnel register in the shipping
  commit. Releasing it is the user's go; no OTA or submission without asking.
- The store copy is not changed (copy changes still wait for the `app_design`
  read).

## Left to the builder

Final symbol list and severity copy (reviewed), runtime choice from the spike,
model input size, augmentation probabilities and ranges within the rules above, screen layout within each arm's
existing look, the service-to-light resolve mapping, test layout.
