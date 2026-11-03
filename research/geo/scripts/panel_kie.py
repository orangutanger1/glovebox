"""Run the GEO prompt panel through kie.ai: OpenAI (web_search) and Gemini (Google Search grounding).

Usage: python3 panel_kie.py OUT_DIR ENGINE PROMPT_NO[,PROMPT_NO...] [RUN]
  ENGINE: openai | gemini
Saves raw JSON per call to OUT_DIR/raw/ and appends a row to OUT_DIR/panel-kie.csv.
Reads KIE_API_KEY from the environment; never prints it.
"""
import csv, json, os, re, sys, time, urllib.request, urllib.parse

PROMPTS = {
    1: "best car maintenance app",
    2: "best app to track car service history on iPhone",
    3: "car maintenance log app iPhone",
    4: "CARFAX Car Care alternative",
    5: "app to track oil changes and tire rotations",
    6: "car maintenance tracker with no account",
    7: "app to keep service records to show when selling my car",
    8: "what is the Wrenchy app",
    9: "Wrenchy car service log app price",
    10: "how to keep track of car maintenance if I do my own oil changes",
    11: "beste App für Wartungsheft Auto iPhone",
    12: "mejor app para registrar mantenimiento del coche iPhone",
    13: "車 メンテナンス 記録 アプリ iPhone",
}
MODELS = {"openai": "gpt-6-1-sol", "gemini": "gemini-4-argon"}
BASE = "https://api.kie.ai"
used_model = {}


def post(path, body):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + os.environ["KIE_API_KEY"], "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read().decode("utf-8", "replace")


def credit():
    req = urllib.request.Request(BASE + "/api/v1/chat/credit", headers={"Authorization": "Bearer " + os.environ["KIE_API_KEY"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get("data")


def run_openai(prompt):
    raw = post("/codex/v1/responses", {
        "model": MODELS["openai"], "stream": False,
        "input": [{"role": "user", "content": [{"type": "input_text", "text": prompt}]}],
        "tools": [{"type": "web_search"}], "reasoning": {"effort": "low"},
    })
    d = json.loads(raw)
    resp = d.get("response", d)
    text, urls = [], []
    for item in resp.get("output", []) or []:
        for c in item.get("content", []) or []:
            if c.get("type") == "output_text":
                text.append(c.get("text", ""))
                urls += [a.get("url") for a in c.get("annotations", []) or [] if a.get("url")]
        if item.get("type") == "web_search_call":
            for s in (item.get("action") or {}).get("sources", []) or []:
                if s.get("url"):
                    urls.append(s["url"])
    return raw, "\n".join(text), urls


def run_gemini(prompt):
    # kie.ai strips groundingMetadata, so citations come only from URLs in the answer text.
    # gemini-4-argon often times out (Cloudflare 524); retry once, then fall back to flash.
    body = {"stream": False, "contents": [{"role": "user", "parts": [{"text": prompt}]}], "tools": [{"googleSearch": {}}]}
    raw = ""
    for model in (MODELS["gemini"], MODELS["gemini"], "gemini-3-8-flash"):
        try:
            raw = post(f"/gemini/v1/models/{model}:streamGenerateContent", body)
            if raw.lstrip().startswith("{") or raw.lstrip().startswith("["):
                used_model["gemini"] = model
                break
        except Exception as e:
            raw = f"error: {e}"
    if not (raw.lstrip().startswith("{") or raw.lstrip().startswith("[")):
        raise RuntimeError(raw[:200])
    try:
        chunks = json.loads(raw)
    except json.JSONDecodeError:  # SSE fallback: "data: {...}" lines
        chunks = [json.loads(l[5:]) for l in raw.splitlines() if l.startswith("data:") and l[5:].strip().startswith("{")]
    if isinstance(chunks, dict):
        chunks = [chunks]
    text, urls = [], []
    for ch in chunks:
        for cand in ch.get("candidates", []) or []:
            for p in (cand.get("content") or {}).get("parts", []) or []:
                if p.get("text") and not p.get("thought"):
                    text.append(p["text"])
            for g in (cand.get("groundingMetadata") or {}).get("groundingChunks", []) or []:
                w = g.get("web") or {}
                urls.append(w.get("title") or w.get("uri"))  # uri is a Google redirect; title is the domain
    answer = "".join(text)
    urls += re.findall(r"https?://[^\s)\]>\"']+", answer)
    return raw, answer, urls


def main():
    out, engine, nums = sys.argv[1], sys.argv[2], [int(n) for n in sys.argv[3].split(",")]
    run = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    os.makedirs(os.path.join(out, "raw"), exist_ok=True)
    csv_path = os.path.join(out, "panel-kie.csv")
    new = not os.path.exists(csv_path)
    # utf-8-sig on a new file writes a BOM so Excel reads curly quotes right.
    with open(csv_path, "a", newline="", encoding="utf-8-sig" if new else "utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "engine", "model", "prompt_no", "run", "wrenchy_mentioned", "credits_used", "cited", "answer"])
        for n in nums:
            before = credit()
            try:
                raw, text, urls = (run_openai if engine == "openai" else run_gemini)(PROMPTS[n])
            except Exception as e:  # keep going; record the failure
                raw, text, urls = str(e), "ERROR: " + str(e), []
            after = credit()
            with open(os.path.join(out, "raw", f"{engine}-p{n}-r{run}.json"), "w") as rf:
                rf.write(raw)
            mentioned = "y" if re.search(r"wrenchy(?!\s*\(shop)", text, re.I) and n not in (8, 9) else ("check" if re.search("wrenchy", text, re.I) else "n")
            seen = list(dict.fromkeys(u for u in urls if u))
            used = round(before - after, 2) if isinstance(before, (int, float)) and isinstance(after, (int, float)) else ""
            w.writerow([time.strftime("%Y-%m-%d"), engine, used_model.pop(engine, MODELS[engine]), n, run, mentioned, used, " | ".join(seen), text])
            f.flush()
            print(f"{engine} p{n} r{run}: mentioned={mentioned} credits={used} cites={len(seen)} chars={len(text)} left={after}")


if __name__ == "__main__":
    main()
