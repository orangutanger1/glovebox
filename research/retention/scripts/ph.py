"""PostHog HogQL helper. Key from ~/.omp/posthog/car.json, never printed."""
import json, sys, urllib.request
from pathlib import Path

PH = json.load(open(Path.home() / ".omp/posthog/car.json"))
DEV = "$RCAnonymousID:b970276df6f24532984df5792b32a262"


def hogql(sql, timeout=300):
    req = urllib.request.Request(
        f"https://us.posthog.com/api/projects/{PH['projectId']}/query/",
        data=json.dumps({"query": {"kind": "HogQLQuery", "query": sql}}).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {PH['personalApiKey']}"})
    r = json.load(urllib.request.urlopen(req, timeout=timeout))
    return r["results"], r.get("columns")


if __name__ == "__main__":
    rows, cols = hogql(sys.stdin.read())
    print(cols)
    for r in rows:
        print(r)
