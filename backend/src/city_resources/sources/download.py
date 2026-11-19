"""Download raw files and keep a provenance manifest next to them."""

import hashlib
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

USER_AGENT = "city-resources/0.1 (research project)"
MANIFEST = "manifest.json"


def download(url: str, dest: Path, *, force: bool = False) -> Path:
    """Download `url` to `dest` unless it already exists, and record its provenance.

    The manifest (`manifest.json` in the same folder) stores the URL, download
    date, size and SHA-256 of every file, so results can be traced back to the
    exact data they were computed from.
    """
    if dest.exists() and not force:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        content = response.read()
    dest.write_bytes(content)
    _record(dest, url, content)
    return dest


def _record(dest: Path, url: str, content: bytes) -> None:
    manifest_path = dest.parent / MANIFEST
    manifest = json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else {}
    manifest[dest.name] = {
        "url": url,
        "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), "utf-8")
