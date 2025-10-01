import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline


def build_and_train(df: pd.DataFrame):
    df = df.copy()
    df['ret'] = df['close'].pct_change()
    df.dropna(inplace=True)
    X = df[['ret']].values[:-1]
    y = (df['ret'].shift(-1) > 0).astype(int).dropna().values
    pipe = Pipeline([('scaler', StandardScaler()), ('clf', LogisticRegression(max_iter=200))])
    pipe.fit(X, y)
    return pipe
