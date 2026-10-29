"""Export RevenueCat per-customer events for every PostHog buyer id -> data/raw/rc_events.jsonl"""
import json, time, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from ph import hogql, DEV

KEY = open(Path.home() / ".omp/revenuecat/car.key").read().strip()
BASE = "https://api.revenuecat.com/v2/projects/projf0d996da"
OUT = Path(__file__).resolve().parents[1] / "data/raw"


def get(url):
    for attempt in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(
                url, headers={"Authorization": f"Bearer {KEY}"}), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(2 + attempt * 3); continue
            raise


rows, _ = hogql(f"""select person_id, groupUniqArray(distinct_id) from events
  where distinct_id != '{DEV}' and person_id in (
    select person_id from events where event in ('subscription_success','paywall_purchase_started'))
  group by person_id limit 5000""")
n = 0
with open(OUT / "rc_events.jsonl", "w") as f:
    for pid, ids in rows:
        for cid in ids:
            if not cid.startswith("$RCAnonymousID"):
                continue
            url = f"{BASE}/customers/{urllib.parse.quote(cid, safe='')}/events?limit=100"
            while url:
                try:
                    r = get(url)
                except urllib.error.HTTPError as e:
                    if e.code == 404: break
                    raise
                for it in r["items"]:
                    f.write(json.dumps({"person_id": pid, "customer_id": cid, **it}) + "\n"); n += 1
                url = ("https://api.revenuecat.com" + r["next_page"]) if r.get("next_page") else None
print("events", n, "people", len(rows))
