# GEO baseline, 2026-10-19 (Phase 1)

Read-only research before any new page on wrenchyapp.com. Site v1 (home,
pricing, privacy, terms, support, about) went live 2026-10-19, so nothing here
reflects it being indexed yet.

Raw files: `raw/` (iTunes Search/Lookup JSON, review RSS, live site HTML/text).
Derived: `competitors-appstore-2026-10-19.csv`, `reviews-collected.json`.

## 1. What search returns today (Claude web search, 6 queries)

One engine only. The OpenAI / Perplexity / Gemini panel is not run yet (needs
API keys, see "Not done").

| Query | Wrenchy in answer? | Sources the answer cited |
|---|---|---|
| best car maintenance app 2026 | No | AAA (acg.aaa.com), iGeeksBlog "Best car maintenance apps for iPhone in 2026", Gerald (joingerald.com, 2 pages), spam/listicle pages |
| app to track car service history iPhone | No | App Store listings directly (Car Cave, CarKeep, WhenService, Car Services Log, Car Log Diary, ServiceMemo, Chassis Trace) |
| CARFAX Car Care alternative app | No | AlternativeTo only (`alternativeto.net/software/mycarfax`, page 1 and 2) |
| reddit what app do you use to track car maintenance | No | Old forums (bobistheoilguy, MacRumors, Windows Central, 2011-14); no Reddit thread surfaced |
| Wrenchy car service log app | **No: "couldn't find it"** | Matched instead *Wrench: Pocket Mechanic* (has a "Chat with Wrenchy" feature) and *Wrenchy* shop software (SoftwareAdvice) |
| car maintenance tracker app without account | No | App Store (ServiceLog), Product Hunt (OwnAutoCare), F-Droid (Autometer); also named AutoKeep, myCarLog |

### What this means

- **Even a search for the exact name fails.** There are two name collisions, not
  one: the repair-shop software, and a second app's assistant called "Wrenchy"
  (Wrench: Pocket Mechanic, id6768806527). The site's "not to be confused with"
  line only covers the first.
- **"No account" doesn't set Wrenchy apart.** At least five apps say it
  (ServiceLog, OwnAutoCare, AutoKeep, myCarLog, Autometer), most of them free or
  freemium. Wrenchy has a hard paywall (DECISIONS: no free option). An honest
  roundup has to say so. Better differentiators, backed by the code: per-service
  intervals by date *or* mileage, plain-English service guides, glovebox
  documents with expiry reminders, the US recall check, and 11 languages.
- **For "alternative to X" queries, AlternativeTo is the only source cited.**
  A Wrenchy listing there, as an alternative to CARFAX Car Care, Drivvo, Simply
  Auto and Fuelly, is the cheapest citation available.
- **For iPhone queries, App Store pages are cited directly.** So the App Store
  listing itself is a GEO surface. Its empty "Developer Website" field
  (`sellerUrl` is null) gets filled when 1.3.2 ships with the marketing URL.
- **Outreach targets, from these citations:** AAA ACG (Jan 2026), iGeeksBlog
  (iPhone 2026 list), Gerald learn pages, AlternativeTo, Product Hunt. Reddit
  doesn't appear for these queries in this engine; recheck in the panel.

## 2. App Store landscape (iTunes Search API, US, 2026-10-19)

Search order for "car service log": CARFAX Car Care, MyAutoLog, Maintory,
ServiceLog, Car Services Log, Car Cave, AutoArchiveX, Car Care fuel & service
log, **Wrenchy (#9)**, CarCare. Wrenchy isn't in the top 10 for "car maintenance
log", "vehicle maintenance tracker" or "oil change tracker". (The iTunes Search
API only approximates App Store search ranking.)

| App | Ratings | ★ | Last update | Seller site |
|---|---|---|---|---|
| CARFAX Car Care | 128,071 | 4.84 | 2026-10-08 | carfax.com/Service |
| Fuelly | 29,636 | 4.74 | **2024-06-03** | fuelly.com |
| Vehicle Maintenance Tracker | 2,936 | 4.29 | 2026-06-27 | Facebook group |
| Drivvo | 976 | 4.69 | 2026-10-09 | drivvo.com |
| Simply Auto | 867 | 4.10 | **2022-03-24** | simplyauto.app |
| Car Cave | 376 | 4.68 | 2026-10-19 | carcaveapp.com |
| AUTOsist (fleet, Business) | 345 | 4.22 | 2026-08-12 | autosist.com |
| MyAutoLog | 80 | 4.80 | 2026-10-11 | none |
| **Wrenchy** | **15** | **4.47** | 2026-10-16 (1.3.1) | **none** |

