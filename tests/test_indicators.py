import pandas as pd
from app.core import indicators


class DummyDB:
    def __init__(self):
        self.symbols = {}
        self.indicators = []
        self.committed = False

    def query(self, model):
        class Q:
            def __init__(self, outer):
                self.outer = outer
                self._model = model

            def filter(self, cond):
                # intercepta filtro por ticker
                if model.__name__ == "Symbol":
                    ticker_value = str(cond.right.value) if hasattr(cond, "right") else None
                    self._filtered = [
                        s for s in self.outer.symbols.values()
                        if not ticker_value or s.ticker == ticker_value
                    ]
                else:
                    self._filtered = []
                return self

            def first(self):
                return self._filtered[0] if self._filtered else None

            def all(self):
                return list(self.outer.symbols.values())

        return Q(self)

    def execute(self, stmt):
        self.indicators.append(stmt)
        return stmt

    def commit(self):
        self.committed = True

    def close(self):
        pass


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

    db.symbols["TEST"] = type("Symbol", (), {"id": 1, "ticker": "TEST"})()

    indicators.update_indicators(db, "TEST")

    assert db.committed is True
    assert len(db.indicators) > 0


def test_update_indicators_empty(monkeypatch):
    # Mock fetch_ohlcv para retornar DF vazio
    monkeypatch.setattr(indicators, "fetch_ohlcv", lambda *a, **k: pd.DataFrame())

    db = DummyDB()
    indicators.update_indicators(db, "TEST")

    # Não deve ter commit nem inserts
    assert db.committed is False
    assert len(db.indicators) == 0


def test_update_indicators_for_all(monkeypatch):
    df = pd.DataFrame({
        "date": pd.date_range("2021-01-01", periods=25, freq="D"),
        "open": range(25),
        "high": range(25),
        "low": range(25),
        "close": range(25),
        "volume": [100] * 25
    })
    monkeypatch.setattr(indicators, "fetch_ohlcv", lambda *a, **k: df)

    # Dummy DB com dois símbolos
    db = DummyDB()
    db.symbols = {
        "T1": type("Symbol", (), {"id": 1, "ticker": "T1"})(),
        "T2": type("Symbol", (), {"id": 2, "ticker": "T2"})(),
    }

    # monkeypatch SessionLocal para retornar DummyDB
    monkeypatch.setattr(indicators, "SessionLocal", lambda: db)

    indicators.update_indicators_for_all()

    assert db.committed is True
    assert len(db.indicators) > 0
