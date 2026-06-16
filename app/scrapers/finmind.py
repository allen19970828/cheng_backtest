"""FinMind API 爬蟲 (補遺用)
所有函數回傳 list[dict]，不操作資料庫。
需要設定 FINMIND_TOKEN 環境變數。
"""
import json, time
from urllib.request import Request, urlopen
from .base import HEADERS
from ..config import FINMIND_BASE, FINMIND_TOKEN, FINMIND_RATE_LIMIT


def _fetch(dataset, params=None, retries=2):
    token = FINMIND_TOKEN
    query = {"dataset": dataset, "token": token}
    if params:
        query.update(params)
    qs = "&".join(f"{k}={v}" for k, v in query.items())
    url = f"{FINMIND_BASE}/data?{qs}"
    req = Request(url, headers=HEADERS)
    for attempt in range(retries + 1):
        try:
            with urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if attempt < retries:
                time.sleep(3 * (attempt + 1))
                continue
            raise


def fetch_stock_prices(stock_id, start_date, end_date=None):
    """FinMind TaiwanStockPrice"""
    params = {"data_id": stock_id, "start_date": start_date}
    if end_date:
        params["end_date"] = end_date
    data = _fetch("TaiwanStockPrice", params)
    if data.get("status") != 200:
        return []
    rows = []
    for item in data.get("data", []):
        rows.append(dict(
            date=item["date"],
            stock_id=stock_id,
            open=item.get("open", 0),
            high=item.get("max", 0),
            low=item.get("min", 0),
            close=item.get("close", 0),
            volume=int(item.get("Trading_Volume", 0) or 0),
            value=float(item.get("Trading_money", 0) or 0),
            trade_count=0,
            change=float(item.get("spread", 0) or 0),
        ))
    return rows


def fetch_institutional(stock_id, start_date, end_date=None):
    """FinMind TaiwanStockInstitutionalInvestorsBuySell"""
    params = {"data_id": stock_id, "start_date": start_date}
    if end_date:
        params["end_date"] = end_date
    data = _fetch("TaiwanStockInstitutionalInvestorsBuySell", params)
    if data.get("status") != 200:
        return []
    rows = []
    for item in data.get("data", []):
        rows.append(dict(
            date=item["date"],
            stock_id=item["stock_id"],
            foreign_buy=int(item.get("Foreign_Investor_Buy", 0) or 0),
            foreign_sell=int(item.get("Foreign_Investor_Sell", 0) or 0),
            trust_buy=int(item.get("Investment_Trust_Buy", 0) or 0),
            trust_sell=int(item.get("Investment_Trust_Sell", 0) or 0),
            dealer_buy=int(item.get("Dealer_Self_Buy", 0) or 0),
            dealer_sell=int(item.get("Dealer_Self_Sell", 0) or 0),
            dealer_hedge_buy=int(item.get("Dealer_Hedge_Buy", 0) or 0),
            dealer_hedge_sell=int(item.get("Dealer_Hedge_Sell", 0) or 0),
        ))
    return rows


def fetch_per(date):
    """FinMind TaiwanStockPER (全市場單日)"""
    data = _fetch("TaiwanStockPER", {"date": date})
    if data.get("status") != 200:
        return []
    rows = []
    for item in data.get("data", []):
        rows.append(dict(
            date=item["date"],
            stock_id=item["stock_id"],
            pe_ratio=float(item.get("PEratio", 0) or 0),
            dividend_yield=float(item.get("DividendYield", 0) or 0),
            pb_ratio=float(item.get("PBRatio", 0) or 0),
        ))
    return rows