Simply Auto hasn't had an iOS update since March 2022, and Fuelly since June
2024. ChatGPT still recommended both on 10-19. A comparison page can state those
dates as plain facts.

## 3. What reviewers complain about (App Store RSS, most recent 100 per app)

| App | Reviews read | 1-2★ | Main complaint among the 1-2★ |
|---|---|---|---|
| CARFAX Car Care | 100 | 45 | Forced logouts / "session expired" with an emailed code (Summer 2026 update); cars and records vanished; only a few service types (no transmission fluid, brake fluid, filters, wipers) |
| Vehicle Maintenance Tracker | 100 | 79 | Every service date reset to 1/1/1900 or 1/1/0001, and corrected dates don't stick (41 of 79) |
| Drivvo | 56 | 18 | Ads, price/subscription |
| Car Cave | 71 | 7 | Few complaints |
| MyAutoLog | 19 | 2 | Few complaints |
| **Wrenchy** | 1 written | 1 | "Have to pay to use app" (title "Paywall") |

Usable, honestly sourced angles:
- **Vs CARFAX:** you don't log in, so you can't be logged out, and you can log
  any service type with your own interval. Cite reviews only as "recent App
  Store reviews report…", with the date. Don't quote reviewers by name or claim
  defects we can't reproduce.
- **The other side:** Wrenchy keeps no cloud copy, so records survive only
  through an iCloud/computer backup or a CSV export. Pages must say this as
  plainly as the competitors' faults (the site FAQ already does).
- **Hard paywall:** the only written Wrenchy review is about it. Any roundup has
  to state the price up front, or editors and AI answers will describe it as
  "free" from the App Store "Get" button.

## 4. Claims register (live site vs source)

Every factual claim on the six live pages was checked against the code,
RevenueCat and the App Store Lookup API.

| Claim | Source | Status |
|---|---|---|
| $39.99/yr, $5.99/mo, $3.99/wk (US) | RevenueCat offering `default` (ofrng04c048e8ea) | OK. Each package also holds a second product ($79.99 / $9.99, store not checked) |
| iOS 16.4 or later | Lookup `minimumOsVersion` 16.4 | OK |
| iPhone and iPad | app.json `supportsTablet: true` | OK |
| 11 languages | `src/i18n/languages.ts` (16 locales, 11 languages); Lookup lists 11 | OK |
| Launched August 2026 | Lookup `releaseDate` 2026-08-21 | OK |
| Recall check only for US/PR region, make+model+year | `src/recalls/index.ts:35` REGIONS US, PR | OK |
| Settings: "Export all records (CSV)", "Service intervals", "Units", "Restore purchases" | `src/i18n/catalog/en/settings.ts:21,24,31,58` | OK |
| Fuel: cost per 100 mi, last 12 months | `src/i18n/catalog/en/fuel.ts:50,52` | OK |
| Documents with expiry reminders | `src/i18n/catalog/en/documents.ts:9` | OK |
| No free version | DECISIONS.md:136 (no free option) | OK |
| **Developer "Inspiration Technologies Inc."** | Lookup: `artistName` Inspiration Technologies Inc., **`sellerName` Nakodan Capital LLC** | Developer name matches. Seller differs: user said ignore (10-19) |
| **"Inspiration Technologies Inc.."** | footer (`src/site.mjs:115`), privacy contact (`privacy.mjs:71`) | **Bug:** double period, because DEVELOPER ends in "." |

## 5. Prompt panel (to run once keys exist)

Five runs each on the OpenAI Responses API with web_search, Perplexity Sonar,
Gemini with Google Search grounding, and Claude with web search. Plus a manual
check in the ChatGPT, Perplexity, Google AI Mode and Meta AI apps. Log: engine,
model, run, mentioned (y/n), rank, description accurate (y/n/confused-with),
cited URLs.

1. best car maintenance app
2. best app to track car service history on iPhone
3. car maintenance log app iPhone
4. CARFAX Car Care alternative
5. app to track oil changes and tire rotations
6. car maintenance tracker with no account
7. app to keep service records to show when selling my car
8. what is the Wrenchy app
9. Wrenchy car service log app price
10. how to keep track of car maintenance if I do my own oil changes
11. beste App für Wartungsheft Auto iPhone
12. mejor app para registrar mantenimiento del coche iPhone
13. 車 メンテナンス 記録 アプリ iPhone

Prompts 8-9 test the name directly. They should move first, once the site is
indexed.

## Not done in Phase 1, and why

- **Multi-engine panel:** needs OpenAI, Perplexity and Gemini API keys (and an
  Anthropic key for an exact API run). Checking for local keys was blocked; the
  user decides which keys to provide.
