"""Mirror detection for Roboflow's baked-in horizontal-flip augmentation.

Roboflow exports hold ~3 augmented variants per original, each flipped or not at
random, and flipped copies of non-flip-safe symbols are wrong training labels
(the spec allows horizontal flip only for flip_safe classes). No variant is
known to be the original, so orientation is judged in absolute terms: each box
is compared with crops of the same class from sources that were not flip
augmented, both as is and mirrored. A variant is mirrored when the mirrored
templates match its boxes better.
"""

from __future__ import annotations

import random
import re
from collections import defaultdict

import numpy as np
from PIL import Image

SIZE = 32
_RF = re.compile(r"\.rf\.[0-9a-f]+$", re.IGNORECASE)


def stem_of(image_path: str) -> str:
    """Original image name: file name without extension and without Roboflow's `.rf.<hash>`."""
    name = image_path.replace("\\", "/").rsplit("/", 1)[-1]
    name = name.rsplit(".", 1)[0] if "." in name else name
    return _RF.sub("", name)


def crop_feature(im: Image.Image, box) -> np.ndarray | None:
    """Polarity-independent, unit-norm 32x32 feature of a normalised (x, y, w, h) box."""
    W, H = im.size
    x, y, w, h = box
    x0, y0, x1, y1 = int(x * W), int(y * H), int(np.ceil((x + w) * W)), int(np.ceil((y + h) * H))
    if x1 - x0 < 6 or y1 - y0 < 6:
        return None
    g = np.asarray(im.crop((x0, y0, x1, y1)).convert("L").resize((SIZE, SIZE), Image.BILINEAR), dtype=np.float32)
    ring = np.concatenate([g[0], g[-1], g[:, 0], g[:, -1]])
    f = np.abs(g - np.median(ring)).ravel()
    f -= f.mean()
    n = np.linalg.norm(f)
    return f / n if n > 1e-6 else None


def _flip(f: np.ndarray) -> np.ndarray:
    return f.reshape(SIZE, SIZE)[:, ::-1].ravel()


class TemplateBank:
    def __init__(self, direct: dict[int, np.ndarray]):
        self.direct = direct
        self.flipped = {c: np.stack([_flip(t) for t in m]) for c, m in direct.items()}

    @classmethod
    def from_samples(cls, samples, class_ids, per_class: int = 80, seed: int = 0) -> "TemplateBank":
        """Templates from samples that are known to be unmirrored."""
        pool = defaultdict(list)
        for s in samples:
            for b in s.boxes:
                if b[0] in class_ids:
                    pool[b[0]].append((s.image_path, b[1:]))
        rng = random.Random(seed)
        direct = {}
        for c, items in pool.items():
            rng.shuffle(items)
            feats = []
            for path, box in items:
                if len(feats) >= per_class:
                    break
                with Image.open(path) as im:
                    f = crop_feature(im, box)
                if f is not None:
                    feats.append(f)
            if len(feats) >= 5:
                direct[c] = np.stack(feats)
        return cls(direct)

    def box_vote(self, cid: int, f: np.ndarray) -> float | None:
        """> 0: box looks mirrored; < 0: upright; None: class has no templates."""
        if cid not in self.direct:
            return None
        return float((self.flipped[cid] @ f).max() - (self.direct[cid] @ f).max())

    def variant_vote(self, sample, flip_safe_ids) -> tuple[float, int]:
        """(summed vote, number of boxes with evidence) over the sample's non-flip-safe boxes."""
        total, n = 0.0, 0
        with Image.open(sample.image_path) as im:
            im = im.convert("RGB")
            for cid, *box in sample.boxes:
                if cid in flip_safe_ids:
                    continue
                f = crop_feature(im, box)
                v = None if f is None else self.box_vote(cid, f)
                if v is not None:
                    total += v
                    n += 1
        return total, n


def choose_variant(variants, bank: TemplateBank, flip_safe_ids, margin: float):
    """Keep exactly one variant of an original, or None.

    A variant whose boxes are all flip-safe is fine in either orientation. Otherwise it must be
    judged upright (vote < -margin); mirrored or undecidable variants are dropped, never kept."""
    best, best_vote = None, 0.0
    for s in sorted(variants, key=lambda s: s.image_path):
        if all(b[0] in flip_safe_ids for b in s.boxes):
            return s
        total, n = bank.variant_vote(s, flip_safe_ids)
        if n and total < -margin and (best is None or total < best_vote):
            best, best_vote = s, total
    return best


def select_variants(samples, bank: TemplateBank, flip_safe_ids, margin: float) -> tuple[list, dict]:
    """One variant per original (grouped by group_key). Returns (kept, stats)."""
    groups = defaultdict(list)
    for s in samples:
        groups[s.group_key or s.image_path].append(s)
    kept = []
    for _, vs in groups.items():
        c = choose_variant(vs, bank, flip_safe_ids, margin)
        if c is not None:
            kept.append(c)
    return kept, {"originals": len(groups), "kept": len(kept), "dropped_originals": len(groups) - len(kept),
                  "variants_in": len(samples)}
