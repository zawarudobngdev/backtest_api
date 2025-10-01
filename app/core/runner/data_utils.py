import pandas as pd
from sqlalchemy.orm import Session
from app.db import models
from app.services.yfinance_service import fetch_ohlcv


def clean_and_validate_ohlcv(df: pd.DataFrame, min_required: int) -> pd.DataFrame:
    if df is None or df.empty:
        raise ValueError("No OHLCV data available")

    df = df.copy()

    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")
    elif not pd.api.types.is_datetime64_any_dtype(df.index):
        df.index = pd.to_datetime(df.index)

    df.index.name = "date"

    required_cols = ["open", "high", "low", "close", "volume"]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df = df.loc[~df["close"].isna()]
    df = df.sort_index().loc[~df.index.duplicated(keep="first")]

    if len(df) < min_required:
        raise ValueError(f"Not enough candles: {len(df)} rows available, need ≥ {min_required}.")

    return df


def estimate_min_required(params: dict) -> int:
    p = params or {}
    candidates = [
        int(p.get("fast", 0) or 0),
        int(p.get("slow", 0) or 0),
        int(p.get("atr_period", 0) or 0),
        int(p.get("lookback", 0) or 0),
        20,
    ]
    base = max(candidates)
    buffer = max(5, int(base * 0.2))
    return base + buffer


def load_price_dataframe(db: Session, ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
    symbol = db.query(models.Symbol).filter(ticker == models.Symbol.ticker).first()
    if not symbol:
        raise ValueError(f"Symbol {ticker} not found. Please seed symbols or fetch data.")

    q = db.query(models.Price).filter(models.Price.symbol_id == symbol.id)
    if start_date:
        q = q.filter(models.Price.date >= pd.to_datetime(start_date).date())
    if end_date:
        q = q.filter(models.Price.date <= pd.to_datetime(end_date).date())

    rows = q.order_by(models.Price.date).all()
    if not rows:
        return fetch_ohlcv(ticker, start_date, end_date)

    data = [{
        "date": r.date, "open": r.open, "high": r.high,
        "low": r.low, "close": r.close, "volume": r.volume
    } for r in rows]

    df = pd.DataFrame(data)
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date")
