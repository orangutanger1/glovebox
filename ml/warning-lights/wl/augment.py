"""Camera-realism augmentation for training images (albumentations, offline).

Real phone photos of a cluster are tilted, blurred, glared on, noisy, JPEG'd. This makes the
training images look like that, with one hard rule: **the lit colour is protected**, because it
carries the severity (amber brake light vs red one).

How colour is protected
- Every tonal operation (exposure, gamma, contrast, vignette, moire, noise) is applied as a
  per-pixel *scalar* gain on all three channels, so the hue of a pixel does not move.
- Glare and sun streaks blend toward white (a linear blend with white keeps hue and only
  desaturates), they never add-and-clip.
- Hue shift is a single custom transform capped at `color.hue_deg` (default 3) degrees,
  white balance is a mild red/blue gain (<= 5%), saturation 0.85-1.15.
- Not used, and checked by a test: ToGray, ChannelShuffle, RGBShift, HueSaturationValue,
  ColorJitter, FancyPCA, Solarize, Equalize, ToSepia, InvertImg, ISONoise.
- Horizontal flip is applied per image, and only when every box's class is `flip_safe`.

Boxes are tracked through the geometry as their four corners (albumentations keypoints, which are
never clipped), so the final visibility is exact and cumulative: area(quad inside the frame) / area(quad),
a box below `min_visibility=0.6` of the original is dropped. A draw that would drop any box is
redrawn (keep_all); after `tries` the photometric-only pipeline is used, which keeps every box. Output is letterboxed
(top-left aligned, grey 114 padding, as PaddleDetection's PadResize) to `out_size` square.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import random
from pathlib import Path

os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")

import albumentations as A  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from albumentations.core.transforms_interface import ImageOnlyTransform  # noqa: E402

from .intake import Sample  # noqa: E402

PAD = 114
MIN_VISIBILITY = 0.6

DEFAULTS: dict = {
    "out_size": 640,
    "copies": 1,
    "tries": 8,  # redraws while any box would drop below 60% visible; then photometric-only
    # per-transform probabilities
    "p": {
        "flip": 0.5, "perspective": 0.6, "affine": 0.8, "crop": 0.3, "motion_blur": 0.2, "defocus": 0.2,
        "lens": 0.3, "vignette": 0.4, "chromatic": 0.3, "tone": 0.9, "white_balance": 0.5, "color": 0.5,
        "glare": 0.25, "sun": 0.12, "noise": 0.7, "jpeg": 0.8, "downscale": 0.3, "moire": 0.08,
    },
    "perspective_scale": [0.03, 0.14],   # ~ up to 35 degrees of phone tilt
    "rotate_deg": 15,
    "scale": [0.6, 1.4],
    "crop_scale": [0.5, 0.95],
    "motion_blur_px": [3, 9],
    "defocus_radius": [1, 3],
    "lens_distort": 0.12,
    "vignette": [0.15, 0.6],
    "chromatic_px": 1.5,
    "ev": 1.5,
    "gamma": [0.8, 1.25],
    "contrast": [0.8, 1.2],
    "white_balance": 0.05,               # red/blue gain, +-5%
    "color": {"hue_deg": 3.0, "saturation": [0.85, 1.15]},
    "glare_alpha": [0.1, 0.35],          # blend toward white
    "sun_alpha": [0.08, 0.25],
    "noise_sigma": 0.07,                 # at full darkness
    "jpeg": [40, 95],
    "downscale": [0.35, 0.8],
    "moire_amp": [0.03, 0.09],
}


def _merge(base: dict, over: dict | None) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def keypoint_params() -> A.KeypointParams:
    # remove_invisible=False: corners outside the frame are kept so visibility can be computed at the end.
    return A.KeypointParams(format="xy", remove_invisible=False, check_each_transform=False)


def _clip_poly(poly, size):
    """Sutherland-Hodgman clip of a polygon to the frame [0, W] x [0, H] (size = (W, H) or a square side)."""
    W, H = (size, size) if isinstance(size, (int, float)) else size
    def clip(pts, inside, inter):
        out = []
        for k in range(len(pts)):
            a, b = pts[k - 1], pts[k]
            if inside(b):
                if not inside(a):
                    out.append(inter(a, b))
                out.append(b)
            elif inside(a):
                out.append(inter(a, b))
        return out

    def ix(v):
        return lambda a, b: (v, a[1] + (b[1] - a[1]) * (v - a[0]) / (b[0] - a[0]))

    def iy(v):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1]), v)

    pts = list(poly)
    for inside, inter in ((lambda q: q[0] >= 0, ix(0)), (lambda q: q[0] <= W, ix(W)),
                          (lambda q: q[1] >= 0, iy(0)), (lambda q: q[1] <= H, iy(H))):
        if not pts:
            break
        pts = clip(pts, inside, inter)
    return pts


def _area(poly) -> float:
    return abs(sum(poly[k - 1][0] * poly[k][1] - poly[k][0] * poly[k - 1][1] for k in range(len(poly)))) / 2.0


def _valid_fraction(quad, valid: np.ndarray, area: float) -> float:
    """Share of the quad's area that lies on real image content (inside the frame AND on pixels that
    survived every earlier crop; `valid` is a 0/1 mask pushed through the same geometry)."""
    h, w = valid.shape[:2]
    canvas = np.zeros((h, w), np.uint8)
    cv2.fillPoly(canvas, [np.round(np.array(quad)).astype(np.int32)], 1)
    return min(1.0, float((canvas & (valid > 0)).sum()) / area)


def visible_boxes(corners: list, size, min_visibility: float = MIN_VISIBILITY, valid: np.ndarray | None = None):
    """corners: per box, its 4 transformed corners [(x, y)] x4. Returns, per box, an axis-aligned
    (x0, y0, x1, y1) of the part inside the frame, or None if less than min_visibility of the
    transformed box is inside (cumulative over the whole pipeline) or it is under 2 px."""
    out = []
    for quad in corners:
        a = _area(quad)
        clipped = _clip_poly(quad, size) if a > 1e-6 else []
        if len(clipped) < 3 or _area(clipped) / a < min_visibility:
            out.append(None)
            continue
        if valid is not None and _valid_fraction(quad, valid, a) < min_visibility:
            out.append(None)  # inside the frame, but over fill: those pixels were cropped away earlier
            continue
        xs, ys = [q[0] for q in clipped], [q[1] for q in clipped]
        box = (min(xs), min(ys), max(xs), max(ys))
        out.append(box if box[2] - box[0] >= 2 and box[3] - box[1] >= 2 else None)
    return out


class FilledOpticalDistortion(A.OpticalDistortion):
    """OpticalDistortion that fills the uncovered wedges with grey (albumentations 1.4.24 ignores
    border_mode/value/fill here and leaves black)."""

    def apply(self, img, map_x, map_y, **params):
        from albumentations.augmentations.geometric import functional as fgeometric
        return fgeometric.remap(img, map_x, map_y, self.interpolation, cv2.BORDER_CONSTANT, (PAD, PAD, PAD))


# ---------------------------------------------------------------- colour-safe light/sensor ops

def _f32(img: np.ndarray) -> np.ndarray:
    return img.astype(np.float32) / 255.0


def _u8(x: np.ndarray) -> np.ndarray:
    return np.clip(x * 255.0 + 0.5, 0, 255).astype(np.uint8)


def _fit(x: np.ndarray) -> np.ndarray:
    """Bring a float image into 0..1 by scaling each pixel's channels together (hue kept)."""
    m = x.max(-1, keepdims=True)
    return x / np.maximum(m, 1.0)


