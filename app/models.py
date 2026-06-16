from datetime import datetime
from sqlalchemy import (
    Column, String, Float, BigInteger, Integer, Boolean,
    Date, DateTime, Text, ForeignKey,
    PrimaryKeyConstraint, Index, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import DOUBLE_PRECISION, BIGINT
from .database import Base


class Stock(Base):
    __tablename__ = "stocks"

    stock_id = Column(String(20), primary_key=True)
    name = Column(String(100), nullable=False)
    industry_id = Column(String(10))
    industry_name = Column(String(50))
    market = Column(String(10), nullable=False, default="TSE")  # TSE / OTC
    listing_date = Column(Date)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class StockDaily(Base):
    __tablename__ = "stock_daily"

    date = Column(Date, nullable=False)
    stock_id = Column(String(20), nullable=False)
    open = Column(DOUBLE_PRECISION)
    high = Column(DOUBLE_PRECISION)
    low = Column(DOUBLE_PRECISION)
    close = Column(DOUBLE_PRECISION)
    volume = Column(BIGINT)
    value = Column(DOUBLE_PRECISION)
    trade_count = Column(Integer)
    change = Column(DOUBLE_PRECISION)

    __table_args__ = (
        PrimaryKeyConstraint("date", "stock_id"),
    )


class IndexDaily(Base):
    __tablename__ = "index_daily"

    date = Column(Date, nullable=False)
    index_id = Column(String(20), nullable=False)
    open = Column(DOUBLE_PRECISION)
    high = Column(DOUBLE_PRECISION)
    low = Column(DOUBLE_PRECISION)
    close = Column(DOUBLE_PRECISION)

    __table_args__ = (
        PrimaryKeyConstraint("date", "index_id"),
    )


class FuturesMain(Base):
    __tablename__ = "futures_main"

    date = Column(Date, primary_key=True)
    contract = Column(String(10), nullable=False, default="TX")
    contract_month = Column(String(10))
    open = Column(DOUBLE_PRECISION)
    high = Column(DOUBLE_PRECISION)
    low = Column(DOUBLE_PRECISION)
    close = Column(DOUBLE_PRECISION)
    volume = Column(BIGINT)
    oi = Column(BIGINT)


class FuturesDaily(Base):
    __tablename__ = "futures_daily"

    date = Column(Date, nullable=False)
    contract = Column(String(10), nullable=False)
    contract_month = Column(String(10), nullable=False)
    session = Column(String(10), default="一般")
    open = Column(DOUBLE_PRECISION)
    high = Column(DOUBLE_PRECISION)
    low = Column(DOUBLE_PRECISION)
    close = Column(DOUBLE_PRECISION)
    settlement = Column(DOUBLE_PRECISION)
    volume = Column(BIGINT)
    oi = Column(BIGINT)

    __table_args__ = (
        PrimaryKeyConstraint("date", "contract", "contract_month", "session"),
    )


class InstitutionalInvestors(Base):
    __tablename__ = "institutional_investors"

    date = Column(Date, nullable=False)
    stock_id = Column(String(20), nullable=False)
    foreign_buy = Column(BIGINT)
    foreign_sell = Column(BIGINT)
    trust_buy = Column(BIGINT)
    trust_sell = Column(BIGINT)
    dealer_buy = Column(BIGINT)
    dealer_sell = Column(BIGINT)
    dealer_hedge_buy = Column(BIGINT)
    dealer_hedge_sell = Column(BIGINT)

    __table_args__ = (
        PrimaryKeyConstraint("date", "stock_id"),
    )


class MarginBalance(Base):
    __tablename__ = "margin_balance"

    date = Column(Date, nullable=False)
    stock_id = Column(String(20), nullable=False)
    margin_buy = Column(BIGINT)
    margin_sell = Column(BIGINT)
    margin_balance = Column(BIGINT)
    short_sell = Column(BIGINT)
    short_buy = Column(BIGINT)
    short_balance = Column(BIGINT)

    __table_args__ = (
        PrimaryKeyConstraint("date", "stock_id"),
    )


class MonthlyRevenue(Base):
    __tablename__ = "monthly_revenue"

    date = Column(String(7), nullable=False)  # YYYY-MM
    stock_id = Column(String(20), nullable=False)
    revenue = Column(BIGINT)
    revenue_prev = Column(BIGINT)
    revenue_mom = Column(DOUBLE_PRECISION)
    revenue_yoy = Column(DOUBLE_PRECISION)
    accumulated_revenue = Column(BIGINT)

    __table_args__ = (
        PrimaryKeyConstraint("date", "stock_id"),
    )


class ExDividend(Base):
    __tablename__ = "ex_dividend"

    stock_id = Column(String(20), nullable=False)
    year = Column(String(7), nullable=False)  # 股利年度
    ex_date = Column(Date)
    cash_dividend = Column(DOUBLE_PRECISION)
    stock_dividend = Column(DOUBLE_PRECISION)
    cash_reduction = Column(DOUBLE_PRECISION)

    __table_args__ = (
        PrimaryKeyConstraint("stock_id", "year"),
    )


class ValuationRatio(Base):
    __tablename__ = "valuation_ratios"

    date = Column(Date, nullable=False)
    stock_id = Column(String(20), nullable=False)
    pe_ratio = Column(DOUBLE_PRECISION)
    dividend_yield = Column(DOUBLE_PRECISION)
    pb_ratio = Column(DOUBLE_PRECISION)

    __table_args__ = (
        PrimaryKeyConstraint("date", "stock_id"),
    )


class OptionsPcr(Base):
    __tablename__ = "options_pcr"

    date = Column(Date, primary_key=True)
    put_volume = Column(BIGINT)
    call_volume = Column(BIGINT)
    volume_pcr = Column(DOUBLE_PRECISION)
    put_oi = Column(BIGINT)
    call_oi = Column(BIGINT)
    oi_pcr = Column(DOUBLE_PRECISION)


class ScraperLog(Base):
    __tablename__ = "scraper_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(50), nullable=False)
    table_name = Column(String(50), nullable=False)
    ref_date = Column(String(20))
    rows_count = Column(Integer, default=0)
    status = Column(String(20), nullable=False)
    error_msg = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
