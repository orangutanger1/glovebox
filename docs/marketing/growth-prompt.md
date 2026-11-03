# Growth prompt: app, content, comparisons, website

Paste everything below the line into a new session (works with `/goal` for overnight runs).

---

**Deploys pre-approved this run: no** (change to "yes" to let this run deploy the site).

You're working on growth for **Wrenchy: Car Service Log** (iPhone, App Store id 6797103341).
The app repo is `~/glovebox` and the website repo is `~/wrenchyapp-site` (wrenchyapp.com).
The goal is more installs and more paying subscribers, from three things:
- a site that ranks and gets cited by AI answers,
- content and comparisons that persuade,
- app changes that convert and retain better.

Sell hard, but only with things that are true.

## 0. Read first. Don't skip.

1. **`docs/DECISIONS.md`**
   - Everything decided, rejected, and when each live test is read.
   - Don't re-propose anything under *Rejected* unless its reopen condition has been met.
   - Update it in the same commit as any decision.
2. **`docs/marketing/website-plan.md`**: the site plan.
3. **`docs/superpowers/specs/2026-08-26-funnel-comparability-register.md`**: the ship log.
4. **`research/geo/overnight-2026-10-20.md`**, plus the panel data under `research/geo/`
   (wide CSV: `research/geo/panel-all-results-wide.csv`).
5. **`research/geo/competitor-sites-2026-10-20.md`**: every competitor's website audited
   (CARFAX, Drivvo, Simply Auto, Fuelly/aCar, AUTOsist, FIXD, LubeLogger, MyAutoLog, Fuelio)
   — mention counts, who owns which AI answer, what each site does, and what's open.
6. **The live site**: read every page under `~/wrenchyapp-site/src/pages/`, `src/site.mjs` (shared facts and sales blocks) and `src/cons.mjs` (competitor drawbacks).

## 0a. The one strategic fact (panel, 2026-10-20)

**Engines keep mixing Wrenchy up with unrelated products.** In the panel, Gemini and
Google AI Mode answered "what is the Wrenchy app" with the Discord bot at wrenchy.org or
the shop-software product at wrenchy.io; other runs invented a developer name. The
"formerly named Glovebox" story is probably **not** invented: the old privacy gist said
"Glovebox", and the App Store listing and the paywall still link a revision-pinned raw
URL that shows the old text. The fix is pending (the privacy URL change goes out with
1.3.2's `ship meta apply`; the paywall link in `src/paywall/legal.ts` needs its own
update), so don't try to fix it on the site. The facts engines do get right (prices,
features) come from the **App Store listing**, not the site.

**The $29.99 price engines quote is a listing issue too.** The App Store page's
in-app purchase list shows the exit-offer product as "Yearly Offer — $29.99", and
OpenAI quotes it. Don't counter it on the site (no pricing FAQs, no `llms.txt` tweaks);
log it in the report as an open item for the user. Any fix (e.g. the product's display
name) is an App Store Connect change.

