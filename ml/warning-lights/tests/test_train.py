import json

import yaml

from wl.mix import build_mix
from wl.train import derived_config, schedule, smoke_subset


def _coco(n):
    return {"images": [{"id": i + 1, "file_name": f"{i}.jpg", "width": 10, "height": 10} for i in range(n)],
            "annotations": [{"id": i + 1, "image_id": i + 1, "category_id": 0, "bbox": [0, 0, 5, 5]} for i in range(n)],
            "categories": [{"id": 0, "name": "a"}]}


def _set(data, name, n):
    p = data / name / "labels" / "train"
    p.mkdir(parents=True)
    (p / "annotations.json").write_text(json.dumps(_coco(n)))


def test_schedule_keeps_proportions():
    k = schedule(60, 0.08)
    assert k["epoch"] == 60 and k["LearningRate"]["schedulers"][0]["max_epochs"] == 60
    assert k["PicoHeadV2"]["static_assigner_epoch"] == 20 and k["TrainReader"]["mosaic_epoch"] == 50


def test_derived_config_inherits(tmp_path):
    base = tmp_path / "picodet_wl_real_only.yml"
    base.write_text("epoch: 120\n")
    p = derived_config(base, tmp_path / "out", schedule(10, 0.01))
    d = yaml.safe_load(p.read_text())
    assert p.stem == base.stem and d["_BASE_"] == [str(base.resolve())] and d["epoch"] == 10


def test_stage2_mix_is_real_heavy(tmp_path):
    for name, n in (("v1", 10), ("v1-aug", 10), ("v1-synth-aug", 40)):
        _set(tmp_path, name, n)
    info = build_mix(tmp_path, "stage2")
    assert info["images"] == 10 + 10 + 10  # every 4th synthetic image
    files = [i["file_name"] for i in json.loads((tmp_path / "mix" / "stage2" / "train.json").read_text())["images"]]
    assert sum(f.startswith("v1-synth-aug/") for f in files) == 10


def test_smoke_subset(tmp_path):
    (tmp_path / "mix" / "real_only").mkdir(parents=True)
    (tmp_path / "mix" / "real_only" / "train.json").write_text(json.dumps(_coco(1000)))
    rel = smoke_subset(tmp_path, "real_only", 200)
    d = json.loads((tmp_path / rel).read_text())
    assert len(d["images"]) == 200 and len(d["annotations"]) == 200
