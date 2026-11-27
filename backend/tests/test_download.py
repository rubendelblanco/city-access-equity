import io
import json
import urllib.error

import pytest

from city_resources.sources import download as dl


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _fake_urlopen(outcomes):
    calls = []

    def urlopen(request, timeout):
        calls.append(request.full_url)
        outcome = outcomes[len(calls) - 1]
        if isinstance(outcome, Exception):
            raise outcome
        return _Response(outcome)

    return urlopen, calls


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(dl.time, "sleep", lambda s: None)


def test_retries_a_timeout_and_records_the_file(monkeypatch, tmp_path):
    urlopen, calls = _fake_urlopen([TimeoutError("stalled"), b"data"])
    monkeypatch.setattr(dl.urllib.request, "urlopen", urlopen)

    dest = dl.download("https://example.org/f.csv", tmp_path / "f.csv")

    assert dest.read_bytes() == b"data"
    assert len(calls) == 2
    manifest = json.loads((tmp_path / dl.MANIFEST).read_text("utf-8"))
    assert manifest["f.csv"]["bytes"] == 4


def test_gives_up_after_the_last_attempt(monkeypatch, tmp_path):
    urlopen, calls = _fake_urlopen([TimeoutError("stalled")] * dl.ATTEMPTS)
    monkeypatch.setattr(dl.urllib.request, "urlopen", urlopen)

    with pytest.raises(TimeoutError):
        dl.download("https://example.org/f.csv", tmp_path / "f.csv")
    assert len(calls) == dl.ATTEMPTS
    assert not (tmp_path / "f.csv").exists()


def test_does_not_retry_client_errors(monkeypatch, tmp_path):
    not_found = urllib.error.HTTPError("https://example.org/f.csv", 404, "Not Found", {}, None)
    urlopen, calls = _fake_urlopen([not_found, b"data"])
    monkeypatch.setattr(dl.urllib.request, "urlopen", urlopen)

    with pytest.raises(urllib.error.HTTPError):
        dl.download("https://example.org/f.csv", tmp_path / "f.csv")
    assert len(calls) == 1