class Tone(ImageOnlyTransform):
    """Exposure (EV), gamma and contrast as one gain on each pixel's brightest channel, so
    the channel ratios, hence the hue, are unchanged."""

    def __init__(self, ev=1.5, gamma=(0.8, 1.25), contrast=(0.8, 1.2), p=0.9):
        super().__init__(p=p)
        self.ev, self.gamma, self.contrast = ev, tuple(gamma), tuple(contrast)

    def get_params(self):
        return {"ev": self.py_random.uniform(-self.ev, self.ev),
                "gamma": self.py_random.uniform(*self.gamma),
                "contrast": self.py_random.uniform(*self.contrast)}

    def apply(self, img, ev=0.0, gamma=1.0, contrast=1.0, **_):
        x = _f32(img)
        v = x.max(-1, keepdims=True)
        v2 = np.clip((v ** gamma) * (2.0 ** ev), 0, None)
        v2 = (v2 - 0.5) * contrast + 0.5
        v2 = np.clip(v2, 0, None)
        out = x * (v2 / np.maximum(v, 1e-3))
        return _u8(_fit(out))

    def get_transform_init_args_names(self):
        return ("ev", "gamma", "contrast")


class WhiteBalance(ImageOnlyTransform):
    """Mild warm (cabin bulbs) / cool (daylight) cast: red up and blue down, or the reverse."""

    def __init__(self, strength=0.05, p=0.5):
        super().__init__(p=p)
        self.strength = float(strength)

    def get_params(self):
        return {"d": self.py_random.uniform(-self.strength, self.strength)}

    def apply(self, img, d=0.0, **_):
        x = _f32(img)
        x[..., 0] *= 1.0 + d
        x[..., 2] *= 1.0 - d
        return _u8(_fit(x))

    def get_transform_init_args_names(self):
        return ("strength",)


