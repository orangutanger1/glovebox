#!/usr/bin/env python3
"""Pull the growth tracker's numbers into research/geo/growth/*.json.

Sources (all read-only):
  PostHog     installs and the purchase funnel, source answers, app_design arms
  RevenueCat  revenue, new paid subscriptions, active subscriptions
  Cloudflare  wrenchyapp.com page requests, per page, and crawler hits
  panel       AI-answer identity rates, from research/geo/identity-*.md (by hand)

Days are UTC everywhere. The dev device is excluded and people are counted by
person_id (see the posthog-hogql-access notes). Cloudflare keeps per-request
detail for about 30 days on this plan, so site files merge with what is already
on disk: a day once pulled is kept.

Run:  python3 research/geo/scripts/growth_snapshot.py [--since 2026-10-05]
Then upload the files to the Wrenchy Growth Tracker dashboard.
"""
import argparse, datetime as dt, json, re, subprocess, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "growth"
LAUNCH = "2026-10-19"  # wrenchyapp.com went live
DEV = "$RCAnonymousID:b970276df6f24532984df5792b32a262"
RC_PROJECT = "projf0d996da"
CF_ZONE = "7ebe7978745eaca044a235e76cc28db7"
SITE_REPO = Path.home() / "wrenchyapp-site"


def post(url, body, headers):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", **headers})
    return json.load(urllib.request.urlopen(req, timeout=180))


def get(url, headers):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=180))


# --- PostHog -----------------------------------------------------------------

PH = json.load(open(Path.home() / ".omp/posthog/car.json"))


def hogql(sql):
    return post(f"https://us.posthog.com/api/projects/{PH['projectId']}/query/",
                {"query": {"kind": "HogQLQuery", "query": sql}},
                {"Authorization": f"Bearer {PH['personalApiKey']}"})["results"]


def app_daily(since):
    # One row per UTC day: distinct people reaching each step that day.
    sql = f"""
    select toDate(timestamp) d,
      count(distinct if(event = 'experiment_assigned', person_id, null)),
      count(distinct if(event = 'paywall_presented', person_id, null)),
      count(distinct if(event = 'paywall_presented' and properties.offering = 'current', person_id, null)),
      count(distinct if(event = 'paywall_purchase_started', person_id, null)),
      count(distinct if(event = 'subscription_success' and properties.plan is not null, person_id, null)),
      count(distinct if(event = 'service_logged', person_id, null)),
      count(distinct if(event = 'Application Opened', person_id, null))
    from events
    where timestamp >= '{since}' and distinct_id != '{DEV}'
      and event in ('experiment_assigned', 'paywall_presented', 'paywall_purchase_started',
                    'subscription_success', 'service_logged', 'Application Opened')
    group by d order by d limit 1000"""
    keys = ["installs", "paywall_viewers", "main_paywall_viewers", "buy_tappers", "paid",
            "service_loggers", "app_openers"]
    return [{"day": str(r[0]), **dict(zip(keys, r[1:]))} for r in hogql(sql)]


def sources_daily(since):
    sql = f"""
    select toDate(timestamp) d, properties.source s, count(distinct person_id)
    from events where event = 'source_answered' and timestamp >= '{since}' and distinct_id != '{DEV}'
    group by d, s order by d, s limit 5000"""
    return [{"day": str(d), "source": s or "unknown", "people": n} for d, s, n in hogql(sql)]


def arms(since):
    # app_design read counts installs on 1.3.1 or later only (DECISIONS): the
    # build is the one the person installed (their experiment_assigned row), so
    # a 1.3.0 install that updated still counts as "before 1.3.1".
    sql = f"""
    select properties.exp_app_design arm,
      if(person_id in (select person_id from events where event = 'experiment_assigned'
                         and properties.$app_version >= '1.3.1'), '1.3.1+', 'before 1.3.1') build,
      count(distinct if(event = 'paywall_presented' and properties.offering = 'current', person_id, null)),
      count(distinct if(event = 'paywall_purchase_started', person_id, null)),
      count(distinct if(event = 'subscription_success' and properties.plan is not null, person_id, null))
    from events
    where timestamp >= '{since}' and distinct_id != '{DEV}'
      and properties.exp_app_design in ('redesign', 'classic')
      and event in ('paywall_presented', 'paywall_purchase_started', 'subscription_success')
    group by arm, build order by build, arm limit 20"""
    return [{"arm": a, "build": b, "main_paywall_viewers": v, "buy_tappers": t, "paid": p}
            for a, b, v, t, p in hogql(sql)]


# --- RevenueCat --------------------------------------------------------------

RC_KEY = (Path.home() / ".omp/revenuecat/car.key").read_text().strip()


def rc_chart(chart, since, until):
    d = get(f"https://api.revenuecat.com/v2/projects/{RC_PROJECT}/charts/{chart}"
            f"?start_date={since}&end_date={until}&resolution=0",
            {"Authorization": f"Bearer {RC_KEY}"})
    names = [m["display_name"] for m in d["measures"]]
    rows = {}
    for v in d["values"]:
        day = dt.datetime.fromtimestamp(v["cohort"], dt.timezone.utc).date().isoformat()
        rows.setdefault(day, {})[names[v["measure"]]] = v["value"]
    return rows


