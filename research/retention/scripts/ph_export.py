"""Export every PostHog event since instrumentation began -> data/raw/ph_events.jsonl.
The dev device is kept here and dropped in clean.py, so the raw file stays complete."""
import datetime as dt, json, sys
from pathlib import Path
from ph import hogql

OUT = Path(__file__).resolve().parents[1] / "data/raw/ph_events.jsonl"
start = dt.date(2026, 8, 24)
end = dt.date.today() + dt.timedelta(days=1)
LIMIT = 10000


def window(a, b, f):
    """Write events in [a, b); halve the window whenever it hits the row limit."""
    rows, _ = hogql(f"""select uuid, timestamp, event, toString(person_id), distinct_id, properties
      from events where timestamp >= '{a:%Y-%m-%d %H:%M:%S}' and timestamp < '{b:%Y-%m-%d %H:%M:%S}'
      order by timestamp limit {LIMIT}""")
    if len(rows) == LIMIT:
        m = a + (b - a) / 2
        return window(a, m, f) + window(m, b, f)
    for u, ts, ev, pid, did, props in rows:
        p = json.loads(props) if isinstance(props, str) else props
        f.write(json.dumps({"uuid": u, "ts": ts, "event": ev, "person_id": pid,
                            "distinct_id": did, "props": p}) + "\n")
    return len(rows)


n = 0
with open(OUT, "w") as f:
    d = dt.datetime.combine(start, dt.time())
    while d.date() < end:
        n += window(d, d + dt.timedelta(days=1), f)
        print(d.date(), n, file=sys.stderr, flush=True)
        d += dt.timedelta(days=1)
print("events", n)
