"""Build out/findings.html from out/results*.json and out/describe.json."""
import html, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
R = json.load(open(OUT / "results.json"))
D = json.load(open(OUT / "describe.json"))
CUTS = {"09-28": "results_cut20260928.json", "10-06": "results_cut1006.json", "10-13": "results_cut20261013.json"}
RC = {k: json.load(open(OUT / v)) for k, v in CUTS.items()}
e = html.escape
pct = lambda x, d=0: f"{100 * x:.{d}f}%"

PERIODS = [("p1_week_headline", "09-18 → 09-24", "per-week offer headline"),
           ("p2_year_headline", "09-25 → 09-30", "yearly offer headline"),
           ("p4_short_flow", "10-01 → 10-12", "shorter onboarding"),
           ("p5_app_design", "10-13 → 10-28", "app_design test")]


def dot_rows(step, xmax):
    """One small multiple: a dot and Wilson CI per period for one funnel step."""
    W, H, L, R_, rowh = 640, 26 * 4 + 34, 170, 20, 26
    sx = lambda v: L + (W - L - R_) * v / xmax
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(step)} by period">']
    ticks = [xmax * i / 4 for i in range(5)]
    for t in ticks:
        out.append(f'<line x1="{sx(t):.1f}" x2="{sx(t):.1f}" y1="6" y2="{H - 24}" class="grid"/>'
                   f'<text x="{sx(t):.1f}" y="{H - 8}" class="tick" text-anchor="middle">{pct(t)}</text>')
    for i, (p, dates, what) in enumerate(PERIODS):
        r = D["steps"][p][step]
        y = 18 + i * rowh
        lo, hi = r["ci"]
        out.append(f'<text x="0" y="{y + 4}" class="lab">{dates}</text>'
                   f'<g class="mark"><title>{dates} ({what}): {r["k"]}/{r["n"]} = {pct(r["rate"], 1)}, 95% CI {pct(lo, 1)}–{pct(hi, 1)}</title>'
                   f'<rect x="{sx(0)}" y="{y - 11}" width="{W - L - R_}" height="22" fill="transparent"/>'
                   f'<line x1="{sx(lo):.1f}" x2="{sx(hi):.1f}" y1="{y}" y2="{y}" class="ci"/>'
                   f'<circle cx="{sx(r["rate"]):.1f}" cy="{y}" r="5" class="dot"/></g>'
                   f'<text x="{min(sx(hi) + 8, W - 60):.1f}" y="{y + 4}" class="val">{r["k"]}/{r["n"]}</text>')
    out.append("</svg>")
    return "".join(out)


def cancel_chart():
    hrs = D["buyers"]["cancel_hours"]
    bins = [(0, 6), (6, 12), (12, 18), (18, 24), (24, 30), (30, 36), (36, 42), (42, 48), (48, 72), (72, 168), (168, 10_000)]
    labels = ["0–6 h", "6–12", "12–18", "18–24", "24–30", "30–36", "36–42", "42–48", "2–3 d", "3–7 d", "7 d +"]
    counts = [sum(a <= h < b for h in hrs) for a, b in bins]
    W, H, L, B_ = 640, 200, 28, 40
    bw = (W - L) / len(bins)
    top = max(counts)
    sy = lambda v: (H - B_) - (H - B_ - 14) * v / top
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Hours from purchase to cancellation">']
    for t in range(0, top + 1, 2):
        out.append(f'<line x1="{L}" x2="{W}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" class="grid"/>'
                   f'<text x="{L - 6}" y="{sy(t) + 4:.1f}" class="tick" text-anchor="end">{t}</text>')
    for i, (c, lab) in enumerate(zip(counts, labels)):
        x = L + i * bw + 2
        hot = 4 <= i <= 5
        if c:
            h = (H - B_) - sy(c)
            out.append(f'<g class="mark"><title>{lab}: {c} cancellation{"s" if c != 1 else ""}</title>'
                       f'<path d="M{x:.1f},{H - B_} v{-(h - 4):.1f} q0,-4 4,-4 h{bw - 12:.1f} q4,0 4,4 v{h - 4:.1f} z" class="{"bar hot" if hot else "bar"}"/></g>'
                       f'<text x="{x + (bw - 4) / 2:.1f}" y="{sy(c) - 4:.1f}" class="val" text-anchor="middle">{c}</text>')
        out.append(f'<text x="{x + (bw - 4) / 2:.1f}" y="{H - B_ + 16}" class="tick" text-anchor="middle">{lab}</text>')
    out.append(f'<line x1="{L}" x2="{W}" y1="{H - B_}" y2="{H - B_}" class="axis"/></svg>')
    return "".join(out)


