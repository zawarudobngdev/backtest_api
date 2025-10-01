import pandas as pd
import numpy as np
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db import models
from app.db.base import Base
from app.core.runner.job import run_backtest_job


def make_price_df():
    dates = pd.date_range("2021-01-01", periods=60, freq="D")

    # Cria tendência de queda e depois forte alta, gerando cruzamento
    down = np.linspace(30, 10, 30)  # 30→10
    up = np.linspace(10, 40, 30)  # 10→40
    prices = np.concatenate([down, up])

    return pd.DataFrame({
        "date": dates,
        "open": prices,
        "high": prices * 1.01,
        "low": prices * 0.99,
        "close": prices,
        "volume": 1000
    })


@pytest.fixture()
def sqlite_session(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    url = f"sqlite:///{db_file}"
    engine = create_engine(url)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    sym = models.Symbol(ticker='TEST', name='Test Symbol')
    session.add(sym)
    session.commit()
    session.refresh(sym)
    df = make_price_df()
    for _, row in df.iterrows():
        price = models.Price(symbol_id=sym.id, date=row['date'].date(), open=row['open'], high=row['high'],
                             low=row['low'], close=row['close'], volume=row['volume'])
        session.add(price)
    session.commit()
    yield session
    session.close()
    engine.dispose()


def test_run_backtest_job_persists_results(sqlite_session, monkeypatch):
    monkeypatch.setattr('app.core.runner.job.fetch_ohlcv',
                        lambda *args, **kwargs: make_price_df())

    backtest_id, metrics = run_backtest_job(
        sqlite_session,
        ticker='TEST',
        strategy_type='sma_cross',
        params={'fast': 5, 'slow': 10},
        start_date='2021-01-01',
        end_date='2021-03-01',
        initial_cash=10000,
        commission=0.0
    )

    # Verifica que Backtest e Metric foram criados
    bt = sqlite_session.query(models.Backtest).get(backtest_id)
    assert bt is not None
    metric = sqlite_session.query(models.Metric).filter_by(backtest_id=backtest_id).first()
    assert metric is not None
    assert metric.total_return is not None or metric.sharpe is not None

    # Trades e posições podem ou não existir
    trades = sqlite_session.query(models.Trade).filter_by(backtest_id=backtest_id).all()
    positions = sqlite_session.query(models.DailyPosition).filter_by(backtest_id=backtest_id).all()

    # Se existirem, devem referenciar o backtest correto
    for t in trades:
        assert t.backtest_id == backtest_id
    for p in positions:
        assert p.backtest_id == backtest_id
