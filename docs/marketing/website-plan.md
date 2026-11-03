# Wrenchy website plan (SEO / AEO / GEO)

Date: 2026-10-19
Status: plan only, nothing built. Domain: `wrenchyapp.com` (chosen 2026-10-19,
not yet bought; unregistered per Verisign RDAP that day).

## Why

When asked for "best car maintenance apps" or "apps for tracking car service
logs", ChatGPT names CARFAX Car Care, Drivvo, Simply Auto, Fuelly and AUTOsist
(asked 2026-10-19). It cites roundup articles (AAA, MaintainAhead, CarCody) and
each app's own website. Wrenchy has neither:

- No website. The privacy policy is a GitHub gist, support is a Google Form, and
  there's no marketing URL.
- A web search for "Wrenchy car service log app" turns up only *Wrenchy*, a
  repair-shop management product (SoftwareAdvice). An AI model that sees the
  name thinks of that product.

Goal: when someone asks an AI or a search engine for a car service log app, an
iPhone maintenance tracker, or "a CARFAX Car Care alternative without an
account", Wrenchy is in the answer, described correctly.

## Principles (what the research supports)

Google's AI optimization guide (updated 2026-07-10) says optimizing for AI
search **is SEO**: there's no separate AEO/GEO trick. What it and the other
engines' docs support:

1. **Crawlable, indexable, plain HTML.** Facts (what it is, price, features) in
   the server-sent HTML, not injected by JavaScript. Semantic elements (`<nav>`,
   `<main>`, `<article>`, `<button>`, real `<h1>`–`<h3>`), alt text, labelled
   controls.
2. **Let the answer engines' crawlers in.** ChatGPT search needs
   `OAI-SearchBot`. Opting out removes you from its answers. Meta AI uses
   `meta-webindexer`, Perplexity uses `PerplexityBot`, Claude uses
   `Claude-SearchBot`. Google and Bing use their normal bots. ChatGPT search
   leans on Bing, so Bing Webmaster Tools matters as much as Search Console.
3. **Unique, first-hand content beats commodity content.** Google says scaled
   pages made to catch query variations can break the scaled-content-abuse
   policy. Write a few real pages, not 200 generated ones.
4. **Specific, quotable facts.** The GEO paper (Aggarwal et al., 2023) found
   that adding statistics, citations to sources and quotations raised how often
   AI answers used a page. Keyword stuffing did not. Write sentences a model can
   lift whole: "Wrenchy is an iPhone app that…", "As of October 2026, Wrenchy
   costs…".
5. **Third-party mentions carry most of the weight for "best X" questions.**
   Owned sites and listings are each roughly 40-45% of AI citations (Yext, a
   vendor). For list questions the model repeats the roundups. Google warns that
   *inauthentic* mentions don't help, so earn real ones.
6. **Not needed (Google says so):** `llms.txt`, AI-specific schema, "chunking"
   content, a special writing style. Structured data is still worth adding for
   rich results and to tie the brand together. `llms.txt` is harmless to add
   but low priority.

## Domain

