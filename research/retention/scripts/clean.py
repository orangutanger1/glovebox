"""Clean the raw exports into data/clean/.

  events.parquet   one row per event: merged person, period tags, the props we use
  people.parquet   one row per real person: install cohort, pre-paywall answers,
                   funnel outcomes, purchase and RevenueCat history, return days
  periods.csv      the ship-log periods used for tagging (from the register)

Cleaning rules
  - drop the dev device and sandbox testers (any person with a SANDBOX RevenueCat
    event, plus the two known tester ids)
  - merge split identities: PostHog person_id first, then union persons that
    RevenueCat says are one customer (aliases)
  - tag every event with the period its *bundle* belongs to, from ota_created_at
    (an OTA applies on the next launch, so the bundle, not the clock, decides
    what the user saw); embedded bundles without it fall back to the event time

Run: python3 scripts/clean.py
"""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN = ROOT / "data/raw", ROOT / "data/clean"
CLEAN.mkdir(parents=True, exist_ok=True)

DEV = "$RCAnonymousID:b970276df6f24532984df5792b32a262"
TESTER_PREFIXES = ("$RCAnonymousID:4fdcd0",)
TESTER_PERSONS = ("a8bbffd4",)

# Funnel boundaries from docs/superpowers/specs/2026-08-26-funnel-comparability-register.md
# (publish time of the OTA that opened each period, UTC). Only boundaries that
# change what a new install sees before or at the paywall, or what a buyer gets.
PERIODS = [
    ("p0_presale",       "2026-08-24 00:00", "before subscription_success was honest (register 09-17); sales from RevenueCat only"),
    ("p1_week_headline", "2026-09-18 00:54", "OTA 01a0b200: sale event honest; exit offer $29.99/yr led by per-week figure; symptoms/payoff A/B"),
    ("p2_year_headline", "2026-09-24 23:18", "OTA 01a0d5a2..01a0d6ca: yearly headline, catch-up, recalls, check-in, glovebox; paywall_preview A/B"),
    ("p3_rows_all",      "2026-09-30 21:42", "OTA 01a0f442: benefit rows for everyone"),
    ("p4_short_flow",    "2026-10-01 22:29", "OTA 01a0f993/01a0f9c8: shorter onboarding; exit_offer_plans A/B; 1.3.0 widget build"),
    ("p5_app_design",    "2026-10-13 06:37", "OTA 01a133f8: app_design A/B; exit offer yearly only"),
    ("p6_reminders",     "2026-10-25 22:00", "OTA 01a174e3/01a1751b: reminders reworked (post-purchase only), privacy link"),
]
P_START = pd.to_datetime([p[1] for p in PERIODS], utc=True)
P_NAME = [p[0] for p in PERIODS]


def period_of(ts):
    i = np.searchsorted(P_START.values, ts.values, side="right") - 1
    return pd.Series(np.array(P_NAME)[np.clip(i, 0, None)], index=ts.index)


KEEP_PROPS = ["route", "quiz_step", "first_view", "offering", "plan", "outcome", "result", "reason",
              "trigger", "source", "heard_from", "experiment", "variant", "ms", "option", "alert",
              "answer_year", "answer_drive", "answer_service", "answer_when", "answer_tracking",
              "answer_worries", "answer_worries_count", "answer_has_make", "answer_has_model",
              "exp_onboarding_symptoms", "exp_onboarding_payoff", "exp_paywall_preview",
              "exp_exit_offer_plans", "exp_app_design", "ota_update_id", "ota_created_at",
              "ota_is_embedded", "$app_version", "$app_build", "$geoip_country_code", "$os_version"]


def load_events():
    rows = []
    with open(RAW / "ph_events.jsonl") as f:
        for line in f:
            e = json.loads(line)
            p = e["props"] or {}
            r = {"uuid": e["uuid"], "ts": e["ts"], "event": e["event"],
                 "person_id": e["person_id"], "distinct_id": e["distinct_id"]}
            for k in KEEP_PROPS:
                v = p.get(k)
                r[k.lstrip("$")] = None if v is None else str(v)
            rows.append(r)
    ev = pd.DataFrame(rows)
    ev["ts"] = pd.to_datetime(ev["ts"], utc=True, format="ISO8601")
    return ev


def load_rc():
    return [json.loads(l) for l in open(RAW / "rc_events.jsonl")]


class UF:
    def __init__(self): self.p = {}
    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]; x = self.p[x]
        return x
    def union(self, a, b): self.p[self.find(a)] = self.find(b)


