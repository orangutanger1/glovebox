"""Combine every GEO panel run into one CSV (long: one row per engine, prompt, run)
plus a wide copy in the hand-kept sheet's layout (one row per engine and run,
one column per prompt). Both are written with a BOM so Excel and Google Sheets
read the curly quotes. Add new runs to SOURCES; code prompts 8 and 9 in CODES.

Usage: python3 -I scripts/combine_panels.py  (from research/geo)
"""
import csv, re, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(HERE, "baseline-2026-10-19")

PROMPTS = {
    "1": "best car maintenance app",
    "2": "best app to track car service history on iPhone",
    "3": "car maintenance log app iPhone",
    "4": "CARFAX Car Care alternative",
    "5": "app to track oil changes and tire rotations",
    "6": "car maintenance tracker with no account",
    "7": "app to keep service records to show when selling my car",
    "8": "what is the Wrenchy app",
    "9": "Wrenchy car service log app price",
    "10": "how to keep track of car maintenance if I do my own oil changes",
    "11": "beste App für Wartungsheft Auto iPhone",
    "12": "mejor app para registrar mantenimiento del coche iPhone",
    "13": "車 メンテナンス 記録 アプリ iPhone",
    "wrenchyapp.com": "wrenchyapp.com",
}

# Hand coding of the name prompts: (date, engine, prompt, run) -> (which Wrenchy, notes).
# From reading each answer; matches the tables in baseline-2026-10-19/README.md
# and overnight-2026-10-20.md.
CODES = {
    ("2026-10-19", "ChatGPT (API)", "8", "1"): ("our app (also mentions wrenchy.io)", "Correct."),
    ("2026-10-19", "ChatGPT (API)", "8", "2"): ("our app (also mentions the Discord bot)", "Wrong: 'free tier for one vehicle, Pro upgrade'. Says 'previously called Glovebox'."),
    ("2026-10-19", "ChatGPT (API)", "8", "3"): ("our app (also mentions wrenchy.io)", "Correct."),
    ("2026-10-19", "ChatGPT (API)", "9", "1"): ("our app", "Prices correct, including the $29.99 special yearly offer."),
    ("2026-10-19", "ChatGPT (API)", "9", "2"): ("our app", "Prices correct, including the $29.99 'Yearly Offer'."),
    ("2026-10-19", "ChatGPT (API)", "9", "3"): ("our app", "Prices correct, including the $29.99 special yearly offer."),
    ("2026-10-19", "Gemini (API)", "8", "1"): ("our app, listed first among several", "Says 'formerly Glovebox', 'free to try with a single vehicle'."),
    ("2026-10-19", "Gemini (API)", "8", "2"): ("(empty answer)", "API returned no text."),
    ("2026-10-19", "Gemini (API)", "8", "3"): ("NOT our app", "Shop software, Discord bot, Wrench: Pocket Mechanic's assistant, WrenchBot."),
    ("2026-10-19", "Gemini (API)", "9", "1"): ("our app, wrong facts", "Price ranges ($3.99–4.99/wk, $39.99–49.99/yr), offer 'around $34.99'."),
    ("2026-10-19", "Gemini (API)", "9", "2"): ("our app", "Prices correct; says earlier versions had 1 vehicle free."),
    ("2026-10-19", "Gemini (API)", "9", "3"): ("our app, wrong facts", "Invents a free tier for 1 car, price ranges, 'Nakodan LLC'."),
    ("2026-10-19", "Perplexity", "8", "1"): ("NOT our app", "Wrenchy Discord bot (wrenchy.org)."),
    ("2026-10-19", "Perplexity", "8", "2"): ("NOT our app", "Wrenchy Discord bot (wrenchy.org)."),
    ("2026-10-19", "Perplexity", "9", "1"): ("our app, wrong facts", "Says 'free'; cites the Japanese App Store page."),
    ("2026-10-19", "Perplexity", "9", "2"): ("our app, wrong facts", "Says 'free'; cites the Japanese App Store page."),
    ("2026-10-19", "Google AI Mode", "8", "1"): ("NOT our app", "Shop software (wrenchy.io)."),
    ("2026-10-19", "Google AI Mode", "8", "2"): ("NOT our app", "Shop software (wrenchy.io) and look-alikes."),
    ("2026-10-19", "Google AI Mode", "9", "1"): ("our app, wrong facts", "'$4.99–5.49/week, $39.99–49.99/yr'."),
    ("2026-10-19", "Google AI Mode", "9", "2"): ("our app, wrong facts", "Price ranges."),
    ("2026-10-19", "Meta AI", "8", "1"): ("NOT our app", "Shop software (wrenchy.io)."),
    ("2026-10-19", "Meta AI", "8", "2"): ("NOT our app", "Shop software (wrenchy.io)."),
    ("2026-10-19", "Meta AI", "9", "1"): ("NOT our app", "Shop software, $79–114.99/mo."),
    ("2026-10-19", "Meta AI", "9", "2"): ("NOT our app", "Shop software."),
    ("2026-10-19", "Copilot", "8", "1"): ("our app", "Says 'start with one vehicle for free'."),
    ("2026-10-19", "Copilot", "8", "2"): ("our app", ""),
    ("2026-10-19", "Copilot", "9", "1"): ("our app", "Prices correct, quoting the developer's pricing page."),
    ("2026-10-19", "Copilot", "9", "2"): ("our app", "Prices correct, quoting the developer's pricing page."),
    ("2026-10-20", "ChatGPT (API)", "8", "1"): ("our app (also mentions wrenchy.io)", "Correct; says 'previously called Glovebox'."),
    ("2026-10-20", "ChatGPT (API)", "9", "1"): ("our app", "Prices correct, including the $29.99 'Yearly Offer'."),
    ("2026-10-20", "Gemini (API)", "8", "1"): ("NOT our app", "Shop software, Discord bot, Wrench assistant, WrenchBot, Wrench, Wrenchly."),
    ("2026-10-20", "Gemini (API)", "9", "1"): ("our app, wrong facts", "Invents a free plan for 1 car; price ranges; says Mac."),
}