class MildColor(ImageOnlyTransform):
    """The only hue and saturation change in the pipeline: hue within +-hue_deg degrees."""

    def __init__(self, hue_deg=3.0, saturation=(0.85, 1.15), p=0.5):
        super().__init__(p=p)
        self.hue_deg = min(float(hue_deg), 5.0)
        self.saturation = tuple(saturation)

    def get_params(self):
        return {"dh": self.py_random.uniform(-self.hue_deg, self.hue_deg),
                "ds": self.py_random.uniform(*self.saturation)}

    def apply(self, img, dh=0.0, ds=1.0, **_):
        hsv = cv2.cvtColor(_f32(img), cv2.COLOR_RGB2HSV)  # float: H 0..360
        hsv[..., 0] = (hsv[..., 0] + dh) % 360.0
        hsv[..., 1] = np.clip(hsv[..., 1] * ds, 0, 1)
        return _u8(cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB))

    def get_transform_init_args_names(self):
        return ("hue_deg", "saturation")


class Vignette(ImageOnlyTransform):
    def __init__(self, strength=(0.15, 0.6), p=0.4):
        super().__init__(p=p)
        self.strength = tuple(strength)

    def get_params(self):
        return {"s": self.py_random.uniform(*self.strength)}

    def apply(self, img, s=0.3, **_):
        h, w = img.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
        gain = 1.0 - s * np.clip(r, 0, 1) ** 2
        return _u8(_f32(img) * gain[..., None])

    def get_transform_init_args_names(self):
        return ("strength",)


class ChromaticAberration(ImageOnlyTransform):
    """Red and blue planes scaled a hair apart around the centre (fringes at the edges)."""

    def __init__(self, max_px=1.5, p=0.3):
        super().__init__(p=p)
        self.max_px = float(max_px)

    def get_params(self):
        return {"k": self.py_random.uniform(0.3, 1.0) * self.max_px * self.py_random.choice((-1, 1))}

    def apply(self, img, k=1.0, **_):
        h, w = img.shape[:2]
        eps = k / (max(h, w) / 2)
        out = img.copy()
        for ch, sign in ((0, 1.0), (2, -1.0)):
            s = 1.0 + sign * eps
            m = cv2.getRotationMatrix2D((w / 2, h / 2), 0, s)
            out[..., ch] = cv2.warpAffine(img[..., ch], m, (w, h), flags=cv2.INTER_LINEAR,
                                          borderMode=cv2.BORDER_REPLICATE)
        return out

    def get_transform_init_args_names(self):
        return ("max_px",)


def _soft_blob(h, w, cx, cy, sx, sy, angle):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    c, s = np.cos(angle), np.sin(angle)
    u = (xx - cx) * c + (yy - cy) * s
    v = -(xx - cx) * s + (yy - cy) * c
    return np.exp(-0.5 * ((u / sx) ** 2 + (v / sy) ** 2))


