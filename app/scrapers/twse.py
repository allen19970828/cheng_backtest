"""TWSE 證交所公開資料爬蟲
所有函數回傳 list[dict]，不操作資料庫。
"""
from datetime import datetime
from .base import fetch_json, roc_to_ad, roc_date_to_ad
from ..config import (
    TWSE_STOCK_LIST, TWSE_DAILY_ALL, TWSE_DAILY, TWSE_INDEX,
    TWSE_MARGIN, TWSE_VALUATION_ALL, TWSE_MONTHLY_REVENUE,
    TWSE_EX_DIVIDEND,
)

_industry_map = {
    "01": "水泥工業", "02": "食品工業", "03": "塑膠工業", "04": "紡織纖維",
    "05": "電機機械", "06": "電器電纜", "07": "化學生技醫療", "08": "玻璃陶瓷",
    "09": "造紙工業", "10": "鋼鐵工業", "11": "橡膠工業", "12": "汽車工業",
    "13": "電子工業", "14": "建材營造", "15": "航運業", "16": "觀光餐旅",
    "17": "金融保險", "18": "貿易百貨", "19": "綜合", "20": "其他",
    "21": "化學工業", "22": "生技醫療", "23": "油電燃氣", "24": "半導體業",
    "25": "電腦及週邊設備", "26": "光電業", "27": "通信網路業",
    "28": "電子零組件業", "29": "電子通路業", "30": "資訊服務業",
    "31": "其他電子業", "32": "文化創意業", "33": "農業科技",
    "34": "航運業", "35": "電機機械", "36": "金融保險", "37": "證券業",
}


def fetch_stock_list():
    """上市股票基本資料"""
    data = fetch_json(TWSE_STOCK_LIST)
    rows = []
    for s in data:
        sid = s["公司代號"]
        name = s["公司簡稱"]
        ind_id = s.get("產業別", "")
        ind_name = _industry_map.get(ind_id, "")
        listing = s.get("上市日期", "")
        listing_date = None
        if listing and len(listing) == 8:
            listing_date = f"{int(listing[:3])+1911}-{listing[3:5]}-{listing[5:7]}"
        rows.append(dict(
            stock_id=sid, name=name, industry_id=ind_id,
            industry_name=ind_name, market="TSE",
            listing_date=listing_date,
        ))
    return rows


def fetch_daily_stocks():
    """全市場日K (STOCK_DAY_ALL) — 回傳 list[dict]"""
    data = fetch_json(TWSE_DAILY_ALL)
    rows = []
    for s in data:
        try:
            rows.append(dict(
                date=roc_to_ad(s["Date"]),
                stock_id=s["Code"],
                name=s.get("Name", ""),
                open=float(s.get("OpeningPrice", 0) or 0),
                high=float(s.get("HighestPrice", 0) or 0),
                low=float(s.get("LowestPrice", 0) or 0),
                close=float(s.get("ClosingPrice", 0) or 0),
                volume=int(s.get("TradeVolume", 0) or 0),
                value=float(s.get("TradeValue", 0) or 0),
                trade_count=int(s.get("Transaction", 0) or 0),
                change=float(s.get("Change", 0) or 0),
            ))
        except (ValueError, KeyError):
            continue
    return rows


def fetch_stock_history(stock_id, start_ymd, end_ymd=None):
    """單一股票歷史日K (逐月爬取)"""
    if end_ymd is None:
        end_ymd = datetime.today().strftime("%Y%m%d")
    start_dt = datetime.strptime(str(start_ymd), "%Y%m%d")
    rows = []
    y, m = start_dt.year, start_dt.month
    while True:
        date_str = f"{y}{m:02d}01"
        if date_str > end_ymd:
            break
        try:
            data = fetch_json(TWSE_DAILY, {"response": "json", "date": date_str, "stockNo": stock_id})
        except Exception:
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
            continue
        if data.get("stat") != "OK":
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
            continue
        for item in data.get("data", []):
            try:
                parts = item[0].strip().split("/")
                ad = f"{int(parts[0])+1911}-{parts[1]}-{parts[2]}"
                if ad.replace("-", "") > end_ymd:
                    continue
                rows.append(dict(
                    date=ad, stock_id=stock_id,
                    open=float(item[3].replace(",", "")) if item[3] else 0,
                    high=float(item[4].replace(",", "")) if item[4] else 0,
                    low=float(item[5].replace(",", "")) if item[5] else 0,
                    close=float(item[6].replace(",", "")) if item[6] else 0,
                    volume=int(item[1].replace(",", "")) if item[1] else 0,
                    value=float(item[2].replace(",", "")) if item[2] else 0,
                    trade_count=int(item[8].replace(",", "")) if item[8] else 0,
                    change=float(item[7].replace(",", "")) if item[7] else 0,
                ))
            except (ValueError, IndexError):
                continue
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return rows


