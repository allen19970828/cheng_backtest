from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from .config import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_size=5, max_overflow=10)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_session():
    return SessionLocal()


def init_db():
    """Create all tables (idempotent)."""
    from .models import (  # noqa: import all models
        Stock,
        StockDaily,
        IndexDaily,
        FuturesMain,
        FuturesDaily,
        InstitutionalInvestors,
        MarginBalance,
        MonthlyRevenue,
        ExDividend,
        ValuationRatio,
        OptionsPcr,
        ScraperLog,
    )

    Base.metadata.create_all(bind=engine)
