import backtrader as bt
import pandas as pd
from .recording import RecordingStrategy


class BacktestEngine:
    def __init__(self, strategy_cls, strategy_params=None,
                 initial_cash: float = 100000, commission: float = 0.0):
        self.strategy_cls = strategy_cls
        self.strategy_params = strategy_params or {}
        self.initial_cash = initial_cash
        self.commission = commission

    def _make_wrapped_strategy(self):
        parent_cls = self.strategy_cls

        class Wrapped(RecordingStrategy, parent_cls):
            def __init__(self, **kwargs):
                RecordingStrategy.__init__(self)
                parent_cls.__init__(self, **kwargs)

        return Wrapped

    def run_with_dataframe(self, df: pd.DataFrame):
        cerebro = bt.Cerebro()
        cerebro.broker.setcash(self.initial_cash)
        if self.commission:
            cerebro.broker.setcommission(commission=self.commission)

        df2 = df.copy()
        if "date" in df2.columns:
            df2["date"] = pd.to_datetime(df2["date"])
            df2 = df2.set_index("date")
        elif not pd.api.types.is_datetime64_any_dtype(df2.index):
            df2.index = pd.to_datetime(df2.index)

        data = bt.feeds.PandasData(dataname=df2)
        cerebro.adddata(data)

        WrappedStrategy = self._make_wrapped_strategy()
        cerebro.addstrategy(WrappedStrategy, **self.strategy_params)

        cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe")
        cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")
        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="tradeanalyzer")
        cerebro.addanalyzer(bt.analyzers.Returns, _name="returns")

        results = cerebro.run()
        strat = results[0]

        metrics = self._collect_metrics(strat)
        return cerebro, metrics, strat.trades, strat.equity_curve

    def _collect_metrics(self, strat):
        def safe_get(analyzer, key=None):
            try:
                a = analyzer.get_analysis()
                if key is None:
                    return a
                if isinstance(a, dict):
                    return a.get(key)
                return getattr(a, key, None)
            except Exception:
                return None

        sharpe_val = safe_get(strat.analyzers.sharpe, "sharperatio")

        dd = safe_get(strat.analyzers.drawdown)
        max_dd = dd.get("max", {}).get("drawdown") if isinstance(dd, dict) else getattr(getattr(dd, "max", None),
                                                                                        "drawdown", None)

        returns_a = safe_get(strat.analyzers.returns)
        total_return = returns_a.get("rtot") if isinstance(returns_a, dict) else getattr(returns_a, "rtot", None)

        ta = safe_get(strat.analyzers.tradeanalyzer) or {}
        closed = ta.get("total", {}).get("closed", 0) if isinstance(ta, dict) else 0
        wins = ta.get("won", {}).get("total", 0) if isinstance(ta, dict) else 0
        win_rate = (wins / closed) if closed else None

        return {
            "sharpe": sharpe_val,
            "max_drawdown": max_dd,
            "total_return": total_return,
            "win_rate": win_rate
        }