# wrenchyapp.com citations the text alone doesn't show: Copilot's answers cite the
# developer's pricing page without printing the URL (README, 10-19); the Claude row
# for the bare domain says "no page for wrenchyapp.com (not indexed)".
CITED = {
    ("2026-10-19", "Copilot", "9", "1"): "yes",
    ("2026-10-19", "Copilot", "9", "2"): "yes",
    ("2026-10-19", "Claude web search", "wrenchyapp.com", "1"): "no",
}

MANUAL_ENGINES = {
    "perplexity": ("Perplexity", "Perplexity (web, by hand)"),
    "google ai mode": ("Google AI Mode", "Google AI Mode (web, by hand)"),
    "meta ai (instant)": ("Meta AI", "Meta AI Instant (web, by hand)"),
    "copilot (m365 copilot based on gpt 5 model)": ("Copilot", "M365 Copilot, GPT-5 based (by hand)"),
}

rows = []


def add(date, engine, model, method, prompt, run, answer, sources="", which="", notes=""):
    code = CODES.get((date, engine, prompt, run))
    if code:
        which, notes = code[0], (code[1] + (" " + notes if notes else "")).strip()
    elif not which:
        which = "named" if re.search(r"wrenchy", answer, re.I) else "not named"
    cited = CITED.get((date, engine, prompt, run)) or ("yes" if "wrenchyapp.com" in (answer + " " + sources) else "no")
    rows.append({
        "date": date, "engine": engine, "model": model, "how run": method,
        "prompt no": prompt, "prompt": PROMPTS[prompt], "run": run,
        "Wrenchy in answer": which, "wrenchyapp.com cited": cited, "notes": notes,
        "sources cited": re.sub(r"[?&]utm_source=openai", "", sources), "answer": answer,
    })


# 1. Engines run by hand in their web apps, 10-19 (two attempts on prompts 8 and 9).
m = list(csv.reader(open(os.path.join(B, "panel-manual-2026-10-19.csv"), encoding="utf-8-sig")))
for r in m[1:]:
    engine, model = MANUAL_ENGINES[r[0]]
    for h, cell in zip(m[0][1:], r[1:]):
        if not cell.strip():
            continue
        p = h.split()[1]
        add("2026-10-19", engine, model, "by hand", p, "2" if "second" in h else "1", cell)

# 2. kie.ai API runs (scripts/panel_kie.py), 10-19 baseline and later re-runs.
for path, date_override in [
    (os.path.join(B, "kie", "panel-kie.csv"), None),
    (os.path.join(B, "kie-gemini", "panel-kie.csv"), None),
    (os.path.join(HERE, "panel-2026-10-20", "panel-kie.csv"), "2026-10-20"),  # run 23:4x Pacific 10-19, filed as the 10-20 re-run
]:
    for r in list(csv.reader(open(path, encoding="utf-8-sig")))[1:]:
        date = date_override or r[0]
        engine = "ChatGPT (API)" if r[1] == "openai" else "Gemini (API)"
        method = "kie.ai API, web search on" if r[1] == "openai" else "kie.ai API, Google Search on"
        notes = f"answered by {r[2]} after gemini-4-argon timed out" if r[2] == "gemini-3-8-flash" else ""
        add(date, engine, r[2], method, r[3], r[4], r[8], r[7], notes=notes)

# 3. Claude web search, 10-19: only a summary was recorded, not the full answer.
c = list(csv.reader(open(os.path.join(B, "panel-claude-websearch-2026-10-19.csv"), encoding="utf-8-sig")))
for r in c[1:]:
    summary = f"(summary only) Apps named, in order: {r[5]}" + (f". Confused with: {r[6]}" if r[6] else "")
    which = f"NOT our app ({r[6]})" if r[6] else ("named" if r[4] == "y" else "not named")
    add(r[0], "Claude web search", "Claude (session web search)", "by hand, in a Claude session", r[2], r[3], summary, r[7].replace("; ", " | "), which=which)

order = {k: i for i, k in enumerate(PROMPTS)}
rows.sort(key=lambda x: (x["date"], x["engine"], x["run"], order[x["prompt no"]]))

with open(os.path.join(HERE, "panel-all-results.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

# Wide copy: the hand-kept sheet's layout, one row per date + engine + run.
cols = [p for p in PROMPTS]
wide = {}
for x in rows:
    key = (x["date"], x["engine"], x["model"], x["run"])
    wide.setdefault(key, {})[x["prompt no"]] = x["answer"]
with open(os.path.join(HERE, "panel-all-results-wide.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["date", "engine", "model", "run"] + [f"prompt {p}: {PROMPTS[p]}" if p != "wrenchyapp.com" else "query: wrenchyapp.com" for p in cols])
    for key in sorted(wide):
        w.writerow(list(key) + [wide[key].get(p, "") for p in cols])

print(f"{len(rows)} rows -> panel-all-results.csv; {len(wide)} rows -> panel-all-results-wide.csv")
