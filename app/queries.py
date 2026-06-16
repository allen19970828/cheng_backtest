"""查詢 Helper"""
from datetime import date as date_type
from sqlalchemy import text
from .database import get_session


def get_stock_daily(stock_id, start_date=None, end_date=None):
    session = get_session()
    q = "SELECT * FROM stock_daily WHERE stock_id=:sid"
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
    return rows


def get_futures_main(contract="TX", start_date=None, end_date=None):
    session = get_session()
    q = "SELECT * FROM futures_main WHERE contract=:c"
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
    return rows


def get_index_daily(index_id="TAIEX", start_date=None, end_date=None):
    session = get_session()
    q = "SELECT * FROM index_daily WHERE index_id=:iid"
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
    return rows


def get_institutional(stock_id, start_date=None, end_date=None):
    session = get_session()
    q = "SELECT * FROM institutional_investors WHERE stock_id=:sid"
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
    return rows


def get_margin_balance(stock_id, start_date=None, end_date=None):
    session = get_session()
    q = "SELECT * FROM margin_balance WHERE stock_id=:sid"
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
    return rows