def main():
    ev = load_events()
    rc = load_rc()
    n0, p0 = len(ev), ev.person_id.nunique()

    # --- testers -----------------------------------------------------------
    sandbox_ids = {e["customer_id"] for e in rc if e["body"].get("environment") == "SANDBOX"}
    did_person = ev.groupby("distinct_id").person_id.first()
    tester_persons = set(did_person[did_person.index.isin(sandbox_ids | {DEV})])
    tester_persons |= set(ev.loc[ev.distinct_id.str.startswith(TESTER_PREFIXES), "person_id"])
    tester_persons |= {p for p in ev.person_id.unique() if p.startswith(TESTER_PERSONS)}
    ev = ev[~ev.person_id.isin(tester_persons) & (ev.distinct_id != DEV)]

    # --- identity merge ----------------------------------------------------
    uf = UF()
    for p in ev.person_id.unique():
        uf.find(p)
    for e in rc:
        ids = set(e["body"].get("aliases") or []) | {e["body"].get("original_app_user_id"), e["customer_id"]}
        ps = {did_person.get(i) for i in ids if i in did_person.index} - {None} - tester_persons
        ps = list(ps)
        for q in ps[1:]:
            uf.union(ps[0], q)
    ev["person"] = ev.person_id.map(uf.find)
    merged = ev.person_id.nunique() - ev.person.nunique()

    # --- period tags -------------------------------------------------------
    created = pd.to_datetime(ev.ota_created_at, utc=True, errors="coerce", format="ISO8601")
    bundle_ts = created.fillna(ev.ts)
    ev["bundle_period"] = period_of(bundle_ts)
    ev["clock_period"] = period_of(ev.ts)
    ev = ev.sort_values(["person", "ts"]).reset_index(drop=True)
    ev.to_parquet(CLEAN / "events.parquet", index=False)
    pd.DataFrame(PERIODS, columns=["period", "starts_utc", "what"]).to_csv(CLEAN / "periods.csv", index=False)

    people = build_people(ev, rc, uf, did_person)
    people.to_parquet(CLEAN / "people.parquet", index=False)
    people.to_csv(CLEAN / "people.csv", index=False)

    print(f"events {n0} -> {len(ev)}; persons {p0} -> {ev.person.nunique()} "
          f"(testers dropped {len(tester_persons)}, merged {merged})")
    print(people.groupby("install_period")[["tapped", "paid_ph", "paid_rc"]].agg(["count", "sum"]))


