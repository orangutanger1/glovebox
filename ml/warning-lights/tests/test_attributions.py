import csv

from wl.attributions import collect, render_ts


def _csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return path


def test_collects_cc_by_works_once_each_and_skips_free_ones(tmp_path):
    m = _csv(tmp_path / "m.csv", ["image", "source", "licence", "attribution", "split", "classes"], [
        ["a.jpg", "AutoCare", "CC BY 4.0", "ts (Roboflow Universe workspace ts-rek4f), project AutoCare", "train", "1"],
        ["b.jpg", "AutoCare", "CC BY 4.0", "ts (Roboflow Universe workspace ts-rek4f), project AutoCare", "train", "1"],
        ["c.jpg", "roboflow:dashboard-icons", "CC BY 4.0", "Dashboard icons / x.jpg by someone", "train", "1"],
        ["d.jpg", "synthetic", "CC0", "Synthetic composite by Wrenchy (procedural background, own work)", "train", "1"],
        ["e.jpg", "synthetic", "CC BY-SA 4.0",
         'Synthetic composite by Wrenchy on a photo; "B01 Brake failure.svg" by Ehsnils, CC BY-SA 3.0, via Wikimedia Commons; '
         '"Kombi.jpg" by S, CC BY-SA 4.0, via Wikimedia Commons', "train", "1"],
        ["f.jpg", "synthetic", "CC BY-SA 4.0", 'Synthetic composite by Wrenchy on a photo; "Kombi.jpg" by S, CC BY-SA 4.0, via Wikimedia Commons', "test", "1"],
    ])
    art = _csv(tmp_path / "art.csv", ["file", "source_url", "author", "licence", "attribution"], [
        ["commons/x.svg", "https://c/x", "A", "Public domain", '"x.svg" by A, Public domain'],
        ["commons/y.svg", "https://c/y", "B", "CC BY-SA 3.0", '"y.svg" by B, CC BY-SA 3.0, via Wikimedia Commons'],
        ["own/z.svg", "", "Wrenchy", "own work (CC0)", "own"],
    ])
    sources = {"AutoCare": {"attribution": "ts (Roboflow Universe workspace ts-rek4f), project AutoCare", "url": "https://u/autocare"},
               "Dashboard icons": {"attribution": "Shourya Chambial, project Dashboard icons", "url": "https://u/di"}}
    got = collect([m], art, sources)
    credits = [g["credit"] for g in got]
    assert credits.count("ts (Roboflow Universe workspace ts-rek4f), project AutoCare") == 1
    assert "Shourya Chambial, project Dashboard icons" in credits
    assert '"B01 Brake failure.svg" by Ehsnils, CC BY-SA 3.0, via Wikimedia Commons' in credits
    assert credits.count('"Kombi.jpg" by S, CC BY-SA 4.0, via Wikimedia Commons') == 1
    assert '"y.svg" by B, CC BY-SA 3.0, via Wikimedia Commons' in credits
    assert not any("Synthetic composite" in c or "Public domain" in c or c == "own" for c in credits)
    assert {g["licence"] for g in got} <= {"CC BY 4.0", "CC BY-SA 3.0", "CC BY-SA 4.0"}
    assert next(g for g in got if "AutoCare" in g["credit"])["url"] == "https://u/autocare"
    ts = render_ts(got)
    assert "export const ATTRIBUTIONS" in ts and "AutoCare" in ts
