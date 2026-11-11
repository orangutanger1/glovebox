"""Perceptual-hash near-duplicate grouping, across all sources.

Test wins: a train image that has a near-duplicate in the test split is
removed from train (never the other way round).
"""

from __future__ import annotations

from typing import Iterable

import numpy as np

_POP16 = np.array([bin(i).count("1") for i in range(1 << 16)], dtype=np.uint8)


def phash64(path: str) -> int:
    import imagehash
    from PIL import Image

    with Image.open(path) as im:
        bits = imagehash.phash(im.convert("RGB"), hash_size=8).hash.flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def phash_groups(paths: Iterable[str], max_distance: int = 6, keys: Iterable[str] | None = None) -> list[list[str]]:
    """Connected components of images whose 64-bit phashes differ by <= max_distance bits, or that
    share a key (keys: one per path, e.g. the original image name that Roboflow's augmented copies
    keep, which phash does not link once shear/flip/blur are applied).

    Groups are ordered by their first member's position in `paths`; members keep input order.
    """
    paths = list(paths)
    n = len(paths)
    hashes = np.array([phash64(p) for p in paths], dtype=np.uint64)
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    if keys is not None:
        first: dict[str, int] = {}
        for i, k in enumerate(keys):
            if k in first:
                a, b = find(first[k]), find(i)
                if a != b:
                    parent[max(a, b)] = min(a, b)
            else:
                first[k] = i
    for i in range(n - 1):
        x = hashes[i + 1 :] ^ hashes[i]
        dist = _POP16[x.view(np.uint16).reshape(-1, 4)].sum(axis=1)
        for j in np.nonzero(dist <= max_distance)[0]:
            a, b = find(i), find(i + 1 + int(j))
            if a != b:
                parent[max(a, b)] = min(a, b)
    groups: dict[int, list[str]] = {}
    for i, p in enumerate(paths):
        groups.setdefault(find(i), []).append(p)
    return [groups[k] for k in sorted(groups)]


def dedupe_samples(train: list, test: list, max_distance: int = 6):
    """Return (kept_train, removed_train, groups). groups = phash groups over train+test paths."""
    both = train + test
    groups = phash_groups([s.image_path for s in both], max_distance,
                          keys=[s.group_key or s.image_path for s in both])
    test_paths = {s.image_path for s in test}
    banned = set()
    for g in groups:
        if any(p in test_paths for p in g):
            banned.update(p for p in g if p not in test_paths)
    kept = [s for s in train if s.image_path not in banned]
    removed = [s for s in train if s.image_path in banned]
    return kept, removed, groups
