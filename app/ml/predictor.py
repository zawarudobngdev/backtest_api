import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
import numpy as np

class DirectionPredictor:
    def __init__(self):
        self.model = Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression())
        ])

    def fit(self, df: pd.DataFrame):
        df['return'] = df['Close'].pct_change()
        df.dropna(inplace=True)
        X = df[['return']].values
        y = (df['return'].shift(-1) > 0).astype(int).iloc[:-1]
        self.model.fit(X[:-1], y)

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        df['return'] = df['Close'].pct_change()
        df.dropna(inplace=True)
        X = df[['return']].values
        return self.model.predict(X)