class Glare(ImageOnlyTransform):
    """Windshield reflection: a large soft diagonal band or blob, blended toward white."""

    def __init__(self, alpha=(0.1, 0.35), p=0.25):
        super().__init__(p=p)
        self.alpha = tuple(alpha)

    def get_params(self):
        r = self.py_random
        return {"a": r.uniform(*self.alpha), "cx": r.random(), "cy": r.random(), "ang": r.uniform(0, np.pi),
                "sx": r.uniform(0.08, 0.5), "sy": r.uniform(0.5, 1.2), "two": r.random() < 0.3}

    def apply(self, img, a=0.2, cx=0.5, cy=0.5, ang=0.0, sx=0.2, sy=0.8, two=False, **_):
        h, w = img.shape[:2]
        m = _soft_blob(h, w, cx * w, cy * h, sx * w, sy * h, ang)
        if two:
            m = np.maximum(m, _soft_blob(h, w, (1 - cx) * w, (1 - cy) * h, sx * w * 0.6, sy * h, ang + 0.5))
        al = (a * m)[..., None]
        return _u8(_f32(img) * (1 - al) + al)

    def get_transform_init_args_names(self):
        return ("alpha",)


class SunStreaks(ImageOnlyTransform):
    """A few thin, blurred bright diagonal streaks (sun through trees or the glass edge)."""

    def __init__(self, alpha=(0.08, 0.25), p=0.12):
        super().__init__(p=p)
        self.alpha = tuple(alpha)

    def get_params(self):
        r = self.py_random
        return {"n": r.randint(1, 3), "a": r.uniform(*self.alpha), "ang": r.uniform(0.2, 1.3),
                "pos": [r.random() for _ in range(3)], "wid": [r.uniform(0.01, 0.05) for _ in range(3)]}

    def apply(self, img, n=1, a=0.15, ang=0.8, pos=(0.5,), wid=(0.02,), **_):
        h, w = img.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = (xx / w) * np.sin(ang) - (yy / h) * np.cos(ang)  # distance across the streak direction
        m = np.zeros((h, w), np.float32)
        for i in range(n):
            m = np.maximum(m, np.exp(-0.5 * ((d - (pos[i] - 0.5)) / wid[i]) ** 2))
        al = (a * m)[..., None]
        return _u8(_f32(img) * (1 - al) + al)

    def get_transform_init_args_names(self):
        return ("alpha",)


class LowLightNoise(ImageOnlyTransform):
    """ISO-style noise, stronger the darker the image. Mostly luminance noise (a gain on all
    three channels), a little chroma noise."""

    def __init__(self, sigma=0.07, p=0.7):
        super().__init__(p=p)
        self.sigma = float(sigma)

    def get_params(self):
        return {"seed": self.py_random.getrandbits(32), "boost": self.py_random.uniform(0.3, 1.0)}

    def apply(self, img, seed=0, boost=1.0, **_):
        x = _f32(img)
        dark = 1.0 - float(np.clip(x.max(-1).mean() * 2.0, 0, 1))  # 1 when the frame is dark
        s = self.sigma * boost * (0.15 + 0.85 * dark)
        g = np.random.default_rng(seed)
        h, w = x.shape[:2]
        lum = g.normal(0, s, (h, w, 1)).astype(np.float32)
        chroma = g.normal(0, s * 0.2, (h, w, 3)).astype(np.float32)
        out = x * (1.0 + 2.0 * lum) + lum * 0.25 + chroma * 0.5
        return _u8(np.clip(out, 0, 1))

    def get_transform_init_args_names(self):
        return ("sigma",)


class LcdMoire(ImageOnlyTransform):
    """Faint interference grating as seen when photographing a screen cluster."""

    def __init__(self, amp=(0.03, 0.09), p=0.08):
        super().__init__(p=p)
        self.amp = tuple(amp)

    def get_params(self):
        r = self.py_random
        return {"amp": r.uniform(*self.amp), "f1": r.uniform(0.15, 0.45), "f2": r.uniform(0.15, 0.45),
                "ph": r.uniform(0, 6.28)}

    def apply(self, img, amp=0.05, f1=0.3, f2=0.3, ph=0.0, **_):
        h, w = img.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        g = np.sin(xx * f1 + ph) * np.sin(yy * f2 + ph * 0.7)
        return _u8(_f32(img) * (1.0 + amp * g)[..., None])

    def get_transform_init_args_names(self):
        return ("amp",)