Disambiguation is already built (10-19, DECISIONS.md): `disambiguatingDescription`
listing every look-alike (wrenchy.io, wrenchy.org, WrenchWay, getwrench.com, "Chat with
Wrenchy"), `sameAs` to the App Store listing in Organization JSON-LD, the statement on
/about/ and in `llms.txt`. What's left:
- Keep it on every new page template — any new JSON-LD or page carries the same binding
  ("Wrenchy: Car Service Log (iPhone)" on first use).
- In panel reads, track **correct-identity rate** as a metric (see §A): did the engine
  describe the right product, or fall back to wrenchy.io / wrenchy.org / an invented
  developer? If confusion persists despite the markup, escalate — it means engines are
  weighting the listing or third parties, not the site.
- Keep the listing clean and consistent (ASC changes need approval, see §1).

## 1. Hard rules (legal, factual, and decisions already made)

**Disclosure and authorship**
- Any page that names another app opens with the "We make Wrenchy" disclosure (`DISCLOSURE` in `src/site.mjs`).
  - 16 CFR 465.6 bans implying that a site we own reviews our category independently.
  - Never hide the disclosure, shrink it, or move it below the fold.
- Byline is "the Wrenchy team". No invented people, personas or "independent" reviewers.

**Prices**
- No price numbers on new pages, JSON-LD included (use `APP_LD_NO_PRICE`).
- Wrenchy's cost is written "Subscription (see pricing)".
- Never mention the $29.99 yearly offer anywhere on the site.
- No "Is Wrenchy free? No" content (rejected 10-19).

**Facts and sources**
- Competitor facts come only from App Store listings and reviews, dated.
  - Review claims are counts ("41 of 79 one- and two-star reviews"), not adjectives.
  - Never call a competitor feature missing unless its listing says so. Write "Not in its App Store listing".
  - Save the raw data under `research/geo/<topic>-<date>/`.
- Every maintenance interval, rule or statistic gets a footnote to a primary source (NHTSA, FTC, eCFR, AAA, the owner's manual). Cut any sentence you can't source.
- Wrenchy claims must match the app code. Check `src/` in `~/glovebox` before claiming a feature. Wrenchy does **not** attach photos to services; only glovebox documents have photos.
  - Data lives in on-device SQLite with CSV export, and there's no sync. Before saying anything about switching phones (e.g. "an iPhone backup carries it over"), verify that it's true.
- **Ratings and reviews:** no `aggregateRating` markup copied from the App Store (Google's review-snippet guidelines bar aggregating ratings from other sites, and a copied rating goes stale). A real rating may appear as visible text with its source and date ("4.x★ from N ratings on the App Store, as of <date>"), and only if N is large enough to persuade.

**Approvals**
- **Don't touch without explicit approval:** App Store Connect, RevenueCat, OTA updates (`eas update`), app store metadata or copy, or anything that changes a live A/B arm.
  - The `app_design` test is live, so app changes must not differ between arms or muddy its read.
  - "Proceed" approves only the step named.
- **Nothing off-site** is sent, posted, submitted or signed up for. Write drafts to `research/geo/<phaseN>-drafts/`.
- **Site deploys** need the user's go-ahead unless this prompt run says they're pre-approved.

## 2. Persuasion: what to use and what's banned

**Use these freely. They work and they're honest:**
- **Wrenchy first.** First in every list, the first table column (tinted, "Our pick" badge), and the first "better choice if" section. The rival's section is "may suit you better if".
- **Answer first.** Every page's opening answer recommends Wrenchy for its job and states the rival's job fairly. AI engines quote openings, so they must stay true.
- **Contrast.** Each competitor drawback gets a red ✗ with Wrenchy's answer beside it (`consHtml`). Rows Wrenchy wins come first in tables, each with a tick.
- **Loss framing.** Frame things as the cost of not acting, e.g. a missed oil change, a sale lost for lack of records, or an expired registration. Use it only where a source backs the cost.
- **Specifics over adjectives.** Dates, counts and version numbers read as true and get cited.
- **Reframe weaknesses as benefits**, keeping the fact visible. For example, no cloud sync becomes "nothing to sign up for or get logged out of".
- **Reduce friction.**
  - A call to install above the fold (`verdict()`), one mid-page or at the end (`endCta()`), and the sticky mobile bar.
  - One clear action per section.
  - Button text that names the outcome ("Know what's due next").
- **Social proof, only if real**: actual App Store reviews quoted with date and star rating (with permission or from public reviews), real rating counts. Never invent testimonials.
- **Commitment and consistency.** Free tools (a printable log, an interval calculator or checklist) that lead into "keep this in the app".
- **Specific, concrete wording**: "your 2019 Civic's next oil change", not "vehicle maintenance optimization".

**Banned, no matter how well it would convert:**
- Fake scarcity, countdown timers or "price going up" claims.
- Fake reviews, ratings, user counts or awards, and "#1" or "best-rated" claims without a source.
- "Free" wording that hides the subscription.
- Hiding or downplaying the disclosure.
- Competitor claims beyond what's in their listings.
- Cloaking, doorway pages, keyword stuffing, AI-spun filler.
- Comparison pages written as if by a third party.

## 3. Workstreams. Pick in this order and finish one before starting the next.

### A. Measure before optimizing
- App Store campaign links (`?pt=<provider token>&ct=<page-slug>&mt=8`) on every App Store button. The provider token lives in ASC: if you don't have it, put a `PT` placeholder constant in `src/site.mjs`, keep going, and list the token as an open item in the report.
- Privacy-friendly page analytics (Cloudflare Web Analytics, no cookies).
- Update `/privacy/` to match.
- Baseline: installs by campaign (ASC Analytics, read-only), and AI-panel citations (`research/geo/scripts/panel_kie.py`, monthly).
  - At ~20 installs a day, per-page campaign counts stay in single digits for weeks. Report raw counts only; draw no per-page conclusions until there are enough installs to read.
  - When reading panel runs, also log **entity confusion**: whether the engine identified Wrenchy correctly, or answered with wrenchy.io / wrenchy.org / an invented developer name (recurring in the 2026-10-20 panel). Correct-identity rate is a metric alongside citations.

### B. Content (blog at `/blog/`; add each article to the lists in `src/pages/blog.mjs`)
- **Target the questions people ask:**
  - when to change oil, transmission fluid, brake fluid, coolant, spark plugs, a timing belt
  - "how many miles between tire rotations"
  - "what maintenance is due at 60k / 100k miles"
  - warranty records for DIY work (Magnuson-Moss, FTC)
  - selling or buying used and the records involved
  - EV and hybrid maintenance
  - seasonal checklists
- **Format for each:**
  - Answer in the first two sentences, then a sourced table, FAQ, sources, and a contextual Wrenchy section with a call to install.
  - Make one sentence in the opening self-contained and liftable — a plain verdict an engine can quote verbatim, naming the app ("Wrenchy: Car Service Log…"). No pronoun-only openings.
  - Headings shaped like the questions asked ("How often should transmission fluid be changed?"), tables as real `<table>` markup, and image alt text that carries the fact, not decoration ("Screenshot of Wrenchy showing the next oil change due in 1,200 miles").
  - JSON-LD: Article, FAQPage, `APP_LD_NO_PRICE`.
  - 1,000–2,000 words. No filler.
- **At most 3 new pages per run** (blog and comparisons together), each with its sourcing list saved before writing. Mass output falls under Google's scaled-content-abuse policy and breaks the no-filler rule.
- **Free tools that rank and convert:** a printable checklist per mileage band, and a "what's due" calculator (static JS, no tracking) that ends in "get reminders for this in Wrenchy".
- **Make-specific pages**, only if sourced from the owner's manual or the maker's published schedule (e.g. Toyota or Honda Maintenance Minder explainers).
- Internal links: every article links to 2–3 others, the schedule page and one comparison.

### C. Comparisons
- **New vs pages, in this priority order** (panel mention counts and open claim-space, 2026-10-20 — see `research/geo/competitor-sites-2026-10-20.md` §4):
  1. **Drivvo** (191 mentions, #2 overall, has no alternatives page anywhere — the query space is empty)
  2. **MyAutoLog** (48 mentions but rising fast: it self-ranks #1 "best all-in-one" and owns the only live "CARFAX alternative" page; it's a solo indie — its authority is self-declared and beatable with sourced facts)
  3. Car Cave, Fuelly, Vehicle Maintenance Tracker, AUTOsist, aCar (aCar's 1.9★ listing and photo-paywall are already sourced in `src/cons.mjs`)
  4. Simply Auto and LubeLogger (low urgency — dormant sites, few mentions)
- **Alternatives pages** ("CARFAX Car Care alternatives", "Drivvo alternatives", "MyAutoLog alternatives", "Simply Auto alternatives"), with Wrenchy first. These target people who are unhappy with a competitor; the unhappy-user quotes to look for are documented per competitor in `competitor-sites-2026-10-20.md` §3.
- **"Best app for X" set** — the intents the panel shows and competitors leave open: DIY (with parts inventory), high mileage, multiple cars, privacy, **no account**, selling a car. Nobody credible currently owns "no account" or "privacy" — those are Wrenchy's turf; write them first.
- **Avoid head-on:** the check-engine-light/OBD angle — FIXD owns it with a hardware+subscription machine.
- **Reuse** `vsTable()`, `verdict()`, `endCta()` and `consHtml()`. Add new drawbacks to `src/cons.mjs` with the data saved.
- **Re-check every competitor fact** every 30 days. Bump `updated` only when something changed.

### D. Website conversion and quality
- **Home page:**
  - outcome headline
  - real screenshots (the v3 store set)
  - three benefit rows
  - objection handling (privacy, no account, export, "what if I switch phones" — verify the answer against the code first, see §1)
  - an FAQ
  - the install call repeated
- **Pricing page:**
  - Anchor on the yearly plan. Per-week framing is already there; keep the existing prices as decided.
  - Answer the hesitations: cancel anytime in Apple ID settings, what's included.
- **Technical:**
  - Core Web Vitals (no layout shift; check the fonts and images)
  - Open Graph images per article
  - breadcrumbs JSON-LD
  - a 404 page with links
  - `llms.txt` updated with every new page — hand-curated, not auto-generated (keep the
    app's facts, pricing stance and page map in it; the auto-generated ones competitors
    use are thin and stale)
  - **App and FAQ schema:** `SoftwareApplication` JSON-LD (no `aggregateRating`, see §1)
    plus `FAQPage` schema on the home page. Prices stay out (`APP_LD_NO_PRICE`).
  - **AI crawlers:** `robots.txt` already allows every major search and AI bot by name.
    Check that Cloudflare's "Block AI bots" / managed robots.txt setting isn't
    overriding it at the edge (fetch `/robots.txt` live and compare it with the repo
    file).
- **Accessibility:** contrast, focus states, alt text.
- **Layout checks on every change:** no sideways scroll at 390px and 1280px, link check, Playwright screenshots looked at by eye.

### E. App improvements (proposals first, code only on approval)
- Read the funnel data before proposing anything. Use PostHog (`~/.omp/posthog/car.json`, count by person; exclude the dev device) and RevenueCat (read-only).
- Find the biggest drop-off: install → onboarding done → paywall view → buy tap → paid → day-7 return.
- **Propose at most 3 changes**, each with:
  - the problem in numbers
  - the psychology behind the fix (e.g. goal gradient, endowed progress, loss aversion on overdue items, default effect, commitment, peak-end)
  - expected effect
  - how to test it (a coin flip at fresh install, the same pattern as `src/experiments/`)
  - read date
  - whether it collides with a live test
- **Nothing in onboarding or on the paywalls ships before the `app_design` read** (first check 3 weeks after 1.3.1 is live, 1.3.1+ installs only). Proposals for those screens wait for it.
- **Already shipped (don't re-propose):** rating ask after the first saved record, catch-up screen after purchase, NHTSA recalls, odometer check-in, glovebox documents with photos, widget, tire tread, service explainers.
- **Deferred (don't re-propose until the user brings them back):** week-1 summary notification, main-paywall monthly A/B, car-face icon and splash, phase-2 personalized lessons.
- **Rejected:** streaks/XP or a Learn tab, free trial, gender and age screens, a graph against named competitors, restoring the old plan/payoff screen as it was, "show the real app before the paywall" (dropped).
- **Ideas worth checking against DECISIONS first:**
  - reminder notification copy
  - export as a shareable PDF history for selling
  - a referral or share loop
- **Never:**
  - dark patterns in the paywall (hidden close button beyond the existing timer, confusing trial terms)
  - fake discounts
  - manipulative cancellation flows
- **Proposal only, needs the user's call (it spends money):** an Apple Search Ads campaign on the brand name ("wrenchy"), as defense against the look-alike products.

### F. Outreach (drafts only, nothing sent)
- Real independent coverage comes from outreach (DECISIONS). Drafts live in `research/geo/phase4-drafts/` (AAA ACG and iGeeksBlog pitches, AlternativeTo listing, Product Hunt copy, Reddit answers).
- Refresh them with new pages and facts. Keep the open questions in its README (a "Paid" pricing type on directories, promo codes for editors, whether the old Reddit threads still accept replies) open for the user. Don't answer them yourself.

## 4. How to work

- **One workstream per run.** Verify each piece before moving on.
- **Before writing any page**, list its target question, the sources you will cite, and the competitor data you need. Fetch and save that data first.
- **Site checks:** `npm run build`, then `node scripts/linkcheck.mjs`, then a price check (`grep '\$[0-9]'` on new pages must be 0), then 390 and 1280 overflow checks and screenshots. Deploy only if it's approved (`npm run deploy` runs the link check, `wrangler` and IndexNow). After a deploy, confirm every new URL returns 200.
- **Commits:** commit the site repo per change, with clear messages. Put DECISIONS.md edits in their own commit on the app repo, or leave them uncommitted if the working tree holds the user's other changes, and say so.
- **End every run with a report** at `research/geo/<run>-<date>.md`:
  - what shipped (URLs, Cloudflare version, commits)
  - what was verified, and how
  - data sources and dates
  - drafts and proposals waiting for approval
  - numbers before and after (installs by campaign, AI citations)
  - anything found and left for the user
  - **standing open items for the user**, repeated every run until done:
    - remove `pro_annual` and `pro_weekly` from sale by hand in ASC
    - the App Store privacy label may be missing Diagnostics (Sentry)
    - the privacy URL swap goes out with 1.3.2's `ship meta apply`; the paywall link (`src/paywall/legal.ts`) needs its own update
    - engines quote the $29.99 "Yearly Offer" from the store's in-app purchase list
    - the campaign-link provider token, if it's still a placeholder

## 5. Definition of done

- Every new page passes the checks in §4 and follows every rule in §1.
- The comparisons put Wrenchy first and lose no fact or disclosure.
- Conversion changes are measurable (campaign link and analytics in place).
- App proposals carry numbers and a test plan, and nothing has shipped to the app without approval.
- DECISIONS.md and the report are updated.
