"""Test-set labels in labelme JSON (one file per image), with two additions.

Per box (labelme rectangle shape): `label` = class id from classes.yaml, plus `colour` = the lit
colour seen in the photo (red | amber | green | blue | white).

Per image: top-level `ignore` = list of {points: [[x0, y0], [x1, y1]], note}: lit symbols that are
not one of our classes or that could not be identified with confidence. Eval must treat a
detection overlapping an ignore region as don't-care (neither true nor false positive).
Also top-level `make` (car make, '' if unknown). Only LIT symbols are labelled; unlit ghosts are
neither boxed nor ignored.

labelme ignores unknown keys when it opens these files, so they stay editable in labelme.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .catalog import COLOURS


@dataclass(frozen=True)
class Box:
    cls: str
    colour: str
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass(frozen=True)
class Ignore:
    x0: float
    y0: float
    x1: float
    y1: float
    note: str = ""


@dataclass
class ImageLabels:
    image: str
    width: int
    height: int
    boxes: list = field(default_factory=list)
    ignore: list = field(default_factory=list)
    make: str = ""

    def validate(self, catalog=None) -> None:
        ids = {s.id for s in catalog} if catalog is not None else None
        for b in list(self.boxes) + list(self.ignore):
            if not (0 <= b.x0 < b.x1 <= self.width and 0 <= b.y0 < b.y1 <= self.height):
                raise ValueError(f"{self.image}: box {b} is empty or outside the {self.width}x{self.height} image")
        for b in self.boxes:
            if ids is not None and b.cls not in ids:
                raise ValueError(f"{self.image}: class {b.cls!r} is not in classes.yaml")
            if b.colour not in COLOURS:
                raise ValueError(f"{self.image}: colour {b.colour!r} is not one of {COLOURS}")


def is_red(cls: str, colour: str, catalog) -> bool:
    """Red (stop-level) for the acceptance bar: a stop-severity class, except that for colour_decides
    classes (brake_system, power_steering, master_warning) only a box observed lit red counts.
    check_engine flashing (the urgent form) cannot be seen in a still photo, so it never counts."""
    s = next(s for s in catalog if s.id == cls)
    if s.colour_decides:
        return colour == "red"
    return s.severity == "stop"


def to_labelme(lbl: ImageLabels) -> dict:
    return {
        "version": "5.2.1",
        "flags": {},
        "shapes": [{"label": b.cls, "colour": b.colour, "points": [[b.x0, b.y0], [b.x1, b.y1]],
                    "group_id": None, "description": "", "shape_type": "rectangle", "flags": {}}
                   for b in lbl.boxes],
        "imagePath": lbl.image,
        "imageData": None,
        "imageHeight": lbl.height,
        "imageWidth": lbl.width,
        "make": lbl.make,
        "ignore": [{"points": [[g.x0, g.y0], [g.x1, g.y1]], "note": g.note} for g in lbl.ignore],
    }


def _rect(points) -> tuple[float, float, float, float]:
    (ax, ay), (bx, by) = points[0], points[1]
    return min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)


def from_labelme(d: dict) -> ImageLabels:
    boxes = []
    for s in d.get("shapes") or []:
        if s.get("shape_type", "rectangle") != "rectangle":
            raise ValueError(f"{d.get('imagePath')}: only rectangles are allowed, got {s.get('shape_type')}")
        boxes.append(Box(s["label"], s.get("colour", ""), *_rect(s["points"])))
    ignore = [Ignore(*_rect(g["points"]), g.get("note", "")) for g in d.get("ignore") or []]
    return ImageLabels(image=d["imagePath"], width=int(d["imageWidth"]), height=int(d["imageHeight"]),
                       boxes=boxes, ignore=ignore, make=d.get("make", ""))


def save_labels(lbl: ImageLabels, path, catalog=None) -> None:
    lbl.validate(catalog)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(to_labelme(lbl), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def load_labels(path) -> ImageLabels:
    return from_labelme(json.loads(Path(path).read_text(encoding="utf-8")))


def from_sample(sample, names: list[str], width: int, height: int, colours: list[str], image: str,
                make: str = "") -> ImageLabels:
    """A wl.intake.Sample (normalised x, y, w, h boxes) -> ImageLabels; `colours` one per box."""
    boxes = [Box(names[cid], col, round(x * width, 1), round(y * height, 1), round((x + w) * width, 1),
                 round((y + h) * height, 1)) for (cid, x, y, w, h), col in zip(sample.boxes, colours)]
    return ImageLabels(image=image, width=width, height=height, boxes=boxes, make=make)