# ---------------------------------------------------------------- pipeline

def flat_transforms(compose) -> list:
    out = []
    for t in compose.transforms:
        if hasattr(t, "transforms"):
            out.extend(flat_transforms(t))
        else:
            out.append(t)
    return out


_GEOMETRY = ("perspective", "affine", "crop", "lens")


def build_pipeline(cfg: dict | None = None, catalog=None, _fallback: bool = True) -> A.Compose:
    """`cfg` is the `augment:` block of config.yaml (anything missing takes DEFAULTS).
    The returned Compose carries `.flip_safe_ids`, `.p_flip`, `.out_size` and `.fallback` (the same
    pipeline without geometry) for `augment_arrays`."""
    c = _merge(DEFAULTS, cfg)
    p = c["p"]
    S = int(c["out_size"])
    if catalog is None:
        from .catalog import load_catalog
        catalog = load_catalog(Path(__file__).resolve().parents[1] / "classes.yaml")
    fill = dict(border_mode=cv2.BORDER_CONSTANT, fill=PAD)
    rot = float(c["rotate_deg"])
    t = [
        A.LongestMaxSize(max_size=S, p=1.0),
        A.PadIfNeeded(S, S, position="top_left", border_mode=cv2.BORDER_CONSTANT, fill=PAD, p=1.0),
        # geometry. Lens distortion first: its keypoint mapping is only trustworthy for points inside the frame.
        FilledOpticalDistortion(distort_limit=(-c["lens_distort"], c["lens_distort"]), p=p["lens"]),
        A.Perspective(scale=tuple(c["perspective_scale"]), keep_size=True, fit_output=False, p=p["perspective"], **fill),
        A.Affine(scale=tuple(c["scale"]), rotate=(-rot, rot), translate_percent=(-0.08, 0.08), p=p["affine"],
                 **fill),
        A.RandomResizedCrop(size=(S, S), scale=tuple(c["crop_scale"]), ratio=(0.9, 1.1), p=p["crop"]),
        # optics
        A.OneOf([A.MotionBlur(blur_limit=tuple(c["motion_blur_px"]), p=1.0)], p=p["motion_blur"]),
        A.Defocus(radius=tuple(c["defocus_radius"]), alias_blur=(0.1, 0.4), p=p["defocus"]),
        ChromaticAberration(max_px=c["chromatic_px"], p=p["chromatic"]),
        Vignette(strength=c["vignette"], p=p["vignette"]),
        # light
        Tone(ev=c["ev"], gamma=c["gamma"], contrast=c["contrast"], p=p["tone"]),
        WhiteBalance(strength=c["white_balance"], p=p["white_balance"]),
        MildColor(hue_deg=c["color"]["hue_deg"], saturation=c["color"]["saturation"], p=p["color"]),
        Glare(alpha=c["glare_alpha"], p=p["glare"]),
        SunStreaks(alpha=c["sun_alpha"], p=p["sun"]),
        LcdMoire(amp=c["moire_amp"], p=p["moire"]),
        # sensor / file
        LowLightNoise(sigma=c["noise_sigma"], p=p["noise"]),
        A.Downscale(scale_range=tuple(c["downscale"]), interpolation_pair={"downscale": cv2.INTER_AREA,
                                                                           "upscale": cv2.INTER_LINEAR},
                    p=p["downscale"]),
        A.ImageCompression(quality_range=tuple(c["jpeg"]), p=p["jpeg"]),
    ]
    pipe = A.Compose(t, keypoint_params=keypoint_params())
    pipe.out_size = S
    pipe.p_flip = float(p["flip"])
    pipe.flip_safe_ids = frozenset(i for i, s in enumerate(catalog) if s.flip_safe)
    pipe.tries = int(c["tries"])
    pipe.fallback = None
    if _fallback:
        nogeo = _merge(c, {"p": {k: 0.0 for k in _GEOMETRY}})
        pipe.fallback = build_pipeline(nogeo, catalog, _fallback=False)
    return pipe


