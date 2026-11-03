#!/usr/bin/env python3
"""Upload a creative asset (header / search results art) to Wrenchy's App Asset Library.

Upload only: reserve -> PUT -> commit -> wait for processing. It creates no placement
and submits nothing; placing it on a version, CPP or PPO treatment is a separate step.
Reads the API key from ~/.asc/config.json.

    python3 store/creative/upload.py <file.png> "<reference name>"
"""
import base64, json, os, sys, time, urllib.error, urllib.request
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

APP_ID = "6797103341"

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


def main():
    path, name = Path(sys.argv[1]), sys.argv[2]
    data = path.read_bytes()
    lib = api("GET", f"/v1/apps/{APP_ID}/assetLibrary")["data"]["id"]
    img = api("POST", "/v1/appAssetLibraryImages", {"data": {
        "type": "appAssetLibraryImages",
        "attributes": {"fileName": path.name, "fileSize": len(data), "category": "CREATIVE_ASSETS", "referenceName": name},
        "relationships": {"assetLibrary": {"data": {"type": "appAssetLibraries", "id": lib}}}}})["data"]
    iid = img["id"]
    print("reserved", iid)
    for op in img["attributes"]["uploadOperations"]:
        chunk = data[op["offset"]:op["offset"] + op["length"]]
        req = urllib.request.Request(op["url"], method=op["method"], data=chunk,
                                     headers={h["name"]: h["value"] for h in op.get("requestHeaders") or []})
        urllib.request.urlopen(req).read()
    api("PATCH", f"/v1/appAssetLibraryImages/{iid}", {"data": {"type": "appAssetLibraryImages", "id": iid, "attributes": {"uploaded": True}}})
    print("committed, processing...")
    for _ in range(60):
        a = api("GET", f"/v1/appAssetLibraryImages/{iid}")["data"]["attributes"]
        if a["state"] not in ("AWAITING_UPLOAD", "UPLOAD_COMPLETE"):
            break
        time.sleep(5)
    print(json.dumps({"id": iid, "state": a["state"], "stateDetails": a.get("stateDetails"), "specId": a.get("specId"),
                      "imageAsset": a.get("imageAsset")}, indent=1))


if __name__ == "__main__":
    main()
