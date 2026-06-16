import os

# Database
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://cheng:cheng@localhost:5432/cheng_backtest",
)

# Redis / Celery
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", REDIS_URL)
CELERY_RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", REDIS_URL)

# FinMind
FINMIND_BASE = "https://api.finmindtrade.com/api/v4"
FINMIND_TOKEN = os.environ.get("FINMIND_TOKEN") or ""
FINMIND_RATE_LIMIT = 7.0

# TWSE OpenAPI
TWSE_STOCK_LIST = "https://openapi.twse.com.tw/v1/opendata/t187ap03_L"
TWSE_DAILY_ALL = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
TWSE_DAILY = "https://www.twse.com.tw/exchangeReport/STOCK_DAY"
TWSE_INDEX = "https://www.twse.com.tw/indicesReport/MI_5MINS_HIST"
TWSE_MARGIN = "https://openapi.twse.com.tw/v1/exchangeReport/MI_MARGN"
TWSE_VALUATION = "https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_d"
TWSE_VALUATION_ALL = "https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_ALL"
TWSE_MONTHLY_REVENUE = "https://openapi.twse.com.tw/v1/opendata/t187ap05_L"
TWSE_EX_DIVIDEND = "https://openapi.twse.com.tw/v1/exchangeReport/TWT48U_ALL"

# TPEx OpenAPI
TPEX_BASE = "https://www.tpex.org.tw/openapi/v1"
TPEX_DAILY = "https://www.tpex.org.tw/web/stock/aftertrading/daily_close_quotes/stk_quote_result.php"
TPEX_MARGIN = f"{TPEX_BASE}/tpex_mainboard_margin_balance"
TPEX_VALUATION = f"{TPEX_BASE}/tpex_mainboard_peratio_analysis"
TPEX_REVENUE = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O"
TPEX_EX_DIVIDEND = f"{TPEX_BASE}/tpex_exright_prepost"
TPEX_STOCK_INFO = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O"

# Taifex
TAIFEX_DAILY = "https://www.taifex.com.tw/cht/3/futDataDown"

# Misc
CACHE_DIR = os.environ.get("CACHE_DIR") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache"
)
os.makedirs(CACHE_DIR, exist_ok=True)
