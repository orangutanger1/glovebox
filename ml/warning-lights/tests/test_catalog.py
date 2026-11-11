from pathlib import Path

from wl.catalog import class_index, load_catalog, render_ts

ROOT = Path(__file__).resolve().parents[1]
CLASSES = ROOT / "classes.yaml"
CATALOG_TS = ROOT.parents[1] / "src" / "warnings" / "catalog.ts"


def catalog():
    return load_catalog(CLASSES)


def by_id():
    return {s.id: s for s in catalog()}


def test_ids_unique():
    ids = [s.id for s in catalog()]
    assert len(ids) == len(set(ids))


def test_class_index_follows_file_order():
    cat = catalog()
    idx = class_index(cat)
    assert list(idx) == [s.id for s in cat]
    assert list(idx.values()) == list(range(len(cat)))


def test_every_symbol_has_two_sources_from_different_makes():
    for s in catalog():
        makes = {src.make for src in s.sources}
        assert len(makes) >= 2, s.id
        for src in s.sources:
            assert src.manual.strip() and str(src.page).strip(), s.id


def test_check_engine_asks_flashing():
    ce = by_id()["check_engine"]
    assert ce.flashing_question is True
    assert ce.severity == "soon"


def test_stop_symbols_include():
    stop = [s for s in catalog() if s.severity == "stop"]
    assert {"oil_pressure", "coolant_temp", "brake_system", "charging"} <= {s.id for s in stop}


def test_info_symbols_never_todo():
    for s in catalog():
        if s.severity == "info":
            assert s.todo is False, s.id


def test_low_fuel_is_soon_without_a_todo():
    lf = by_id()["low_fuel"]
    assert lf.severity == "soon" and lf.todo is False


def test_colour_decides_has_two_colours():
    for s in catalog():
        if s.colour_decides:
            assert len(s.colours) >= 2, s.id
    brake = by_id()["brake_system"]
    assert brake.colour_decides and {"red", "amber"} <= set(brake.colours)


def test_load_rejects_unknown_severity(tmp_path):
    bad = tmp_path / "classes.yaml"
    bad.write_text(CLASSES.read_text().replace("severity: soon", "severity: later", 1))
    try:
        load_catalog(bad)
    except ValueError as e:
        assert "later" in str(e)
    else:
        raise AssertionError("an unknown severity loaded")


def test_generated_ts_matches_yaml(tmp_path):
    out = tmp_path / "catalog.ts"
    out.write_text(render_ts(catalog()))
    assert out.read_bytes() == CATALOG_TS.read_bytes()
