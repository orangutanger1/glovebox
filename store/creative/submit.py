#!/usr/bin/env python3
"""Creative-asset review and placement for Wrenchy's header and search results art.

    python3 store/creative/submit.py status                  # every asset's state
    python3 store/creative/submit.py submit                  # one standalone review submission with every unsubmitted asset
    python3 store/creative/submit.py place <version>         # header + search placements on that version, approved assets only

Three sets, each a locale -> asset id map:
  assets.json               header stills (appAssetLibraryImages)
  header_video_assets.json  animated headers (appAssetLibraryVideos), preferred over the still once approved
  search_assets.json        search results stills (appAssetLibraryImages)
A locale without its own asset is placed with its base locale's (FALLBACK; identical art).
"""
import json, sys
from pathlib import Path

exec(open(Path(__file__).with_name("upload.py")).read().split("def main")[0])  # shared ASC auth + api()

ROOT = Path(__file__).resolve().parent


def load(name):
    p = ROOT / name
    return json.load(open(p)) if p.exists() else {}


SETS = {  # name -> (ids, resource type, review item relationship)
    "header": (load("assets.json"), "appAssetLibraryImages", "appAssetLibraryImage"),
    "header_video": (load("header_video_assets.json"), "appAssetLibraryVideos", "appAssetLibraryVideo"),
    "search": (load("search_assets.json"), "appAssetLibraryImages", "appAssetLibraryImage"),
}
FALLBACK = {
    "header": {"en-GB": "en-US", "en-AU": "en-US", "en-CA": "en-US", "es-MX": "es-ES", "fr-CA": "fr-FR"},
    "header_video": {"en-GB": "en-US", "en-AU": "en-US", "en-CA": "en-US", "es-MX": "es-ES", "fr-CA": "fr-FR"},
    # en-GB and en-AU have their own search art ("Tyre"); en-CA spells it "Tire".
    "search": {"en-AU": "en-GB", "en-CA": "en-US", "es-MX": "es-ES", "fr-CA": "fr-FR"},
}


def states(name):
    ids, rtype, _ = SETS[name]
    return {loc: api("GET", f"/v1/{rtype}/{i}")["data"]["attributes"]["state"] for loc, i in ids.items()}


def asset_for(name, loc, st):
    ids = SETS[name][0]
    src = loc if loc in ids else FALLBACK[name].get(loc)
    return (ids[src], src) if src and st.get(src) == "APPROVED" else (None, src)


def submit():
    open_subs = api("GET", f"/v1/reviewSubmissions?filter[app]={APP_ID}"
                           "&filter[state]=READY_FOR_REVIEW,WAITING_FOR_REVIEW,IN_REVIEW,UNRESOLVED_ISSUES")["data"]
    if open_subs:
        sys.exit(f"an open review submission already exists: {[(s['id'], s['attributes']['state']) for s in open_subs]}")
    items = []
    for name, (ids, _, rel) in SETS.items():
        for loc, s in states(name).items():
            if s == "PREPARE_FOR_SUBMISSION":
                items.append((name, loc, rel, ids[loc]))
            elif s != "APPROVED":
                print("not ready, skipped:", name, loc, s)
    if not items:
        sys.exit("nothing to submit")
    sub = api("POST", "/v1/reviewSubmissions", {"data": {"type": "reviewSubmissions", "attributes": {"platform": "IOS"},
              "relationships": {"app": {"data": {"type": "apps", "id": APP_ID}}}}})["data"]["id"]
    for name, loc, rel, aid in items:
        api("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems", "relationships": {
            "reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub}},
            rel: {"data": {"type": rel + "s", "id": aid}}}}})
        print("added", name, loc)
    r = api("PATCH", f"/v1/reviewSubmissions/{sub}", {"data": {"type": "reviewSubmissions", "id": sub, "attributes": {"submitted": True}}})
    print("submitted", sub, r["data"]["attributes"]["state"])


def create(ptype, rel, rtype, aid, lid):
    return api("POST", "/v1/appAssetLibraryPlacements", {"data": {"type": "appAssetLibraryPlacements",
        "attributes": {"placementType": ptype, "placementGroup": "DEFAULT_PROFILE"},
        "relationships": {rel: {"data": {"type": rtype, "id": aid}},
                          "appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": lid}}}}})["data"]


def place(version):
    v = [x for x in api("GET", f"/v1/apps/{APP_ID}/appStoreVersions?limit=10")["data"] if x["attributes"]["versionString"] == version][0]
    locs = {l["attributes"]["locale"]: l["id"] for l in api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")["data"]}
    st = {name: states(name) for name in SETS}
    for loc, lid in sorted(locs.items()):
        # header: the animation if approved, else the still
        vid, _ = asset_for("header_video", loc, st["header_video"])
        if vid:
            p = create("PRODUCT_PAGE_HEADER_ASSET", "video", "appAssetLibraryVideos", vid, lid)
            print("placed header video", loc, p["id"], p["attributes"]["state"])
        else:
            img, src = asset_for("header", loc, st["header"])
            if img:
                p = create("PRODUCT_PAGE_HEADER_ASSET", "image", "appAssetLibraryImages", img, lid)
                print("placed header still", loc, p["id"], p["attributes"]["state"])
            else:
                print("skip header", loc, st["header"].get(src))
        img, src = asset_for("search", loc, st["search"])
        if img:
            p = create("APP_STORE_SEARCH_RESULTS_ASSET", "image", "appAssetLibraryImages", img, lid)
            print("placed search", loc, p["id"], p["attributes"]["state"])
        else:
            print("skip search", loc, st["search"].get(src))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "status":
        print(json.dumps({name: states(name) for name in SETS}, indent=1))
    elif cmd == "submit":
        submit()
    elif cmd == "place":
        place(sys.argv[2])
