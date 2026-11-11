"""Roboflow public download API (COCO export) into raw/<slug>/.

The API key is read from ROBOFLOW_API_KEY or ~/.config/roboflow/api_key. It is
never printed or logged; every error message is scrubbed of it first.
Everything downloaded is untrusted data: only image files and COCO JSON are
extracted, with path checks, and nothing in raw/ is ever executed.
"""

from __future__ import annotations

import io
import os
import zipfile
from pathlib import Path

import requests

API = "https://api.roboflow.com"
KEY_FILE = Path.home() / ".config" / "roboflow" / "api_key"
_KEEP = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def api_key() -> str:
    key = os.environ.get("ROBOFLOW_API_KEY", "").strip()
    if not key and KEY_FILE.exists():
        key = KEY_FILE.read_text().strip()
    if not key:
        raise SystemExit("roboflow: no API key (set ROBOFLOW_API_KEY or ~/.config/roboflow/api_key)")
    return key


def _scrub(msg: str, key: str) -> str:
    return msg.replace(key, "<redacted>")


def safe_extract(data: bytes, dest: Path) -> int:
    """Extract images and *.json only; refuse anything that would land outside dest."""
    dest = dest.resolve()
    n = 0
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            name = info.filename
            ext = Path(name).suffix.lower()
            if ext not in _KEEP and not name.endswith(".json"):
                continue
            if (info.external_attr >> 16) & 0o170000 == 0o120000:  # symlink
                continue
            target = (dest / name).resolve()
            if dest not in target.parents:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(info))
            n += 1
    return n


def download(workspace: str, project: str, version: int, dest: Path) -> int:
    key = api_key()
    try:
        r = requests.get(f"{API}/{workspace}/{project}/{version}/coco", params={"api_key": key}, timeout=60)
        r.raise_for_status()
        link = r.json()["export"]["link"]
        z = requests.get(link, timeout=600)
        z.raise_for_status()
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(_scrub(f"{workspace}/{project}/{version}: {type(e).__name__}: {e}", key)) from None
    dest.mkdir(parents=True, exist_ok=True)
    return safe_extract(z.content, dest)
