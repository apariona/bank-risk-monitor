"""Downloader behaviour with a fake API: paging, retries, resuming, truncation."""
import json

import pytest

from bankrisk import fdic

CFG = dict(base_url="http://x", page_size=2, max_retries=3, timeout_seconds=1)


class Resp:
    def __init__(self, code=200, body=None, headers=None):
        self.status_code, self._b, self.headers, self.url, self.text = code, body, headers or {}, "u", "t"

    def json(self):
        return self._b


class Session:
    def __init__(self, n=5, fail_first=(), lie=0):
        self.n, self.fail, self.calls, self.lie = n, list(fail_first), 0, lie

    def get(self, url, params, timeout):
        self.calls += 1
        if self.fail:
            return Resp(self.fail.pop(0), headers={"Retry-After": "0"})
        o, k = params["offset"], params["limit"]
        return Resp(body={"meta": {"total": self.n + self.lie, "index": {}},
                          "data": [{"data": {"CERT": i}} for i in range(self.n)][o:o + k]})


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(fdic.get_json, "__defaults__", (lambda s: None,))


def test_pages_until_total(tmp_path):
    assert fdic.fetch_all(Session(5), "e", {}, tmp_path, "s", CFG) == 5
    assert len(list(tmp_path.glob("s_p*.json.gz"))) == 3


def test_retries_then_succeeds(tmp_path):
    assert fdic.fetch_all(Session(2, fail_first=[429, 503]), "e", {}, tmp_path, "s", CFG) == 2


def test_gives_up_loudly(tmp_path):
    with pytest.raises(RuntimeError, match="after 3 attempts"):
        fdic.fetch_all(Session(2, fail_first=[500] * 3), "e", {}, tmp_path, "s", CFG)
    with pytest.raises(RuntimeError, match="returned 400"):
        fdic.fetch_all(Session(2, fail_first=[400]), "e", {}, tmp_path, "s", CFG)
    assert not list(tmp_path.glob("*.complete.json"))


def test_resume_skips_finished_quarters(tmp_path):
    s = Session(5)
    fdic.fetch_all(s, "e", {}, tmp_path, "s", CFG)
    before = s.calls
    assert fdic.fetch_all(s, "e", {}, tmp_path, "s", CFG) == 5 and s.calls == before


def test_short_download_raises(tmp_path):
    with pytest.raises(RuntimeError, match="API reported"):
        fdic.fetch_all(Session(5, lie=1), "e", {}, tmp_path, "s", CFG)


def test_quarter_ends():
    from datetime import date
    assert [str(d) for d in fdic.quarter_ends(date(2005, 3, 31), date(2005, 12, 31))] == [
        "2005-03-31", "2005-06-30", "2005-09-30", "2005-12-31"]