def build_people(ev, rc, uf, did_person):
    g = ev.groupby("person")
    first = g.ts.min()
    P = pd.DataFrame({"install_ts": first})
    P["install_period"] = g.bundle_period.first()
    P["install_clock_period"] = period_of(P.install_ts)
    P["app_version"] = g.app_version.first()
    P["country"] = g.geoip_country_code.agg(lambda s: s.dropna().iloc[0] if s.notna().any() else None)
    P["os_major"] = g.os_version.agg(lambda s: s.dropna().iloc[0].split(".")[0] if s.notna().any() else None)
    P["install_hour_utc"] = P.install_ts.dt.hour
    P["last_ts"] = g.ts.max()

    # experiment arms (assignment rows, the canonical source)
    ea = ev[ev.event == "experiment_assigned"].dropna(subset=["experiment"])
    arms = ea.groupby(["person", "experiment"]).variant.first().unstack()
    for c in arms.columns:
        P["arm_" + c] = arms[c]

    # first main-paywall moment: predictors must come before it
    pw = ev[(ev.event == "paywall_presented")]
    P["first_paywall_ts"] = pw.groupby("person").ts.min()
    pre = ev.merge(P[["first_paywall_ts"]], left_on="person", right_index=True)
    pre = pre[pre.first_paywall_ts.isna() | (pre.ts < pre.first_paywall_ts)]
    gp = pre.groupby("person")

    qa = pre[pre.event == "quiz_answered"]
    def last_answer(col):
        s = qa.dropna(subset=[col]).groupby("person")[col].last()
        return s
    P["car_year"] = pd.to_numeric(last_answer("answer_year"), errors="coerce")
    P["drive"] = last_answer("answer_drive")
    P["last_service"] = last_answer("answer_service")
    P["last_service_when"] = last_answer("answer_when")
    P["tracking"] = last_answer("answer_tracking")
    P["worries"] = last_answer("answer_worries")
    P["worries_n"] = pd.to_numeric(last_answer("answer_worries_count"), errors="coerce")
    P["has_make"] = last_answer("answer_has_make")
    P["has_model"] = last_answer("answer_has_model")
    src = pre[pre.event == "source_answered"].groupby("person").source.last()
    P["source"] = src
    P["notif"] = pre[pre.event == "notification_permission"].groupby("person").outcome.last()
    P["n_back"] = gp.apply(lambda d: (d.event == "onboarding_step_back").sum())
    P["n_blocked"] = gp.apply(lambda d: (d.event == "onboarding_step_blocked").sum())
    P["n_steps"] = gp.apply(lambda d: ((d.event == "onboarding_step_viewed") & (d.first_view == "True")).sum())
    P["onb_seconds"] = (P.first_paywall_ts - P.install_ts).dt.total_seconds()
    P["n_sessions_pre"] = gp.apply(lambda d: (d.event.isin(["Application Opened", "Application Became Active"])).sum())

    # funnel outcomes
    def first_ts(mask):
        return ev[mask].groupby("person").ts.min()
    P["saw_main_ts"] = first_ts((ev.event == "paywall_presented") & (ev.offering == "current"))
    P["saw_offer_ts"] = first_ts((ev.event == "paywall_presented") & (ev.offering == "discount"))
    P["tap_ts"] = first_ts(ev.event == "paywall_purchase_started")
    P["tap_main_ts"] = first_ts((ev.event == "paywall_purchase_started") & (ev.offering == "current"))
    P["paid_ts_ph"] = first_ts((ev.event == "subscription_success") & ev.plan.notna())
    P["tapped"] = P.tap_ts.notna()
    P["tapped_main"] = P.tap_main_ts.notna()
    P["saw_main"] = P.saw_main_ts.notna()
    P["paid_ph"] = P.paid_ts_ph.notna()
    obj = ev[ev.event == "paywall_objection"].groupby("person").reason.agg(lambda s: "|".join(s.dropna()))
    P["objection"] = obj
    cc = ev[ev.event == "customer_center_survey"].groupby("person").option.agg(lambda s: "|".join(s.dropna()))
    P["cancel_survey"] = cc
    P["cc_refund_started"] = P.index.isin(ev.loc[ev.event == "customer_center_refund_started", "person"])

    # RevenueCat history per merged person (production only)
    rcp = defaultdict(list)
    for e in rc:
        if e["body"].get("environment") != "PRODUCTION":
            continue
        pid = did_person.get(e["customer_id"]) or e["person_id"]
        rcp[uf.find(pid)].append(e)
    recs = {}
    for pid, es in rcp.items():
        es.sort(key=lambda e: e["body"]["event_timestamp_ms"])
        t = lambda typ: [e for e in es if e["type"] == "PURCHASES_" + typ]
        ms = lambda e, k="event_timestamp_ms": pd.Timestamp(e["body"][k], unit="ms", tz="UTC")
        ini = t("INITIAL_PURCHASE")
        if not ini:
            continue
        i0 = ini[0]
        can = t("CANCELLATION")
        exp = t("EXPIRATION")
        recs[pid] = {
            "paid_rc": True,
            "rc_product": i0["body"]["product_id"],
            "rc_offering": i0["body"].get("presented_offering_id"),
            "rc_price": i0["body"].get("price"),
            "rc_purchase_ts": ms(i0, "purchased_at_ms"),
            "rc_first_expiry_ts": ms(i0, "expiration_at_ms"),
            "rc_cancel_ts": ms(can[0]) if can else pd.NaT,
            "rc_cancel_reason": can[0]["body"].get("cancel_reason") if can else None,
            "rc_refunded": any(e["body"].get("cancel_reason") == "CUSTOMER_SUPPORT" for e in can),
            "rc_renewals": len(t("RENEWAL")),
            "rc_expired_ts": ms(exp[0]) if exp else pd.NaT,
            "rc_country": i0["body"].get("country_code"),
        }
    R = pd.DataFrame.from_dict(recs, orient="index")
    P = P.join(R)
    P["paid_rc"] = P.paid_rc.fillna(False).astype(bool)

    # return after purchase: distinct UTC-agnostic 24h days with any foreground event
    fg = ev[ev.event.isin(["Application Opened", "Application Became Active", "service_logged",
                           "home_first_view", "notification_opened", "explainer_opened"])]
    buy = P.rc_purchase_ts.fillna(P.paid_ts_ph)
    fg = fg.merge(buy.rename("buy_ts"), left_on="person", right_index=True)
    fg = fg[fg.buy_ts.notna()]
    fg["day"] = ((fg.ts - fg.buy_ts).dt.total_seconds() // 86400).astype(int)
    days = fg[fg.day >= 1].groupby("person").day.agg(lambda s: sorted(set(s)))
    P["buy_ts"] = buy
    P["return_days"] = days
    P["returned_d1_7"] = P.return_days.apply(lambda d: isinstance(d, list) and any(1 <= x <= 7 for x in d))
    P["returned_d1_2"] = P.return_days.apply(lambda d: isinstance(d, list) and any(1 <= x <= 2 for x in d))
    P["logged_service"] = P.index.isin(ev.loc[ev.event == "service_logged", "person"])
    P["opened_notification"] = P.index.isin(ev.loc[ev.event == "notification_opened", "person"])
    P.index.name = "person"
    return P.reset_index()


if __name__ == "__main__":
    main()