def calib_chart(res):
    cal = res["calibration"]
    W, H, L, B_ = 300, 230, 40, 34
    m = max(max(c["pred"] for c in cal), max(c["obs"] for c in cal)) * 1.15
    sx = lambda v: L + (W - L - 10) * v / m
    sy = lambda v: (H - B_) - (H - B_ - 10) * v / m
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Calibration on test installs">',
           f'<line x1="{sx(0)}" y1="{sy(0)}" x2="{sx(m)}" y2="{sy(m)}" class="diag"/>']
    for t in [0, m / 2, m]:
        out.append(f'<text x="{sx(t):.1f}" y="{H - B_ + 16}" class="tick" text-anchor="middle">{pct(t)}</text>'
                   f'<text x="{L - 6}" y="{sy(t) + 4:.1f}" class="tick" text-anchor="end">{pct(t)}</text>')
    out.append(f'<text x="{(L + W) / 2}" y="{H - 4}" class="tick" text-anchor="middle">predicted tap rate</text>')
    base = res["train_rate"]
    for c in cal:
        out.append(f'<g class="mark"><title>Quintile {int(c["q"]) + 1}: predicted {pct(c["pred"], 1)}, observed {pct(c["obs"], 1)} (n={c["n"]})</title>'
                   f'<circle cx="{sx(c["pred"]):.1f}" cy="{sy(c["obs"]):.1f}" r="5" class="dot"/></g>')
    out.append(f'<line x1="{sx(base):.1f}" x2="{sx(base):.1f}" y1="{sy(0)}" y2="{sy(m)}" class="base"/>'
               f'<text x="{sx(base) + 4:.1f}" y="{sy(m) + 12:.1f}" class="tick">baseline {pct(base)}</text></svg>')
    return "".join(out)


def screen_table():
    rows = [r for r in R["screen"] if r["outcome"] == "tap"][:8]
    t = ['<table><thead><tr><th>Before the paywall</th><th class="n">People</th><th class="n">Tap with</th>'
         '<th class="n">Tap without</th><th class="n">q (BH)</th><th>Train</th><th>Test</th></tr></thead><tbody>']
    names = {"worry_upsell": "Worried about shop upselling", "track_nothing": "Tracks maintenance with nothing",
             "last_oil": "Last service was an oil change", "when_1mo": "Last service a month ago",
             "worry_resale": "Worried about resale value", "worries_3plus": "Picked 3+ worries",
             "last_other": "Last service was “Other”", "when_3mo": "Last service 3 months ago"}
    for r in rows:
        tr = "pass" if r["passes_train"] else "—"
        te = ("holds" if r.get("survives") else "fails") if r["passes_train"] else "not tested"
        cls = "fail" if r["passes_train"] and not r.get("survives") else ""
        t.append(f'<tr><td>{e(names.get(r["feature"], r["feature"]))}</td><td class="n">{r["n_with"]}</td>'
                 f'<td class="n">{pct(r["rate_with"])}</td><td class="n">{pct(r["rate_without"])}</td>'
                 f'<td class="n">{r["q_bh"]:.2f}</td><td>{tr}</td><td><span class="chip {cls}">{te}</span></td></tr>')
    t.append("</tbody></table>")
    return "".join(t)


