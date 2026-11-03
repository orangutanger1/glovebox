#!/usr/bin/env python3
"""Upload a creative video (the animated header) to Wrenchy's App Asset Library.

Same reserve -> PUT -> commit -> wait as upload.py, against appAssetLibraryVideos.
The preview frame is the first frame: the loop's resting state, which matches the
still header. Upload only; no placement, no submission.

    python3 store/creative/upload_video.py <file.mp4> "<reference name>"
"""
import json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

exec(open(Path(__file__).with_name("upload.py")).read().split("def main")[0])  # shared ASC auth + api()


def put(op, data):
    chunk = data[op["offset"]:op["offset"] + op["length"]]
    for attempt in range(3):
        try:
            req = urllib.request.Request(op["url"], method=op["method"], data=chunk,
                                         headers={h["name"]: h["value"] for h in op.get("requestHeaders") or []})
            urllib.request.urlopen(req, timeout=120).read()
            return
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2)


def main():
    path, name = Path(sys.argv[1]), sys.argv[2]
    data = path.read_bytes()
    lib = api("GET", f"/v1/apps/{APP_ID}/assetLibrary")["data"]["id"]
    vid = api("POST", "/v1/appAssetLibraryVideos", {"data": {
        "type": "appAssetLibraryVideos",
        "attributes": {"fileName": path.name, "fileSize": len(data), "category": "CREATIVE_ASSETS",
                       "previewFrameTimeCode": "00:00:00:00", "referenceName": name},
        "relationships": {"assetLibrary": {"data": {"type": "appAssetLibraries", "id": lib}}}}})["data"]
    vid_id = vid["id"]
    print("reserved", vid_id, len(vid["attributes"]["uploadOperations"]), "parts")
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda op: put(op, data), vid["attributes"]["uploadOperations"]))
    api("PATCH", f"/v1/appAssetLibraryVideos/{vid_id}", {"data": {"type": "appAssetLibraryVideos", "id": vid_id,
                                                                   "attributes": {"uploaded": True}}})
    print("committed, processing...")
    for _ in range(120):
        a = api("GET", f"/v1/appAssetLibraryVideos/{vid_id}")["data"]["attributes"]
        # COMPLETE is an intermediate state for videos; done is PREPARE_FOR_SUBMISSION or FAILED.
        if a["state"] in ("PREPARE_FOR_SUBMISSION", "FAILED"):
            break
        time.sleep(5)
    print(json.dumps({"id": vid_id, "state": a["state"], "stateDetails": a.get("stateDetails"),
                      "specId": a.get("specId")}, indent=1))


if __name__ == "__main__":
    main()
