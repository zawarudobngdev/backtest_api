import pandas as pd
import yfinance as yf
import pytest
from app.services import yfinance_service


def make_df():
    dates = pd.date_range('2021-01-01', periods=5)
    df = pd.DataFrame({
        'Open': [1, 2, 3, 4, 5],
        'High': [1, 2, 3, 4, 5],
        'Low': [1, 2, 3, 4, 5],
        'Close': [1, 2, 3, 4, 5],
        'Adj Close': [1, 2, 3, 4, 5],
        'Volume': [100, 100, 100, 100, 100]
    }, index=dates)
    return df


def test_fetch_ohlcv_flatten(monkeypatch):
    monkeypatch.setattr(yf, 'download', lambda *args, **kwargs: make_df())
    df = yfinance_service.fetch_ohlcv('AAA', '2021-01-01', '2021-01-05')
    assert list(df.columns) == ['date', 'open', 'high', 'low', 'close', 'volume']
    assert len(df) == 5


def test_fetch_ohlcv_no_data(monkeypatch):
    monkeypatch.setattr(yf, 'download', lambda *args, **kwargs: pd.DataFrame())
    with pytest.raises(ValueError):
        yfinance_service.fetch_ohlcv('AAA', '2021-01-01', '2021-01-05')
