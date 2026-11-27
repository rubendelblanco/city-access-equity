"""Download raw files and keep a provenance manifest next to them."""

import hashlib
import json
import logging
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

USER_AGENT = "city-resources/0.1 (research project)"
MANIFEST = "manifest.json"
# Public data portals sometimes stall mid-transfer; a retry usually succeeds
ATTEMPTS = 4
TIMEOUT_S = 120
BACKOFF_S = 10

log = logging.getLogger(__name__)


def download(url: str, dest: Path, *, force: bool = False) -> Path:
    """Download `url` to `dest` unless it already exists, and record its provenance.

    The manifest (`manifest.json` in the same folder) stores the URL, download
    date, size and SHA-256 of every file, so results can be traced back to the
    exact data they were computed from.
    """
    if dest.exists() and not force:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    content = _fetch(url)
    dest.write_bytes(content)
    _record(dest, url, content)
    return dest


def _fetch(url: str) -> bytes:
    """GET `url`, retrying timeouts, connection errors and 5xx responses."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(1, ATTEMPTS + 1):
        log.info("Downloading %s", url)
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == ATTEMPTS:
                raise
            reason: object = error
        except (TimeoutError, urllib.error.URLError, ConnectionError) as error:
            if attempt == ATTEMPTS:
                raise
            reason = error
        wait = BACKOFF_S * attempt
        log.warning("Download failed (%s), retrying in %d s", reason, wait)
        time.sleep(wait)
    raise AssertionError("unreachable")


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