def holdout_table():
    t = ['<table><thead><tr><th>Cutoff</th><th class="n">Train / test</th><th class="n">Tap AUC (95% CI)</th>'
         '<th class="n">Brier gain vs baseline</th><th class="n">Paid AUC</th><th>Beats baseline?</th></tr></thead><tbody>']
    for k, r in RC.items():
        h = r["holdout"]
        g = h["tap"]["brier_gain_ci"]
        beats = g[0] > 0
        t.append(f'<tr><td>{k}{" (pre-set)" if k == "10-06" else ""}</td><td class="n">{r["train"]} / {r["test"]}</td>'
                 f'<td class="n">{h["tap"]["model"]["auc"]:.2f} ({h["tap"]["auc_ci"][0]:.2f}–{h["tap"]["auc_ci"][1]:.2f})</td>'
                 f'<td class="n">{g[0] * 1000:+.1f} to {g[1] * 1000:+.1f} ‰</td>'
                 f'<td class="n">{h["paid"]["model"]["auc"]:.2f}</td><td><span class="chip {"" if beats else "fail"}">{"yes" if beats else "no"}</span></td></tr>')
    t.append("</tbody></table>")
    return "".join(t)


def replay_table():
    t = ['<table><thead><tr><th>Cutoff</th><th class="n">Chain from train predicts</th><th class="n">95% interval</th>'
         '<th class="n">Test observed</th></tr></thead><tbody>']
    for k, r in RC.items():
        p = r["replay"]
        t.append(f'<tr><td>{k}</td><td class="n">{pct(p["train_chain_predicted"], 1)}</td>'
                 f'<td class="n">{pct(p["sim_interval_95"][0], 1)}–{pct(p["sim_interval_95"][1], 1)}</td>'
                 f'<td class="n">{pct(p["test_observed_paid_rate"], 1)}</td></tr>')
    t.append("</tbody></table>")
    return "".join(t)


b = D["buyers"]
S = R["survival"]
steps = [("tap main | saw main", "Main paywall: viewers who tap buy", 0.25),
         ("paid main | tapped main", "Main paywall: taps that pay", 0.6),
         ("tap offer | saw offer", "Exit offer: viewers who tap buy", 0.25),
         ("paid offer | saw offer", "Exit offer: viewers who pay", 0.06)]
all_ = D["steps"]["all"]
mult = "".join(f'<figure><figcaption>{e(lbl)} <span class="muted">· all periods {all_[k]["k"]}/{all_[k]["n"]} = {pct(all_[k]["rate"], 1)}</span></figcaption>{dot_rows(k, xm)}</figure>'
               for k, lbl, xm in steps)
tap = R["holdout"]["tap"]
obj = b["objections"]
objn = sum(obj.values())