def fetch_index_history():
    """大盤指數歷史 (MI_5MINS_HIST) — 全量回傳"""
    data = fetch_json(TWSE_INDEX, {"response": "json"})
    rows = []
    for item in data.get("data", []):
        try:
            parts = item[0].strip().split("/")
            ad = f"{int(parts[0])+1911}-{parts[1]}-{parts[2]}"
            rows.append(dict(
                date=ad, index_id="TAIEX",
                open=float(item[1].replace(",", "")),
                high=float(item[2].replace(",", "")),
                low=float(item[3].replace(",", "")),
                close=float(item[4].replace(",", "")),
            ))
        except (ValueError, IndexError):
            continue
    return rows


def fetch_margin_balance():
    """融資融券餘額 (MI_MARGN)"""
    data = fetch_json(TWSE_MARGIN)
    rows = []
    for s in data:
        try:
            d = s.get("Date", "")
            if not d:
                continue
            date_ad = roc_to_ad(d)
            rows.append(dict(
                date=date_ad,
                stock_id=s["Code"],
                margin_buy=int(s.get("買進", 0).replace(",", "") or 0),
                margin_sell=int(s.get("賣出", 0).replace(",", "") or 0),
                margin_balance=int(s.get("現金差額", s.get("現金餘額", 0)).replace(",", "") or 0) if isinstance(s.get("現金差額", 0), str) else int(s.get("現金差額", s.get("現金餘額", 0)) or 0),
                short_sell=int(s.get("融券賣出", 0).replace(",", "") or 0),
                short_buy=int(s.get("融券買進", 0).replace(",", "") or 0),
                short_balance=int(s.get("融券餘額", 0).replace(",", "") or 0),
            ))
        except (ValueError, KeyError):
            continue
    return rows


def fetch_valuation_all():
    """本益比/殖利率/淨值比 (BWIBBU_ALL)"""
    data = fetch_json(TWSE_VALUATION_ALL)
    rows = []
    for s in data:
        try:
            d = s.get("Date", "")
            if not d:
                continue
            rows.append(dict(
                date=roc_to_ad(d),
                stock_id=s["Code"],
                pe_ratio=float(s.get("本益比", 0) or 0),
                dividend_yield=float(s.get("殖利率", 0) or 0),
                pb_ratio=float(s.get("股價淨值比", 0) or 0),
            ))
        except (ValueError, KeyError):
            continue
    return rows


def fetch_monthly_revenue():
    """上市公司每月營收 (t187ap05_L)"""
    data = fetch_json(TWSE_MONTHLY_REVENUE)
    rows = []
    for s in data:
        try:
            date_str = s.get("年度", "") + "-" + s.get("月份", "").zfill(2)
            rev_str = s.get("當月營收", "0").replace(",", "")
            prev_str = s.get("去年同期營收", "0").replace(",", "")
            acc_str = s.get("累計營收", "0").replace(",", "")
            rev = int(rev_str) if rev_str else 0
            prev = int(prev_str) if prev_str else 0
            acc = int(acc_str) if acc_str else 0
            mom = float(s.get("月增率", 0) or 0) if s.get("月增率") else 0
            yoy = float(s.get("年增率", 0) or 0) if s.get("年增率") else 0
            rows.append(dict(
                date=date_str,
                stock_id=s["公司代號"],
                revenue=rev,
                revenue_prev=prev,
                revenue_mom=mom,
                revenue_yoy=yoy,
                accumulated_revenue=acc,
            ))
        except (ValueError, KeyError):
            continue
    return rows


def fetch_ex_dividend():
    """上市除權息預告 (TWT48U_ALL)"""
    data = fetch_json(TWSE_EX_DIVIDEND)
    rows = []
    for s in data:
        try:
            ex_d = s.get("除權息日期", "").replace("/", "-")
            if ex_d and len(ex_d) == 9:  # 115/06/12
                parts = ex_d.split("-")
                ex_d = f"{int(parts[0])+1911}-{parts[1]}-{parts[2]}"
            rows.append(dict(
                stock_id=s.get("股票代號", s.get("Code", "")),
                year=s.get("股利所屬年度", ""),
                ex_date=ex_d,
                cash_dividend=float(s.get("現金股利", 0) or 0),
                stock_dividend=float(s.get("股票股利", 0) or 0),
                cash_reduction=float(s.get("現金減資", 0) or 0),
            ))
        except (ValueError, KeyError):
            continue
    return rows
