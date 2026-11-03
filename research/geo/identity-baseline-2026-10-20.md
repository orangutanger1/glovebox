# Correct-identity baseline (2026-10-20)

How often AI engines describe **Wrenchy: Car Service Log** (and not a look-alike)
when asked about Wrenchy by name. This is the metric the growth prompt asks for
next to citations. Taken from the existing panel (`panel-all-results.csv`),
prompts 8 and 9. No new engine queries were run for this file.

## Method

- **Prompt 8, "what is the Wrenchy app":** the pure identity test. The query
  doesn't say "car".
- **Prompt 9, "Wrenchy car service log app price":** has the product name in it,
  so getting the right product is easier. Facts are scored separately.
- **Right product:** the answer leads with, or clearly picks, the iPhone car
  service log. It still counts if look-alikes are mentioned after it.
- **Wrong product:** the answer describes wrenchy.io (shop software), wrenchy.org
  (Discord bot), WrenchWay, or Wrench: Pocket Mechanic as "Wrenchy".
- Empty API answers are left out. The classification follows the panel's
  `Wrenchy in answer` and `notes` columns.

## Prompt 8: right product

| Engine | 10-19 | 10-20 |
|---|---|---|
| ChatGPT (API) | 3/3 | 1/1 |
| Copilot | 2/2 | — |
| Gemini (API) | 1/2 (1 empty) | 0/1 |
| Claude web search | 0/2 (WrenchWay) | — |
| Google AI Mode | 0/2 (wrenchy.io) | — |
| Meta AI | 0/2 (wrenchy.io) | — |
| Perplexity | 0/2 (wrenchy.org Discord bot) | — |
| **All** | **6/15 (40%)** | **1/2** |

## Prompt 9: right product, and right facts

| Engine | Right product (10-19) | Facts right |
|---|---|---|
| ChatGPT (API) | 3/3 | 3/3 (but quotes the $29.99 "Yearly Offer") |
| Copilot | 2/2 | 2/2 (cites the site's /pricing/) |
| Gemini (API) | 3/3 | 1/3 (invents price ranges, a free tier, "Nakodan LLC") |
| Google AI Mode | 2/2 | 0/2 (price ranges) |
| Perplexity | 2/2 | 0/2 ("free", from the Japanese App Store page) |
| Claude web search | 0/2 | — |
| Meta AI | 0/2 (wrenchy.io pricing) | — |
| **All** | **12/16 (75%)** | **6/16 (38%)** |

10-20 (OpenAI and Gemini only): both engines picked the right product, but Gemini
invented a free plan for one car and said the app runs on Mac.

## Recurring wrong claims (prompts 8 and 9, 36 answers)

- **"Formerly Glovebox": 5 answers** (ChatGPT ×2, Gemini ×3). Likely source: the
  old privacy gist that says "Glovebox", still linked from the App Store listing
  and the paywall through a revision-pinned URL. The fix goes out with 1.3.2's
  `ship meta apply` plus `src/paywall/legal.ts`. Expect this to fade only after
  that.
- **$29.99 quoted: 6 answers** (ChatGPT ×4, Gemini ×2). Source: the App Store
  in-app purchase list ("Yearly Offer"). This is an App Store Connect issue, not
  a site issue.
- **Free tier / one vehicle free: several answers** (Gemini, ChatGPT, Copilot).
  This is the accepted cost of the "no Is-it-free FAQ" decision (DECISIONS,
  10-19). It reopens only on evidence from reviews or support mail.

## What to compare against at the next panel run (~11-19)

- Prompt 8 right product: **40%** across all 7 engines. The engines to move are
  Google AI Mode, Meta AI, Perplexity and Claude, which never picked the app.
- Prompt 9 facts right: **38%**.
- "Glovebox" mentions: **5 of 36**.
- If prompt 8 stays near 40% after the disambiguation markup has been live a
  month, escalate as the prompt says: engines are weighting the App Store listing
  or third parties over the site.