- **Chosen: `wrenchyapp.com`** (user's call, 2026-10-19). Wrenchy only, never
  reused for another project. `wrenchy.app` and `getwrenchy.com` were taken.
  A Wrenchy-only domain ties the name to the app, which matters because a
  repair-shop product called Wrenchy exists.
- Never repurpose it: citations, links and indexed pages build up on the URLs.
  Reusing the domain throws that away and leaves AI answers pointing at the
  wrong product.
- **Extension:** no ranking effect (Google: generic TLDs neither help nor hurt).
  `.com` is the most typed and trusted.
- **Ownership is obvious by design.** The site is the app's own site, so every
  page that compares or ranks apps is plainly by the maker (16 CFR 465.6 bans
  implying an owned site gives independent reviews). Bylines are real people.
  No invented "independent" writers.

## Stack

- Static site generator (Astro), output as plain HTML, no client JS needed to
  read any fact. Cloudflare Pages or Vercel, free tier.
- A separate repo or `site/` in this one. Separate is cleaner, and keeps the site
  out of OTA and EAS builds.
- Lighthouse 95+ on mobile, no layout shift, every image with `width`/`height`
  and alt text.

## Pages (v1, about 15)

| Path | Purpose | Notes |
|---|---|---|
| `/` | What it is, for whom, the App Store link | See "Home page" below |
| `/pricing` | Plans and prices "as of <date>" | Weekly $3.99, yearly $39.99, monthly. Check current prices in RevenueCat before writing |
| `/privacy` | Replaces the gist | Same text. Say plainly what leaves the phone (recall lookup sends make, model and year to api.nhtsa.gov) |
| `/terms` | Points to Apple's standard EULA, plus subscription terms | |
| `/support` | Contact email, FAQ, restoring purchases, CSV export | Replaces the Google Form (keep the form linked if wanted) |
| `/about` | Who makes it, when it launched (2026), where, contact | Entity page: one paragraph of plain facts, links to the App Store, TikTok, Product Hunt |
| `/compare/carfax-car-care` | Wrenchy vs CARFAX Car Care | See "Comparison pages" |
| `/compare/simply-auto` | Wrenchy vs Simply Auto | |
| `/compare/drivvo` | Wrenchy vs Drivvo | |
| `/best-car-maintenance-apps` | An honest roundup, Wrenchy disclosed as ours | Name where each app is the better pick. Keep it honest: a self-promotional list is the kind of page that loses trust |
| `/guides/` (index plus about 8) | Maintenance guides built from the in-app service explainers | Oil change interval, tire rotation, brake pads, transmission fluid, coolant, cabin and engine air filter, "what to record when you service your car", "service records when selling a car" |

Later, only if v1 gets impressions: more guides, a "my car at 60,000 miles"
page per mileage band, a localized site for the main non-English markets.

### Home page

```
<h1>Wrenchy: Car Service Log for iPhone</h1>
<p>Wrenchy is an iPhone app for keeping your car's service history: every oil
change, tire rotation and repair, with date, mileage, cost and receipt photos.
It reminds you when each service is due by date or mileage, works for any
number of vehicles, and keeps everything on your phone with no account.</p>
[App Store badge]

<h2>What's the easiest way to keep track of car maintenance?</h2>
<p>An "it depends" answer of 100 words or fewer: paper logbook vs CARFAX (auto
history from network shops) vs a log app. Wrenchy fits people who do their own
work or use any mechanic and want records they control.</p>

<h2>What Wrenchy does</h2>  (features as text list, screenshots with alt)
<h2>Who it's for</h2>
<h2>How much it costs</h2>  (as of <month year>)
<h2>Questions</h2>          (FAQ: export? multiple cars? Android? data loss? )
```

- No slogans in headings. "Your service records, kept forever" can stay as a
  line of copy, but the first sentence on the page is the definition.
- Reviews and quotes (App Store reviews, with permission) as selectable text,
  not images.
- Smart App Banner: `<meta name="apple-itunes-app" content="app-id=6797103341">`.

### Comparison pages

- First heading after the H1 is the question as typed: "Which is better,
  CARFAX Car Care or Wrenchy?" Then an "it depends" answer of 100 words or
  fewer that gives the competitor its real wins. CARFAX is free, has 4.8★ from
  128K ratings, and fills in history from its network of shops. Then a feature
  table and a "who should pick which" section.
- Use the positioning already decided in DECISIONS.md (Versus CARFAX):
  Wrenchy logs what CARFAX can't see (DIY work, any mechanic, your own
  intervals, no account).
- **Trademark:** naming a competitor on a website to compare facts is common
  and generally allowed (nominative use). It is different from the App Store
  metadata rule in DECISIONS.md. No competitor logos or screenshots, no claims
  that can't be backed up, and date every fact ("as of October 2026").

### Guides

- Start from the approved explainer copy
  (`docs/superpowers/specs/2026-10-13-service-explainers-design.md`), then
  expand: typical intervals with sources (owner's manuals, manufacturer pages,
  AAA), DIY vs shop, typical cost range with a date, signs it's due.
- Each guide ends with a short, honest line on logging it in Wrenchy.
  No pop-ups.
- Byline, "Published" and "Updated" dates at the top. Update only when
  something actually changes. Bumping dates with no real change is the kind of
  manipulation Google warns about.

## Technical checklist

- `robots.txt`: allow everything, and list the AI crawlers explicitly so a
  later rule doesn't block them by accident:

  ```
  User-agent: *
  Allow: /

  User-agent: OAI-SearchBot
  Allow: /
  User-agent: ChatGPT-User
  Allow: /
  User-agent: GPTBot
  Allow: /
  User-agent: PerplexityBot
  Allow: /
  User-agent: Claude-SearchBot
  Allow: /
  User-agent: ClaudeBot
  Allow: /
  User-agent: meta-webindexer
  Allow: /
  User-agent: Google-Extended
  Allow: /

  Sitemap: https://<domain>/sitemap.xml
  ```

  The training bots (`GPTBot`, `ClaudeBot`, `Google-Extended`) are allowed on
  purpose: a small app wants future models to know it exists.
- Check that Cloudflare's "block AI bots" / bot-fight setting is **off**. It
  blocks the crawlers above by default on some plans.
