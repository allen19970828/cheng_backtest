"""批次下載任務 (API trigger)"""
import time
from datetime import datetime
from celery import shared_task
from sqlalchemy import text
from ..database import get_session
from ..models import Stock, ScraperLog
from ..scrapers import finmind
from ..config import FINMIND_RATE_LIMIT


@shared_task(bind=True)
def finmind_otc_history(self):
    """OTC 全市場歷史日K (FinMind TaiwanStockPrice)"""
    return _finmind_market_batch(self, "OTC", "stock_daily")


@shared_task(bind=True)
def finmind_tse_history(self):
    """TSE 全市場歷史日K (FinMind TaiwanStockPrice)"""
    return _finmind_market_batch(self, "TSE", "stock_daily")


@shared_task(bind=True)
def finmind_institutional_all(self):
    """全市場三大法人買賣超 全歷史"""
    session = get_session()
    try:
        stocks = session.query(Stock.stock_id).filter(
            Stock.is_active == True
        ).order_by(Stock.stock_id).all()
    finally:
        session.close()

    stock_ids = [s[0] for s in stocks]
    total = len(stock_ids)
    stats = {"ok": 0, "skip": 0, "err": 0, "total_rows": 0}

    for i, sid in enumerate(stock_ids):
        session = get_session()
        try:
            existing = session.execute(
                text("SELECT COUNT(*) FROM institutional_investors WHERE stock_id=:sid"),
                {"sid": sid},
            ).scalar()
        finally:
            session.close()

        if existing > 250:
            stats["skip"] += 1
            self.update_state(state="PROGRESS", meta={
                "done": i + 1, "total": total, **stats,
                "current": sid, "pct": round((i + 1) / total * 100, 1),
            })
            continue

        try:
            rows = finmind.fetch_institutional(sid, "1998-01-01")
            if rows:
                session = get_session()
                try:
                    for r in rows:
                        session.execute(
                            text("""
                                INSERT INTO institutional_investors (date, stock_id, foreign_buy, foreign_sell, trust_buy, trust_sell, dealer_buy, dealer_sell, dealer_hedge_buy, dealer_hedge_sell)
                                VALUES (:date, :stock_id, :foreign_buy, :foreign_sell, :trust_buy, :trust_sell, :dealer_buy, :dealer_sell, :dealer_hedge_buy, :dealer_hedge_sell)
                                ON CONFLICT (date, stock_id) DO UPDATE SET
                                    foreign_buy=EXCLUDED.foreign_buy, foreign_sell=EXCLUDED.foreign_sell,
                                    trust_buy=EXCLUDED.trust_buy, trust_sell=EXCLUDED.trust_sell,
                                    dealer_buy=EXCLUDED.dealer_buy, dealer_sell=EXCLUDED.dealer_sell,
                                    dealer_hedge_buy=EXCLUDED.dealer_hedge_buy, dealer_hedge_sell=EXCLUDED.dealer_hedge_sell
                            """),
                            r,
                        )
                    session.commit()
                    stats["ok"] += 1
                    stats["total_rows"] += len(rows)
                finally:
                    session.close()
            else:
                stats["err"] += 1
        except Exception:
            stats["err"] += 1

        self.update_state(state="PROGRESS", meta={
            "done": i + 1, "total": total, **stats,
            "current": sid, "pct": round((i + 1) / total * 100, 1),
        })

        if i < total - 1:
            time.sleep(FINMIND_RATE_LIMIT)

    return f"Institutional batch: {stats}"


def _finmind_market_batch(self, market, target_table):
    session = get_session()
    try:
        stocks = session.query(Stock.stock_id).filter(
            Stock.market == market, Stock.is_active == True
        ).order_by(Stock.stock_id).all()
    finally:
        session.close()

    stock_ids = [s[0] for s in stocks]
    total = len(stock_ids)
    stats = {"ok": 0, "skip": 0, "err": 0, "total_rows": 0}

    for i, sid in enumerate(stock_ids):
        session = get_session()
        try:
            existing = session.execute(
                text("SELECT COUNT(*) FROM stock_daily WHERE stock_id=:sid"),
                {"sid": sid},
            ).scalar()
        finally:
            session.close()

        if existing > 250:
            stats["skip"] += 1
        else:
            try:
                rows = finmind.fetch_stock_prices(sid, "1998-01-01")
                if rows:
                    session = get_session()
                    try:
                        for r in rows:
                            session.execute(
                                text("""
                                    INSERT INTO stock_daily (date, stock_id, open, high, low, close, volume, value, trade_count, change)
                                    VALUES (:date, :stock_id, :open, :high, :low, :close, :volume, :value, :trade_count, :change)
                                    ON CONFLICT (date, stock_id) DO NOTHING
                                """),
                                r,
                            )
                        session.commit()
                        stats["ok"] += 1
                        stats["total_rows"] += len(rows)
                    finally:
                        session.close()
                else:
                    stats["err"] += 1
            except Exception:
                stats["err"] += 1

        self.update_state(state="PROGRESS", meta={
            "done": i + 1, "total": total, **stats,
            "current": sid, "pct": round((i + 1) / total * 100, 1),
        })

        if i < total - 1:
            time.sleep(FINMIND_RATE_LIMIT)

    return f"{market} batch: {stats}"