def _letterbox_only(image: np.ndarray, boxes: list, size: int):
    """Top-left letterbox to size x size (also the fallback when a draw loses every box)."""
    h, w = image.shape[:2]
    r = size / max(h, w)
    nw, nh = max(1, round(w * r)), max(1, round(h * r))
    out = np.full((size, size, 3), PAD, np.uint8)
    out[:nh, :nw] = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_AREA if r < 1 else cv2.INTER_LINEAR)
    nb = [(c, x * nw / size, y * nh / size, bw * nw / size, bh * nh / size) for c, x, y, bw, bh in boxes]
    return out, nb


def _once(image, boxes, pipe, rng):
    h, w = image.shape[:2]
    boxes = list(boxes)
    if boxes and rng.random() < pipe.p_flip and all(b[0] in pipe.flip_safe_ids for b in boxes):
        image = np.ascontiguousarray(image[:, ::-1])
        boxes = [(c, 1.0 - x - bw, y, bw, bh) for c, x, y, bw, bh in boxes]
    pipe.set_random_seed(rng.getrandbits(32))
    kps = []
    for _, x, y, bw, bh in boxes:
        x0, y0, x1, y1 = x * w, y * h, (x + bw) * w, (y + bh) * h
        kps += [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    r = pipe(image=image, keypoints=kps, mask=np.ones(image.shape[:2], np.uint8))
    S = r["image"].shape[0]
    pts = [tuple(map(float, k[:2])) for k in r["keypoints"]]
    quads = [pts[4 * i: 4 * i + 4] for i in range(len(boxes))]
    out, dropped = [], 0
    for b, vis in zip(boxes, visible_boxes(quads, S, valid=r["mask"])):
        if vis is None:
            dropped += 1
            continue
        out.append((int(b[0]), vis[0] / S, vis[1] / S, (vis[2] - vis[0]) / S, (vis[3] - vis[1]) / S))
    return r["image"], out, dropped


def augment_arrays(image: np.ndarray, boxes: list, pipe: A.Compose, rng: random.Random, info: dict | None = None):
    """image uint8 HWC RGB, boxes normalised (cls, x, y, w, h) -> augmented (image, boxes).
    keep_all: a draw that drops any box (under 60% of it visible) is redrawn up to pipe.tries times;
    then the photometric-only pipeline (no geometry) is used, which keeps every box. `info["fallback"]`
    says which happened."""
    for _ in range(pipe.tries):
        img, out, dropped = _once(image, boxes, pipe, rng)
        if not dropped:
            if info is not None:
                info["fallback"] = False
            return img, out
    if info is not None:
        info["fallback"] = True
    if pipe.fallback is not None:
        img, out, dropped = _once(image, boxes, pipe.fallback, rng)
        if not dropped:
            return img, out
    return _letterbox_only(image, boxes, pipe.out_size)


def augment(sample: Sample, pipe: A.Compose, rng: random.Random, out_dir, name: str | None = None,
            info: dict | None = None) -> Sample:
    """Read the sample's image, augment, write a JPEG into out_dir, return the new Sample
    (same source, licence, attribution and group_key)."""
    from PIL import Image

    with Image.open(sample.image_path) as im:
        arr = np.asarray(im.convert("RGB"))
    img, boxes = augment_arrays(arr, sample.boxes, pipe, rng, info)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / (name or (Path(sample.image_path).stem + "_aug.jpg"))
    Image.fromarray(img).save(dst, quality=93)
    return Sample(str(dst), boxes, sample.source, sample.licence, sample.attribution, group_key=sample.group_key)


# ---------------------------------------------------------------- dataset level (train only)

_W: dict = {}


def _init_worker(cfg, seed):
    _W["pipe"] = build_pipeline(cfg)
    _W["seed"] = seed


def _work(job):
    i, k, sample, out_dir, name = job
    h = hashlib.sha256(f"{_W['seed']}:{i}:{k}".encode()).digest()
    rng = random.Random(int.from_bytes(h[:8], "little"))
    info: dict = {}
    return i, k, augment(sample, _W["pipe"], rng, out_dir, name, info), info


def read_train(src: Path):
    """data/vN train split -> [Sample] (licence/attribution from manifest.csv)."""
    import csv

    from PIL import Image  # noqa: F401  (sizes come from the COCO json)

    src = Path(src)
    coco = json.loads((src / "labels" / "train" / "annotations.json").read_text(encoding="utf-8"))
    meta = {}
    with (src / "manifest.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            meta[row["image"]] = row
    by_img: dict = {}
    for a in coco["annotations"]:
        by_img.setdefault(a["image_id"], []).append(a)
    out = []
    for im in coco["images"]:
        rel = f"images/train/{im['file_name']}"
        m = meta[rel]
        W, H = float(im["width"]), float(im["height"])
        boxes = [(a["category_id"], a["bbox"][0] / W, a["bbox"][1] / H, a["bbox"][2] / W, a["bbox"][3] / H)
                 for a in by_img.get(im["id"], [])]
        out.append(Sample(str(src / rel), boxes, m["source"], m["licence"], m["attribution"],
                          group_key=im["file_name"]))
    return out


def augment_dataset(src, out, cfg: dict | None, seed: int, names: list, workers: int = 3, limit=None) -> dict:
    """Write an augmented copy of src's *train* split to out (images/train, labels/train,
    manifest.csv). val and test are never read or written. Streams one image at a time."""
    import multiprocessing as mp
    import shutil

    from .manifest import write_manifest

    src, out = Path(src), Path(out)
    c = _merge(DEFAULTS, cfg)
    samples = read_train(src)
    if limit:
        samples = samples[:limit]
    if out.exists():
        shutil.rmtree(out)
    img_dir = out / "images" / "train"
    img_dir.mkdir(parents=True)
    copies = int(c["copies"])
    jobs = []
    for i, s in enumerate(samples):
        for k in range(copies):
            stem = Path(s.image_path).stem
            jobs.append((i, k, s, str(img_dir), f"{stem}_a{k}.jpg" if copies > 1 else f"{stem}.jpg"))
    results = []
    if workers <= 1:
        _init_worker(c, seed)
        it = (_work(j) for j in jobs)
        results = list(it)
    else:
        with mp.get_context("fork").Pool(workers, _init_worker, (c, seed)) as pool:
            results = list(pool.imap(_work, jobs, chunksize=8))
    results.sort(key=lambda r: (r[0], r[1]))
    fallbacks = sum(1 for r in results if r[3].get("fallback"))
    images, anns, new, rel = [], [], [], {}
    aid = 1
    S = int(c["out_size"])
    for n, (_, _, s, _) in enumerate(results, 1):
        name = Path(s.image_path).name
        images.append({"id": n, "file_name": name, "width": S, "height": S})
        for cid, x, y, bw, bh in s.boxes:
            anns.append({"id": aid, "image_id": n, "category_id": cid, "bbox": [x * S, y * S, bw * S, bh * S],
                         "area": bw * S * bh * S, "iscrowd": 0})
            aid += 1
        new.append(s)
        rel[s.image_path] = f"images/train/{name}"
    lab = out / "labels" / "train"
    lab.mkdir(parents=True)
    (lab / "annotations.json").write_text(json.dumps({
        "images": images, "annotations": anns,
        "categories": [{"id": i, "name": n} for i, n in enumerate(names)]}), encoding="utf-8")
    write_manifest(new, "train", out / "manifest.csv", rel_to=rel)
    src_pc: dict = {}
    kept_pc: dict = {}
    for s in samples:
        for b in s.boxes:
            src_pc[b[0]] = src_pc.get(b[0], 0) + 1
    for s in new:
        for b in s.boxes:
            kept_pc[b[0]] = kept_pc.get(b[0], 0) + 1
    per_class = {names[c]: {"src": n, "kept": kept_pc.get(c, 0), "retention": round(kept_pc.get(c, 0) / n, 4)}
                 for c, n in sorted(src_pc.items())}
    nsrc = sum(src_pc.values())
    return {"images": len(images), "boxes": len(anns), "src_boxes": nsrc,
            "retention": round(len(anns) / max(1, nsrc), 4), "fallback_images": fallbacks,
            "per_class": per_class, "samples": new}