def revenue_daily(since, until):
    rev, new, act = (rc_chart(c, since, until) for c in ("revenue", "actives_new", "actives"))
    out = []
    for day in sorted(set(rev) | set(new) | set(act)):
        n = new.get(day, {})
        out.append({
            "day": day,
            "revenue": rev.get(day, {}).get("Revenue", 0),
            "transactions": rev.get(day, {}).get("Transactions", 0),
            "new_paid": n.get("Total Paid Subscriptions", 0),
            "active_subscriptions": act.get(day, {}).get("Actives"),
        })
    return out


# --- Cloudflare --------------------------------------------------------------

AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-User", "Claude-SearchBot",
           "anthropic-ai", "PerplexityBot", "Perplexity-User", "meta-externalagent", "meta-webindexer",
           "CCBot", "Bytespider", "Amazonbot", "DuckAssistBot", "MistralAI-User", "cohere-ai",
           "Google-CloudVertexBot", "GoogleOther"]
SEARCH_BOTS = ["Googlebot", "bingbot", "Applebot", "YandexBot", "DuckDuckBot", "Baiduspider", "IndexNow"]
OTHER_BOT = re.compile(r"bot|crawl|spider|scan|curl|wget|python|go-http|headless|httpclient|java/|"
                       r"node-fetch|axios|iisec|monitor|preview|facebookexternalhit|slurp", re.I)


def classify(ua):
    for b in AI_BOTS:
        if b.lower() in ua.lower():
            return "ai", b
    for b in SEARCH_BOTS:
        if b.lower() in ua.lower():
            return "search", b
    if OTHER_BOT.search(ua) or not ua:
        return "other_bot", "Other bots and scanners"
    return "browser", "Browsers and unidentified"


def cf_token():
    out = subprocess.run(["npx", "wrangler", "auth", "token"], cwd=SITE_REPO,
                         capture_output=True, text=True, timeout=120).stdout.strip().splitlines()
    return out[-1]


def cf(query, token):
    d = post("https://api.cloudflare.com/client/v4/graphql", {"query": query},
             {"Authorization": f"Bearer {token}"})
    if d.get("errors"):
        raise RuntimeError(d["errors"])
    return d["data"]["viewer"]["zones"][0]


def site(since):
    token = cf_token()
    # Cloudflare's per-request detail only reaches back ~30 days.
    start = max(since, (dt.date.today() - dt.timedelta(days=29)).isoformat())
    groups = cf(f"""{{viewer{{zones(filter:{{zoneTag:"{CF_ZONE}"}}){{
      httpRequestsAdaptiveGroups(limit:10000, filter:{{datetime_geq:"{start}T00:00:00Z",
        edgeResponseContentTypeName:"html", edgeResponseStatus:200}}){{
        count dimensions{{date userAgent clientRequestPath}} }} }} }} }}""", token)["httpRequestsAdaptiveGroups"]
    daily, pages, bots = {}, {}, {}
    for g in groups:
        day, ua, path = g["dimensions"]["date"], g["dimensions"]["userAgent"], g["dimensions"]["clientRequestPath"]
        kind, name = classify(ua)
        row = daily.setdefault(day, {"day": day, "browser": 0, "ai": 0, "search": 0, "other_bot": 0})
        row[kind] += g["count"]
        if kind == "browser":
            k = (day, path)
            pages[k] = pages.get(k, 0) + g["count"]
        if kind in ("ai", "search"):
            k = (day, name, kind)
            bots[k] = bots.get(k, 0) + g["count"]
    return (list(daily.values()),
            [{"day": d, "path": p, "requests": n} for (d, p), n in pages.items()],
            [{"day": d, "crawler": b, "kind": k, "hits": n} for (d, b, k), n in bots.items()])


def merge(name, fresh, days_pulled):
    """Keep days on disk that this pull no longer reaches; replace the rest."""
    path = OUT / name
    old = json.loads(path.read_text()) if path.exists() else []
    kept = [r for r in old if r["day"] not in days_pulled]
    return sorted(kept + fresh, key=lambda r: (r["day"], json.dumps(r, sort_keys=True)))


# --- AI panel ----------------------------------------------------------------

def identity():
    # Hand-scored per panel run; add a row here after each run (~monthly).
    return [{"run": "2026-10-19", "engines": 7, "p8_right": 6, "p8_answers": 15,
             "p9_facts_right": 6, "p9_answers": 16, "glovebox_mentions": 5, "answers": 36,
             "site_cited": 0}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-10-05")
    a = ap.parse_args()
    today = dt.date.today().isoformat()
    OUT.mkdir(exist_ok=True)
    files = {
        "app_daily.json": app_daily(a.since),
        "sources_daily.json": sources_daily(a.since),
        "app_design_arms.json": arms("2026-10-13"),
        "revenue_daily.json": revenue_daily(a.since, today),
        "ai_identity.json": identity(),
    }
    daily, pages, bots = site(LAUNCH)
    pulled = {r["day"] for r in daily}
    files["site_daily.json"] = merge("site_daily.json", daily, pulled)
    files["site_pages_daily.json"] = merge("site_pages_daily.json", pages, pulled)
    files["crawlers_daily.json"] = merge("crawlers_daily.json", bots, pulled)
    for name, rows in files.items():
        (OUT / name).write_text(json.dumps(rows, indent=1) + "\n")
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