page = f"""<title>Wrenchy Funnel Model</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
/* Layout: one reading column, findings first, method and limits last. Workshop-ledger tone. */
:root {{
  --bg:#f7f6f2; --surface:#fcfcfb; --fg:#1b1a17; --muted:#5d5b55; --rule:#dedbd2;
  --series:#2a78d6; --accent2:#eb6834; --bad:#d03b3b; --good:#0b7f0b;
  --display:"Fraunces", Georgia, serif; --body:"IBM Plex Sans", system-ui, sans-serif; --mono:"IBM Plex Mono", ui-monospace, monospace;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg:#141413; --surface:#1a1a19; --fg:#f0efec; --muted:#b4b2a8; --rule:#383835;
  --series:#3987e5; --accent2:#d95926; --bad:#e66767; --good:#4cc24c; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#141413; --surface:#1a1a19; --fg:#f0efec; --muted:#b4b2a8; --rule:#383835;
  --series:#3987e5; --accent2:#d95926; --bad:#e66767; --good:#4cc24c; color-scheme:dark }}
body {{ background:var(--bg); color:var(--fg); font:15px/1.6 var(--body);
  padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); padding-block:32px 64px }}
main {{ max-width:760px; margin:0 auto; display:grid; gap:40px }}
header {{ display:grid; gap:8px }}
.eyebrow {{ font:500 12px/1 var(--mono); letter-spacing:.08em; text-transform:uppercase; color:var(--muted) }}
h1 {{ font:600 clamp(28px,5vw,40px)/1.1 var(--display); margin:0; text-wrap:balance }}
h2 {{ font:600 22px/1.2 var(--display); margin:0 0 4px; text-wrap:balance }}
h3 {{ font:600 15px/1.3 var(--body); margin:0 }}
p {{ margin:0; max-width:65ch }}
section {{ display:grid; gap:14px; min-width:0 }}
.muted {{ color:var(--muted) }}
.verdict {{ display:grid; gap:10px; border-left:3px solid var(--fg); padding:4px 0 4px 16px }}
.verdict p {{ font-size:17px }}
figure {{ margin:0; background:var(--surface); border:1px solid var(--rule); border-radius:8px; padding:14px 16px 8px; display:grid; gap:6px; min-width:0 }}
figcaption {{ font-weight:600; font-size:14px }}
svg {{ width:100%; height:auto; display:block; font-family:var(--mono) }}
.grid {{ stroke:var(--rule); stroke-width:1 }} .axis {{ stroke:var(--muted); stroke-width:1 }}
.tick {{ fill:var(--muted); font-size:11px }} .lab {{ fill:var(--fg); font-size:12px }} .val {{ fill:var(--fg); font-size:11px }}
.ci {{ stroke:var(--series); stroke-width:2; stroke-linecap:round; opacity:.45 }}
.dot {{ fill:var(--series); stroke:var(--surface); stroke-width:2 }}
.bar {{ fill:var(--series); opacity:.45 }} .bar.hot {{ opacity:1 }}
.diag {{ stroke:var(--muted); stroke-dasharray:3 4 }} .base {{ stroke:var(--accent2); stroke-width:2 }}
.mark:hover .dot, .mark:hover .bar {{ opacity:1; stroke:var(--fg) }}
.wrap {{ overflow-x:auto; min-width:0 }}
table {{ border-collapse:collapse; width:100%; font-size:13.5px }}
th {{ text-align:left; font:500 11px/1.3 var(--mono); letter-spacing:.06em; text-transform:uppercase; color:var(--muted); border-bottom:1px solid var(--rule); padding:6px 10px 6px 0 }}
td {{ border-bottom:1px solid var(--rule); padding:8px 10px 8px 0; vertical-align:top }}
.n {{ text-align:right; font-variant-numeric:tabular-nums; font-family:var(--mono); font-size:13px; white-space:nowrap }}
.chip {{ font:500 11px/1 var(--mono); padding:3px 7px; border-radius:99px; border:1px solid var(--good); color:var(--good); white-space:nowrap }}
.chip.fail {{ border-color:var(--bad); color:var(--bad) }}
.two {{ display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1.2fr); gap:20px; align-items:start }}
@media (max-width:640px) {{ .two {{ grid-template-columns:1fr }} }}
ol.changes {{ margin:0; padding:0; list-style:none; display:grid; gap:14px; counter-reset:c }}
ol.changes li {{ counter-increment:c; display:grid; gap:6px; background:var(--surface); border:1px solid var(--rule); border-radius:8px; padding:14px 16px }}
ol.changes li h3::before {{ content:counter(c) ". "; color:var(--muted) }}
dl {{ display:grid; grid-template-columns:auto 1fr; gap:4px 14px; margin:0; font-size:14px }}
dt {{ color:var(--muted) }} dd {{ margin:0; min-width:0 }}
@media (max-width:520px) {{ dl {{ grid-template-columns:1fr; gap:0 }} dd {{ margin-bottom:8px }} }}
ul {{ margin:0; padding-left:20px; display:grid; gap:4px; max-width:65ch }}
</style>
<main>
<header>
  <div class="eyebrow">Wrenchy · retention and conversion · data to 2026-10-28</div>
  <h1>What held up on installs the model never saw</h1>
  <p class="muted">{R["funnel_cohort"]:,} installs from 09-18 (when the sale event became honest), {R["cohort"]:,} of them reached a paywall; {b["buyers"]} buyers (RevenueCat). Trained on installs before 10-06, tested on the {R["test"]} after. The rules for what counts were fixed before the test set was opened.</p>
</header>

<section class="verdict">
  <p><strong>No onboarding answer predicts who taps buy.</strong> One passed the screen on the training installs and failed on the test installs at all three cutoffs. A model of all of them does no better than the base rate.</p>
  <p><strong>The exit offer is the weakest step, and that holds in every period:</strong> {all_["paid offer | saw offer"]["k"]} sales from {all_["paid offer | saw offer"]["n"]} viewers. Its buy taps pay 7%, the main paywall's 27%.</p>
  <p><strong>Buyers are too few to model.</strong> {S["n"]} buyers, {S["events"]} cancellations, {b["first_renewal_due"]} first renewals due. Described below, not modelled.</p>
</section>

<section>
  <h2>The funnel, period by period</h2>
  <p class="muted">Each dot is one period's rate with its 95% interval. The steps barely move between periods; the exit offer converts about 1 viewer in 100 in all of them. Hover a dot for the counts.</p>
  {mult}
  <h3>Replay: the funnel fitted on earlier installs, run on later ones</h3>
  <p class="muted">A first-passage chain (install → onboarding → main paywall → tap → exit offer → tap → paid) fitted on train predicts paid per install on test within its interval at every cutoff. The 10-13 split sits at the top edge: that is the <code>app_design</code> period, read on ~11-06.</p>
  <div class="wrap">{replay_table()}</div>
</section>

<section>
  <h2>Predictors of a buy tap</h2>
  <p class="muted">41 answers and behaviours from before the first paywall (source, car age, mileage, last service, how they track, worries, notification answer, back-taps, time in onboarding, country, iOS, time of day), among people who saw a paywall. Compared within each period, corrected for testing all of them (Benjamini-Hochberg q &lt; 0.10). The 8 strongest:</p>
  <div class="wrap">{screen_table()}</div>
  <p class="muted">“Worried about upselling”: 35% vs 19% tap on train; on test 30% vs 21%, CI −3 to +23 points. It fails the rule.</p>
  <div class="two">
    <figure><figcaption>Calibration on test (cutoff 10-06)</figcaption>{calib_chart(tap)}<p class="muted" style="font-size:12.5px">Predicted vs observed tap rate by quintile; the dashed line is perfect calibration. The quintiles straddle the baseline without spreading out.</p></figure>
    <div class="wrap" style="display:grid;gap:10px"><h3>Penalised model vs the base rate</h3>{holdout_table()}<p class="muted" style="font-size:13px">Brier gain in thousandths: positive means better than predicting the training base rate for everyone. Every interval includes zero.</p></div>
  </div>
</section>

<section>
  <h2>Buyers: when they cancel</h2>
  <figure><figcaption>Hours from purchase to cancellation, {len(b["cancel_hours"])} cancellations of {b["buyers"]} buyers</figcaption>{cancel_chart()}</figure>
  <p><strong>{b["cancel_25_36h"]} of {len(b["cancel_hours"])} cancellations come 24–36 hours after purchase.</strong> Nothing in the app fired then before the 10-25 reminder update; the 24-hour setup nudge is cancelled once onboarding ends. Coming back to the app in the first 24 hours does not protect: of buyers still subscribed at 24 h, 4 of 15 who came back cancelled by 72 h, against 7 of 29 who did not (p = 1.0). The cause sits outside what the logs can see.</p>
  <dl>
    <dt>Kaplan-Meier, still subscribed at 7 days</dt><dd>{pct(S["km"]["all"]["S"]["7"])} (95% CI {pct(S["km"]["all"]["ci"]["7"][0])}–{pct(S["km"]["all"]["ci"]["7"][1])})</dd>
    <dt>Annual vs monthly/weekly</dt><dd>log-rank p = {S["logrank_plan_p"]:.2f}</dd>
    <dt>Cox, 2 covariates</dt><dd>short plan HR {S["cox"]["short_plan"]["HR"]} ({S["cox"]["short_plan"]["ci"][0]}–{S["cox"]["short_plan"]["ci"][1]}); TikTok HR {S["cox"]["tiktok"]["HR"]} ({S["cox"]["tiktok"]["ci"][0]}–{S["cox"]["tiktok"]["ci"][1]})</dd>
    <dt>Renewals</dt><dd>{b["renewed"]} of {b["first_renewal_due"]} whose first renewal came due; yearly renewals start ~Sept 2027</dd>
    <dt>Week-1 return screen</dt><dd>{R["buyer_screen"]["returned"]} of {R["buyer_screen"]["n"]} buyers returned on days 1–7; best corrected q = {R["buyer_screen"]["min_q"]:.2f}</dd>
  </dl>
</section>

<section>
  <h2>Why, in people's own words</h2>
  <dl>
    <dt>Exit-offer objections</dt><dd>{", ".join(f"{k.replace('_', ' ')} {v}" for k, v in obj.items())} ({objn} answers). Price is {pct(obj.get("price", 0) / objn)}.</dd>
    <dt>Cancel survey</dt><dd>purchased by mistake 3, don't use it 2 (Customer Center only; most cancel in iOS Settings, which asks nothing)</dd>
    <dt>Cancel Google Form</dt><dd>0 responses</dd>
    <dt>App Store reviews</dt><dd>1 written review: 1★, “Have to pay to use app” (09-16)</dd>
  </dl>
  <p class="muted">Screen walkthrough: the exit offer and Apple's payment sheet, then <code>/subscribed</code> → <code>/catchup</code> → home. To run on a TestFlight build, not from here.</p>
</section>

<section>
  <h2>Changes, ranked</h2>
  <p class="muted">Only where a finding above supports it. Nothing is built until you approve, and onboarding and paywall stay frozen until the <code>app_design</code> read (~11-06).</p>
  <ol class="changes">
    <li><h3>Exit offer price A/B, after the <code>app_design</code> read</h3>
      <dl><dt>Why</dt><dd>1.1% of offer viewers pay, steady in every period; price is the top objection; buy taps that bail at Apple's sheet</dd>
      <dt>Prediction</dt><dd>A $19.99 yearly arm reaches ≥ 2.2% paid per offer viewer, and revenue per viewer is not lower (break-even 1.65%)</dd>
      <dt>Traffic</dt><dd>Thin: a 3× gap needs ~650 viewers per arm, ~74 days at 18 a day; a 2× gap ~2,000 per arm. Practical only with the TikTok traffic.</dd>
      <dt>Cost</dt><dd>Medium: one new App Store product, a RevenueCat offering, a coin flip on the offer screen</dd></dl></li>
    <li><h3>Tag test purchases on the sale event</h3>
      <dl><dt>Why</dt><dd>3 PostHog sales have no RevenueCat record</dd>
      <dt>Prediction</dt><dd>PostHog and RevenueCat sale counts match exactly</dd>
      <dt>Traffic</dt><dd>Not a test; an OTA-safe analytics change</dd>
      <dt>Cost</dt><dd>Small</dd></dl></li>
  </ol>
  <h3>Not to build</h3>
  <ul>
    <li>Personalising the paywall or offer by quiz answers: no answer carries signal on held-out installs.</li>
    <li>Anything new after purchase until the 10-25 reminder rework is read. Prediction on record: <strong>no change</strong> in 48-hour cancellations (24% before, 11/45, CI 14–39%), since coming back didn't protect. Readable at ~100 buyers after it.</li>
  </ul>
</section>

<section>
  <h2>Method and limits</h2>
  <ul class="muted">
    <li>Cleaned dataset: 105,685 events, 1,696 people; dev device and sandbox testers dropped; identities merged by PostHog person and RevenueCat aliases; every event tagged with the release period of the bundle it ran.</li>
    <li>A finding counts only if it passes on train and its test effect has the same sign with a 95% bootstrap interval that excludes zero.</li>
    <li>Not in the data: Apple's payment sheet beyond open and close, why people cancel in iOS Settings, App Store impressions and page views (Apple's analytics API timed out on 10-20 and 10-28), notifications delivered but not opened, widget views, crash detail from Sentry (sign-in pending; PostHog's crash events touch 1–3 people).</li>
    <li>Re-run at ~200 buyers or ~3,000 paywall viewers: <code>research/retention/</code>, five scripts, all take the cutoff as a flag.</li>
  </ul>
</section>
</main>
"""
(OUT / "findings.html").write_text(page)
print("wrote", OUT / "findings.html", len(page))
