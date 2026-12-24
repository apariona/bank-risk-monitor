"""Download from the FDIC BankFind Suite API.

Raw responses are cached unmodified (gzipped JSON) under data/raw, one file per
page. A file is written to a temporary name and renamed only when complete, so an
interrupted download resumes by skipping whatever already exists.
"""
from __future__ import annotations

import gzip
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

import requests

from .config import RAW

RETRY_STATUS = {429, 500, 502, 503, 504}


def quarter_ends(first: date, last: date) -> list[date]:
    out = []
    for year in range(first.year, last.year + 1):
        for month, day in ((3, 31), (6, 30), (9, 30), (12, 31)):
            d = date(year, month, day)
            if first <= d <= last:
                out.append(d)
    return out


def get_json(session, url: str, params: dict, cfg: dict, sleep=time.sleep) -> dict:
    """GET with exponential backoff. Honours Retry-After; gives up loudly."""
    last_error = None
    for attempt in range(cfg["max_retries"]):
        wait = min(60, 2 ** attempt) + random.random()
        try:
            r = session.get(url, params=params, timeout=cfg["timeout_seconds"])
            if r.status_code == 200:
                payload = r.json()
                if "data" not in payload or "meta" not in payload:
                    raise RuntimeError(f"Unexpected response shape from {r.url}")
                return payload
            if r.status_code not in RETRY_STATUS:
                raise RuntimeError(f"FDIC API returned {r.status_code} for {r.url}: {r.text[:300]}")
            last_error = f"HTTP {r.status_code}"
            retry_after = r.headers.get("Retry-After", "")
            if retry_after.isdigit():
                wait = max(wait, int(retry_after))
        except (requests.ConnectionError, requests.Timeout, ValueError) as e:
            last_error = repr(e)
        if attempt < cfg["max_retries"] - 1:
            sleep(wait)
    raise RuntimeError(f"FDIC API failed after {cfg['max_retries']} attempts ({last_error}): {url}")


def write_atomic(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(payload, f)
    os.replace(tmp, path)


def fetch_all(session, endpoint: str, params: dict, folder: Path, stem: str, cfg: dict,
              force: bool = False) -> int:
    """Fetch every page of one query. Returns the number of records.

    The page count is checked against the total the API reports, so a short or
    truncated download raises instead of passing silently.
    """
    done = folder / f"{stem}.complete.json"
    if done.exists() and not force:
        return json.loads(done.read_text())["records"]
    for old in folder.glob(f"{stem}_p*.json.gz"):
        old.unlink()
    size, offset, page, got = cfg["page_size"], 0, 0, 0
    while True:
        payload = get_json(session, f"{cfg['base_url']}/{endpoint}",
                           {**params, "limit": size, "offset": offset, "format": "json"}, cfg)
        total = payload["meta"]["total"]
        got += len(payload["data"])
        write_atomic(folder / f"{stem}_p{page}.json.gz", payload)
        if got >= total or not payload["data"]:
            break
        offset += size
        page += 1
    if got != total:
        raise RuntimeError(f"{endpoint} {stem}: received {got} records, API reported {total}")
    done.write_text(json.dumps({
        "records": got, "index": payload["meta"].get("index", {}),
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}))
    return got


def latest_quarter(session, cfg: dict) -> date:
    payload = get_json(session, f"{cfg['base_url']}/financials",
                       {"fields": "REPDTE", "sort_by": "REPDTE", "sort_order": "DESC", "limit": 1}, cfg)
    return datetime.strptime(payload["data"][0]["data"]["REPDTE"], "%Y%m%d").date()


def download(config: dict, force: bool = False, log=print) -> None:
    cfg = config["data"]
    session = requests.Session()
    session.headers["User-Agent"] = "bank-risk-monitor (educational project)"
    newest = latest_quarter(session, cfg)
    quarters = quarter_ends(cfg["first_quarter"], newest)
    log(f"Latest quarter available: {newest}. Quarters needed: {len(quarters)}")
    fields = ",".join(cfg["financial_fields"])

    # Banks amend recent reports, so the last four quarters are fetched again if the cached
    # copy is more than a day old. Older quarters stay cached unless --force is used.
    recent = quarters[-4:]

    def is_old(stem: str) -> bool:
        done = RAW / "financials" / f"{stem}.complete.json"
        return done.exists() and time.time() - done.stat().st_mtime > 86400

    def one(q: date) -> str:
        stem = q.strftime("%Y%m%d")
        n = fetch_all(session, "financials",
                      {"filters": f"REPDTE:{stem}", "fields": fields,
                       "sort_by": "CERT", "sort_order": "ASC"},
                      RAW / "financials", stem, cfg, force or (q in recent and is_old(stem)))
        return f"  {q}: {n:,} banks"

    (RAW / "financials").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(cfg["workers"]) as pool:
        for line in pool.map(one, quarters):
            log(line)
    # Failures and institution status change between quarters, so always refresh them.
    first = cfg["first_quarter"].isoformat()
    for endpoint, stem, params in (
        ("failures", "failures", {"filters": f"FAILDATE:[{first} TO *]",
                                  "fields": ",".join(cfg["failure_fields"]),
                                  "sort_by": "FAILDATE", "sort_order": "ASC"}),
        ("institutions", "institutions", {"fields": ",".join(cfg["institution_fields"]),
                                          "sort_by": "CERT", "sort_order": "ASC"}),
    ):
        n = fetch_all(session, endpoint, params, RAW / endpoint, stem, cfg, force=True)
        log(f"  {endpoint}: {n:,} records")
