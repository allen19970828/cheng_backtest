"""
SQLite → PostgreSQL 搬遷腳本
用法: python migrate_sqlite2pg.py <sqlite_db_path>
需要先設定 DATABASE_URL env var
"""
import sys, os
import sqlite3
from datetime import datetime

from sqlalchemy import text
from app.database import engine, SessionLocal, init_db
from app.config import DATABASE_URL

# SQLite → PostgreSQL 型別轉換
TABLE_MAP = {
    "stocks": {
        "columns": ["stock_id", "name", "industry_id", "industry_name", "market", "listing_date", "is_active"],
        "insert_sql": """
            INSERT INTO stocks (stock_id, name, industry_id, industry_name, market, listing_date, is_active)
            VALUES (:stock_id, :name, :industry_id, :industry_name, :market, :listing_date, :is_active)
            ON CONFLICT (stock_id) DO UPDATE SET
                name=EXCLUDED.name, industry_id=EXCLUDED.industry_id,
                industry_name=EXCLUDED.industry_name, market=EXCLUDED.market,
                listing_date=EXCLUDED.listing_date, is_active=EXCLUDED.is_active
        """,
    },
    "stock_daily": {
        "columns": ["date", "stock_id", "open", "high", "low", "close", "volume", "value", "trade_count", "change"],
        "insert_sql": """
            INSERT INTO stock_daily (date, stock_id, open, high, low, close, volume, value, trade_count, change)
            VALUES (:date, :stock_id, :open, :high, :low, :close, :volume, :value, :trade_count, :change)
            ON CONFLICT (date, stock_id) DO NOTHING
        """,
    },
    "index_daily": {
        "columns": ["date", "index_id", "open", "high", "low", "close"],
        "insert_sql": """
            INSERT INTO index_daily (date, index_id, open, high, low, close)
            VALUES (:date, :index_id, :open, :high, :low, :close)
            ON CONFLICT (date, index_id) DO NOTHING
        """,
    },
    "futures_main": {
        "columns": ["date", "contract", "contract_month", "open", "high", "low", "close", "volume", "oi"],
        "insert_sql": """
            INSERT INTO futures_main (date, contract, contract_month, open, high, low, close, volume, oi)
            VALUES (:date, :contract, :contract_month, :open, :high, :low, :close, :volume, :oi)
            ON CONFLICT (date) DO NOTHING
        """,
    },
    "futures_daily": {
        "columns": ["date", "contract", "contract_month", "session", "open", "high", "low", "close", "settlement", "volume", "oi"],
        "insert_sql": """
            INSERT INTO futures_daily (date, contract, contract_month, session, open, high, low, close, settlement, volume, oi)
            VALUES (:date, :contract, :contract_month, :session, :open, :high, :low, :close, :settlement, :volume, :oi)
            ON CONFLICT (date, contract, contract_month, session) DO NOTHING
        """,
    },
}


def migrate():
    if len(sys.argv) < 2:
        print("用法: python migrate_sqlite2pg.py <sqlite_db_path>")
        sys.exit(1)

    sqlite_path = sys.argv[1]
    print(f"來源: SQLite {sqlite_path}")
    print(f"目標: PostgreSQL {DATABASE_URL}")

    # Init PostgreSQL tables
    init_db()
    print("✅ PostgreSQL 表格已建立")

    # Connect SQLite
    src = sqlite3.connect(sqlite_path)
    src.row_factory = sqlite3.Row

    # Connect PostgreSQL
    pg = SessionLocal()

    for table, cfg in TABLE_MAP.items():
        cols = cfg["columns"]
        print(f"\n搬遷 {table}...")

        # Count
        src_rows = src.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  SQLite: {src_rows} 筆")

        # Batch insert
        batch_size = 5000
        offset = 0
        total = 0
        while True:
            rows = src.execute(
                f"SELECT {', '.join(cols)} FROM {table} ORDER BY {cols[0]} LIMIT {batch_size} OFFSET {offset}"
            ).fetchall()
            if not rows:
                break

            for row in rows:
                d = dict(row)
                # Clean up date fields
                for k, v in d.items():
                    if isinstance(v, str) and v == "":
                        d[k] = None
                pg.execute(text(cfg["insert_sql"]), d)

            pg.commit()
            total += len(rows)
            offset += batch_size
            print(f"  → {total}/{src_rows}", end="\r")

        print(f"\n  ✅ {table}: {total} 筆")

    pg.close()
    src.close()
    print("\n🎉 搬遷完成!")


if __name__ == "__main__":
    migrate()