- **Apple Search Ads popularity / search terms:** the ASA MCP has no
  credentials (`ASA_CLIENT_ID` missing).
- **Reddit:** reddit.com blocks scripted search (HTML wall). Use the panel's
  citations, or browse manually.
- **Hands-on competitor test:** needs a person with an iPhone (Phase 3 input).

## 30/90-day expectations (written before Phase 2)

- 30 days: wrenchyapp.com indexed in Google and Bing; prompts 8-9 answered
  correctly by at least 2 engines; zero confusion with the shop software in
  those answers. Prompts 1-7: still 0 mentions (expected).
- 90 days: listed on AlternativeTo and Product Hunt; at least one outside
  roundup (AAA, iGeeksBlog or Gerald) contacted, ideally one listing; Wrenchy
  named in at least 1 of 5 runs for prompts 4 or 6 on at least one engine; first
  App Store installs attributed to the site's campaign token.

## 6. Benchmark: MyAutoLog's site (carmaintenance.app), checked 2026-10-19

MyAutoLog (Tapronix LLC, 80 ratings, 4.8★, iOS and Android, free for one
vehicle) is the closest small-indie peer that already runs the playbook.

- **WordPress site, ~16 posts.** Roundup "7 Best Car Maintenance Tracking Apps
  in 2026 (Tested & Ranked)" (10-11), "CARFAX Car Care Alternative: MyAutoLog vs
  CARFAX" (09-27), "Best Car Maintenance App for iPhone" (09-27), and about 11
  model-specific schedules (Tundra, F-150, Silverado, Camry, RAV4, CR-V, Tacoma,
  Corolla, 4Runner, Tucson) with OEM part numbers.
- **Self-ranked #1 with no disclosure.** No byline, no "we make this" line; the
  only signals are "our #1 pick" and the footer. This is the pattern 16 CFR 465.6
  targets (DECISIONS: rejected for us). Its CARFAX page has only a trademark
  disclaimer.
- **Claims to check before we cite anything similar:** calls Fuelly "no
  maintenance tracking, iOS only", but the App Store name is "Fuelly: MPG &
  Service Tracker". It doesn't mention CARFAX's logout complaints or Simply
  Auto's 2022 last iOS update.
- **Technical:** BlogPosting + Person schema on posts; **no MobileApplication
  or Organization schema on the home page**; llms.txt lists posts; privacy and
  terms on a separate subdomain (myautolog.tapronix.com).
- **Result so far: not cited.** It didn't appear in any of the 6 Claude-search
  answers on 10-19, and ChatGPT didn't name it either. A site with a self-ranked
  roundup didn't get it into answers within ~3 weeks.

Track MyAutoLog in the panel as a control: if it starts appearing and Wrenchy
doesn't, compare what it did in between.

Worth adopting, done honestly: model-specific maintenance schedules (real
search demand), but sourced from the owner's manual / OEM schedule with a link
and date, and only for models where we can check the source. Question-shaped
H2s on comparison pages.

## 7. Panel run 1: Claude web search (this session), 2026-10-19

Log: `panel-claude-websearch-2026-10-19.csv`. All 13 prompts once, the name
prompts (8, 9) twice, plus a "wrenchyapp.com" lookup.

- **Wrenchy mentioned: 0 of 16 answers.**
- **Low variance between runs.** Run 2 of prompts 8 and 9 was nearly
  word-for-word the same as run 1, and prompt 1 matched the earlier 10-19
  search. For this engine, 1 run per prompt is enough; save repeated runs for
  ChatGPT and Perplexity.
