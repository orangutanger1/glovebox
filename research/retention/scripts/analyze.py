"""Model the past and test it on unseen installs.

Rules fixed before looking at the test set (so a 'finding' can't be chosen after):
  - cohort: installs whose first bundle is p1 or later (subscription_success is
    honest from OTA 01a0b200, 2026-09-18 00:54 UTC); paid = RevenueCat
  - TRAIN = installs before CUTOFF, TEST = installs on/after it
  - predictors are only things that happen before the person's first paywall
  - screen: each candidate vs buy tap, stratified by period (Cochran-Mantel-
    Haenszel), Benjamini-Hochberg q<0.10 across all candidates, bootstrap 95% CI
    for the pooled risk difference
  - a finding SURVIVES only if it passes the screen on TRAIN and its TEST risk
    difference has the same sign with a 95% bootstrap CI that excludes 0
  - the multivariable model must beat the naive baseline (train base rate) on
    TEST Brier score with a bootstrap CI that excludes 0

Run: python3 scripts/analyze.py [--cutoff 2026-10-06]
Writes out/results.json and out/*.png.
"""
import argparse, json, warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
CLEAN, OUT = ROOT / "data/clean", ROOT / "out"
OUT.mkdir(exist_ok=True)
RNG = np.random.default_rng(20261028)
B = 2000
NOW = pd.Timestamp("2026-10-28", tz="UTC")

# --- features ---------------------------------------------------------------

def features(P):
    X = pd.DataFrame(index=P.index)
    src = P.source.fillna("unasked")
    X["src_tiktok"] = src == "tiktok"
    X["src_app_store"] = src == "app_store"
    X["src_other"] = src.isin(["other", "instagram", "youtube", "friend"])
    yr = P.car_year
    X["car_pre2010"] = yr < 2010
    X["car_2010_15"] = yr.between(2010, 2015)
    X["car_2016_plus"] = yr >= 2016
    X["car_unknown"] = yr.isna()
    for v in ["low", "average", "high", "very_high"]:
        X[f"drive_{v}"] = P.drive == v
    X["last_oil"] = P.last_service == "Oil Change"
    X["last_other"] = P.last_service == "Other"
    for v, k in [("Just now", "now"), ("Last month", "1mo"), ("3 months ago", "3mo"),
                 ("6 months ago", "6mo"), ("Not sure", "unsure")]:
        X[f"when_{k}"] = P.last_service_when == v
    for v in ["memory", "nothing", "receipts", "spreadsheet", "dealer"]:
        X[f"track_{v}"] = P.tracking == v
    w = P.worries.fillna("")
    for v in ["missed", "bills", "records", "resale", "upsell"]:
        X[f"worry_{v}"] = w.str.contains(v)
    X["worries_3plus"] = P.worries_n >= 3
    X["model_given"] = P.has_model == "True"
    X["notif_granted"] = P.notif == "granted"
    X["notif_denied"] = P.notif == "denied"
    X["went_back"] = P.n_back > 0
    X["was_blocked"] = P.n_blocked > 0
    s = P.onb_seconds
    X["onb_fast"] = s < s.quantile(1 / 3)
    X["onb_slow"] = s > s.quantile(2 / 3)
    X["multi_session_pre"] = P.n_sessions_pre > 1
    X["country_us"] = P.country == "US"
    X["ios_26_plus"] = pd.to_numeric(P.os_major, errors="coerce") >= 26
    h = (P.install_ts.dt.tz_convert("America/Los_Angeles").dt.hour)
    X["install_evening"] = h.between(18, 23)
    X["install_night"] = h.between(0, 5)
    return X.fillna(False).astype(bool)


# --- statistics helpers -------------------------------------------------------

def cmh(x, y, strata):
    """Cochran-Mantel-Haenszel test of x vs y across strata; returns (MH risk diff, p)."""
    num = den = 0.0
    a_sum = e_sum = v_sum = 0.0
    for _, idx in pd.Series(strata).groupby(strata).groups.items():
        xi, yi = x[idx], y[idx]
        n1, n0 = xi.sum(), (~xi).sum()
        n = n1 + n0
        if n1 == 0 or n0 == 0:
            continue
        a, c = (xi & yi).sum(), (~xi & yi).sum()
        m1 = a + c
        num += (a * n0 - c * n1) / n
        den += n1 * n0 / n
        a_sum += a
        e_sum += n1 * m1 / n
        if n > 1:
            v_sum += n1 * n0 * m1 * (n - m1) / (n * n * (n - 1))
    if den == 0 or v_sum == 0:
        return np.nan, np.nan
    chi = (abs(a_sum - e_sum) - 0.5) ** 2 / v_sum
    return num / den, stats.chi2.sf(chi, 1)


