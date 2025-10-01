import pandas as pd
from app.core import indicators
from app.db import models


class DummyDB:
    """Simula sessão SQLAlchemy mínima"""

    def __init__(self):
        self.symbols = [models.Symbol(id=1, ticker="TEST", name="Test")]
        self._merged = []
        self._committed = False

    def query(self, model):
        class Q:
            def __init__(self, symbols): self._symbols = symbols

            def all(self): return self._symbols

            def filter(self, cond): return self

            def first(self): return self._symbols[0]

        return Q(self.symbols)

    def merge(self, obj):
        self._merged.append(obj)

    def commit(self):
        self._committed = True

    def close(self): pass


def test_update_indicators(monkeypatch):
    # mock fetch_ohlcv com 30 candles
    df = pd.DataFrame({
        "date": pd.date_range("2021-01-01", periods=30, freq="D"),
        "open": range(30),
        "high": range(30),
        "low": range(30),
        "close": range(30),
        "volume": [100] * 30
    })
    monkeypatch.setattr(indicators, "fetch_ohlcv", lambda *args, **kwargs: df)
    db = DummyDB()
    indicators.update_indicators(db, "TEST")
    assert db._committed
    assert any(isinstance(x, models.Indicator) for x in db._merged)


def test_update_indicators_empty(monkeypatch):
    monkeypatch.setattr(indicators, "fetch_ohlcv", lambda *args, **kwargs: pd.DataFrame())
    db = DummyDB()
    indicators.update_indicators(db, "TEST")
    assert db._committed is False  # nada a commitar


def test_update_indicators_for_all(monkeypatch):
    db = DummyDB()
    called = {}
    monkeypatch.setattr(indicators, "SessionLocal", lambda: db)
    monkeypatch.setattr(indicators, "update_indicators", lambda db, ticker: called.setdefault("ok", True))
    indicators.update_indicators_for_all()
    assert called["ok"] is True
