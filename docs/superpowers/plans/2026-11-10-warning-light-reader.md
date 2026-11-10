# Warning Light Reader Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A photo of the dashboard → each lit warning symbol named, explained, given a severity (stop / soon / info), and, when it needs a mechanic, added to that car's To-do with an optional reminder; on-device, shipping in native 1.3.2 to both `app_design` arms.

**Architecture:** Two halves sharing one source of truth. `ml/warning-lights/` (Python) holds the symbol catalog (`classes.yaml`), data intake, the synthetic compositor and camera-realism augmentation, PP-PicoDet training, evaluation with the acceptance gate, and export. The app reads a generated TypeScript catalog (`src/warnings/catalog.ts`), runs the exported model through a lazily-required native runtime, stores findings in a new `warning_lights` table, shows them on the vehicle screen in both arms, and schedules reminders in `src/notify`.

**Tech Stack:** Python 3.10, PaddlePaddle + PaddleDetection (PP-PicoDet), albumentations, cairosvg, imagehash, pytest; paddle2onnx; Expo 57 / React Native 0.86, expo-sqlite, expo-image-picker (already in the app), expo-notifications, jest + better-sqlite3; on-device runtime chosen in Task 7 (`onnxruntime-react-native` or a Core ML Expo module).

**Spec:** `docs/superpowers/specs/2026-11-10-warning-light-reader-design.md` (read it first; it carries the why). Decision entry: `docs/DECISIONS.md` → "Warning light reader".

## Global Constraints

- Ships to **both** `app_design` arms identically: same entry, same screens' behaviour, same events. **No change** to onboarding, the paywall, Today, Upcoming, the widget, the garage card, or `src/notify/collect.ts`'s `upcomingDueDates`/`nextDueDate` (the onboarding preview and garage card read them).
- No home-screen quick action (`src/quickactions/index.ts` stays at two rows).
- Photos never leave the iPhone. No network call in the reader. Photos stored as file names under the app's documents directory (pattern: `src/documents/photos.ts`).
- Native modules are required lazily and the feature degrades to the picker when absent (an OTA must never crash an older binary).
- Detector: **PP-PicoDet** (Apache 2.0). No Ultralytics/AGPL code or weights anywhere.
- Severity levels: `stop` (red, To-do due today), `soon` (amber, due +7 days), `info` (no To-do). Check engine: flashing or "not sure" → `stop`; steady → `soon`.
- Reminders default **on** for `stop` and `soon`. Cadence: `stop` → next morning 09:00 local, then every 2 days; `soon` → due date 09:00, then weekly. Stop on resolve or switch off. At most **8** of the 60 scheduled slots (`MAX_SCHEDULED`), scheduled before documents and services.
- Camera path goes live only if the acceptance gate passes on the held-out real set: **≥ 90% red-symbol recall and zero red → non-red labels**. Otherwise `WARNING_CAMERA = false` and 1.3.2 ships picker-only.
- Training/test data from online sources only; every image has source, licence and attribution in `manifest.csv`; CC BY attributions shown in the app.
- Colour augmentation: hue shift capped at **±5°**; no grayscale, no channel swaps; horizontal flip only for classes marked `flip_safe`.
- Strings in all 18 catalogs under `src/i18n/catalog`. User-facing wording says "how soon to see a mechanic", never "safe to drive" / "you're fine".
- Untrusted downloads live in `ml/warning-lights/raw/` (git-ignored) and are only read by scripts run with `python -I`.
- No OTA publish, no App Store submission, no store-copy change without the user's explicit go.

## Review Focus

1. **A photo with no dashboard or no lit symbol** → the result screen says "Didn't recognise that" and shows the picker, never an empty list or a "nothing wrong" message. Test in Task 11.
2. **The same light scanned twice for the same car** → one open To-do item, refreshed (newest photo, more urgent severity wins, earliest due date kept), not two. Test in Task 9.
3. **A car is deleted** → its open warning items disappear from lists and their reminders are not scheduled. Test in Task 9 and Task 13.
4. **Camera permission denied** → library and "Pick from a list" still work; no crash, no dead end. Test in Task 11.
5. **Notifications not granted / reminder switched off after scheduling** → the switch state is saved, `rescheduleAll()` drops that item's reminders, nothing throws. Test in Task 13.

---

## Part A — Model and data (`ml/warning-lights/`)

Setup shared by Part A (fold into Task 1): `ml/warning-lights/requirements.txt` pinning `paddlepaddle-gpu` to a version whose wheel supports the local **GTX 1080 (sm_61, 8 GB)** — verify with `python -c "import paddle; paddle.utils.run_check()"` before pinning; PaddleDetection as a pinned git tag; `albumentations`, `cairosvg`, `imagehash`, `pillow`, `pyyaml`, `requests`, `pytest`, `paddle2onnx`, `onnxruntime`. A venv at `ml/warning-lights/.venv` (git-ignored with `raw/`, `data/`, `runs/`). Machine has 7 GB RAM: dataloader workers ≤ 4. One entry point `ml/warning-lights/run.py <step>` with steps `catalog | intake | synth | testset | train | eval | export`, all reading `config.yaml` and a global `seed`.

