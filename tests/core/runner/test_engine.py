import pandas as pd
import backtrader as bt
from app.core.runner.engine import BacktestEngine


class DummyStrategy(bt.Strategy):
    def next(self): pass


def test_engine_runs_with_dataframe():
    df = pd.DataFrame({
        "date": pd.date_range("2021-01-01", periods=30),
        "open": range(30),
        "high": range(30),
        "low": range(30),
        "close": range(30),
        "volume": range(30),
    })
    engine = BacktestEngine(DummyStrategy)
    cerebro, metrics, trades, equity = engine.run_with_dataframe(df)
    assert isinstance(metrics, dict)
    assert isinstance(trades, list)
    assert isinstance(equity, list)
