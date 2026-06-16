"""Base utilities for all scrapers."""
import json, time
from urllib.request import Request, urlopen

HEADERS = {"User-Agent": "Mozilla/5.0"}


def fetch_json(url, params=None, retries=2, timeout=30):
    if params:
        qs = "&".join(f"{k}={v}" for k, v in params.items())
        url = f"{url}?{qs}"
    req = Request(url, headers=HEADERS)
    for attempt in range(retries + 1):
        try:
            with urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if attempt < retries:
                time.sleep(3 * (attempt + 1))
                continue
            raise


def roc_to_ad(roc_str):
    """民國年月日 → YYYY-MM-DD  例: 1150612 → 2026-06-12"""
    s = roc_str.strip()
    y = int(s[:3]) + 1911
    m = s[3:5]
    d = s[5:7]
    return f"{y:04d}-{m:02d}-{d:02d}"


def roc_date_to_ad(roc_date):
    """民國年/月/日 → YYYY-MM-DD  例: 115/06/12 → 2026-06-12"""
    parts = roc_date.strip().split("/")
    return f"{int(parts[0])+1911}-{parts[1]}-{parts[2]}"
