import sys, pickle
sys.path.insert(0, '.'); sys.argv=[sys.argv[0]]
from tools.round4.score import score, cards_lamp
D = pickle.load(open(sys.stdin.readline().strip(), 'rb'))
def run(cfg, col=False):
    out=[]
    for sn, data in D.items():
        sub = {i["id"] for i in data["gts"]["images"] if not i["file_name"].startswith("rf-")} if sn=="test" else None
        t,_ = score(data, cards_lamp, cfg, only=sub, use_colour=col, full_labels=(sn=="test"))
        out.append(f"{sn}: right {t['lamp_right']} wrong {t['wrong']} false {t['false']} amb {t['ambiguous']} redsafe {t['red_safe']}/{t['red']}")
    print(cfg, col, " | ".join(out))
for cfg in [{}, {"th_scale":1.3}, {"th_scale":1.6}, {"th_scale":2.0}, {"margin":0.3}, {"margin":0.5}, {"min_side":12}, {"min_side":16}, {"lamp_iou":0.2}, {"lamp_iou":0.4}, {"th_scale":1.3,"margin":0.4}]:
    run(cfg)