### Task 1: Symbol catalog and severity content

**Files:**
- Create: `ml/warning-lights/classes.yaml`, `ml/warning-lights/wl/catalog.py`, `ml/warning-lights/run.py`, `ml/warning-lights/config.yaml`, `ml/warning-lights/requirements.txt`, `ml/warning-lights/README.md`, `ml/warning-lights/.gitignore`
- Create (generated, committed): `src/warnings/catalog.ts`
- Test: `ml/warning-lights/tests/test_catalog.py`, `tests/warnings-catalog.test.ts`

**Interfaces:**
- Produces: `classes.yaml` entries `{id, names_seen: [str], severity: stop|soon|info, colours: [red|amber|green|blue|white], colour_decides: bool, flashing_question: bool, flip_safe: bool, todo: bool, sources: [{make, manual, page}]}` plus per-locale-free English copy keys (copy lives in i18n, Task 14). Python `load_catalog(path) -> list[Symbol]`, `class_index(catalog) -> dict[str, int]` (stable order = file order). Generated TS: `export const SYMBOLS: readonly SymbolDef[]` with `SymbolDef = { id: string; severity: Severity; colours: LitColour[]; colourDecides: boolean; flashingQuestion: boolean; todo: boolean }`, `export type Severity = "stop" | "soon" | "info"`, `export type LitColour = "red" | "amber" | "green" | "blue" | "white"`.

- [ ] **Step 1: Write failing tests**

`test_catalog.py`: `test_ids_unique`, `test_every_symbol_has_two_sources_from_different_makes`, `test_check_engine_asks_flashing` (`check_engine.flashing_question is True`, `severity == "soon"`), `test_stop_symbols_include` (`{"oil_pressure","coolant_temp","brake_system","charging"} <= {s.id for s in stop}`), `test_info_symbols_never_todo`, `test_colour_decides_has_two_colours`, `test_generated_ts_matches_yaml` (re-generate to a temp file, byte-equal to `src/warnings/catalog.ts`).
`warnings-catalog.test.ts`: `SYMBOLS.length` between 35 and 45; every `id` matches `/^[a-z0-9_]+$/`.

- [ ] **Step 2: Run, expect FAIL** — `cd ml/warning-lights && .venv/bin/pytest tests/test_catalog.py -q` and `npx jest tests/warnings-catalog.test.ts`.

