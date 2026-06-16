"""Cron 排程派發器 — 每天 10:30 UTC 執行
只 dispatch Celery tasks，不做爬蟲。
"""
from datetime import datetime, date
from .tasks.daily import (
    twse_stock_day_all, tpex_otc_daily, taifex_futures,
    margin_tse, margin_otc, valuation_tse, valuation_otc,
)


def dispatch_daily():
    print(f"[{datetime.now():%H:%M:%S}] 灣岸 — 每日排程開始")

    tasks = [
        ("TWSE 日K",        twse_stock_day_all.delay),
        ("TPEx OTC 日K",    tpex_otc_daily.delay),
        ("Taifex 期貨",     lambda: taifex_futures.delay(lookback_years=1)),
        ("Margin TSE",      margin_tse.delay),
        ("Margin OTC",      margin_otc.delay),
        ("Valuation TSE",   valuation_tse.delay),
        ("Valuation OTC",   valuation_otc.delay),
    ]

    for name, fn in tasks:
        try:
            task = fn()
            print(f"  ✓ {name}: task_id={task.id}")
        except Exception as e:
            print(f"  ✗ {name}: {e}")

    print(f"[{datetime.now():%H:%M:%S}] 每日排程完成")


if __name__ == "__main__":
    dispatch_daily()
