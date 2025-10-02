import logging
import pandas as pd
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.services.yfinance_service import fetch_ohlcv
from app.db.session import SessionLocal
from app.db import models

logger = logging.getLogger("indicators")


def calc_sma(df: pd.DataFrame, period: int):
    return df["close"].rolling(period).mean()


INDICATOR_FUNCTIONS = {
    "sma20": lambda df: calc_sma(df, 20),
    "sma50": lambda df: calc_sma(df, 50),
}


def update_indicators_for_all():
    """Recalcula indicadores para todos os tickers no banco."""
    db = SessionLocal()
    try:
        symbols = db.query(models.Symbol).all()
        for s in symbols:
            logger.info("Updating indicators for %s", s.ticker)
            update_indicators(db, s.ticker)
    finally:
        db.close()


def update_indicators(db: Session, ticker: str):
    """Recalcula e persiste indicadores para um ticker específico."""
    df = fetch_ohlcv(ticker, None, None)
    if df is None or df.empty:
        logger.warning("No data for %s, skipping indicators", ticker)
        return

    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")
    else:
        df.index = pd.to_datetime(df.index)

    for name, func in INDICATOR_FUNCTIONS.items():
        try:
            df[name] = func(df)
        except Exception as e:
            logger.exception("Failed to compute %s for %s: %s", name, ticker, e)

    symbol = db.query(models.Symbol).filter(models.Symbol.ticker == ticker).first()
    if not symbol:
        logger.error("Symbol %s not found in DB", ticker)
        return
    sid = symbol.id

    for date, row in df.iterrows():
        for name in INDICATOR_FUNCTIONS.keys():
            value = row.get(name)
            stmt = insert(models.Indicator).values(
                symbol_id=sid,
                date=date.date(),
                name=name,
                value=None if pd.isna(value) else float(value),
                params_hash=name,
            ).on_conflict_do_update(
                constraint="_ind_uc",
                set_={"value": None if pd.isna(value) else float(value)}
            )
            db.execute(stmt)

    db.commit()
    logger.info("Indicators updated for %s", ticker)