- [ ] **Step 3: Write `classes.yaml`** (~40 symbols from the spec's list). Severity per the spec table; where two manuals disagree, the more urgent level wins. Record each manual (make, title, page) in `sources`. `colour_decides: true` for symbols that some makes show in amber and others in red (brake system, at minimum).

- [ ] **Step 4: Implement `load_catalog`, `class_index`, and `run.py catalog`** which writes `src/warnings/catalog.ts` (header comment: generated, do not edit).

- [ ] **Step 5: Run both tests, expect PASS.**

- [ ] **Step 6: Commit** — `feat(ml): warning light symbol catalog with sourced severities`

### Task 2: Real-data intake

**Files:**
- Create: `ml/warning-lights/wl/intake.py`, `ml/warning-lights/wl/dedupe.py`, `ml/warning-lights/wl/manifest.py`, `ml/warning-lights/wl/contact.py`, `ml/warning-lights/sources.yaml`
- Test: `ml/warning-lights/tests/test_intake.py`, `tests/fixtures/` under `ml/warning-lights/tests/fixtures/`

**Interfaces:**
- Consumes: `load_catalog`, `class_index` (Task 1).
- Produces: `sources.yaml` entries `{name, url, licence, attribution, role: train|test}`; `intake(source) -> list[Sample]` with `Sample = {image_path, boxes: [(cls_id, x, y, w, h) normalised], source, licence, attribution}`; `remap(name: str, catalog) -> str | None`; `phash_groups(paths, max_distance=6) -> list[list[str]]`; `write_manifest(samples, split, path)`; `contact_sheet(samples, n=200, out)`. Dataset written to `data/vN/{images,labels}/{train,val,test}` in COCO JSON (PaddleDetection's format).

- [ ] **Step 1: Failing tests** — `test_remap_known_aliases` (`remap("Check Engine")=="check_engine"`, `remap("SRS-Airbag")=="airbag"`, `remap("Anti Lock Braking System")=="abs"`), `test_remap_unknown_returns_none`, `test_unknown_class_box_dropped_not_relabelled`, `test_phash_groups_near_duplicates` (fixture: an image and its 90%-JPEG copy grouped; an unrelated image not), `test_test_split_wins_dedupe` (duplicate across train/test → removed from train), `test_manifest_has_licence_and_attribution_for_every_row`, `test_rejects_nc_nd_licences` (`CC BY-NC`, `CC BY-ND` → `ValueError`).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.** Roboflow export via its public download API in COCO format (key read from `ROBOFLOW_API_KEY` or else `~/.config/roboflow/api_key` (stored 11-10, mode 600); never printed, never committed). `sources.yaml` starts with: train = "Car Dashboard Icons" (start-yxp7s), "Car Dashboard Icons" (ts-rek4f), "teletale", "Car Dashboard Icons 2"; test = "Dashboard icons" (shourya-chambial-axqy0), "warning light" (embeddedfinalproject). Before adding each, open its page and record the licence shown; only CC BY 4.0 / CC BY-SA / CC0 / public domain accepted. Val = 10% of train, split by source image group, seeded.
- [ ] **Step 4: Run, expect PASS.** Then `python -I run.py intake`; open the contact sheets in `runs/intake/`; any source with > 5% bad boxes is marked `role: drop` in `sources.yaml` with the reason.
- [ ] **Step 5: Commit** (code, `sources.yaml`, tests; not `raw/`/`data/`) — `feat(ml): real-data intake, class remap, dedupe, manifest`

### Task 3: Synthetic compositor

**Files:**
- Create: `ml/warning-lights/wl/symbols.py` (SVG render + variants), `ml/warning-lights/wl/lit.py` (lit look), `ml/warning-lights/wl/backgrounds.py` (photo + procedural clusters), `ml/warning-lights/wl/compose.py` (placement, negatives, occluders), `ml/warning-lights/art/` (SVGs, `ART_LICENCES.csv`)
- Test: `ml/warning-lights/tests/test_compose.py`

**Interfaces:**
- Consumes: catalog (Task 1); `Sample`, `write_manifest` (Task 2).
- Produces: `render_symbol(symbol_id, variant, size_px) -> RGBA`; `light(rgba, colour, glow_radius, core_clip) -> RGBA`; `compose(rng, catalog, n_symbols: int) -> Sample` (image + boxes); `run.py synth --count N`.

Rules from the spec (each pinned by a test):
- 2–4 style variants per class (outline weight, filled vs outline).
- Colour drawn only from that class's `colours`; additive glow; core pushed toward white (`core_clip` 0.6–0.95); slight colour fringe.
- 1–8 symbols per image, laid in rows/strips, symbol width 2–12% of image width.
- Hard negatives: unlit grey "ghost" symbols (not labelled) and look-alikes (gear letters P R N D, turn arrows, menu icons, mirrored reflections of lit symbols) — never labelled.
- Occluders (wheel-rim arcs, spokes, hands, glare streaks) cover 0–30% of a symbol; a box whose symbol stays < 60% visible is **dropped**.
- Backgrounds: freely licensed cluster photos listed in `art/ART_LICENCES.csv`, and procedural clusters (dials, needles, numerals, LCD panels), day and night. **No AI-generated dashboards.**

- [ ] **Step 1: Failing tests** — `test_colour_only_from_class` (compose 200 seeded images; sample each box's dominant hue; within ±10° of an allowed colour), `test_box_count_1_to_8`, `test_box_width_2_to_12_percent`, `test_ghosts_and_lookalikes_unlabelled` (compose with `force_negatives=True`; boxes == lit symbols only), `test_occluded_below_60_dropped` (forced occluder covering 50% → box kept; 45% visible → dropped), `test_boxes_inside_frame`, `test_seed_reproducible` (same seed → identical bytes).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement**, symbols from Commons "Category:Dashboard icons" where the file licence allows (record in `ART_LICENCES.csv`), else redrawn ISO 2575 shapes.
- [ ] **Step 4: Run, expect PASS.** `python -I run.py synth --count 500` and eyeball `runs/synth/contact.jpg`.
- [ ] **Step 5: Commit** — `feat(ml): synthetic dashboard compositor with lit look, negatives, occluders`

### Task 4: Camera-realism augmentation

**Files:**
- Create: `ml/warning-lights/wl/augment.py`, `ml/warning-lights/configs/picodet_wl.yml` (PaddleDetection config; online mosaic/mixup + colour distort)
- Test: `ml/warning-lights/tests/test_augment.py`

**Interfaces:**
- Consumes: catalog `flip_safe`; `Sample`.
- Produces: `build_pipeline(cfg) -> albumentations.Compose` (bbox-aware, `min_visibility=0.6`); `augment(sample, pipeline, rng) -> Sample`; `run.py synth` and `run.py intake` apply it offline to train only (never val/test).

Ranges (defaults in `config.yaml`, builder may tune within the rule):
- Geometry: perspective up to ~35° equivalent, rotation ±15°, scale jitter 0.6–1.4, crop keeping ≥ 60% of each box, letterbox to model input.
- Optics: motion blur, defocus, lens distortion, vignette, chromatic aberration.
- Light: exposure ±1.5 EV, contrast, gamma, white-balance shift, windshield-glare overlay, sun streaks.
- Sensor/file: low-light noise scaled by darkness, JPEG 40–95, down-then-up scale, LCD moiré.
- Colour protected: hue ±5° max, mild saturation, no grayscale/ToGray/ChannelShuffle.
- Flip: horizontal flip applied per image only when **every** box's class is `flip_safe`.
- PaddleDetection online: mosaic, mixup at low rate, `RandomDistort` hue range set to the same ±5°.

- [ ] **Step 1: Failing tests** — `test_hue_shift_capped` (pure red patch through 500 pipeline draws: hue stays within ±5° of red), `test_no_grayscale_or_channel_shuffle_in_pipeline` (inspect transforms), `test_flip_only_when_all_flip_safe` (sample with a non-flip-safe box never flipped across 500 seeded draws), `test_boxes_below_60_visible_dropped`, `test_val_and_test_untouched` (`run.py` on a fixture dataset leaves val/test file hashes unchanged), `test_paddle_config_hue_cap` (parse `picodet_wl.yml`; `RandomDistort` hue range ≤ 5).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run, expect PASS**; eyeball 50 augmented samples in `runs/augment/contact.jpg`.
- [ ] **Step 5: Commit** — `feat(ml): camera-realism augmentation with protected colour`

### Task 5: Held-out real test set (online sources)

**Files:**
- Create: `ml/warning-lights/wl/harvest.py` (Commons + Flickr search by licence), `ml/warning-lights/wl/label.py` (export to/import from labelme JSON), `ml/warning-lights/testset/` (labels + `manifest.csv` committed; images git-ignored, re-fetchable from URLs in the manifest)
- Test: `ml/warning-lights/tests/test_testset.py`

**Interfaces:**
- Consumes: dedupe/manifest (Task 2), catalog.
- Produces: `harvest(query, licences=("cc0","by","by-sa")) -> list[Candidate{url, licence, author, title}]`; `testset_stats(path) -> {photos, makes, red_instances, per_class}`; the test split in `data/vN/test`.

- [ ] **Step 1: Failing tests** — `test_harvest_filters_licence` (mocked API response with NC/ND items → filtered out), `test_no_train_test_phash_leak` (every test image's phash distance > 6 from every train image), `test_stats_counts_red` (fixture labels → expected counts), `test_manifest_rows_have_url_author_licence`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement**, then harvest: queries like "instrument cluster warning lights", "dashboard bulb check", "check engine light dashboard", per make; Commons categories of car interiors/instrument clusters. Label by hand in labelme (builder's labels; Claude does this). Combine with the test-role Roboflow projects. Target ~150 photos, 15+ makes, ≥ 40 red instances.
- [ ] **Step 4: Run, expect PASS.** Write `testset_stats` output to `ml/warning-lights/RESULTS.md` under "Test set". If red instances < 40, write the shortfall there plainly; the bar is not lowered.
- [ ] **Step 5: Commit** — `feat(ml): held-out real test set from free-licence photos`

### Task 6: Train, evaluate, acceptance gate

**Files:**
- Create: `ml/warning-lights/wl/train.py`, `ml/warning-lights/wl/evaluate.py`, `ml/warning-lights/RESULTS.md` (append)
- Test: `ml/warning-lights/tests/test_evaluate.py`

**Interfaces:**
- Consumes: datasets (Tasks 2–5), `configs/picodet_wl.yml`.
- Produces: `evaluate(preds, gts, catalog, iou=0.5) -> {map50, red_recall, red_to_nonred: int, per_class, confusion}`; `thresholds(preds, gts, catalog) -> dict[str, float]` (per class; for red classes the lowest threshold with zero red → non-red on val); `gate(metrics) -> bool` = `red_recall >= 0.90 and red_to_nonred == 0`; `run.py eval` exits 0 on pass, 1 on fail; best weights at `runs/best/`.

- [ ] **Step 1: Failing tests** — `test_red_recall` (3 red GTs, 2 matched → 0.667), `test_red_to_nonred_counts_mislabel` (red GT matched by an amber-class box → 1), `test_gate_pass_and_fail` (0.90/0 → True; 0.95/1 → False; 0.89/0 → False), `test_thresholds_red_no_confusion`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.** **Training runs on vast.ai (user's call, 11-10)**, not the local GTX 1080. CLI `vastai` (miniforge), key already at `~/.config/vastai/vast_api_key` (never in the repo or logs). Account credit was **$1.61** on 11-10: keep the whole of Task 6 under ~$1.50, or stop and ask the user to top up.
  - **Rank by full cost, not the GPU's hourly price (user's call):** some hosts list a cheap GPU and charge a lot for bandwidth or disk. Search with `vastai search offers 'reliability>0.98 num_gpus=1 gpu_ram>=12 inet_down>=200 disk_space>=60 cuda_vers>=11.8 verified=true rentable=true cpu_cores_effective>=8 cpu_ram>=30 storage_cost<=0.4 inet_down_cost<=0.005 inet_up_cost<=0.01' -o 'dph_total' --raw`, then for each offer estimate `total = dph_base*H + storage_cost/730*disk_GB*H + inet_down_cost*GB_in + inet_up_cost*GB_out` (H ≈ 8, disk 60, in ≈ 20 GB incl. docker image + data, out ≈ 3 GB) and pick the best `dlperf / total`, excluding hosts in mainland China (pip/GitHub/Paddle downloads). On 11-10 that was offer `35125838` (RTX 4070 12 GB, UK, $0.093/h, storage $0.20/GB/mo, $0.0026/GB in, $0.0039/GB out, rel 0.995, 16 cores; ≈ $0.94 for 8 h all-in); backups `54650683` (RTX 4070, Nevada, ≈ $1.07) and `45498590` (RTX 4070, Alberta, ≈ $1.15). Offers change; re-run the search and the estimate, and print the estimate before renting.
  - Image: an official PaddlePaddle GPU docker image matching the offer's CUDA (`cuda_max_good`). Disk 60 GB.
  - Flow: `rsync` `data/vN/` + `ml/warning-lights/` up; train all three runs back to back in one `tmux` session; `rsync` `runs/` (weights, logs, plots) back; **`vastai destroy instance <id>` immediately after** (stopped instances still bill storage). Log instance id, hours and cost in `RESULTS.md`.
  - Smoke test first: 1 epoch on 200 images, check GPU use (`nvidia-smi`) and throughput, extrapolate the full cost, then launch.
  - Model PP-PicoDet-S (start 320×320 input; builder may try 416). Three runs, same schedule, seed fixed: `real_only`, `real_synth`, `real_synth_aug`. Stage 2 for the winner: fine-tune on real-heavy data at 0.1× LR. Each run saves `confusion.png` and a contact sheet of the 20 worst misses.
- [ ] **Step 4: Run, expect PASS.** Run `run.py train` for the three runs, then `run.py eval`. Write the three-row table (mAP@0.5, red recall, red → non-red) and the gate result to `RESULTS.md`. If `real_synth*` is worse than `real_only`, ablate augmentations one family at a time and record which hurt.
- [ ] **Step 5: Commit** (code + `RESULTS.md`, not weights) — `feat(ml): PicoDet training, evaluation and acceptance gate`

### Task 7: Export and on-device runtime spike

**Files:**
- Create: `ml/warning-lights/wl/export.py`; `assets/models/warning-lights.onnx` (or `.mlpackage`, per decision); `src/warnings/model.json`
- Modify: `package.json` (+ runtime dep), `app.json` (plugin if needed)
- Test: `ml/warning-lights/tests/test_export.py`

**Interfaces:**
- Produces: `src/warnings/model.json` = `{ "input": 320, "classes": ["<id>", ...], "thresholds": {"<id>": 0.0}, "nms_iou": 0.5, "version": "wl-1" }` (class order = `class_index`); the model file; the runtime decision recorded in `RESULTS.md` and the spec's "Model" section.

- [ ] **Step 1: Failing test** — `test_onnx_matches_paddle` (10 test images: ONNX vs Paddle boxes IoU > 0.95, scores within 0.02), `test_model_json_classes_match_catalog`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Export** via `paddle2onnx` (fold NMS out; the app does NMS in JS, Task 10).
- [ ] **Step 4: Spike on a real iPhone (dev client build)** with each candidate: `onnxruntime-react-native` vs Core ML (converted with `coremltools`, run through a minimal local Expo module). Measure median inference time over 20 runs and the IPA size delta. Pick the first that meets **< 150 ms on an iPhone 12-class phone** and **< 10 MB added**; tie → fewer native moving parts. Throwaway spike code is deleted; only the chosen dep stays.
- [ ] **Step 5: Run test, expect PASS.** Commit — `feat(ml): export warning-light model; <runtime> chosen on device`

---

## Part B — App

### Task 8: Severity and due-date logic

**Files:**
- Create: `src/warnings/index.ts`
- Test: `tests/warnings.test.ts`

**Interfaces:**
- Consumes: `SYMBOLS`, `Severity`, `LitColour` (Task 1).
- Produces:
  - `symbolDef(id: string): SymbolDef | undefined`
  - `type Answers = { flashing?: "yes" | "no" | "unsure"; colour?: LitColour }`
  - `severityFor(id: string, answers: Answers): Severity` — check engine: `yes|unsure → "stop"`, `no → "soon"`, unanswered → `"stop"`; `colourDecides` symbols: `red → "stop"`, `amber → "soon"`, unanswered → the more urgent of the two; otherwise catalog severity.
  - `needsTodo(id: string, severity: Severity): boolean` — `severity !== "info" && symbolDef(id).todo`
  - `dueAtFor(severity: Severity, foundAt: Date): string | undefined` — `stop` → end of the local found day (23:59), `soon` → +7 days local 09:00, `info` → undefined.
  - `sortByUrgency<T extends { severity: Severity }>(items: T[]): T[]` (stop, soon, info; stable).

- [ ] **Step 1: Failing tests** with those exact cases (check engine × 4 answers; brake red/amber/unanswered; low fuel `soon` but `needsTodo` false; seat belt info; due dates for a found time of 2026-11-10 15:00 local → stop `2026-11-10T23:59` local, soon `2026-11-17T09:00` local; sort stability).
- [ ] **Step 2: `npx jest tests/warnings.test.ts`, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit** — `feat(warnings): severity, To-do and due-date rules`

### Task 9: Storage

**Files:**
- Modify: `src/db/schema.ts` (migration 13)
- Create: `src/db/warnings.ts`
- Test: `tests/warnings-db.test.ts` (better-sqlite3 mock pattern from `tests/documents.test.ts`), extend `tests/migrations.test.ts`

**Interfaces:**
- Consumes: `dataChanged`, `newId`, `row/rows`, `getDb`; `dueAtFor`, `severityFor` (Task 8).
- Produces:
  - Migration 13: `CREATE TABLE IF NOT EXISTS warning_lights (id TEXT PRIMARY KEY NOT NULL, vehicle_id TEXT NOT NULL, symbol TEXT NOT NULL, severity TEXT NOT NULL, flashing TEXT, colour TEXT, photo TEXT, found_at TEXT NOT NULL, due_at TEXT, remind INTEGER NOT NULL DEFAULT 1, resolved_at TEXT, resolved_how TEXT, created_at TEXT NOT NULL); CREATE INDEX IF NOT EXISTS idx_warning_lights_vehicle ON warning_lights (vehicle_id, resolved_at);`
  - `type WarningLight` (row shape above; `remind: 0 | 1`)
  - `recordWarning(vehicleId: string, input: { symbol: string; severity: Severity; flashing?: string; colour?: LitColour; photo?: string; remind: boolean }, now?: Date): WarningLight` — upserts on (vehicle, symbol, open): newer photo, more urgent severity, earliest `due_at`.
  - `openWarnings(vehicleId: string): WarningLight[]` (urgency order, live vehicles only)
  - `allOpenWarningsWithReminders(): (WarningLight & { vehicle_name: string })[]` (excludes deleted vehicles, `remind = 0`, resolved)
  - `setRemind(id: string, remind: boolean): void`
  - `resolveWarning(id: string, how: "fixed" | "service_logged", now?: Date): void`
  - All writes call `dataChanged()`.

- [ ] **Step 1: Failing tests** — `migration 13 creates warning_lights`, `record then list`, **`same symbol twice → one open item, severity escalates, earliest due kept, newest photo`** (Review Focus 2), `resolved item not listed and a new scan opens a fresh one`, **`deleted vehicle → not in openWarnings nor allOpenWarningsWithReminders`** (Review Focus 3), `setRemind(false) excludes from reminders`, `info severity can be stored but never has due_at`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run, expect PASS** (plus `npx jest tests/migrations.test.ts`).
- [ ] **Step 5: Commit** — `feat(warnings): warning_lights table and queries`

### Task 10: Detector wrapper

**Files:**
- Create: `src/warnings/detect.ts`, `src/warnings/postprocess.ts`, `src/warnings/flag.ts`
- Test: `tests/warnings-detect.test.ts`

**Interfaces:**
- Consumes: `src/warnings/model.json`, model asset, runtime (Task 7).
- Produces:
  - `export const WARNING_CAMERA: boolean` in `flag.ts` (`true` only if Task 6 gate passed; set in Task 15).
  - `canDetect(): boolean` — flag on and native runtime loadable (lazy `require` in try/catch, like `src/documents/photos.ts`).
  - `type Detection = { symbol: string; score: number; box: [number, number, number, number] }` (normalised x, y, w, h)
  - `detect(photoUri: string): Promise<{ status: "found"; detections: Detection[] } | { status: "unsure" } | { status: "unavailable" }>`
  - `postprocess(raw: { boxes: Float32Array; scores: Float32Array; classes: Int32Array }, meta: ModelMeta): Detection[]` — per-class thresholds from `model.json`, class-wise NMS at `nms_iou`, unknown class index dropped.
  - `unsure` when no detection passes threshold.

- [ ] **Step 1: Failing tests** (postprocess on hand-built tensors) — below-threshold dropped, overlapping same-class boxes merged, overlapping different-class boxes kept, out-of-range class index dropped, empty → `detect` resolves `unsure` (runtime mocked), runtime missing → `canDetect() === false` and `detect` resolves `unavailable`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** (image resize/letterbox to `input` via the chosen runtime's preprocessing or `expo-image-manipulator` if already present; do not add a second image lib if the runtime handles it).
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit** — `feat(warnings): on-device detector wrapper with lazy runtime`

### Task 11: Reader screens

**Files:**
- Create: `app/vehicle/[id]/warning.tsx` (capture → result), `app/vehicle/[id]/warning-pick.tsx` (symbol grid), `src/warnings/ResultCard.tsx`, `src/warnings/photos.ts` (store photo under `Paths.document/warnings/`, reuse the picker pattern from `src/documents/photos.ts`), `src/warnings/art/` (symbol images for the grid and cards, rendered from Task 3's SVGs)
- Modify: `src/routes.ts` (two hrefs: `warningHref(vehicleId)`, `warningPickHref(vehicleId)`)
- Test: `tests/warning-screens.test.tsx` (use `tests/screen.ts` helpers: press by printed text)

**Interfaces:**
- Consumes: `detect`, `canDetect` (Task 10); `severityFor`, `needsTodo`, `sortByUrgency` (Task 8); `recordWarning` (Task 9); `track` from `src/analytics`.
- Produces: screens; `ResultCard({ symbol, severity, crop?, answers, onAnswer, addToTodo, remind, onToggleTodo, onToggleRemind })`.

Behaviour:
- Capture screen: "Take a photo", "Choose a photo", "Pick from a list"; the tip line "Ignition on, lights showing, hold steady." When `canDetect()` is false only "Pick from a list" shows.
- Result: one card per detection, most urgent first: crop, name, meaning, severity chip, action line. Check engine card shows "Is it flashing?" (Yes / No / Not sure); `colourDecides` cards show "What colour is it?". Severity updates live from the answer.
- Cards with `needsTodo` show "Add to To-do" (pre-ticked) and **Remind me** (on). Info cards show neither.
- "Done" saves ticked cards via `recordWarning` and returns to the vehicle screen.
- `unsure` → "Didn't recognise that one" + the symbol grid inline.

- [ ] **Step 1: Failing tests** — renders capture options; `canDetect=false` → only picker; detection of `check_engine` shows the flashing question and pressing "Yes" shows the stop chip; **`unsure` result → "Didn't recognise" text and the grid is shown** (Review Focus 1); **camera permission denied → still on capture screen with "Choose a photo" and "Pick from a list" usable** (Review Focus 4); info symbol shows no "Add to To-do"; pressing "Done" calls `recordWarning` once per ticked card with `remind` from the switch; picking from the grid leads to the same card.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement**, styled with the existing tokens (`src/design/tokens`) so it reads right in both arms; no arm-specific behaviour.
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit** — `feat(warnings): reader capture, result and picker screens`

### Task 12: Vehicle-screen entry and open items (both arms)

**Files:**
- Create: `src/warnings/WarningSection.tsx`
- Modify: `app/vehicle/[id].tsx` (classic: entry row next to `RecallsSection`; open items as `ListRow`s at the top of the `vehicle.due` list, rendered even when `due` is empty), `src/redesign/VehicleScreen.tsx` (To-do pane: open items above due services; entry row next to `RecallsSection`)
- Test: `tests/warning-section.test.tsx`; existing `tests/redesign-vehicle.test.tsx`, `tests/garage-card.test.tsx`, `tests/redesign-home.test.tsx`, `tests/widget-snapshot.test.ts` must pass unchanged

**Interfaces:**
- Consumes: `openWarnings`, `resolveWarning`, `setRemind` (Task 9); `warningHref` (Task 11).
- Produces: `WarningEntry({ vehicleId })` (the "Dashboard light?" row), `WarningItems({ vehicleId })` (open items; row press opens a small sheet with the card, Remind switch and "Mark fixed").

- [ ] **Step 1: Failing tests** — classic and redesign vehicle screens both show "Dashboard light?"; an open `stop` item appears in both (classic at the top of Due, redesign in To-do) with the stop badge; "Mark fixed" removes it; toggling Remind calls `setRemind`; **no change to Today, the garage card or widget output** (run the existing suites).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.** Logging a service offers to resolve a matching open item: mapping `{ brake_system: ["brakes"], abs: ["brakes"], oil_pressure: ["oil_change"], engine_oil_level: ["oil_change"], tpms: ["tire_rotation","tires"], service_due: ["*"] }` (builder extends using the app's service type ids in `src/schedule/names.ts`); a confirm prompt, never silent.
- [ ] **Step 4: Run, expect PASS** (`npx jest` full suite).
- [ ] **Step 5: Commit** — `feat(warnings): vehicle-screen entry and open items in both arms`

### Task 13: Reminders

**Files:**
- Modify: `src/notify/collect.ts` (add `collectWarningAlerts`), `src/notify/index.ts` (`rebuild`: schedule warnings first, before documents), `src/notify/select.ts` (`kind: "warning"` in `NotificationData`), `src/routes.ts` if a deep link is needed (the vehicle screen)
- Create: `src/notify/warnings.ts` (pure cadence)
- Test: `tests/warning-reminders.test.ts`, existing `tests/notify-reschedule.test.ts`, `tests/reminders.test.ts`, `tests/service-alerts.test.ts` pass

**Interfaces:**
- Consumes: `allOpenWarningsWithReminders` (Task 9).
- Produces: `warningAlertTimes(w: { severity: Severity; found_at: string; due_at?: string }, now: number, count = 3): string[]`; `collectWarningAlerts(now?: number): WarningAlert[]` capped at `MAX_WARNING_SLOTS = 8`; notification content keys `warnings.notify.title` / `warnings.notify.body`.

- [ ] **Step 1: Failing tests** — stop found 2026-11-10 15:00 → `2026-11-11 09:00`, `2026-11-13 09:00`, `2026-11-15 09:00` local; soon due 2026-11-17 → `2026-11-17 09:00`, `2026-11-24 09:00`, `2026-12-01 09:00`; past times dropped; across the 2026-11-01 US DST change 09:00 stays 09:00 local; 5 open items × 3 → 8 scheduled, soonest first; **resolved or `remind=0` or deleted-vehicle items → none** (Review Focus 3, 5); **`rebuild` with permission not granted schedules nothing and doesn't throw**; documents still get their slots (`documents` cap unchanged) and services fill the remainder.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.** Warnings go before documents in `rebuild`; subtract them from `room`.
- [ ] **Step 4: Run, expect PASS** (full `npx jest`).
- [ ] **Step 5: Commit** — `feat(notify): warning-light reminders, capped at 8 slots`

### Task 14: Strings, analytics, attribution

**Files:**
- Create: `src/i18n/catalog/en/warnings.ts` (all UI strings + per-symbol `warnings.symbol.<id>.name|meaning|action`)
- Modify: `src/i18n/catalog/en/index.ts`, the 17 other catalogs (`de, enAU, enCA, enGB, es, esMX, fr, frCA, it, ja, ko, nl, pl, ptBR, sv` + any others in `src/i18n/catalog`), Settings → About (attribution list for CC BY data and art, from `manifest.csv` + `ART_LICENCES.csv`, generated into `src/warnings/attributions.ts` by `run.py catalog`)
- Modify: screens from Tasks 11–13 to call `track`
- Test: `tests/i18n.test.ts` / `tests/localization-smoke.test.ts` (existing key-parity checks), `tests/warning-events.test.tsx`

Events (exact names and props): `warning_scan_started {source: "vehicle", input: "camera"|"library"|"picker"}`, `warning_scan_result {count, classes, max_severity, ms, fell_back}`, `warning_flashing_answered {answer}`, `warning_added_to_todo {symbol, severity, remind}`, `warning_remind_changed {symbol, remind}`, `warning_resolved {symbol, how}`. No photo, no location, no free text.

Copy rules: every symbol's meaning/action written from its two `sources`; `stop` actions start with "Pull over when it's safe" style wording and say "see a mechanic today"; `soon` say "within about a week"; check engine steady adds "Any auto parts store can read the code for free." Never "safe to drive", never "you're fine". English is signed off by Claude per the spec; translations follow the existing catalogs' tone (en-GB/AU "tyre").

- [ ] **Step 1: Failing tests** — key parity across all catalogs for `warnings.*`; every `SYMBOLS` id has name/meaning/action keys; banned phrases (`/safe to drive|you're fine/i`) absent in `en`; events fire with the exact props from Task 11 flows.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Write strings and wire events.**
- [ ] **Step 4: Run, expect PASS** (full `npx jest`, `npx tsc --noEmit`).
- [ ] **Step 5: Commit** — `feat(warnings): strings in 18 locales, events, data attributions`

### Task 15: Release prep (no submission)

**Files:**
- Modify: `app.json` (camera permission: "Wrenchy uses the camera only when you photograph a glovebox document or a dashboard light. Photos stay on this iPhone." + its 17 `InfoPlist.strings` translations if the project localises it), `src/warnings/flag.ts` (`WARNING_CAMERA` = Task 6 gate result), `docs/DECISIONS.md` (gate result, runtime, 1.3.2 contents), `docs/superpowers/specs/2026-08-26-funnel-comparability-register.md` (1.3.2 entry: new feature in both arms, new events, no funnel step changed), `~/wrenchyapp-site` privacy page (one line: dashboard photos are read on the iPhone and kept there; behind a flag like `CAR_PICTURES`, turned on only when 1.3.2 is live)
- Test: full `npx jest`, `npx tsc --noEmit`, `npm run ota` must report **not** OTA-safe (native change), a dev-client build on device: scan 5 real dashboard photos, check timing and results

- [ ] **Step 1: Make the changes above.**
- [ ] **Step 2: Run the full suite and type check; expect PASS.**
- [ ] **Step 3: Device check** on a dev client: camera, library, picker, To-do item in both arms (switch arm via the existing experiment override), reminder appears in pending notifications, Mark fixed clears it.
- [ ] **Step 4: Commit** — `chore(release): warning light reader ready for 1.3.2`
- [ ] **Step 5: Stop and report to the user** (gate result, runtime, size, timing). Building/submitting 1.3.2 waits for their go.
