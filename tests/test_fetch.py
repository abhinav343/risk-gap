import urllib.error

import pytest

from risk_gap import fetch as module


def test_a_broken_download_is_retried_and_leaves_nothing_behind(tmp_path, monkeypatch):
    calls = []

    def flaky(url, part):
        calls.append(url)
        part.write_text("half")
        if len(calls) < 3:
            raise urllib.error.ContentTooShortError("cut off", None)
        part.write_text("whole")

    monkeypatch.setattr(module.urllib.request, "urlretrieve", flaky)
    module.fetch("u", tmp_path / "a", wait=0)
    assert (tmp_path / "a").read_text() == "whole" and len(calls) == 3
    calls.clear()
    with pytest.raises(OSError):
        module.fetch("u", tmp_path / "b", tries=2, wait=0)
    assert [p.name for p in tmp_path.iterdir()] == ["a"]
