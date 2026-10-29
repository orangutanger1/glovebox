"""Per-person funnel step rates by period (Wilson 95% CI), buyer facts. -> out/describe.json"""
import json
from pathlib import Path
import numpy as np, pandas as pd
from statsmodels.stats.proportion import proportion_confint

ROOT = Path(__file__).resolve().parents[1]
P = pd.read_parquet(ROOT / "data/clean/people.parquet")
P = P[P.install_period != "p0_presale"].copy()
P["period"] = P.install_period.replace({"p3_rows_all": "p4_short_flow", "p6_reminders": "p5_app_design"})
P["saw_offer"] = P.saw_offer_ts.notna()
P["tapped_offer"] = P.tapped & ~P.tapped_main | (P.tap_ts.notna() & P.saw_offer & ~P.tapped_main)
paid_off = P.rc_offering.fillna("") == "discount"


def rate(k, n):
    lo, hi = proportion_confint(k, n, method="wilson") if n else (np.nan, np.nan)
    return {"k": int(k), "n": int(n), "rate": k / n if n else None, "ci": [lo, hi]}


steps = {}
for name, g in list(P.groupby("period")) + [("all", P)]:
    po = paid_off[g.index]
    steps[name] = {
        "installs": int(len(g)),
        "main_paywall | install": rate(g.saw_main.sum(), len(g)),
        "tap main | saw main": rate(g.tapped_main.sum(), g.saw_main.sum()),
        "paid main | tapped main": rate((g.tapped_main & g.paid_rc & ~po).sum(), g.tapped_main.sum()),
        "saw offer | saw main": rate((g.saw_offer & g.saw_main).sum(), g.saw_main.sum()),
        "tap offer | saw offer": rate((g.saw_offer & g.tap_ts.notna() & ~g.tapped_main).sum(), g.saw_offer.sum()),
        "paid offer | saw offer": rate((g.paid_rc & po).sum(), g.saw_offer.sum()),
        "paid | install": rate(g.paid_rc.sum(), len(g)),
    }

A = pd.read_parquet(ROOT / "data/clean/people.parquet")
b = A[A.paid_rc].copy()
h = (b.rc_cancel_ts - b.rc_purchase_ts).dt.total_seconds() / 3600
ota = pd.Timestamp("2026-10-25 22:00", tz="UTC")
pre = b[b.rc_purchase_ts < ota - pd.Timedelta(hours=48)]
facts = {
    "buyers": int(len(b)),
    "cancelled": int(b.rc_cancel_ts.notna().sum()),
    "refunded": int(b.rc_refunded.fillna(False).sum()),
    "cancel_hours": sorted(round(float(x), 1) for x in h.dropna()),
    "cancel_25_36h": int(h.between(24, 36).sum()),
    "cancel_48h_before_reminder_ota": rate((h[pre.index] <= 48).sum(), len(pre)),
    "products": b.rc_product.value_counts().to_dict(),
    "first_renewal_due": int((b.rc_first_expiry_ts < pd.Timestamp("2026-10-28", tz="UTC")).sum()),
    "renewed": int((b.rc_renewals > 0).sum()),
    "cancel_survey": A.cancel_survey.dropna().str.split("|").explode().value_counts().to_dict(),
    "objections": A.objection.dropna().str.split("|").explode().value_counts().to_dict(),
    "buyers_logged_service": int(b.logged_service.sum()),
    "buyers_opened_notification": int(b.opened_notification.sum()),
}
json.dump({"steps": steps, "buyers": facts}, open(ROOT / "out/describe.json", "w"), indent=1, default=str)
for k, v in steps.items():
    print(k, v["installs"], {s: f"{r['k']}/{r['n']}" for s, r in v.items() if s != "installs"})
print(json.dumps(facts, indent=1, default=str))
