# Competitor website audits + panel mention counts — 2026-10-20

Sources: `research/geo/panel-all-results-wide.csv` (19 runs × 13 prompts, 7 engines) and site audits
(webfetch of markdown + raw HTML, robots.txt, sitemaps, JSON-LD) run 2026-10-20.
Website claims are strategy intel; on-site competitor claims must still follow the
listing-only rule (§1 of growth-prompt): App Store listings and reviews, dated.

## 1. Panel mention counts (all engines, all prompts, Wrenchy included for scale)

| App | Mentions | Site | Site state |
|---|---|---|---|
| CARFAX Car Care | 286 | carfax.com/Service/ | huge, active |
| Drivvo | 191 | drivvo.com | most deliberate GEO player |
| **Wrenchy** | 154 | wrenchyapp.com | — |
| Simply Auto | 114 | simplyauto.app | dormant since ~2021 |
| Fuelly | 82 | fuelly.com | stale; content frozen ~2018 |
| AUTOsist | 66 | autosist.com | pivoted B2B fleet; heavy content |
| aCar | 33 | fuelly.com/acar/ | stale; 1.9★ on Play |
| FIXD | 26 | fixdapp.com | aggressive SEO/direct-response |
| LubeLogger | 22 | lubelogger.com | open-source; no SEO surface |
| MyAutoLog | 48 | carmaintenance.app | solo indie; best GEO playbook in category |
| GarageHub | (recurring) | — | paired with MyAutoLog for "DIY/parts inventory" |
| Fuelio | (recurring) | fuel.io | dormant brochure since ~2023 |

## 2. Wrenchy entity confusion (highest-priority finding)

Engines repeatedly fail to disambiguate the name "Wrenchy" and fill gaps with inventions:

- Confused with **wrenchy.org** — a Discord server-moderation bot ("Wrenchy (Discord Bot)"),
  offered as a primary answer to "what is the Wrenchy app" by Gemini and Google AI Mode.
- Confused with **wrenchy.io** — B2B auto-repair shop management software
  ($79.99–$114.99/mo, "3-month free trial"), presented as another meaning of the name.
- Confused with **WrenchBot AI** (AI phone-answering for trades) and an in-app AI assistant
  named "Wrenchy" in "WRENCH: Pocket Mechanic".
- Invented details: "Formerly known as **Glovebox** before rebranding in August 2026"
  (Gemini), developer names vary between answers ("Inspiration Technologies Inc.",
  "Nakodan LLC"). Price tables are quoted correctly from the App Store listing
  ($3.99/wk, $5.99/mo, $39.99/yr, $29.99 special offer) — engines price from the
  listing, not the site.
- One ChatGPT answer answered "what is the Wrenchy app" with "**Wrenchy is a Discord
  bot**" and only appended the car app after asking "Did you mean the car app?"

Implication: the App Store listing is the dominant source engines use for Wrenchy facts.
Wrenchy's disambiguation markup already exists (site `disambiguatingDescription`,
`sameAs`, /about/, llms.txt — see DECISIONS.md 10-19); the open question is whether
engines weight it, so panel reads should track correct-identity rate over citations.

## 3. Per-site audit summaries

### CARFAX Car Care (carfax.com/Service/)
- Contentful magazine: 104 maintenance articles + /insights data journalism + author hubs.
  Every article ends in a "Next Steps" module funneling to Car Care; app woven into bodies.
