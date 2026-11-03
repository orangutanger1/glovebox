#!/usr/bin/env python3
"""Adds the $0.99 first-week introductory offer to `pro_weekly_intro` in every
territory it is sold in (arm b of the `paywall_prices` exit-offer test).

RevenueCat's store-state plans can create free trials but not paid intro
prices, and `asc` cannot reach this endpoint, so this goes to the App Store
Connect API directly. Reads the API key from ~/.asc/config.json.

    python3 store/asc_intro_offer.py          # dry run: prints what it would create
    python3 store/asc_intro_offer.py --apply
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

APP_ID = "6797103341"
PRODUCT_ID = "pro_weekly_intro"
US_PRICE = "0.99"
APPLY = "--apply" in sys.argv

cfg = json.load(open(os.path.expanduser("~/.asc/config.json")))
def pick(*names):
    for n in names:
        for k, v in cfg.items():
            if k.lower().replace("-", "_") == n and v:
                return v
    sys.exit(f"~/.asc/config.json has none of {names}; keys are {sorted(cfg)}")
KEY_ID = pick("key_id", "keyid")
ISSUER = pick("issuer_id", "issuerid", "issuer")
key_src = pick("private_key_path", "key_path", "private_key", "key")
pem = open(os.path.expanduser(key_src)).read() if "BEGIN" not in key_src else key_src
KEY = serialization.load_pem_private_key(pem.encode(), password=None)

def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=")
def token():
    h = b64(json.dumps({"alg": "ES256", "kid": KEY_ID, "typ": "JWT"}).encode())
    now = int(time.time())
    p = b64(json.dumps({"iss": ISSUER, "iat": now, "exp": now + 1000, "aud": "appstoreconnect-v1"}).encode())
    r, s = decode_dss_signature(KEY.sign(h + b"." + p, ec.ECDSA(hashes.SHA256())))
    return (h + b"." + p + b"." + b64(r.to_bytes(32, "big") + s.to_bytes(32, "big"))).decode()

def api(method, path, body=None):
    url = path if path.startswith("http") else "https://api.appstoreconnect.apple.com" + path
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return json.load(r) if r.status != 204 else {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} -> {e.code}: {e.read().decode()[:800]}")

def pages(path):
    while path:
        d = api("GET", path)
        yield from d["data"]
        path = d.get("links", {}).get("next")

sub = None
for g in pages(f"/v1/apps/{APP_ID}/subscriptionGroups?limit=50"):
    for s in pages(f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50"):
        if s["attributes"]["productId"] == PRODUCT_ID:
            sub = s["id"]
if not sub:
    sys.exit(f"{PRODUCT_ID} not found")

existing = list(pages(f"/v1/subscriptions/{sub}/introductoryOffers?limit=200"))
if existing:
    sys.exit(f"{PRODUCT_ID} already has {len(existing)} introductory offer(s); nothing done")

us = next((p for p in pages(f"/v1/subscriptions/{sub}/pricePoints?filter[territory]=USA&limit=200")
           if p["attributes"]["customerPrice"] == US_PRICE), None)
if not us:
    sys.exit(f"no US price point at {US_PRICE}")
points = [(us["id"], "USA")]
for p in pages(f"/v1/subscriptionPricePoints/{us['id']}/equalizations?limit=200&include=territory"):
    points.append((p["id"], p["relationships"]["territory"]["data"]["id"]))

print(f"{PRODUCT_ID} ({sub}): {len(points)} territories, US {US_PRICE} for 1 week, pay as you go")
if not APPLY:
    print("dry run; rerun with --apply")
    sys.exit(0)
failed = []
for point, territory in points:
    try:
        api("POST", "/v1/subscriptionIntroductoryOffers", {"data": {
            "type": "subscriptionIntroductoryOffers",
            "attributes": {"duration": "ONE_WEEK", "offerMode": "PAY_AS_YOU_GO", "numberOfPeriods": 1},
            "relationships": {
                "subscription": {"data": {"type": "subscriptions", "id": sub}},
                "territory": {"data": {"type": "territories", "id": territory}},
                "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": point}},
            }}})
    except SystemExit as e:
        failed.append((territory, str(e)))
print(f"created {len(points) - len(failed)}/{len(points)}")
for t, e in failed[:10]:
    print(" ", t, e)
