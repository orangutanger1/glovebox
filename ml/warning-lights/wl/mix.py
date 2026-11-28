"""One COCO train file per training run (PaddleDetection's COCODataSet reads a single file).

Image paths in the merged file are relative to the data root (`data/`), e.g. `v1/images/train/x.jpg`,
so the Paddle config uses `dataset_dir: <data>`, `image_dir: ''`. Image and annotation ids are
renumbered; categories are checked to be identical. Only train splits are ever merged.
"""

from __future__ import annotations

import json
from pathlib import Path

# run -> train sets (directories under data/). real_synth_aug *replaces* each image by its
# camera-augmented copy, so all three runs see the same number of images per epoch pass.
RUNS = {
    "real_only": ["v1"],
    "real_synth": ["v1", "v1-synth"],
    "real_synth_aug": ["v1-aug", "v1-synth-aug"],
    # stage 2 fine-tune (spec 4): real-heavy. Both real forms plus every 4th camera-augmented synthetic image,
    # about 70% real images.
    "stage2": ["v1", "v1-aug", "v1-synth-aug/4"],
    # 2026-11-11: intake v2 (red lamps the sources named differently now mapped, images with unmapped lamps
    # dropped) + a second synthetic set on 13 photo backgrounds (config_synth2.yaml).
    "v640c": ["v1", "v1-synth", "v1-synth2"],
    # + backlit-tile lamps and full-frame close-ups (config_synth3.yaml); the first synthetic set is left out
    # to keep an epoch near 29k images.
    "v640d": ["v1", "v1-synth2", "v1-synth3"],
    "v640e": ["v1", "v1-synth2", "v1-synth3"],  # v1 without the autocare Parking images
    # 2026-11-26 (round 4): synth3 out, synth4 in: 70% of lit symbols in a random colour (the app asks the user
    # the colour, the detector reads the shape), no 3x oversampling of stop classes, 35% full-frame close-ups.
    # v640f fine-tunes v640e, v640g fine-tunes v640d (the shipped ensemble's two members).
    "v640f": ["v1", "v1-synth2", "v1-synth4"],
    "v640g": ["v1", "v1-synth2", "v1-synth4"],
    # 2026-11-27 (round 5): PP-PicoDet-M at 640 on v1 + synth2 + synth5 (modest 15% colour randomisation,
    # dashboard text/digit hard negatives, 1.5x red / 2x rare weights, 12% close-ups, 20% tiles).
    "m640": ["v1", "v1-synth2", "v1-synth5"],
}


def build_mix(data: Path, run: str) -> dict:
    data = Path(data)
    images, anns, cats = [], [], None
    iid = aid = 0
    for entry in RUNS[run]:
        d, _, every = entry.partition("/")  # "set/k" = every k-th image of the set
        every = int(every or 1)
        coco = json.loads((data / d / "labels" / "train" / "annotations.json").read_text(encoding="utf-8"))
        if cats is None:
            cats = coco["categories"]
        elif coco["categories"] != cats:
            raise ValueError(f"{d}: categories differ from the first set")
        by = {}
        for a in coco["annotations"]:
            by.setdefault(a["image_id"], []).append(a)
        for im in coco["images"][::every]:
            iid += 1
            images.append({**im, "id": iid, "file_name": f"{d}/images/train/{im['file_name']}"})
            for a in by.get(im["id"], []):
                aid += 1
                anns.append({**a, "id": aid, "image_id": iid})
    out = data / "mix" / run
    out.mkdir(parents=True, exist_ok=True)
    (out / "train.json").write_text(json.dumps({"images": images, "annotations": anns, "categories": cats}),
                                    encoding="utf-8")
    return {"sets": RUNS[run], "images": len(images), "boxes": len(anns), "file": str(out / "train.json")}