def mh_rd(x, y, strata):
    return cmh(x, y, strata)[0]


def boot_rd(x, y, strata, b=B):
    n = len(x)
    out = np.empty(b)
    for i in range(b):
        j = RNG.integers(0, n, n)
        out[i] = mh_rd(x[j], y[j], strata[j])
    return np.nanpercentile(out, [2.5, 97.5])


def bh(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    q = np.empty_like(p)
    prev = 1.0
    for rank, i in reversed(list(enumerate(order, 1))):
        prev = min(prev, p[i] * len(p) / rank)
        q[i] = prev
    return q


def screen(X, y, strata, label):
    rows = []
    for c in X.columns:
        x = X[c].values
        if x.sum() < 10 or (~x).sum() < 10:
            continue
        rd, p = cmh(x, y, strata)
        rows.append({"feature": c, "n_with": int(x.sum()), "rate_with": float(y[x].mean()),
                     "rate_without": float(y[~x].mean()), "mh_rd": float(rd), "p": float(p)})
    S = pd.DataFrame(rows)
    S["q_bh"] = bh(S.p.fillna(1))
    S["p_holm"] = 1.0
    # Holm step-down
    order = S.p.fillna(1).sort_values().index
    m, run = len(S), 0.0
    for k, i in enumerate(order):
        run = max(run, min(1, (m - k) * S.at[i, "p"]))
        S.at[i, "p_holm"] = run
    S["outcome"] = label
    return S.sort_values("p")


# --- 1. funnel transition model ------------------------------------------------

STATES = ["install", "onboarding", "main_paywall", "main_tap", "exit_offer", "offer_tap", "paid", "left"]


def path_of(P, E):
    """Each person's path through the coarse funnel states (a first-passage chain)."""
    paths = {}
    for pid, d in E.groupby("person"):
        s = ["install"]
        ev = d.event.values
        off = d.offering.values
        seen = set()
        for e, o in zip(ev, off):
            st = None
            if e in ("onboarding_step_viewed", "quiz_answered"):
                st = "onboarding"
            elif e == "paywall_presented" and o == "current":
                st = "main_paywall"
            elif e == "paywall_purchase_started" and o == "current":
                st = "main_tap"
            elif e == "paywall_presented" and o == "discount":
                st = "exit_offer"
            elif e == "paywall_purchase_started" and o == "discount":
                st = "offer_tap"
            if st and st not in seen:
                seen.add(st)
                s.append(st)
        paths[pid] = s
    return paths


def transitions(paths, paid):
    T = pd.DataFrame(0, index=STATES, columns=STATES, dtype=float)
    for pid, s in paths.items():
        s = s + (["paid"] if paid.get(pid, False) else ["left"])
        for a, b in zip(s, s[1:]):
            T.at[a, b] += 1
    return T


def absorb(T):
    """P(paid) from install, by absorbing-chain algebra."""
    Pm = T.div(T.sum(1).replace(0, np.nan), axis=0).fillna(0)
    tr = [s for s in STATES if s not in ("paid", "left")]
    Q = Pm.loc[tr, tr].values
    R = Pm.loc[tr, ["paid"]].values
    N = np.linalg.inv(np.eye(len(tr)) - Q)
    return float((N @ R)[0, 0]), Pm


def semi_markov_dwell(E):
    """Seconds spent on each paywall before the next funnel event (semi-Markov holding times)."""
    out = {}
    for off in ["current", "discount"]:
        pres = E[(E.event == "paywall_presented") & (E.offering == off)].groupby("person").ts.min()
        nxt = E[E.event.isin(["paywall_closed", "paywall_purchase_started"]) & (E.offering == off)]
        nxt = nxt.merge(pres.rename("t0"), left_on="person", right_index=True)
        nxt = nxt[nxt.ts >= nxt.t0].groupby("person").agg(t=("ts", "min"), ev=("event", "first"), t0=("t0", "first"))
        dwell = (nxt.t - nxt.t0).dt.total_seconds()
        out[off] = {k: [float(x) for x in np.nanpercentile(dwell[nxt.ev == k], [25, 50, 75])] if (nxt.ev == k).sum() else None
                    for k in ["paywall_closed", "paywall_purchase_started"]}
        out[off]["n"] = {k: int((nxt.ev == k).sum()) for k in ["paywall_closed", "paywall_purchase_started"]}
    return out


# --- 2. multivariable holdout ------------------------------------------------------

def holdout(Xtr, ytr, Xte, yte, label):
    from sklearn.linear_model import LogisticRegressionCV
    m = LogisticRegressionCV(Cs=10, cv=5, penalty="l2", scoring="neg_brier_score", max_iter=2000)
    m.fit(Xtr.values, ytr)
    p = m.predict_proba(Xte.values)[:, 1]
    base = np.full(len(yte), ytr.mean())
    from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
    def metrics(pp):
        return {"brier": brier_score_loss(yte, pp), "logloss": log_loss(yte, np.clip(pp, 1e-6, 1 - 1e-6)),
                "auc": roc_auc_score(yte, pp) if len(set(yte)) > 1 and pp.std() > 0 else 0.5}
    res = {"label": label, "n_train": int(len(ytr)), "pos_train": int(ytr.sum()),
           "n_test": int(len(yte)), "pos_test": int(yte.sum()),
           "train_rate": float(ytr.mean()), "test_rate": float(yte.mean()),
           "model": metrics(p), "baseline": metrics(base)}
    # bootstrap the Brier improvement and AUC
    n = len(yte); d = []; aucs = []
    from sklearn.metrics import roc_auc_score as auc
    for _ in range(B):
        j = RNG.integers(0, n, n)
        if yte[j].sum() in (0, n):
            continue
        d.append(((base[j] - yte[j]) ** 2).mean() - ((p[j] - yte[j]) ** 2).mean())
        aucs.append(auc(yte[j], p[j]))
    res["brier_gain_ci"] = [float(x) for x in np.percentile(d, [2.5, 97.5])]
    res["brier_skill"] = 1 - res["model"]["brier"] / res["baseline"]["brier"]
    res["auc_ci"] = [float(x) for x in np.percentile(aucs, [2.5, 97.5])]
    # calibration by quintile of predicted risk
    q = pd.qcut(pd.Series(p).rank(method="first"), 5, labels=False)
    cal = pd.DataFrame({"q": q, "p": p, "y": yte}).groupby("q").agg(pred=("p", "mean"), obs=("y", "mean"), n=("y", "size"))
    res["calibration"] = cal.reset_index().to_dict("records")
    # calibration slope/intercept (logistic recalibration on test)
    lo = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    from sklearn.linear_model import LogisticRegression
    rc = LogisticRegression(C=1e6).fit(lo.reshape(-1, 1), yte)
    res["cal_slope"] = float(rc.coef_[0, 0]); res["cal_intercept"] = float(rc.intercept_[0])
    coefs = pd.Series(m.coef_[0], index=Xtr.columns).sort_values()
    res["top_coefs"] = {**coefs.head(5).round(3).to_dict(), **coefs.tail(5).round(3).to_dict()}
    res["C"] = float(m.C_[0])
    return res, p


# --- 3. survival -------------------------------------------------------------

def survival(P):
    from lifelines import KaplanMeierFitter, CoxPHFitter
    from lifelines.statistics import logrank_test
    b = P[P.paid_rc].copy()
    b["t_cancel"] = (b.rc_cancel_ts.fillna(NOW) - b.rc_purchase_ts).dt.total_seconds() / 86400
    b["cancelled"] = b.rc_cancel_ts.notna()
    b["short_plan"] = ~b.rc_product.str.contains("annual")
    b["tiktok"] = b.source == "tiktok"
    b["returned_d1"] = b.returned_d1_2
    out = {"n": int(len(b)), "events": int(b.cancelled.sum())}
    km = KaplanMeierFitter()
    curves = {}
    for name, g in [("all", b), ("annual", b[~b.short_plan]), ("monthly_weekly", b[b.short_plan])]:
        km.fit(g.t_cancel, g.cancelled)
        sf = km.survival_function_at_times([1, 2, 7, 14, 30]).round(3).to_dict()
        ci = km.confidence_interval_survival_function_
        pts = {}
        for t in [1, 2, 7, 14, 30]:
            row = ci[ci.index <= t].iloc[-1]
            pts[t] = [round(float(row.iloc[0]), 3), round(float(row.iloc[1]), 3)]
        curves[name] = {"n": int(len(g)), "events": int(g.cancelled.sum()), "S": sf, "ci": pts,
                        "timeline": km.survival_function_.reset_index().values.round(4).tolist()}
    out["km"] = curves
    lr = logrank_test(b.t_cancel[b.short_plan], b.t_cancel[~b.short_plan], b.cancelled[b.short_plan], b.cancelled[~b.short_plan])
    out["logrank_plan_p"] = float(lr.p_value)
    # hours from purchase to cancel, the 25-36 h cluster
    h = (b.rc_cancel_ts - b.rc_purchase_ts).dt.total_seconds() / 3600
    out["cancel_hours"] = sorted(round(float(x), 1) for x in h.dropna())
    cph = CoxPHFitter(penalizer=0.1)
    d = b[["t_cancel", "cancelled", "short_plan", "tiktok"]].astype(float)
    cph.fit(d, "t_cancel", "cancelled")
    s = cph.summary
    out["cox"] = {k: {"HR": round(float(s.loc[k, "exp(coef)"]), 2),
                      "ci": [round(float(s.loc[k, "exp(coef) lower 95%"]), 2), round(float(s.loc[k, "exp(coef) upper 95%"]), 2)],
                      "p": round(float(s.loc[k, "p"]), 3)} for k in s.index}
    out["cox_concordance"] = round(float(cph.concordance_index_), 3)
    out["cox_note"] = "2 covariates only (24 events); penalizer 0.1; descriptive"
    # descriptive: cancel within 48h vs returned before cancelling
    out["early_cancel_48h"] = int((h <= 48).sum())
    return out, b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cutoff", default="2026-10-06")
    a = ap.parse_args()
    cutoff = pd.Timestamp(a.cutoff, tz="UTC")

    ALL = pd.read_parquet(CLEAN / "people.parquet")
    E = pd.read_parquet(CLEAN / "events.parquet")
    P = ALL[ALL.install_period != "p0_presale"].reset_index(drop=True)
    P["period"] = P.install_period.replace({"p3_rows_all": "p4_short_flow", "p6_reminders": "p5_app_design"})
    E = E[E.person.isin(P.person)]
    X = features(P)
    y_tap = P.tapped.values
    y_paid = P.paid_rc.values
    strata = P.period.values
    tr = (P.install_ts < cutoff).values
    te = ~tr
    R = {"cutoff": a.cutoff, "cohort": int(len(P)), "train": int(tr.sum()), "test": int(te.sum()),
         "periods": P.period.value_counts().to_dict()}

    # 1. transition model
    paths = path_of(P, E)
    paid = dict(zip(P.person, P.paid_rc))
    per = {}
    for name, idx in list(P.groupby("period").groups.items()) + [("TRAIN", P.index[tr]), ("TEST", P.index[te])]:
        ids = set(P.loc[idx, "person"])
        T = transitions({k: v for k, v in paths.items() if k in ids}, paid)
        p_model, Pm = absorb(T)
        per[name] = {"n": len(ids), "observed_paid": float(P.loc[idx, "paid_rc"].mean()),
                     "chain_paid": p_model, "counts": T.astype(int).to_dict(), "probs": Pm.round(3).to_dict()}
    # replay: TEST installs through the TRAIN chain; bootstrap TRAIN people
    # (parameter uncertainty) then draw TEST outcomes (sampling noise)
    tr_ids = list(P.loc[tr, "person"])
    tr_paths = [paths[k] for k in tr_ids]
    tr_paid = [paid[k] for k in tr_ids]
    sims = []
    for _ in range(1000):
        j = RNG.integers(0, len(tr_ids), len(tr_ids))
        T = transitions({i: tr_paths[k] for i, k in enumerate(j)}, {i: tr_paid[k] for i, k in enumerate(j)})
        sims.append(RNG.binomial(per["TEST"]["n"], absorb(T)[0]) / per["TEST"]["n"])
    R["replay"] = {"test_observed_paid_rate": per["TEST"]["observed_paid"],
                   "train_chain_predicted": per["TRAIN"]["chain_paid"],
                   "sim_interval_95": [float(x) for x in np.percentile(sims, [2.5, 97.5])]}
    # per-step replay: which step moved between train and test
    steps = [("install", "onboarding"), ("onboarding", "main_paywall"), ("main_paywall", "main_tap"),
             ("main_tap", "paid"), ("main_paywall", "exit_offer"), ("exit_offer", "offer_tap"), ("offer_tap", "paid")]
    R["step_rates"] = {f"{a_}->{b_}": {k: (per[k]["probs"].get(b_, {}).get(a_)) for k in per} for a_, b_ in steps}
    R["step_counts"] = {k: {f"{a_}->{b_}": [int(per[k]["counts"].get(b_, {}).get(a_, 0)),
                                            int(sum(per[k]["counts"].get(c, {}).get(a_, 0) for c in STATES))] for a_, b_ in steps}
                        for k in per}
    R["chain"] = {k: {kk: per[k][kk] for kk in ("n", "observed_paid", "chain_paid")} for k in per}
    R["dwell"] = semi_markov_dwell(E)

    # 2. screen on TRAIN, replicate on TEST -- among people who reached a paywall,
    # so a predictor can't just be "got further through onboarding"
    R["funnel_cohort"] = R["cohort"]
    keep = P.first_paywall_ts.notna().values
    P, X = P[keep].reset_index(drop=True), X[keep].reset_index(drop=True)
    y_tap, y_paid, strata = P.tapped.values, P.paid_rc.values, P.period.values
    tr = (P.install_ts < cutoff).values
    te = ~tr
    R.update({"cohort": int(len(P)), "train": int(tr.sum()), "test": int(te.sum())})
    screens = []
    for label, y in [("tap", y_tap), ("paid", y_paid)]:
        S = screen(X[tr].reset_index(drop=True), y[tr], strata[tr], label)
        S["passes_train"] = S.q_bh < 0.10
        reps = []
        for _, r in S.iterrows():
            x = X[r.feature].values
            if r.passes_train:
                ci_tr = boot_rd(x[tr], y[tr], strata[tr])
                rd_te, p_te = cmh(x[te], y[te], strata[te])
                ci_te = boot_rd(x[te], y[te], strata[te])
                same = np.sign(rd_te) == np.sign(r.mh_rd)
                survives = bool(same and (ci_te[0] > 0 or ci_te[1] < 0))
                reps.append({"ci_train": list(map(float, ci_tr)), "rd_test": float(rd_te), "p_test": float(p_te),
                             "ci_test": list(map(float, ci_te)), "n_with_test": int(x[te].sum()),
                             "rate_with_test": float(y[te][x[te]].mean()) if x[te].sum() else None,
                             "rate_without_test": float(y[te][~x[te]].mean()), "survives": survives})
            else:
                reps.append({})
        S = pd.concat([S.reset_index(drop=True), pd.DataFrame(reps)], axis=1)
        screens.append(S)
    SC = pd.concat(screens)
    SC.to_csv(OUT / "screen.csv", index=False)
    R["screen"] = SC.replace({np.nan: None}).to_dict("records")

    # 3. multivariable holdout
    R["holdout"] = {}
    for label, y in [("tap", y_tap), ("paid", y_paid)]:
        res, _ = holdout(X[tr], y[tr], X[te], y[te], label)
        R["holdout"][label] = res

    # 4. buyers: week-1 return screen (expected empty; reported, not used)
    bP = P[P.paid_rc & (P.rc_purchase_ts < NOW - pd.Timedelta(days=8))].reset_index(drop=True)
    bX = features(bP)
    Sb = screen(bX, bP.returned_d1_7.values, np.zeros(len(bP)), "buyer_return_d1_7")
    R["buyer_screen"] = {"n": int(len(bP)), "returned": int(bP.returned_d1_7.sum()),
                         "min_q": float(Sb.q_bh.min()), "top": Sb.head(5).replace({np.nan: None}).to_dict("records")}

    # 5. survival
    R["survival"], b = survival(ALL)

    json.dump(R, open(OUT / "results.json", "w"), indent=1, default=str)
    print(json.dumps({k: R[k] for k in ["cohort", "train", "test", "replay", "chain"]}, indent=1, default=str))
    print(SC[["outcome", "feature", "n_with", "rate_with", "rate_without", "mh_rd", "p", "q_bh", "passes_train", "survives"]].head(25).to_string())
    for k, v in R["holdout"].items():
        print(k, {kk: v[kk] for kk in ["n_train", "pos_train", "n_test", "pos_test", "model", "baseline", "brier_gain_ci", "auc_ci", "cal_slope"]})
    print("buyers", R["buyer_screen"]["n"], R["buyer_screen"]["returned"], "min q", R["buyer_screen"]["min_q"])
    s = R["survival"]
    print("surv", s["n"], s["events"], s["logrank_plan_p"], s["cox"], s["cancel_hours"])


if __name__ == "__main__":
    main()