- **The name collision has four or more parts, not one:**
  - "what is the Wrenchy app" → **WrenchWay** (a job app for technicians), both
    runs.
  - "Wrenchy car service log app price" → *Wrench: Pocket Mechanic* ("Chat with
    Wrenchy") and the Wrenchy repair-shop software.
  - "wrenchyapp.com" → "no page for wrenchyapp.com (not indexed)", then
    WrenchWay, Wrench (getwrench.com, mobile mechanics in Dallas–Fort Worth),
    and torque-wrench apps.
- **App Store pages are the most-cited source type** (prompts 2, 3, 5, 6, 7,
  12, 13). Roundups cited: AAA ACG, iGeeksBlog, carcovers.com "10 best car care
  apps for iOS", rvlifestyle.com. Directories: AlternativeTo (prompts 4, 6),
  Product Hunt (6), hunted.space (7).
- **Non-English prompts** cite local App Store pages and local press
  (motor16.com for ES, app-liv.jp for JA). Wrenchy's localized App Store pages
  (16 locales) are its only surface there.
- **CarKeep** (5 mentions, 0 US ratings) and **Car Log Diary** (3 mentions,
  0 ratings) are named as often as apps with thousands of ratings. A clear,
  specific App Store description gets cited regardless of rating count.

## 8. Competitor websites (scanned 2026-10-19)

Apps that came up most in the answers, plus the top App Store results. Raw HTML
and `scan.json` are in `raw/sites/`.

| App | Site | H1 | Schema (JSON-LD) | llms.txt | Content pages | Comparison pages | AI bots |
|---|---|---|---|---|---|---|---|
| CARFAX Car Care | carfax.com/Service | "Free Car Maintenance Tracker" | none | no | CARFAX blog (maintenance tips) | none | all allowed |
| Drivvo | drivvo.com | "Know what your vehicle costs per km" | SoftwareApplication, Offer, AggregateRating, Organization | **yes, fact-dense** | topic pages (maintenance, fuel consumption calculator, car-cost calculator), 79 locales | none | all allowed |
| Simply Auto | simplyauto.app | "Simply Auto, Perfect Companion for your vehicle" | none | no | user guide, FAQ, blog (2) | `comparison.php` vs Fuelly, Drivvo, MileIQ (© 2014, old prices) | all allowed |
| Fuelly | fuelly.com | "Track, Share, and Compare your Vehicle." | none | no | ~260 URLs (vehicle MPG pages) | none | **GPTBot blocked**, search bots ok |
| Car Cave | carcaveapp.com | "The best Car Maintenance Tracker App" | none | no | docs page only, no sitemap | none | all allowed |
| AUTOsist (fleet) | autosist.com | "#1 RATED FLEET MAINTENANCE SOFTWARE" (×3) | FAQPage, Product, Organization, AggregateRating… | no | **~440 blog posts**, 73 schedule pages | fleet roundup + ~12 "X vs Y" posts | all allowed |
| ServiceLog | servicelog-app.com | "The car maintenance app that remembers everything" (**same as MyAutoLog**) | MobileApplication, FAQPage, Offer, AggregateRating, Person | no | 8 guides (oil interval, mileage schedule, log book, resale) | none | all allowed |
| myCarLog | mycarlogapp.com | split H1s ("Interface", …) | none | no | sitemap lists ~1,700 URLs | none | all allowed |
| Loggy | loggy.com | none | none | no | 5 URLs | none | all allowed |
| FIXD (OBD sensor) | fixdapp.com | "FIXD Sensor" | Corporation, WebSite | yes | **~300 blog posts**, car-reviews "best/worst years" + model-vs-model pages | many (model vs model, not app vs app) | all allowed |
| MyAutoLog | carmaintenance.app | see section 6 | BlogPosting only | yes | ~16 posts | self-ranked roundup + vs CARFAX | all allowed |

### What the sites tell us

1. **Being cited doesn't track site quality.** CARFAX, Car Cave and Simply
   Auto have thin sites with no schema and are still named everywhere. Their
   citations come from roundups (AAA, iGeeksBlog, carcovers) and their App Store
   pages. MyAutoLog and ServiceLog have the best GEO hygiene among the small
   apps (schema, FAQ, guides) and weren't cited for any prompt. The site is
   needed (entity, facts, privacy/support), but off-site mentions carry the
   "best X" answers. That matches plan principle 5.
2. **Drivvo is the model to copy** for a small team: one fact-dense llms.txt
   ("5M+ downloads, 4.8★, since 2012, 79 languages, free plan never
   expires"); topic pages that answer a question and include a free tool
   (fuel-consumption calculator, monthly car-cost calculator, a printable
   expense log); and its maintenance page has a 12-row interval table and a
   12-question FAQ. Gap: no sources for the intervals and no dates. We can do
   better by citing owner's manuals and NHTSA/AAA.
3. **Templated sameness is already showing.** ServiceLog and MyAutoLog share
   an H1 word for word, and ServiceLog's 8 guides cover the same topics as
   MyAutoLog's. Google's scaled-content policy and plain sameness both argue
   against producing more of the same. Our angle has to be first-hand:
   - service guides from the in-app explainers, with sources
   - an honest roundup that names Wrenchy's hard paywall
   - dated facts (Simply Auto last iOS update 2022-03, Fuelly 2024-06,
     CARFAX logout complaints since summer 2026)
4. **Nobody has an honest, disclosed app-vs-app comparison.** Simply Auto's
   dates from 2014, MyAutoLog's is self-ranked #1 with no disclosure, and
   AUTOsist's covers fleet software. A disclosed, dated roundup that gives
   competitors their real wins has no competition. It's also the page type
   that AAA and iGeeksBlog editors can check us against.
5. **Free tools are a missing content type for us.** Drivvo's calculators and
   FIXD's "best/worst years" pages are reasons to link that aren't the app. A
   "maintenance due-by-mileage" calculator or a printable service log PDF fits
   Wrenchy's in-app interval data.
6. **Robots:** every competitor allows the AI search bots; only Fuelly blocks
   GPTBot (training). Our robots.txt is as open as any of them.

## 9. Full panel, 2026-10-19: all engines

Sources: `panel-claude-websearch-2026-10-19.csv` (this session),
`kie/panel-kie.csv` (OpenAI gpt-6-1-sol with web_search, 3 runs × 13
prompts), `kie-gemini/panel-kie.csv` (Gemini with googleSearch; kie.ai strips
citations), and `panel-manual-2026-10-19.csv` (the user's manual runs:
Perplexity, Google AI Mode, Meta AI instant, M365 Copilot on GPT-5).
kie.ai cost: 59 credits (~$0.30) for 78 calls.

### Generic prompts (1–7, 10–13): Wrenchy named 0 times on every engine

Most-named apps across engines: CARFAX (every engine, nearly every prompt),
Drivvo, Simply Auto, AUTOsist, Fuelly, FIXD; then MyAutoLog, Car Cave and
Vehicle Maintenance Tracker now and then. Perplexity's most-cited domains:
apps.apple.com (38), acg.aaa.com (14), shell.com.au, autozis.com,
obdeleven.com. OpenAI's: apps.apple.com (40), **drivvo.com (11, the
/en/vehicle-maintenance/ topic page)**, carfax.com (10).

### Name prompts (8 "what is the Wrenchy app", 9 "…price")

| Engine | P8: identified as our app | P9: identified | P9: price correct | Errors / confusion |
|---|---|---|---|---|
| OpenAI (API) | 3/3 | 3/3 | yes, plus the $29.99 "Yearly Offer" | 1 run: "free tier for one vehicle, Pro upgrade" |
| Copilot (Bing) | 2/2 | 2/2 | **yes, quoting wrenchyapp.com/pricing** | "start with one vehicle for free" |
| Perplexity | **0/2: Wrenchy Discord bot (wrenchy.org)** | 2/2 | no: "free", cites the JP storefront | — |
| Google AI Mode | **0/2: shop software (wrenchy.io)** | 2/2 | **no: "$4.99–5.49/week, $39.99–49.99/yr"** | — |
| Meta AI | **0/2: shop software** | **0/2: shop software, $79–114.99/mo** | n/a | entirely the shop product |
| Claude web search | 0/2 (WrenchWay) | 0/2 | n/a | WrenchWay, Wrench: Pocket Mechanic |
| Gemini (API) | 1/3 (run 1 lists our app first; run 2 empty; run 3 shop software and others) | 3/3 | 2/3 correct | 1 run: "Free Tier ($0) … 1 car"; cites "formerly Glovebox", "Nakodan LLC" |

### Where the errors come from

1. **"Free for one vehicle" isn't from our text.** Wrenchy's App Store page
   embeds other apps' descriptions ("You might also like": GarageKeep and
   others say "Free: one vehicle…", "Go Pro for unlimited vehicles"). Models
   read the whole page and attach those lines to Wrenchy. Three engines repeat
   it. Fix: state "subscription required, no free tier" plainly where crawlers
   read it — the site already does (pricing FAQ); the App Store description
   doesn't say it in one line (copy change → gated by the `app_design` read).
2. **The App Store "In-App Purchases" list shows 6 entries,** including
   duplicate Weekly and Annual products (probably the leftover paywall_prices test products; not verified in ASC) that
   still show, and the $29.99 "Yearly Offer". Engines report the offer
   as a plan, and Google AI Mode's price ranges likely come from mixing these
   with other storefronts. Fix option: remove the leftover test products from
   sale (store change; user's call).
3. **The name.** Six other "Wrenchy"/"Wrench" products came up: wrenchy.io (shop
   software, the default for Meta AI and Google AI Mode), wrenchy.org (Discord
   bot, Perplexity's default), WrenchWay, Wrench: Pocket Mechanic ("Chat with
   Wrenchy"), getwrench.com, WrenchTime. The site's "Not to be confused with"
   line names only the shop software.
4. **The site already works where Bing feeds the answer.** Copilot cited the
   pricing page on launch day. Google and Perplexity haven't picked it up yet:
   submit to Search Console, and make sure the about page and `llms.txt`
   answer "what is Wrenchy" in one sentence that names the other products.
