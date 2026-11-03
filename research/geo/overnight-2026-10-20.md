# Overnight GEO work, 2026-10-19 → 10-20: morning report

Scope followed: no App Store Connect, RevenueCat, OTA or app-code changes. Site deploys were
pre-approved; nothing off-site was sent, posted or signed up for.

## 1. What shipped (wrenchyapp.com, repo `~/wrenchyapp-site`)

| Deploy | Cloudflare version | What |
|---|---|---|
| 1 | `b75e60a3-aec0-4c90-924c-3af740fcd164` | IndexNow key file + post-deploy ping; fix on `/car-maintenance-log/` (see "Fixed") |
| 2 (current) | `dd6cfa21-9721-4888-a9e5-39608d968831` | 3 new pages, cross-links, footer, `llms.txt`, link checker |

New pages:
- https://wrenchyapp.com/compare/drivvo/
- https://wrenchyapp.com/compare/simply-auto/
- https://wrenchyapp.com/service-records-when-selling-a-car/

Site commits: `778c1d4` (IndexNow, log fix), `a8443aa` (pages, link checker), `37a5319`
(`npm run deploy` now runs build → link check → wrangler → IndexNow; this one changed only
`package.json` and wasn't redeployed).

**Fixed:** `/car-maintenance-log/` said Wrenchy keeps "receipt photos". It doesn't attach photos to
services: in the app code only glovebox documents have photos (`src/i18n/catalog/en/documents.ts`),
and the CSV has no photo column (`src/export/csv.ts`). The page now says so, and its table says
apps attach photos "in many apps".

## 2. What was verified

**IndexNow**
- Key file https://wrenchyapp.com/908b6d2bbadc80aebf7ca7ac210d42ca.txt returns 200, `text/plain`, and holds the key.
- Pings to api.indexnow.org: **202 Accepted** (first, 10 URLs), then **200 OK** (key verified, 10 URLs), then **200 OK** on deploy 2 (13 URLs).

**Pages**
- Every sitemap URL (13) plus `llms.txt`, `robots.txt` and the key file returned **200** after deploy 2.
- Link check (`scripts/linkcheck.mjs`): 14 HTML files, 23 external URLs, **0 broken**, all internal links and `#anchors` resolve. The government sources (NHTSA, eCFR, FTC) refuse plain scripted requests but return 200 to a browser User-Agent, which the checker sends.
- Sideways scroll, measured with Playwright: page `scrollWidth` = viewport on all three new pages and on the CARFAX, roundup and log pages, at **390px and 1280px**. Wide tables scroll inside their own box (only the log page's tables need to at 390px). Screenshots checked by eye: `/tmp/claude-1000/-home-myen-glovebox/6d49354b-bb9b-41ff-a006-fe4a83b81172/scratchpad/shots/` (scratch, not kept).
- Rules check on the built HTML of the three new pages: **no `$` amounts anywhere, JSON-LD included** (new `APP_LD_NO_PRICE`, since the shared app schema carries offer prices); no "29.99"; both compare pages open with the "We make Wrenchy" disclosure; Wrenchy's cost row is "Subscription (see pricing)". Byline "the Wrenchy team". The guide names no other app, so it has no disclosure box.

**Facts**
- Drivvo and Simply Auto: US App Store listing (iTunes Lookup + listing page: description, IAP list, privacy label, requirements, languages) fetched 10-20 06:27 UTC; 50 most recent US reviews each (XML feed; the JSON feed was throttled). Raw data and a hand tally of every review count used on the pages: `research/geo/phase4-data/` (`review-tally-2026-10-20.md`).
- Wrenchy rows: App Store lookup (4.5★, 15 ratings, 1.3.1 on 10-16, 11 languages), listing privacy label (no "Data Used to Track You"), app code for no location use, no import, CSV columns.
- Selling guide: every factual sentence has a footnote. Quoted phrases were checked on the **live** pages on 10-20: NHTSA Odometer Fraud ("maintenance or inspection records", "oil change and maintenance stickers", "20,000 or less", "written disclosure of the mileage"), NHTSA Check for Recalls ("0 unrepaired recalls associated with this VIN", "more than 15 years old", "for free"), FTC Buying a Used Car From a Dealer (April 2024: "typically it will not list mechanical problems"), the BJA summary of the FTC's tips ("maintenance record", "repair shop where most of the work was done"), and 49 CFR 580.17 (eCFR, up to date as of 10-16-2026: model years up to 2010 exempt; 2011 and newer exempt after 20 years; over 16,000 lb GVWR exempt). Three sentences without a source were cut or softened before deploy.

## 3. Drafts waiting for approval (`research/geo/phase4-drafts/`)

Nothing sent. Each draft is disclosed, has no price numbers, and is signed `[your name]`.

| Draft | Target | How it would go out |
|---|---|---|
| `pitch-aaa-acg.md` | AAA ACG "The 7 Best Car Maintenance Apps" (Jen Miranda, updated Jan 2026) | No editorial email on the page: ACG newsroom contact or PRHotline@national.aaa.com, asking to forward |
| `pitch-igeeksblog.md` | iGeeksBlog "Best car maintenance apps for iPhone in 2026" (Ava Biswas, updated 2025-12-26) | Contact form, "Review Request", or info@igeeksblog.com |
| `alternativeto-listing.md` | AlternativeTo, as an alternative to CARFAX Car Care, Drivvo, Simply Auto, Fuelly | Your AlternativeTo account |
| `product-hunt-launch.md` | Product Hunt launch copy (3 taglines, description, maker comment) | Your PH account; the "why I built it" line is left for you to write: it has to be your real story |
| `reddit-answers.md` | r/Cartalk `17qg1vp` (2023), r/MechanicAdvice `zujspk` (2022) and `70vims` (2017) | Your Reddit account |

The pitches lead with something useful to the editor (Simply Auto's last iPhone update 2022-03-24,
Fuelly's 2024-06-03), say plainly that Wrenchy is paid and new, and offer a promo code.

**Your calls before sending** (also in the drafts' README):
1. Directories ask for a pricing type. The drafts say "Paid (subscription)", no number. Marking it
   Free would be false, but it touches the 10-19 call about not telling people up front.
2. Promo codes for editors need App Store Connect (not touched).
3. The Reddit threads are real. Their titles and comments were read via Reddit's oEmbed and RSS,
   but I couldn't check whether they still accept replies; Reddit blocks scripted access. Open
   each first. r/MechanicAdvice accepted a reply on its 2017 thread in 2021.

## 4. Panel delta (prompts 8 and 9, kie.ai, 1 run each; `research/geo/panel-2026-10-20/`)

| Engine | Prompt | 10-19 baseline | 10-20 | wrenchyapp.com cited? |
|---|---|---|---|---|
| OpenAI (gpt-6-1-sol, web search) | 8 "what is the Wrenchy app" | 3/3 our app (App Store; also wrenchy.io / Discord) | Our app, correct; also mentions wrenchy.io | **No** (apps.apple.com, wrenchy.io) |
| OpenAI | 9 "…price" | 3/3 correct prices + $29.99 offer | Same: 4 plans including the $29.99 "Yearly Offer", "requires a subscription" | **No** (apps.apple.com) |
| Gemini (gemini-4-argon, Google Search) | 8 | 1/3 our app | **Not our app**: shop software, Discord bot, Wrench assistant, Wrenchly | No (kie.ai strips citations) |
| Gemini | 9 | 3/3 identified, 2/3 price right | Identified, but "free for one vehicle", price ranges, "Mac" | No |

**Delta: none yet.** No engine cites wrenchyapp.com, a day after launch, which is what the 30-day
expectation allows for (prompts 8 and 9 right on at least 2 engines within 30 days). The kie.ai CSV
writes the date as 2026-10-19 because the run was before midnight Pacific. Cost: about 2.3 credits.

## 5. Found and left for you

1. **The roundup's Drivvo entry** says "an Android and web version as well as iPhone". Drivvo's
   App Store listing doesn't say that, so it breaks the listing-only rule (probably true, but not
   sourced). Reword it or cite drivvo.com.
2. **Wrenchy's App Store privacy label** lists only Purchases (linked) and Usage Data (not linked).
   The site's home and privacy pages say the app sends crash reports (Sentry), so the label may be
   missing Diagnostics → Crash Data. It's an ASC change, so not touched. The compare pages quote the
   label's "Data Used to Track You: none listed", which stays true either way.
3. `docs/DECISIONS.md` has the 10-20 entries under "Website and AI search", and the stale "not
   bought yet" now reads "live since 10-19". It is **not committed**: the same file already held
   your uncommitted 10-19 website section, and the working tree has many other uncommitted store
   files on `feat/app-design-v2`, so I left the commit to you.
