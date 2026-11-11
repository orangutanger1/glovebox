# Warning-light detector — results

## Test set

Held-out real test set (Task 5), built by `run.py testset` from `testset/` (labels + manifest committed;
images re-fetchable with `run.py testset --fetch`). Numbers from `runs/testset/stats.json`, 2026-11-10.

| | |
|---|---|
| Photos | **109** (Commons 46, Openverse/Flickr+Wikimedia 20, Roboflow test split 43) |
| Makes identified | **27** (58 photos have no identifiable make, incl. all 43 Roboflow) |
| Boxes (lit symbols) | 263, plus 165 ignore regions |
| **Red instances (gate)** | **85** (bar: ≥ 40 — met) |
| Red instances in harvested photos only | 69 (Commons 49, Openverse 20); Roboflow 16 |
| Photos with ≥ 1 red symbol | 54 |
| Boxes observed lit red (any class) | 136 |

Red instances by class: brake_system 30, charging 23, oil_pressure 16, tpms 8, coolant_temp 3,
power_steering 3, master_warning 2. (fuel_water: 0.)

All boxes by class: brake_system 32, check_engine 25, seat_belt 29, charging 23, oil_pressure 16, abs 15,
parking_brake 13, door_open 13, airbag 11, low_fuel 11, turn_signal 9, power_steering 8, tpms 8,
high_beam 5, low_beam 5, lane_assist 4, coolant_temp 3, master_warning 3, traction_fault 3,
immobiliser 3, fog_front 3, fog_rear 3, cruise 3, frost_warning 3, washer_fluid 3, glow_plug 2,
traction_off 2, trunk_open 2, service_wrench 1, auto_high_beam 1, hood_open 1.
Classes with no test instance: fuel_water, dpf, adblue_def, oil_level, forward_collision_off,
eco_mode, hill_descent, auto_start_stop, passenger_airbag_off.

Licences (manifest rows): CC BY 4.0 46 (Roboflow), CC BY 2.0 16, CC BY-SA 3.0 14, CC BY-SA 4.0 12,
CC BY-SA 2.0 11, Public Domain 5, CC0 3, CC BY 3.0 2. No NC/ND (rejected in code).

How "red" is counted for the gate: class severity `stop` (oil_pressure, coolant_temp, charging,
fuel_water, tpms, and brake_system/power_steering/master_warning), except that for the three
`colour_decides` classes only a lamp observed lit red counts. So an amber brake (!) or an amber
master-warning triangle is non-red, and tpms counts as red even though tyre-pressure lamps are amber.
check_engine is `soon` severity: a flashing check-engine light still counts as **non-red** here (a
still photo cannot show flashing).

Shortfalls and caveats, stated plainly:
- **Photos: 109 against a ~150 target.** Harvested real photos are 66; the rest are the Roboflow test
  split. Openverse yielded about one usable photo per 30-image contact sheet after title filtering;
  triage stopped after 5 of 12 sheets. 4 Openverse photos turned out to be Commons mirrors of photos
  already labelled and were dropped (same photo, 0 phash bits).
- **Roboflow test images are mostly icon graphics on black, not dashboard photos.** Task 6 should
  report recall on harvested photos (69 red) as well as on the whole set.
- Ignore regions (165) are don't-care in eval: text-only lamps (BRAKE, ABS, CHECK ENGINE), lamps
  outside the 40 classes, unreadable or cut-off lamps, and display/gauge icons.
- Blown-out lamps with a red halo and a white/yellow core are recorded as red.
- Leak rule (> 6 phash bits from every train/val and v1-aug image, test wins): 1 near-duplicate pair
  found, removing `autocare_000043.jpg` from v1 train and its v1-aug copy. Current run: 0 pairs.

## Training runs (Task 6), 2026-11-11

vast.ai instance `60169242` (RTX 3080 Ti, $0.140/h all-in), PP-PicoDet-S, input 416, seed fixed, 36 epochs per
stage-1 run; stage 2 = 10 epochs from `real_synth` at 0.1x LR on the real-heavy mix. Wall time: real_only 54 min,
real_synth 3.6 h, real_synth_aug 3.6 h, stage2 42 min. Instance up ~12.7 h (incl. setup, smoke and idle) ≈ $1.8.

| run | val mAP@0.5 | test mAP@0.5 | red recall (full) | red recall (harvested) | red → non-red | gate |
|---|---|---|---|---|---|---|
| real_only | 0.595 | 0.099 | 0.247 (21/85) | 0.217 (15/69) | 8 | fail |
| real_synth | 0.636 | 0.369 | 0.565 (48/85) | 0.580 (40/69) | 8 | fail |
| real_synth_aug | 0.600 | 0.419 | 0.471 (40/85) | 0.507 (35/69) | 6 | fail |
| stage2 | 0.635 | 0.381 | 0.553 (47/85) | 0.594 (41/69) | 11 | fail |

**Acceptance gate: FAIL** (needs red recall ≥ 0.90 and zero red → non-red). `run.py eval` picked `stage2` for
`runs/best/`. Synthetic data is the big win (test mAP 0.10 → 0.37; real-only does not transfer from val to the
held-out photos). Camera-realism augmentation raised test mAP but lowered red recall. Stage 2 did not help and
added red → non-red confusions. The gap to 0.90 is far beyond what more epochs close.
