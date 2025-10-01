import pandas as pd
from unittest.mock import MagicMock
from app.core.runner.job import run_backtest_job


def test_run_backtest_job_runs(monkeypatch):
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = MagicMock(id=1)

    def fake_refresh(obj):
        if hasattr(obj, "id"):
            obj.id = 123

    db.refresh.side_effect = fake_refresh

    df = pd.DataFrame({
        "date": pd.date_range("2021-01-01", periods=50),
        "open": range(50),
        "high": range(50),
        "low": range(50),
        "close": range(50),
        "volume": range(50),
    })

    monkeypatch.setattr("app.core.runner.job.load_price_dataframe", lambda *args, **kwargs: df)

    bt_id, metrics = run_backtest_job(
        db,
        ticker="PETR4.SA",
        strategy_type="sma_cross",
        params={"fast": 5, "slow": 10},
        start_date="2021-01-01",
        end_date="2021-02-28"
    )

    assert isinstance(bt_id, int)
    assert bt_id == 123
    assert "total_return" in metrics
