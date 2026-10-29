# Retention and conversion model (2026-10-28)

Conclusions live in `docs/DECISIONS.md` ("Retention and conversion model"). This folder holds
the data and the code that produced them. Re-run it all at ~200 buyers or ~3,000 paywall
viewers.

Findings page: https://claude.ai/artifact/3nrSoj6HM8FXimU8w3uRRK (built by `scripts/report.py`).

## What it means (2026-10-28)

The data can't yet say much about who buys or who stays. That is a sample-size limit, not a
broken app.

- **Onboarding answers don't predict buyers.** Nothing said or done before the paywall (car
  age, worries, source and the rest) tells us whether someone taps buy. Nothing to personalise on yet.
- **The funnel is stable, and the exit offer is the weak spot.** About half of main-paywall
  viewers land on the $29.99 offer; about 1 in 100 of them pays. Same in every period since
  September, through two headline changes and the monthly-plan test.
- **Cancellations are mostly next-day** (24–36 h after buying). Getting buyers back into the
  app in that window didn't appear to stop it; the likely cause is outside the app (seeing the
  charge, second thoughts), which the logs can't confirm.
- **Retention can't be modelled yet:** 49 buyers is too few.

## What's next

| When | What |
|---|---|
| Next OTA | `sandbox` tag on `subscription_success` (approved and built 10-28) goes out. |
| ~11-06 | `app_design` read. Onboarding and paywall stay frozen until then. |
| After 11-06 | Exit-offer price A/B, the one place the data points to (proposed, not approved). Open question: why `paywall_prices` was reverted on 10-05. |
| TikTok traffic | Every test gets faster; at ~18 offer viewers a day a price test takes ~2.5 months. Traffic is the biggest lever. |
| ~200 buyers or ~3,000 paywall viewers | Re-run everything below; who stays becomes answerable. |

Optional: walk the exit offer and Apple's payment sheet on a TestFlight build, then buy with a
sandbox account and watch the next day; open the Sentry MCP sign-in to add crash data.

## Run

```
python3 scripts/ph_export.py      # PostHog, every event since 08-24 -> data/raw/ph_events.jsonl (~5 min)
python3 scripts/rc_export.py      # RevenueCat v2 events for everyone who tapped buy -> data/raw/rc_events.jsonl
python3 scripts/clean.py          # -> data/clean/{events,people}.parquet, people.csv, periods.csv
python3 scripts/analyze.py --cutoff 2026-10-06   # -> out/results.json, out/screen.csv (~3 min)
python3 scripts/describe.py       # -> out/describe.json
```

Needs `pandas pyarrow scipy scikit-learn lifelines statsmodels`. Keys are read from
`~/.omp/posthog/car.json` and `~/.omp/revenuecat/car.key` and never written out.
`data/` holds customer ids: keep it local, never commit it.

## Cleaning

- Dev device (`$RCAnonymousID:b970276d…`) and sandbox testers (any RevenueCat SANDBOX event,
  `$RCAnonymousID:4fdcd0…`, person `a8bbffd4…`) dropped: 1,698 → 1,696 people.
- Identities: PostHog `person_id`, then persons RevenueCat calls one customer (aliases) are merged.
  The alias pass found nothing beyond PostHog's own merge. A reinstall that never restores
  is a new person and can't be merged.
- Periods: each event is tagged by the period of the **bundle** it ran (`ota_created_at`),
  not the clock, since an OTA applies on the next launch. About 10% of people saw an older
  bundle than the calendar suggests. Boundaries are in `scripts/clean.py` (`PERIODS`), from the register.
- Paid = RevenueCat. PostHog has 3 extra sales with no RevenueCat record (review or TestFlight
  purchases) and misses 2 pre-09-17 weekly sales (the event wasn't honest then).

## Method (fixed before looking at the test set)

- Cohort: first bundle from OTA `01a0b200` (09-18) on. 1,373 installs, 1,065 reached a paywall.
- Train = installs before the cutoff, test = after. Cutoffs 10-06 (pre-registered), 09-28, 10-13.
- Funnel: first-passage chain install → onboarding → main paywall → main tap → exit offer →
  offer tap → paid/left, fitted per period; TRAIN chain replayed on TEST installs (bootstrap
  of train people + binomial draw). Paywall holding times for the semi-Markov part.
- Screen: 41 pre-paywall answers and behaviours vs buy tap (and paid), among paywall viewers,
  Cochran-Mantel-Haenszel by period, Benjamini-Hochberg q<0.10, bootstrap 95% CIs.
  A finding survives only if it passes on train AND its test effect has the same sign with a CI excluding 0.
- Model: L2 logistic (CV-tuned) on all candidates; must beat the train base rate on test Brier.
- Buyers: Kaplan-Meier time to cancel, Cox with 2 covariates, one landmark test at 24 h.

## What the logs cannot see

- **Apple's payment sheet**: only that it opened and how it closed (cancelled or purchased), not what people read.
- **Why people cancel**: most cancel in iOS Settings, which gives no reason. The Customer Center
  survey caught 5 (mistake 3, don't use it 2); the Google Form has 0 responses. RevenueCat's
  `cancel_reason` is Apple's code only (UNSUBSCRIBE, CUSTOMER_SUPPORT = refund, BILLING_ERROR).
- **App Store side**: impressions, page views, store conversion, deletions. The ASC analytics pull
  timed out on Apple's side (10-20 and 10-28); not in this dataset.
- **Notifications** delivered but not opened, and widget views (no events).
- **Ratings without text**: the API returns written reviews only. There is 1 (09-16, 1★, "Have to pay to use app").
- **Crashes**: Sentry not pulled (the local token is CI-only; MCP sign-in pending). PostHog's crash
  events touch 1–3 people in total (`js_error` 4 events, 1 person; `entry_fatal` 1 person;
  `paywall_unavailable` 3 people), so crashes are not a factor in the funnel.
- **Before 09-18**: sales in PostHog; **before build 17**: which OTA an install ran.
- Builds with analytics off (`redesign-check`) and installs that never launched.
