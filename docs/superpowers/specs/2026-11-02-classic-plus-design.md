# Classic+ v2 "Paper": the minimal Wrenchy, with the redesign's features, without the mascot

Date: 2026-11-02. Status: **designed, in reserve.** Nothing is built in the app. No new A/B starts before the `app_design` read (first check ~11-06, see `docs/DECISIONS.md`).

Mockups (12 boards): https://claude.ai/artifact/EyvDcoWDCkBE2D4WY5RhmH
Renders: `design-source/classic-plus/v2/renders/` (`sheet-app.png`, `sheet-onboarding.png`).
Mockup source: `design-source/classic-plus/v2/mockup/build.py` (one token set for every board) + `render.py` (Playwright).
Assets: `design-source/classic-plus/v2/` (kie.ai sheets, `slice2.py`, `objects/`, `cars/`).
Research: `research/redesign/classic-plus/` (Appllama: Flighty, Hevy, Gentler Streak, Structured, HabitKit, car apps; earlier Eden, stoic., 5 Minute Journal, Down Dog, Bevel, Opal, Planta).

## Why

Classic (arm B) is the plain dark app. Arm A grew the features: Today / Upcoming / Garage, the "+" log button, Next up, the road, the vehicle split, the logged moment. Classic+ brings those over with no mascot (user's call), so the later test is *no mascot vs mascot*.

v1 (same day) was dark, serif and photographic (fog road, highway). The user rejected it as gloomy, off-topic for a car app, and "the same basic design with assets added". v2 starts from a system, not from assets.

## What the reference apps actually do (and what v2 takes)

| App | Pattern | Taken as |
|---|---|---|
| Eden (redesign video) | One object per screen on cream; mono tracked eyebrow over a big headline; one pill CTA; nothing else | Every screen has one hero (the car or one service object); one eyebrow per block; ink pill CTA |
| Planta | The plant page leads with *your* plant's photo | The car page, Today and the paywall lead with *your* car |
| Gentler Streak | Light page, white rounded cards, bold 2-line titles, big figure, stat grid, floating pill tab bar | Type scale, card style, the 3-up stat strip, floating tab bar + separate round "+" |
| Flighty | Floating tab bar + round search button; "passport" stat cards | Tab bar layout; the car-page stat strip |
| Structured | Thin progress bar; one illustration per onboarding question | Onboarding step: progress line, one object above the question |
| HabitKit | History as a tile grid per habit | History: service types × 12 months tile matrix |
| Hevy | Calm list rows with a thumbnail, bottom sheets for actions | List rows with an object well; "+" opens a sheet |
| Car apps (Carly, FIXD, MileIQ, Car Scanner) | Cluttered, ad-like, inconsistent | The bar Wrenchy clears; nothing taken |

Measured rhythm (from the references, applied everywhere): 16 px card inset from the screen edge, 20–24 px text inset, 24 px card radius, 18 px option radius, 70 px list rows, 56 px pill CTA, 64 px floating tab bar 28 px above the bottom, ~32 px between sections.

## The system

| Token | Value |
|---|---|
| Page | paper `#F3F1EC` (dark: `#0B0B0C`) |
| Card | white `#FFFFFF`, radius 24, 1 px + soft 24 px shadow (dark: `#17181A`, no shadow) |
| Ink | `#121212`; secondary 52%; faint 34% |
| Signal | red `#D23A2E` only for overdue; green `#2E9A58` only for done/logged |
| Colour | **the user's car is the only colour in the app** |
| Type | System sans (SF Pro on device; Inter in mockups). Large title 34/40 bold −1; H2 24/29 bold; H3 20/25 bold; body 17/23; secondary 15/20; caption 13/17. Tabular figures for all numbers |
| Eyebrow | DM Mono 11/14 medium, +0.12 em, uppercase, 46%. One per block (dates, "Next up", "Overdue", "Preview") |
| Buttons | ink pill 56 h (white in dark); secondary = paper pill; text button 44 h |
| Objects | 16 matte graphite still-lifes (oil, tire, brake, filter, battery, wiper, coolant, brake fluid, spark plug, key, inspection, fuel, odometer, documents, wrench, pressure gauge). 256 px alpha PNG. 38 px in a 48 px paper well in lists, ~90 px in the Next-up card, 128–170 px as a screen hero. CSS/RN `invert(0.9)` in dark mode = white ceramic |
| Car | the user's car, cut out, on the page (never in a list). Today 334 px wide, car page 362, paywall 206 |

No new native font: DM Mono is bundled since 1.3.1 and SF is the system font. The look can therefore ship by OTA (the PNGs are bundled assets).

## The user's car

- **The picture is the user's real car** (user's call): their model and generation, in one of that model's real factory paints. Garage setup screen ("Which colour is your CX-5?"): the paint swatches for that model, a live preview, "Use a photo of my car instead". The generic body types (sedan, SUV, hatchback, pickup, minivan, coupé) remain only as the fallback for models not covered. **Not a new onboarding step** (a test may not add steps).
- Pipeline (spike 11-02, board "Real cars spike", files `design-source/classic-plus/v2/real/`):
  1. One kie text-to-image render per model + generation, one car per image (a 6-car sheet loses detail and turns badges into black blobs). Prompt: year, model, trim, generation code; grey solid paint; front three-quarter facing lower left; paper background; no emblems, with the grille continuing where the badge would be.
  2. Check against a real photo of that generation (Wikimedia Commons). Wrong year, facelift or shape → regenerate with the distinguishing features spelled out; still wrong → body-type fallback. In the spike 6 of 7 matched, and the 2016 Outlander Sport came out with the 2018 front.
  3. One kie edit pass paints the body panels flat magenta = the paint mask.
  4. `recolour.py`: each factory paint is recoloured from the grey render in linear light, with bilateral-smoothed shading and clear-coat highlights, so the shape is identical in every colour. Candy and pearl paints (e.g. Soul Red Crystal) can use a kie repaint of the grey render instead (one call, deeper).
  - Never use a real photo as image-to-image input: the output copies the photo (licence), keeps the badge, and looks over-processed.
