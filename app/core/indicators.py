from app.services.yfinance_service import fetch_ohlcv
from app.db.session import SessionLocal
from app.db import models
import pandas as pd


def update_indicators_for_all():
    db = SessionLocal()
    try:
        symbols = db.query(models.Symbol).all()
        for s in symbols:
            update_indicators(db, s.ticker)
    finally:
        db.close()


def update_indicators(db, ticker: str):
    df = fetch_ohlcv(ticker, None, None)
    if df is None or df.empty:
        return
    df['sma20'] = df['close'].rolling(20).mean()
    symbol = db.query(models.Symbol).filter(models.Symbol.ticker == ticker).first()
    sid = symbol.id if symbol else 1
    for _, row in df.iterrows():
        ind = models.Indicator(symbol_id=sid, date=row['date'].date() if hasattr(row['date'], 'date') else row['date'],
                               name='sma20', value=(row['sma20']) if not pd.isna(row['sma20']) else None,
                               params_hash='sma20')
        db.merge(ind)
    db.commit()
