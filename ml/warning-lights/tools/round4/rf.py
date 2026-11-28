import sys, pickle
sys.path.insert(0, '.')
from tools.round4.score import score, cards_lamp, cards_base
D = pickle.load(open(sys.argv[1], 'rb'))
data = D["test"]
sub = {i["id"] for i in data["gts"]["images"] if i["file_name"].startswith("rf-")}
for name, fn, cfg in [("base", cards_base, {}), ("lamp", cards_lamp, {}), ("lamp m.4", cards_lamp, {"margin": 0.4})]:
    t, wp = score(data, fn, cfg, only=sub, full_labels=True)
    print(name, {k: t[k] for k in ("photos","cards","right","wrong","false","dup","ambiguous","lamps","missed","red","red_safe")})
    print("   ", sorted(wp.items(), key=lambda kv: -kv[1])[:8])
import collections
print(collections.Counter(min(i["width"], i["height"])//100*100 for i in data["gts"]["images"]))
for s in ("check2","check3"): print(s, sorted(min(i["width"], i["height"]) for i in D[s]["gts"]["images"])[:5])
