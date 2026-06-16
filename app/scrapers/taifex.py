"""Taifex 期交所爬蟲
所有函數回傳 list[dict]，不操作資料庫。
"""
import csv, os
from datetime import datetime, timedelta
from urllib.request import Request, urlopen
from .base import HEADERS
from ..config import TAIFEX_DAILY, CACHE_DIR


def _download_csv(year, month):
    """下載期貨 CSV → 回傳原始文字"""
    y = year - 1911
    filename = f"Daily_2020_{y}_{month:02d}.csv"
    url = f"{TAIFEX_DAILY}?downfile=&寨嗁{filename}"
    url = f"{TAIFEX_DAILY}?downfile=/cht/../FUTURE/2020/FUT_ContractMembersDaily_2020_{y}{month:02d}.csv"

    # Try common URL patterns
    for pattern in [
        f"/cht/../FUTURE/{y}/FUT_ContractMembersDaily_{y}{month:02d}.csv",
        f"/cht/../FUTURE/2020/FUT_ContractMembersDaily_2020_{y}{month:02d}.csv",
    ]:
        try:
            full_url = f"{TAIFEX_DAILY}?downfile={pattern}"
            req = Request(full_url, headers=HEADERS)
            with urlopen(req, timeout=60) as r:
                return r.read().decode("cp1252")
        except Exception:
            continue
    return None


def _parse_csv(text):
    """解析期貨 CSV → list[dict]"""
    lines = text.strip().splitlines()
    reader = csv.reader(lines)
    rows = []
    for i, row in enumerate(reader):
        if i < 2:
            continue  # skip header
        if len(row) < 15:
            continue
        try:
            parts = row[0].strip().split("/")
            if len(parts) != 3:
                continue
            date_ad = f"{int(parts[0])+1911}-{parts[1]}-{parts[2]}"
            rows.append(dict(
                date=date_ad,
                contract=row[1].strip(),
                contract_month=row[2].strip(),
                session=row[3].strip(),
                open=float(row[6].replace(",", "")) if row[6] else 0,
                high=float(row[7].replace(",", "")) if row[7] else 0,
                low=float(row[8].replace(",", "")) if row[8] else 0,
                close=float(row[9].replace(",", "")) if row[9] else 0,
                settlement=float(row[10].replace(",", "")) if row[10] else 0,
                volume=int(row[11].replace(",", "")) if row[11] else 0,
                oi=int(row[12].replace(",", "")) if row[12] else 0,
            ))
        except (ValueError, IndexError):
            continue
    return rows


def fetch_month(year, month):
    """下載並解析一個月的期貨資料"""
    text = _download_csv(year, month)
    if not text:
        return []
    return _parse_csv(text)


def fetch_range(start_year, end_year):
    """下載年份範圍內的期貨資料"""
    all_rows = []
    for y in range(start_year, end_year + 1):
        for m in range(1, 13):
            rows = fetch_month(y, m)
            if rows:
                all_rows.extend(rows)
    return all_rows


def build_main_contract(rows):
    """從期貨 rows 找出主力合約 (每日成交量最大的一般時段合約)"""
    daily = {}
    for r in rows:
        if r["session"] != "一般":
            continue
        d = r["date"]
        if d not in daily or r["volume"] > daily[d].get("volume", 0):
            daily[d] = r
    return sorted(daily.values(), key=lambda x: x["date"])
