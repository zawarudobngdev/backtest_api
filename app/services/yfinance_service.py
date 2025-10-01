import pandas as pd
import yfinance as yf


def fetch_ohlcv(ticker: str, start: str, end: str, interval: str = "1d") -> pd.DataFrame:
    df = yf.download(
        ticker,
        start=start,
        end=end,
        interval=interval,
        progress=False,
        auto_adjust=False,
        threads=True,
    )

    if df is None or df.empty:
        raise ValueError(f"No data returned for {ticker}")

    # Trata nomes de colunas com ou sem MultiIndex
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [col[0].lower() for col in df.columns]
    else:
        df.columns = [col.lower() for col in df.columns]

    # Garante que a coluna de data exista com nome 'date'
    df = df.reset_index()
    if "index" in df.columns:
        df.rename(columns={"index": "date"}, inplace=True)
    elif "Date" in df.columns:
        df.rename(columns={"Date": "date"}, inplace=True)

    expected = ["date", "open", "high", "low", "close", "volume"]
    missing = [c for c in expected if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns from yfinance result for {ticker}: {missing}")

    return df[expected].copy()