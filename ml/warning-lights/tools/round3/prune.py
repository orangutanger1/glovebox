# backward elimination of views by val mAP (mean fusion, crops weight 1); prints val/test/c2 at each step
import json, subprocess, sys, os
S = os.path.dirname(__file__); M = f"{S}/ms"
def files(v, split):
    r, k = v.split(":")
    if k == "cr": return f"{M}/{r}_cr_{ {'val':'val','test':'test','c2':'c2'}[split]}.json"
    if split == "val": return {"640": f"runs/{r}/pred_val/bbox.json", "zo": f"{M}/{r}_zo_val.json"}.get(k, f"{M}/{r}_{k}_val/bbox.json")
    if split == "test": return {"640": f"runs/{r}/pred_test/bbox.json", "zo": f"{M}/{r}_zo_test.json"}.get(k, f"{M}/{r}_{k}_test/bbox.json")
    return {"zo": f"{M}/{r}_c2zo.json"}.get(k, f"{M}/{r}_{k}_c2/bbox.json")
def score(views, full=False):
    tag = "p_" + "_".join(v.replace(":", "") for v in views)
    for sp in (["val", "test", "c2"] if full else ["val"]):
        out = f"{S}/fu/{tag}_{sp}.json"
        if not os.path.exists(out):
            subprocess.run([".venv/bin/python", f"{S}/fuse.py", out, "mean", "1", ",".join(files(v, sp) for v in views)], check=True, capture_output=True)
    v = f"{S}/fu/{tag}_val.json"
    if not full:
        import importlib; sys.path.insert(0, "."); from wl.evaluate import evaluate
        from wl.postprocess import red_priority; from wl.catalog import load_catalog
        cat = load_catalog("classes.yaml"); g = json.load(open("data/v1/labels/val/annotations.json"))
        return evaluate(red_priority(json.load(open(v)), cat), g, cat)["map50"]
    o1 = subprocess.run([".venv/bin/python", f"{S}/score2.py", ".", tag, v, f"{S}/fu/{tag}_test.json", "rp"], capture_output=True, text=True).stdout.strip().splitlines()[-1]
    o2 = subprocess.run([".venv/bin/python", f"{S}/score2.py", ".", tag, v, f"{S}/fu/{tag}_c2.json", "rp"], capture_output=True, text=True, env={**os.environ, "TESTGT": "data/check2/v1/labels/test/annotations.json"}).stdout.strip().splitlines()[-1]
    return o1.split("|", 1)[1] + " || c2 " + o2.split("|")[1]
views = [f"{r}:{k}" for r in ("v640d", "v640e") for k in ("640", "832", "1024", "zo", "cr")]
while len(views) > 1:
    base = score(views); print(f"{len(views)} views  val mAP {base:.4f}  {views}", flush=True); print("   ", score(views, True), flush=True)
    cand = sorted(((score([w for w in views if w != v]), v) for v in views), reverse=True)
    views = [w for w in views if w != cand[0][1]]