- Follow-up (11-02, later): (a) the Outlander Sport redo, with the 2016 grille written out in the prompt, came out close, so check-then-regenerate works when the prompt names the distinguishing feature taken from the reference photo. (b) **On-phone tint without a new library**: `layers.py` splits a model into `base` (paint area black), `shade` (white, alpha = mask × shading) and `gloss` (white, alpha = highlight). Stacked as three `<Image>`s, with `tintColor` = the paint hex on `shade` and the opacity of `gloss` set per paint, they render almost the same as `recolour.py` (CSS mask check in `tinttest.html`). That means any paint from about 300 KB per model at 1200 px, OTA-safe. (c) Users: 76% of people active in the last 60 days are in the US (PostHog geo: US 1206, GB 91, PH 64, CA 43), so US models come first. Analytics never record make or model (only `vehicle_entry` field states), so coverage has to come from US vehicles-in-operation rankings, not from our own users.
- **Cheaper pipeline (11-02, replaces steps 1, 3 and 4 above):** one `gpt-image-2-5-flare` call per car at **1K** (6 credits; 1536×1024 is enough for the 362 pt car at @3x) with the body in **glossy emerald green key paint (#2F8F5B)**. `recolour_key.py` keys the green like a green screen. The spill gives a soft paint amount per pixel (bilateral + smoothstep). Despill keeps chrome, glass and reflections neutral. Shading comes from the green channel, and clear-coat highlights are added back in white. No mask call and no special-paint repaints. Plain magenta failed because it clips: shading spread 1.29 against 2.0 for grey. Nano Banana 2.1 and Seedream 5 Flash were rejected (badge blob or real logos kept; room background). Generator: `kgen.py`. Budget: ~100 model-generations × 6 credits ≈ 600, ≈ 720 with regenerations.
- **Delivery (user's call):** the car's layers are downloaded from wrenchyapp.com on pick and cached. This sends make, model and year (same as the NHTSA recall lookup) and needs a privacy-policy line. Offline, the body-type fallback is used.
- **Batch 1 (11-02):** 60 model-generations, `batch1/list.py` (id, make, model, MY range, body, render label). Steps: `run.py` (renders, 10 in parallel, `extra.py` holds the extra prompt text for regenerations), `refs.py` (one Wikimedia photo per generation, for the check only; 7 wrong picks fixed by hand, credits in `refs.json`), `check/sheet*.png` (photo vs render), `check/qa*.png` (all 60 recoloured red and white). Result: 58/60 right first time, 2 redone; 372 credits. No logos (user's call).
- **Paints (11-02):** `batch1/paints.json` `{makes: {Make: {paintId: {name, hex, finish}}}, models: {carId: [paintId]}}`. 13 palettes, 280 paints, about 10 per model; source data in `paints.py` (validated against `list.py`). The picker shows the model's paints as named swatches, then "Another colour" (free hue). Hex = daylight swatch for tinting, not a paint-code match.
- **Cut-outs and layers (11-02):** `matte.py` (rembg ISNet, local, run in a venv) → `batch1/matte/<id>.png`; `carlayers.py render matte outdir` → `base.png` (RGBA: glass, tyres, trim, lights and ground shadow; paint area black), `shade.png` and `gloss.png` (white, alpha only). The app stacks base, then shade with `tintColor={paint.hex}`, then gloss: no Skia, OTA-safe. `batch1/export.py` does all 60 plus check sheets `check/paints1-4.png`. About 0.8 MB per car at 1200 wide (download on pick).
- **Batch 2 (11-02):** the next 40 model-generations, `batch2/list.py` (older generations of batch-1 models still common, plus Kia, Volkswagen, Lexus, BMW). Same steps and style (`batch2/list.py` reuses batch 1's prompt). 39/40 right first time; the Mustang S550 came out stretched and was redone as a two-door fastback; 246 credits. Paints: `batch2/paints.py` adds 4 makes and 150 paints and writes the combined `real/paints.json` (17 makes, 430 paints, 100 models, 980 model-paints): use that file, not `batch1/paints.json`. Layers in `batch2/layers/`; all 100 together about 82 MB (0.8 MB each).
- **Frame-edge fix (11-02):** `carlayers.py` now fades the ground shadow to zero within 80 px of the render's frame, so a shadow cut by the frame never shows as a straight edge. Three renders had the front bumper touching the frame (Accord 10th gen, Crosstrek 2nd gen, Forester SJ) and were re-rendered with more margin (18 credits). Check after any new batch: no `base.png` should have alpha above ~8 on its outer 2 px.
- **Board:** `real/board/allpaints.py` draws every paint of every model as the app would (`allpaints-1..4.jpg`) and the batch-2 grid (`next40.jpg`).
- **Lookup (11-02):** `real/lookup/` turns the free text the user typed (make, model, year; or the vehicle name, "2017 Honda Civic") into one of the 100 ids, or `None` = use the body-type picture for the vehicle's `body_style`. It runs in the background on save; it is not autofill (the app's make autofill in `src/vehicle/makes.ts` is unchanged). `build.py` writes `lookup.json` (make spellings such as chevy/vw; per car: model names, words that mean a different car or body such as "hatchback", "2500", "Mach-E", year range, and the K2XX "LD"/"Limited" trucks sold beside the new ones). Matching is whole-word after splitting letters from digits ("cx5" = "cx 5", so CX-50 does not match CX-5). `match.py` is the reference implementation the app ports to TypeScript; `test_match.py` has 115 messy inputs, all passing. No year: a match only when the model has one generation in the list.
- **Body-type fallback (11-02):** `real/body/`: one generic, unbranded car per app `BodyStyle` (sedan, hatchback, coupe, wagon, suv, pickup, van), same green key and layers; 48 credits (coupe redone as a true two-door).
- **Delivery files (11-02):** `real/dist.py` → `real/dist/<id>/{base,shade,gloss}.webp` + `index.json` (+ `lookup.json`): 107 sets, 22 MB, about 220 KB per car (max 269 KB) instead of 0.8 MB. Base = lossy WebP q88 (same as the PNG at 1:1 on dark; mean difference under 1/255); shade and gloss keep lossless alpha. 256-colour PNG was tried and rejected (blotchy dark plastic). PNG masters stay the source. Check `tintColor` on WebP on a device before shipping.
- **Hosting:** `wrenchyapp.com/cars/v1/<id>/{base,shade,gloss}.webp`, plus `/cars/v1/index.json` (sizes) and `/cars/v1/lookup.json`, from the site repo's `public/cars/v1/` (`Cache-Control` one year immutable, `X-Robots-Tag: noindex`). New pictures go in `/cars/v2/`, never overwrite v1. In the same release as the app: set `CAR_PICTURES = true` in the site's `src/site.mjs` (turns on the privacy paragraph) and deploy.
- **App code (hidden, 11-02):** `src/carlook/` — `catalog.ts` (generated by `real/app_data.py`; rerun after any list/paint/lookup change), `match.ts` (port of `match.py`; both pass `tests/fixtures-carlook-cases.json`), `look.ts` (saved paint, key `carlook.<vehicleId>`), `files.ts` (downloads to `documents/cars/v1/<id>/`, removes half sets), `CarImage.tsx`, `CarHero.tsx`; picker `app/vehicle/[id]/look.tsx`. Flag `src/carlook/flag.ts` off.
- Next for the builder: check `tintColor` on WebP on a device with the flag on locally; then the Classic+ screens themselves, after the `app_design` read and approval.
- Open: model coverage (from our users' cars: top models first), the source of paint lists per model-year (not in NHTSA vPIC), (delivery settled: download on pick, see above).
- Cost: about 10 kie credits per model-generation, plus 10 for the mask, plus about 10 per repainted special paint.
- Photo option: iOS 17 subject lifting (native module; later).
- Cut-out note: the hero's ground shadow keeps a faint floor in dark mode. The dark Today board gives it a soft lit floor on purpose.

## Screens (board → arm-A feature it carries)

1. **Today** → greeting, status line, the car, Next up (object, due line, progress "4,800 of 6,000 mi since the last"), Coming up rows, floating tab bar + "+".
2. **Today · overdue** → the same card in its overdue state: red eyebrow, "Log it" / "Snooze a week".
3. **Today · dark** → system dark appearance; objects inverted.
4. **Upcoming** → the road: a dotted line with stops (object in a white disc), the "You're here · 48,210 mi" marker, the last done item faded above it, overdue ringed red, mono distance at the right.
5. **Car · To-do** → the car large, name + year + colour, stat strip (miles / services / plan done), segmented To-do / Care plan / History, rows with check circles.
6. **Car · History** → "9 services this year · $1,184", service × month tile matrix, entries by month with cost.
7. **"+" opened** → sheet "Add to the record": 2×2 tiles (Log a service, Log fuel, Update odometer, Add a document) + Quick log chips.
8. **Logged moment** → oil object with a green tick, "Oil change logged.", "That's 15 on the record for your CX-5.", Next at / Next by, Done, Undo (the existing 8 s undo).
9. **Welcome** → wordmark, a white SUV on the paper, the **unchanged** headline, button and privacy line.
10. **Onboarding step** → back, progress line, `4/9`, one object (odometer) above the **unchanged** question, options as white rows, projection line.
11. **Your car's look** → the Garage setup screen above.
12. **Main paywall** → the user's car, "Wrenchy Pro", the same three benefit facts on a path, plan rows (prices are StoreKit placeholders), same CTA/legal keys and close-button timing.

## Motion (Emil Kowalski: frequency decides; ease-out for entering; UI under 300 ms)

| Moment | How often | Motion |
|---|---|---|
| Tab switch | many/day | **None.** |
| Press (any button/row/tile) | many/day | scale 0.97, 120 ms ease-out; light haptic on log actions only |
| "+" sheet | daily | sheet from `translateY(100%)`, 260 ms `cubic-bezier(0.32,0.72,0,1)`; backdrop opacity 200 ms; tiles not staggered (used daily) |
| To-do check | weekly | circle fills ink 160 ms, tick draws 200 ms; row stays for the 8 s undo, then collapses 220 ms |
| Odometer update | weekly | keep `OdometerRoll`; the "You're here" marker moves 300 ms ease-in-out |
| Today | daily | no entrance; the Next-up card crossfades 200 ms only when its state changes |
| Car colour/body pick | rare | preview car crossfade 180 ms with 2 px blur |
| Logged moment | rare | delight allowed: object `scale(0.92)→1` + opacity 280 ms ease-out; the green tick pops 60 ms later (`scale(0.6)→1`, spring bounce 0.2); title, next-at card, Done fade + `translateY(6)` staggered 50 ms; success haptic with the tick |
| Reduce Motion | — | opacity only, 200 ms |

## New copy (needs all 16 catalogs; everything else reuses existing keys)

"One service due this month." / "One thing needs doing." (status lines, if A's are not reused), "Next up", "Overdue", "Log it", "Snooze a week", "{a} of {b} mi since the last", "The road ahead, in the order it comes.", "You're here · {reading}", "Add to the record", "Quick log", "That's {count} on the record for your {vehicle}.", "Which one looks like your {vehicle}?", "It's the picture we'll show for it.", body-type and colour names, "Preview", "Change it any time in Garage.", "Use a photo of my car instead", "Service records for your car" (welcome eyebrow, optional: drop it if the test must keep the welcome word-for-word).

## Left to the builder

- A third look value (e.g. `classicPlus`) read at render time like `isRedesign()`, reusing arm A's screen logic in `src/redesign/` with this skin and no `Mascot`. Classic screens reached from it (settings, log form, costs) take the tokens.
- Car picture model: `carModelKey` (make + model + generation, mapped from the vehicle's make/model/year) + `paint` on the vehicle, editable in Garage; `bodyType` only as the fallback. Asset table model-generation × paint.
- Assignment, analytics (`exp_*` on every event), the check build with analytics off, and tests follow the `app_design` pattern.
- Bundle cost: 16 objects (~0.8 MB at 256 px), the user's car pictures: open (see "The user's car"); the 6 fallback body types are bundled.

## When

After the `app_design` read. If A (mascot) wins or ties, test Classic+ vs A (no mascot vs mascot). If B (classic) wins clearly, test Classic+ vs classic.
