import pandas as pd
from datetime import datetime
from sqlalchemy.orm import Session
import logging

from app.db import models
from app.core.strategies import STRATEGY_MAP
from app.services.yfinance_service import fetch_ohlcv
from .data_utils import load_price_dataframe, clean_and_validate_ohlcv, estimate_min_required
from .engine import BacktestEngine

logger = logging.getLogger("backtest")


def run_backtest_job(db: Session, ticker: str, strategy_type: str, params: dict,
                     start_date: str, end_date: str, initial_cash=100000, commission=0.0):
    if strategy_type not in STRATEGY_MAP:
        raise ValueError(f"Unknown strategy_type {strategy_type}")

    params = params or {}
    min_required = estimate_min_required(params)

    try:
        df = load_price_dataframe(db, ticker, start_date, end_date)
    except Exception:
        df = fetch_ohlcv(ticker, start_date, end_date)

    df = clean_and_validate_ohlcv(df, min_required)

    engine = BacktestEngine(STRATEGY_MAP[strategy_type], params, initial_cash, commission)
    cerebro, metrics, trades, equity_curve = engine.run_with_dataframe(df)

    # --- persistência ---
    bt = models.Backtest(
        ticker=ticker,
        start_date=pd.to_datetime(start_date).date() if start_date else None,
        end_date=pd.to_datetime(end_date).date() if end_date else None,
        strategy_type=strategy_type,
        strategy_params_json=params,
        initial_cash=initial_cash,
        commission=commission,
        status="finished",
        created_at=datetime.now(),
    )
    db.add(bt)
    db.commit()
    db.refresh(bt)

    db.add(models.Metric(
        backtest_id=bt.id,
        total_return=metrics.get("total_return"),
        sharpe=metrics.get("sharpe"),
        max_drawdown=metrics.get("max_drawdown"),
        win_rate=metrics.get("win_rate"),
    ))
    db.commit()

    for t in trades:
        db.add(models.Trade(backtest_id=bt.id, **t))
    db.commit()

    max_equity = None
    for e in sorted(equity_curve, key=lambda x: pd.to_datetime(x.get("date"))):
        edate = e.get("date")
        if isinstance(edate, (datetime, pd.Timestamp)):
            edate = edate.date()
        eq_val = e.get("equity") or 0.0
        cash_val = e.get("cash") or 0.0
        max_equity = max(max_equity or eq_val, eq_val)
        drawdown = float((eq_val - max_equity) / max_equity * 100.0) if max_equity else None
        db.add(models.DailyPosition(backtest_id=bt.id,
                                    date=edate,
                                    position_size=None,
                                    cash=cash_val,
                                    equity=eq_val,
                                    drawdown=drawdown))
    db.commit()

    return bt.id, metrics
