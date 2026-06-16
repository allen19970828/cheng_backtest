"""TPEx 櫃買中心公開資料爬蟲
所有函數回傳 list[dict]，不操作資料庫。
"""
from datetime import datetime
from .base import fetch_json
from ..config import (
    TPEX_DAILY, TPEX_MARGIN, TPEX_VALUATION, TPEX_EX_DIVIDEND,
    TPEX_STOCK_INFO,
)


def fetch_otc_daily(date_str=None):
    """上櫃股票日K — 回傳 list[dict]"""
    if date_str is None:
        date_str = datetime.today().strftime("%Y/%m/%d")
    url = f"{TPEX_DAILY}?l=zh-tw&d={date_str}"
    data = fetch_json(url)
    tables = data.get("tables", [])
    if not tables:
        return []
    t = tables[0]
    raw_data = t.get("data", [])
    rows = []
    for item in raw_data:
        try:
            sid = item[0].strip()
            name = item[1].strip()
            c = float(item[2].replace(",", "")) if item[2] else 0
            chg_str = item[3].replace(",", "").replace("X", "")
            chg = float(chg_str) if chg_str and chg_str not in ("-", "--") else 0
            o = float(item[4].replace(",", "")) if item[4] else 0
            h = float(item[5].replace(",", "")) if item[5] else 0
            l = float(item[6].replace(",", "")) if item[6] else 0
            v = int(item[8].replace(",", "")) if item[8] else 0
            val = float(item[9].replace(",", "")) if item[9] else 0
            txn = int(item[10].replace(",", "")) if item[10] else 0
            api_date = t.get("date", "")
            if api_date:
                parts = api_date.split("/")
                ad = f"{int(parts[0])+1911}-{parts[1]}-{parts[2]}"
            else:
                ad = date_str.replace("/", "-")
            rows.append(dict(
                date=ad, stock_id=sid, name=name,
                open=o, high=h, low=l, close=c,
                volume=v, value=val, trade_count=txn, change=chg,
            ))
        except (ValueError, IndexError):
            continue
    return rows


def fetch_margin_balance():
    """上櫃融資融券餘額"""
    try:
        data = fetch_json(TPEX_MARGIN)
    except Exception:
        return []
    rows = []
    for s in data if isinstance(data, list) else data.get("data", []):
        try:
            rows.append(dict(
                date=s.get("date", ""),
                stock_id=s.get("code", s.get("stock_id", "")),
                margin_buy=int(s.get("margin_buy", 0) or 0),
                margin_sell=int(s.get("margin_sell", 0) or 0),
                margin_balance=int(s.get("margin_balance", 0) or 0),
                short_sell=int(s.get("short_sell", 0) or 0),
                short_buy=int(s.get("short_buy", 0) or 0),
                short_balance=int(s.get("short_balance", 0) or 0),
            ))
        except (ValueError, KeyError):
            continue
    return rows


def fetch_valuation():
    """上櫃本益比/殖利率/淨值比"""
    try:
        data = fetch_json(TPEX_VALUATION)
    except Exception:
        return []
    rows = []
    for s in data if isinstance(data, list) else data.get("data", []):
        try:
            rows.append(dict(
                date=s.get("date", ""),
                stock_id=s.get("code", s.get("stock_id", "")),
                pe_ratio=float(s.get("pe_ratio", 0) or 0),
                dividend_yield=float(s.get("dividend_yield", 0) or 0),
                pb_ratio=float(s.get("pb_ratio", 0) or 0),
            ))
        except (ValueError, KeyError):
            continue
    return rows


def fetch_ex_dividend():
    """上櫃除權息預告"""
    try:
        data = fetch_json(TPEX_EX_DIVIDEND)
    except Exception:
        return []
    rows = []
    for s in data if isinstance(data, list) else data.get("data", []):
        try:
            rows.append(dict(
                stock_id=s.get("code", s.get("stock_id", "")),
                year=s.get("year", ""),
                ex_date=s.get("ex_date", ""),
                cash_dividend=float(s.get("cash_dividend", 0) or 0),
                stock_dividend=float(s.get("stock_dividend", 0) or 0),
                cash_reduction=float(s.get("cash_reduction", 0) or 0),
            ))
        except (ValueError, KeyError):
            continue
    return rows


def fetch_stock_info():
    """上櫃股票基本資料 (補產業分類)"""
    try:
        data = fetch_json(TPEX_STOCK_INFO)
    except Exception:
        return []
    rows = []
    for s in data if isinstance(data, list) else data.get("data", []):
        try:
            rows.append(dict(
                stock_id=s.get("code", s.get("stock_id", "")),
                name=s.get("name", s.get("company_name", "")),
                industry_id=s.get("industry_id", ""),
                industry_name=s.get("industry_name", ""),
                market="OTC",
                listing_date=s.get("listing_date", ""),
            ))
        except (ValueError, KeyError):
            continue
    return rows
