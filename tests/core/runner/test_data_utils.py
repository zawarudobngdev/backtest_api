import pandas as pd
from app.core.runner.data_utils import clean_and_validate_ohlcv, estimate_min_required


def test_clean_and_validate_valid_df():
    df = pd.DataFrame({
        "date": pd.date_range("2021-01-01", periods=10),
        "open": range(10),
        "high": range(10),
        "low": range(10),
        "close": range(10),
        "volume": range(10)
    })
    result = clean_and_validate_ohlcv(df, min_required=5)
    assert not result.empty
    assert "close" in result.columns


def test_estimate_min_required():
    params = {"fast": 5, "slow": 15}
    assert estimate_min_required(params) >= 15
