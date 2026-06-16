"""FastAPI Server — 查詢 + 管理端點"""
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Query, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from .database import get_session
from .tasks.celery_app import celery_app
from .tasks.batch import finmind_otc_history, finmind_institutional_all

app = FastAPI(title="灣岸 — 台股資料庫 API", version="1.0.0")


# ── 查詢端點 ──────────────────────────────────────────

class StockDailyRow(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int

class IndexDailyRow(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float

class FuturesMainRow(BaseModel):
    date: str
    contract: str
    contract_month: Optional[str] = None
    open: float
    high: float
    low: float
    close: float
    volume: int
    oi: int

class StockInfo(BaseModel):
    stock_id: str
    name: str
    industry: Optional[str] = None
    market: str


@app.get("/health")
def health():
    return {"status": "ok", "time": datetime.now().isoformat()}


@app.get("/api/v1/stock/{stock_id}/daily", response_model=list[StockDailyRow])
def stock_daily(
    stock_id: str,
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
):
    session = get_session()
    q = "SELECT date, open, high, low, close, volume FROM stock_daily WHERE stock_id=:sid"
    params = {"sid": stock_id}
    if start_date:
        q += " AND date >= :start"
        params["start"] = start_date
    if end_date:
        q += " AND date <= :end"
        params["end"] = end_date
    q += " ORDER BY date"
    rows = session.execute(text(q), params).mappings().all()
    session.close()
    if not rows:
        raise HTTPException(404, f"No data for stock {stock_id}")
    return rows


@app.get("/api/v1/index/{index_id}/daily", response_model=list[IndexDailyRow])
def index_daily(
    index_id: str = "TAIEX",
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
):
    session = get_session()
    q = "SELECT date, open, high, low, close FROM index_daily WHERE index_id=:iid"
    params = {"iid": index_id}
    if start_date:
        q += " AND date >= :start"
        params["start"] = start_date
    if end_date:
        q += " AND date <= :end"
        params["end"] = end_date
    q += " ORDER BY date"
    rows = session.execute(text(q), params).mappings().all()
    session.close()
    if not rows:
        raise HTTPException(404, f"No data for index {index_id}")
    return rows


@app.get("/api/v1/futures/main", response_model=list[FuturesMainRow])
def futures_main(
    contract: str = Query("TX"),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
):
    session = get_session()
    q = "SELECT date, contract, contract_month, open, high, low, close, volume, oi FROM futures_main WHERE contract=:c"
    params = {"c": contract}
    if start_date:
        q += " AND date >= :start"
        params["start"] = start_date
    if end_date:
        q += " AND date <= :end"
        params["end"] = end_date
    q += " ORDER BY date"
    rows = session.execute(text(q), params).mappings().all()
    session.close()
    if not rows:
        raise HTTPException(404, f"No futures main data for {contract}")
    return rows


@app.get("/api/v1/stocks", response_model=list[StockInfo])
def stocks(market: Optional[str] = Query(None), industry: Optional[str] = Query(None)):
    session = get_session()
    q = "SELECT stock_id, name, industry_name AS industry, market FROM stocks WHERE is_active=true"
    params = {}
    if market:
        q += " AND market=:market"
        params["market"] = market
    if industry:
        q += " AND industry_name=:industry"
        params["industry"] = industry
    q += " ORDER BY stock_id"
    rows = session.execute(text(q), params).mappings().all()
    session.close()
    return rows


@app.get("/api/v1/summary")
def summary():
    session = get_session()
    cur = session.execute(text("SELECT COUNT(*) FROM stocks")); stocks = cur.scalar()
    cur = session.execute(text("SELECT COUNT(*) FROM stock_daily")); sdaily = cur.scalar()
    cur = session.execute(text("SELECT COALESCE(MIN(date)::text,'') || ' ~ ' || COALESCE(MAX(date)::text,'') FROM stock_daily")); srange = cur.scalar()
    cur = session.execute(text("SELECT COUNT(*) FROM index_daily")); idx = cur.scalar()
    cur = session.execute(text("SELECT COUNT(*) FROM futures_main")); fmain = cur.scalar()
    cur = session.execute(text("SELECT COUNT(*) FROM futures_daily")); fdaily = cur.scalar()
    cur = session.execute(text("SELECT COUNT(*) FROM margin_balance")); mg = cur.scalar()
    cur = session.execute(text("SELECT COUNT(*) FROM institutional_investors")); inst = cur.scalar()
    cur = session.execute(text("SELECT COUNT(*) FROM valuation_ratios")); val = cur.scalar()
    session.close()
    return dict(
        stocks=stocks, stock_daily=sdaily, index_daily=idx,
        futures_main=fmain, futures_daily=fdaily,
        margin_balance=mg, institutional_investors=inst,
        valuation_ratios=val, stock_daily_range=srange,
    )


# ── 管理端點 (批次下載) ─────────────────────────────

class BatchAction(BaseModel):
    task_id: str
    message: str

class BatchStatus(BaseModel):
    task_id: str
    state: str
    progress: dict = {}


@app.post("/admin/batch/start/otc", response_model=BatchAction)
def start_otc_batch():
    task = finmind_otc_history.delay()
    return BatchAction(task_id=task.id, message="OTC 歷史下載已啟動")


@app.post("/admin/batch/start/institutional", response_model=BatchAction)
def start_institutional_batch():
    task = finmind_institutional_all.delay()
    return BatchAction(task_id=task.id, message="三大法人全歷史下載已啟動")


@app.get("/admin/batch/status/{task_id}", response_model=BatchStatus)
def batch_status(task_id: str):
    result = celery_app.AsyncResult(task_id)
    info = result.info or {}
    return BatchStatus(
        task_id=task_id,
        state=result.state,
        progress=info if isinstance(info, dict) else {"detail": str(info)},
    )


@app.post("/admin/batch/stop/{task_id}")
def batch_stop(task_id: str):
    celery_app.control.revoke(task_id, terminate=True)
    return {"message": f"Task {task_id} 已中止"}
