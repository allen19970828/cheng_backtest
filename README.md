<p align="center">
  <img src="https://img.shields.io/badge/灣岸-cheng_backtest-0055a4?style=for-the-badge">
</p>

# 灣岸 — 台股資料庫暨排程爬蟲系統

灣岸（Wangan）是一個全自動化的台股資料收集平台，涵蓋上市/上櫃股票日K、三大法人買賣超、融資融券餘額、期貨主力合約、除權息、每月營收、本益比/殖利率/淨值比等資料。

## 架構

```
Zeabur Project
├── Managed PostgreSQL     ← 主力資料庫
├── Managed Redis          ← Celery 任務佇列
├── api (Web Service)      ← FastAPI 查詢端點
├── worker (Web Service)   ← Celery Worker (爬蟲)
└── cron (Cron Job)        ← 每日 10:30 UTC 派發任務
```

## 資料表

| 表名 | 說明 | 更新頻率 | 資料源 |
|---|---|---|---|
| `stocks` | 股票基本資料 (TSE+OTC) | 每日 | TWSE/TPEx |
| `stock_daily` | 股票日K | 每日 | TWSE/TPEx/FinMind |
| `index_daily` | 大盤指數 | 每日 | TWSE |
| `futures_main` | 期貨主力合約 | 每日 | Taifex |
| `futures_daily` | 期貨各契約 | 每日 | Taifex |
| `institutional_investors` | 三大法人買賣超 | 一次性補齊後每日增量 | FinMind |
| `margin_balance` | 融資融券餘額 | 每日 | TWSE/TPEx |
| `monthly_revenue` | 每月營收 | 每月 | TWSE/TPEx |
| `ex_dividend` | 除權息行事曆 | 不定期 | TWSE/TPEx |
| `valuation_ratios` | 本益比/殖利率/淨值比 | 每日 | TWSE/TPEx |
| `options_pcr` | 選擇權 Put/Call 比 | — | Taifex |
| `scraper_log` | 爬蟲執行記錄 | 自動 | — |

## 排程

| 時間 (UTC) | 任務 | 說明 |
|---|---|---|
| 每天 10:30 | 7 個每日爬蟲 | TWSE/TPEx 日K、融資融券、本益比、期貨 |
| 週日 10:30 | 月營收 (每月第一週) | TWSE/TPEx 月營收 |
| API 觸發 | OTC 歷史補遺 | FinMind OTC 全歷史 (~10h) |
| API 觸發 | 法人全歷史 | FinMind 三大法人全歷史 (~12h) |

## 環境變數

| 變數 | 說明 | 必要 |
|---|---|---|
| `DATABASE_URL` | PostgreSQL 連線字串 | ✅ |
| `REDIS_URL` | Redis 連線字串 | ✅ |
| `FINMIND_TOKEN` | FinMind API Token (https://finmindtrade.com) | ✅ |
| `CACHE_DIR` | 暫存目錄 (預設 `./cache`) | ❌ |

## 本地開發

```bash
# 環境變數
cp .env.example .env
# 編輯 .env 填入 FINMIND_TOKEN

# 啟動全部服務
docker compose up -d

# 初始化資料庫
docker compose exec api python -m app.cli init

# 查看 API
open http://localhost:8080/health

# 查看 Celery 日誌
docker compose logs -f worker
```

## API 端點

| 方法 | 路徑 | 說明 |
|---|---|---|
| GET | `/health` | 健康檢查 |
| GET | `/api/v1/stock/{id}/daily` | 股票日K |
| GET | `/api/v1/index/{id}/daily` | 指數日K |
| GET | `/api/v1/futures/main` | 期貨主力合約 |
| GET | `/api/v1/stocks` | 股票清單 |
| GET | `/api/v1/summary` | 資料庫概覽 |
| POST | `/admin/batch/start/otc` | 啟動 OTC 歷史下載 |
| POST | `/admin/batch/start/institutional` | 啟動法人全歷史下載 |
| GET | `/admin/batch/status/{task_id}` | 批次進度查詢 |
| POST | `/admin/batch/stop/{task_id}` | 中止批次任務 |

## CLI

```bash
python -m app.cli init          # 初始化資料庫表格
python -m app.cli cron          # 執行每日排程
python -m app.cli api           # 啟動 API server (開發模式)
python -m app.cli otc-batch     # 啟動 OTC 背景下載
python -m app.cli inst-batch    # 啟動法人背景下載
```

## 資料搬遷

從舊版 SQLite (`dawson_backtest/stock.db`) 搬遷到 PostgreSQL：

```bash
export DATABASE_URL=postgresql://...
python migrate_sqlite2pg.py /path/to/stock.db
```

## Zeabur 部署

1. GitHub 連結專案
2. 建立 Managed PostgreSQL + Redis
3. 建立 3 個 Service：
   - **api**: Web Service, port 8080, Dockerfile.api
   - **worker**: Web Service (no port), Dockerfile.worker
   - **cron**: Cron Job, `0 10 * * *`, Dockerfile.cron
4. 設定環境變數
5. 初始化 DB: `python -m app.cli init`
6. 搬遷舊資料 (選用): `python migrate_sqlite2pg.py stock.db`

## License

MIT