- `sitemap.xml` with `lastmod`, canonical tags, one URL per page, HTTPS only.
- JSON-LD: `MobileApplication` (name, operatingSystem iOS,
  applicationCategory, offers with price and currency, `sameAs` App Store URL),
  `Organization` (name, logo, `sameAs` App Store, TikTok, Product Hunt),
  `FAQPage` where there's a real FAQ, `Article` with dates on guides.
  `aggregateRating` only if it matches the App Store rating and is kept
  current.
- Open Graph and Twitter cards on every page.
- Google Search Console (verify the domain, submit the sitemap) and Bing
  Webmaster Tools (import from GSC, turn on IndexNow).
- Run a link checker on every deploy (`lychee` in CI). No broken links.
- `llms.txt`: optional, a 20-line summary with links. No search engine is known
  to use it.

## Off-site (where the "best app" answers come from)

In priority order:

1. **App Store page.** AI answers often link apps.apple.com. More ratings
   help, and the in-app rating ask already shipped. Metadata changes wait for
   the `app_design` read (DECISIONS.md, "Store screenshots").
2. **Roundup editors.** AAA (`acg.aaa.com` best car maintenance apps, updated
   Jan 2026), MaintainAhead, CarCody, Gerald. Email with a short pitch, the
   site link, a press kit and a free promo code. Skip pay-to-rank lists
   (Worldmetrics-style).
3. **Reddit.** r/cars, r/MechanicAdvice, r/Cartalk, r/personalfinance threads
   asking how to track maintenance. Answer as the developer, disclosed, only
   where it fits. Reddit is one of the sources AI answers cite most.
4. **Listings that pin down the name:** Product Hunt launch, AlternativeTo
   (as an alternative to CARFAX Car Care, Simply Auto, Drivvo), a press kit
   page. Always use the full name "Wrenchy: Car Service Log" with the App Store
   link.
5. **TikTok accounts:** link to the site in each bio.

Don't buy mentions or seed fake reviews. Google says inauthentic mentions don't
help much, and they're a ban risk on Reddit and the App Store.

## App Store metadata changes (gated)

- Marketing URL and support URL → the new site; privacy URL → `/privacy`.
  These are store-page edits. The privacy URL sits in App Info; the marketing
  and support URLs are version metadata. Ship them with the next version
  (1.3.2) after deciding whether they touch the `app_design` read (they don't
  change what users see on the product page, so they likely don't). User's
  call.
- No description or keyword changes until the read lands.

## Measuring

- Baseline now: ask the same 10 prompts in ChatGPT, Perplexity, Google AI Mode,
  Meta AI and Claude, and record whether Wrenchy appears and what is said.
  Repeat monthly. Prompts: "best car maintenance app", "app to track car
  service history", "car maintenance log app iPhone", "CARFAX Car Care
  alternative", "app to track oil changes", "maintenance tracker without
  account", plus the German, Spanish and Japanese versions for the top
  non-English markets.
- Search Console: impressions, clicks, and its generative AI performance
  report. Bing Webmaster: the same.
- Referrals: ChatGPT links carry `utm_source=chatgpt.com`. Log referrers to the
  site (Cloudflare Web Analytics or Plausible, no cookies) and App Store
  "Web referrer" sources in App Store Connect analytics.
- Expect months, not weeks.

## Order of work

1. Buy `wrenchyapp.com`.
2. Build `/`, `/privacy`, `/support`, `/about`, `/pricing`, robots, sitemap,
   JSON-LD. Submit to GSC and Bing. Record the prompt baseline.
3. Three comparison pages and the roundup.
4. Guides, two a week, from the explainer copy.
5. Off-site outreach once the site is live (editors need something to link to).
6. Store URLs updated with 1.3.2, if the user approves.

## Sources

- Google, AI optimization guide (updated 2026-07-10):
  https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- OpenAI crawlers (OAI-SearchBot, GPTBot, ChatGPT-User):
  https://developers.openai.com/docs/gptbot
- Meta crawlers (meta-webindexer, meta-externalagent):
  https://developers.facebook.com/docs/sharing/webmasters/web-crawlers
- Aggarwal et al., "GEO: Generative Engine Optimization" (2023):
  https://arxiv.org/abs/2311.09735
- GEO survey 2023–2026: https://arxiv.org/pdf/2607.14035
- AAA car maintenance apps roundup:
  https://www.acg.aaa.com/connect/blogs/4c/auto/best-car-maintenance-apps
- TLD and ranking (Mueller via techmagnate):
  https://www.techmagnate.com/blog/top-level-domain-extension-com-vs-org-vs-net-vs-co-vs-io/
