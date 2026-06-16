"""每日爬蟲任務 (dispatch by cron)"""
from datetime import datetime, date as date_type
from celery import shared_task
from sqlalchemy import text
from ..database import get_session
from ..models import Stock, StockDaily, FuturesMain, FuturesDaily, MarginBalance, ValuationRatio, ScraperLog
from ..scrapers import twse, tpex, taifex


def _log(session, source, table, ref_date, rows, status, err=""):
    session.add(ScraperLog(
        source=source, table_name=table, ref_date=str(ref_date),
        rows_count=rows, status=status, error_msg=err,
    ))
    session.commit()


def _upsert_stock_daily(session, rows):
    """批量 upsert stock_daily + 自動新增 stocks"""
    inserted = 0
    for r in rows:
        # stock_daily
        result = session.execute(
            text("""
                INSERT INTO stock_daily (date, stock_id, open, high, low, close, volume, value, trade_count, change)
                VALUES (:date, :stock_id, :open, :high, :low, :close, :volume, :value, :trade_count, :change)
                ON CONFLICT (date, stock_id) DO NOTHING
            """),
            r,
        )
        inserted += result.rowcount
        # ensure stock exists
        if "name" in r and r["name"]:
            session.execute(
                text("""
                    INSERT INTO stocks (stock_id, name, market)
                    VALUES (:stock_id, :name, :market)
                    ON CONFLICT (stock_id) DO NOTHING
                """),
                {"stock_id": r["stock_id"], "name": r["name"],
                 "market": "TSE" if len(r["stock_id"]) <= 4 else "OTC"},
            )
    session.commit()
    return inserted


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def twse_stock_day_all(self):
    """TWSE STOCK_DAY_ALL — 全市場上市日K"""
    try:
        rows = twse.fetch_daily_stocks()
    except Exception as exc:
        raise self.retry(exc=exc)
    if not rows:
        return "TWSE: 無資料"
    session = get_session()
    try:
        n = _upsert_stock_daily(session, rows)
        ref = rows[0]["date"]
        _log(session, "twse", "stock_daily", ref, n, "success")
        return f"TWSE STOCK_DAY_ALL: {n} 筆"
    finally:
        session.close()


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def tpex_otc_daily(self):
    """TPEx OTC 日K"""
    try:
        rows = tpex.fetch_otc_daily()
    except Exception as exc:
        raise self.retry(exc=exc)
    if not rows:
        return "TPEx: 無資料"
    session = get_session()
    try:
        n = _upsert_stock_daily(session, rows)
        ref = rows[0]["date"]
        _log(session, "tpex", "stock_daily", ref, n, "success")
        return f"TPEx OTC: {n} 筆"
    finally:
        session.close()


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def taifex_futures(self, lookback_years=1):
    """Taifex 期貨資料 (近 N 年)"""
    now = datetime.today()
    try:
        rows = taifex.fetch_range(now.year - lookback_years, now.year)
    except Exception as exc:
        raise self.retry(exc=exc)
    if not rows:
        return "Taifex: 無資料"

    main_contracts = taifex.build_main_contract(rows)
    session = get_session()
    try:
        # futures_daily
        for r in rows:
            session.execute(
                text("""
                    INSERT INTO futures_daily (date, contract, contract_month, session, open, high, low, close, settlement, volume, oi)
                    VALUES (:date, :contract, :contract_month, :session, :open, :high, :low, :close, :settlement, :volume, :oi)
                    ON CONFLICT (date, contract, contract_month, session) DO UPDATE SET
                        open=EXCLUDED.open, high=EXCLUDED.high, low=EXCLUDED.low,
                        close=EXCLUDED.close, settlement=EXCLUDED.settlement,
                        volume=EXCLUDED.volume, oi=EXCLUDED.oi
                """),
                r,
            )
        # futures_main
        for r in main_contracts:
            session.execute(
                text("""
                    INSERT INTO futures_main (date, contract, contract_month, open, high, low, close, volume, oi)
                    VALUES (:date, :contract, :contract_month, :open, :high, :low, :close, :volume, :oi)
                    ON CONFLICT (date) DO UPDATE SET
                        contract=EXCLUDED.contract, contract_month=EXCLUDED.contract_month,
                        open=EXCLUDED.open, high=EXCLUDED.high, low=EXCLUDED.low,
                        close=EXCLUDED.close, volume=EXCLUDED.volume, oi=EXCLUDED.oi
                """),
                r,
            )
        session.commit()
        _log(session, "taifex", "futures_daily", rows[-1]["date"], len(rows), "success")
        return f"Taifex: {len(rows)} 期貨, {len(main_contracts)} 主力"
    finally:
        session.close()


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def margin_tse(self):
    """TWSE 融資融券餘額"""
    try:
        rows = twse.fetch_margin_balance()
    except Exception as exc:
        raise self.retry(exc=exc)
    if not rows:
        return "Margin TSE: 無資料"
    session = get_session()
    try:
        for r in rows:
            session.execute(
                text("""
                    INSERT INTO margin_balance (date, stock_id, margin_buy, margin_sell, margin_balance, short_sell, short_buy, short_balance)
                    VALUES (:date, :stock_id, :margin_buy, :margin_sell, :margin_balance, :short_sell, :short_buy, :short_balance)
                    ON CONFLICT (date, stock_id) DO UPDATE SET
                        margin_buy=EXCLUDED.margin_buy, margin_sell=EXCLUDED.margin_sell,
                        margin_balance=EXCLUDED.margin_balance, short_sell=EXCLUDED.short_sell,
                        short_buy=EXCLUDED.short_buy, short_balance=EXCLUDED.short_balance
                """),
                r,
            )
        session.commit()
        _log(session, "twse", "margin_balance", rows[0]["date"], len(rows), "success")
        return f"Margin TSE: {len(rows)} 筆"
    finally:
        session.close()


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def margin_otc(self):
    """TPEx 融資融券餘額"""
    try:
        rows = tpex.fetch_margin_balance()
    except Exception as exc:
        raise self.retry(exc=exc)
    if not rows:
        return "Margin OTC: 無資料"
    session = get_session()
    try:
        for r in rows:
            session.execute(
                text("""
                    INSERT INTO margin_balance (date, stock_id, margin_buy, margin_sell, margin_balance, short_sell, short_buy, short_balance)
                    VALUES (:date, :stock_id, :margin_buy, :margin_sell, :margin_balance, :short_sell, :short_buy, :short_balance)
                    ON CONFLICT (date, stock_id) DO UPDATE SET
                        margin_buy=EXCLUDED.margin_buy, margin_sell=EXCLUDED.margin_sell,
                        margin_balance=EXCLUDED.margin_balance, short_sell=EXCLUDED.short_sell,
                        short_buy=EXCLUDED.short_buy, short_balance=EXCLUDED.short_balance
                """),
                r,
            )
        session.commit()
        _log(session, "tpex", "margin_balance", rows[0]["date"], len(rows), "success")
        return f"Margin OTC: {len(rows)} 筆"
    finally:
        session.close()


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def valuation_tse(self):
    """TWSE 本益比/殖利率/淨值比"""
    try:
        rows = twse.fetch_valuation_all()
    except Exception as exc:
        raise self.retry(exc=exc)
    if not rows:
        return "Valuation TSE: 無資料"
    session = get_session()
    try:
        for r in rows:
            session.execute(
                text("""
                    INSERT INTO valuation_ratios (date, stock_id, pe_ratio, dividend_yield, pb_ratio)
                    VALUES (:date, :stock_id, :pe_ratio, :dividend_yield, :pb_ratio)
                    ON CONFLICT (date, stock_id) DO UPDATE SET
                        pe_ratio=EXCLUDED.pe_ratio, dividend_yield=EXCLUDED.dividend_yield,
                        pb_ratio=EXCLUDED.pb_ratio
                """),
                r,
            )
        session.commit()
        _log(session, "twse", "valuation_ratios", rows[0]["date"], len(rows), "success")
        return f"Valuation TSE: {len(rows)} 筆"
    finally:
        session.close()


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def valuation_otc(self):
    """TPEx 本益比/殖利率/淨值比"""
    try:
        rows = tpex.fetch_valuation()
    except Exception as exc:
        raise self.retry(exc=exc)
    if not rows:
        return "Valuation OTC: 無資料"
    session = get_session()
    try:
        for r in rows:
            session.execute(
                text("""
                    INSERT INTO valuation_ratios (date, stock_id, pe_ratio, dividend_yield, pb_ratio)
                    VALUES (:date, :stock_id, :pe_ratio, :dividend_yield, :pb_ratio)
                    ON CONFLICT (date, stock_id) DO UPDATE SET
                        pe_ratio=EXCLUDED.pe_ratio, dividend_yield=EXCLUDED.dividend_yield,
                        pb_ratio=EXCLUDED.pb_ratio
                """),
                r,
            )
        session.commit()
        _log(session, "tpex", "valuation_ratios", rows[0]["date"], len(rows), "success")
        return f"Valuation OTC: {len(rows)} 筆"
    finally:
        session.close()