- Never names competitors. "#1" comes from topic-page ownership + third-party listicles
  (AAA's "7 Best Car Maintenance Apps" ranks Carfax first).
- Articles: Person schema (Chris Teague, 84 articles; Patrick Olsen, ex-Edmunds), BreadcrumbList,
  published/modified dates, RSS. **Money page /Service/ has zero JSON-LD** — no app schema, no FAQPage.
- robots.txt: no AI-crawler rules at all (implicitly open). No llms.txt (404).
- Trust: "50 million+ drivers", 4.8★/128K, "35 billion records", "since 1984", Car Fox mascot.
- Psychology: proprietary-data fear ("about 30% are overdue for an oil change" — own data),
  "$2,000 extra resale value" anchoring, data moat ("service history reported to CARFAX",
  90,000+ shops report), consumer-advocate framing ("3,000-mile oil changes are usually overkill").
- Known user pains (Play/App Store reviews): phone-migration data loss ("Great app as long as
  you never change phones"), can't track classic cars (requires 17-digit VIN), forced login,
  Apple privacy label lists "Data Used to Track You".

### Drivvo (drivvo.com)
- 79-locale site; sitemaps refreshed 2026-10-17. Hero "Know what your vehicle costs per mile";
  stat wall (5M downloads, 64M fill-ups, 190+ countries, 79 languages).
- 3 JSON-LD blocks: Organization (foundingDate 2012), WebSite, **SoftwareApplication with
  aggregateRating 4.8/114,000** (Play rating injected into their own schema).
- robots.txt explicitly welcomes AI crawlers with comment `# AI assistants / answer engines
  (crawl + cite this content)` — GPTBot, ClaudeBot, PerplexityBot, Google-Extended all Allowed.
- No blog. SEO tool pages instead: live car-cost calculator (no signup), ~90-question FAQ,
  FAQ-schema pages. Positioning is anti-spreadsheet, never anti-app. Spreadsheet→Drivvo import tool.
- Pricing public: Free / $24.90/yr / PRO $49.90 ("Recommended") / Fleet $42/vehicle.
- Zero authorship: brand voice only, no names anywhere. No press wall.

### Simply Auto (simplyauto.app)
- Dormant: © 2021, no OG tags, no robots.txt (404), no JSON-LD, deprecated UA analytics,
  blog = 11 undated unattributed posts frozen ~2021–22.
- One attack post: "Simply Auto: The Best Alternative To Fuelly / aCar" quoting a review:
  "After losing many years of my Fuelly/aCar data when I switched phones because their app is
  garbage…". Store listing advertises direct import "from Fuelly (aCar)… Drivvo, Fuelio, MileIQ".
- Trust: counters (0.7M downloads, 1.8B miles), 12 case-study pages, "Write For Us!" program
  whose promised author bios never appear. Founder Mrigaen Kapadia named once.

### Fuelly / aCar (fuelly.com)
- 2013-era design; blog link 404; user tips frozen January 2018; aCar page banner "May 29, 2018".
- No JSON-LD, no OG. **robots.txt blocks GPTBot explicitly** (allows Claude/Perplexity/CCBot).
- Counters: 711K users, 16.0B miles; forum "Active Members: 34". aCar: 1.9★ / 21,072 Play reviews.
- Monetization: ads + aCar sub $0.99/mo or $4.99/yr paywalling photo/PDF attachments.
- Authorship: one sentence — "Fuelly was built by Matt and Paul in a little over two weeks
  during July 2008."

### AUTOsist (autosist.com)
- Pivoted to B2B fleet software. 400+ blog posts, near-daily, latest Oct 19 2026, almost all
  bylined "Miya Bholat" with headshot (435 instances — single pen-name/AI-assisted operation).
- 5 JSON-LD blocks: AutomotiveBusiness, Organization, Product + aggregateRating 4.7/114,
  **FAQPage (17 Q&As)**, BreadcrumbList. No SoftwareApplication, no OG tags.
  robots.txt open + sitemap.
- Publishes "Best Fleet Maintenance Software (2026 Comparison Guide)" but never ranks itself
  and never names rivals; "#1" outsourced to Forbes Advisor badges (3 years) + Gartner badges.
- Lead magnets: 65+ guides, free Excel templates, ROI calculator, podcast. CTAs: "GET LIVE
  DEMO" / "START FREE TRIAL", "no credit card required".

### FIXD (fixdapp.com)
- WordPress/Elementor, homepage modified Oct 15 2026. Hardware ($59 sensor, $19.99 promo)
  + Premium $99.99/yr. Hero "FIXD IS THE #1 CAR SCANNER IN AMERICA" + press logos + money-back.
- Blog: huge SEO machine (per-DTC-code pages, "Best/Worst Years of Honda CR-V", repair costs).
  2026 listicles rank FIXD #1 in every sub-category with real rival pricing and caveats;
  disclosed: "FIXD publishes this guide and sells the FIXD Sensor… research, not new hands-on tests."
- Schema: only WebSite + Corporation (no Product/AggregateRating despite 422K reviews shown).
  robots.txt: no AI-bot rules (open). Urgency: rotating evergreen sale banners (inconsistent
  "Summer"/"Winter" simultaneously), "1400+ sold in the last 24 hours".
- Authorship: named freelance-style writers with /author/ pages and bios (Jonathan Pressman,
  Joshua Barrett, etc.). Founder myth: "3 Georgia Tech Grads Vs. the Billion-Dollar Auto Repair Industry."

### LubeLogger (lubelogger.com)
- Static one-pager; no JSON-LD, no OG, no robots.txt (404). Ranks via GitHub (2,904★,
  v1.7.4 Oct 14 2026), HN (112 pts), r/selfhosted. ~98% commits by pseudonymous
  "Hargata Softworks" (Price, Utah).
- Docs are the moat: ~30-page MkDocs wiki, public per-version Roadmap, open changelog
  (incl. disclosed security fixes), live demo with open credentials (test/1234).
- Transparency pages unique in category: annual hiatus announcement ("we'd rather be doing
  other things…"; $200/hr contract work, 40h minimum), a "will never be implemented" list,
  funding page (Patreon; $500 lifetime sponsor; will accept a 1990+ Jeep Comanche).
- Competitor treatment: neutral-generous — "Importing from CSV/Fuelly/SpiritMonitor.de".

### MyAutoLog (carmaintenance.app) — the emerging AI favorite
- Developer: **Tapronix LLC** (solo-scale indie studio; also SeasonLeft, CarTiles, SoundTrace;
  cross-sells fleet product Logtend). Category-keyword EMD domain carmaintenance.app.
- Homepage hand-coded, dark theme, glassmorphism stat cards with concrete mock data
  ("Oil change due in 231 mi", "$745 this year"). Hero: "The car maintenance app that
  remembers everything." Free tier framed as "generous": 1 vehicle, **2 documents**,
  unlimited logging.
- Schema: **MobileApplication with aggregateRating 4.8/74 and offers price 0**, Organization,
  WebSite, **FAQPage (6 Q&As)** on homepage; posts add Person (author "tapronixllc", no human
  name anywhere) + hand-written FAQPage blocks. Missing BreadcrumbList/Review/HowTo.
- **llms.txt present** but plugin-generated and thin (stale mappings, no pricing/policies).
  robots.txt: no AI-bot rules (passively open).
- Blog (15 posts, ~weekly, latest Oct 11 2026): self-ranking listicle "7 Best Car Maintenance
  Tracking Apps in 2026 (Tested & Ranked)" — **MyAutoLog ranks itself #1**, assigns rivals
  niches ("Best for shop-reported history — CARFAX", "Best for tax mileage — Simply Auto",
  "Best for codes — FIXD", "Best for fleets — Drivvo"); head-to-head "CARFAX Car Care
  Alternative: MyAutoLog vs CARFAX (2026)" with "MyAutoLog wins 6 of 9 rounds"; 10
  make/model schedule posts (Toyota/Honda/Ford…). Answer-first openings engineered to be
  quoted: "Our pick for the best all-in-one car maintenance app is MyAutoLog", "MyAutoLog is
  the best CARFAX Car Care alternative for most drivers."
- No prices quoted anywhere on site ("check the App Store"). White-glove migration offer
  ("support can import your existing data from other apps for you").
- Weaknesses: no human authorship/founder story; no testimonials/user counts/press; all
  authority self-declared ("we tested… for 60 days"); App Store privacy label declares
  "Data Used to Track You" while site says "we never sell your data"; App Store category
  is "Finance"; rating count drift (74/75/80); only one head-to-head page.

## 4. Claim-space map (who owns which answer, 2026-10-20)

| Query intent | Owned by | Open? |
|---|---|---|
| "best car maintenance app" | CARFAX (AAA listicle #1), MyAutoLog self-claims | contested |
| "CARFAX Car Care alternative" | MyAutoLog (self-published head-to-head) | attackable — they're uncredentialed |
| "DIY / parts inventory" | MyAutoLog + GarageHub (unofficially) | open |
| "no account / privacy" | nobody well | **open — Wrenchy's turf** |
| "Drivvo alternative" | nobody | **open — Drivvo is #2 most-mentioned** |
| "Simply Auto alternative" | Simply Auto (one stale attack post) | open |
| "fuel + maintenance combo" | Drivvo, Fuelio, Fuelly | open (stale incumbents) |
| "self-hosted / export" | LubeLogger | open (no hosted/mobile polish) |
| "check engine light / OBD" | FIXD (owns it) | avoid head-on |

## 5. What to emulate / avoid (website patterns)

**Emulate (all honest versions possible):**
- Drivvo's robots.txt AI-crawler welcome + comment; SoftwareApplication schema with real
  aggregateRating from the listing; per-feature SEO pages + calculators.
- MyAutoLog's quotable verdict-first answer sentences, question-shaped H2s, semantic tables,
  FAQ schema on money pages, data-carrying screenshot alt text, "updated" freshness discipline.
- Carfax's Person/author schema, BreadcrumbList, published/modified dates, RSS, outbound
  citations to primary sources in data articles.
- LubeLogger's public roadmap/changelog as trust; AUTOsist's FAQPage schema breadth.

**Avoid / attack (each backed by their own listing, reviews, or site):**
- Fuelly's staleness + GPTBot block; aCar's 1.9★ and paywalled photos/PDFs.
- Simply Auto's dormant site (its attack post still ranks — beat it with a fresh, sourced page).
- MyAutoLog's 2-document free cap, privacy-label contradiction, anonymous authority.
- CARFAX's phone-migration data-loss complaints, VIN-locked classic cars, forced account.
- Nobody combines named authorship + third-party citations + comparison breadth — the trio is open.
