import backtrader as bt
from datetime import datetime
from typing import List, Dict, Any


class RecordingStrategy(bt.Strategy):
    """Mixin para registrar trades e curva de equity."""

    def __init__(self):
        self._trades: List[Dict[str, Any]] = []
        self._equity: List[Dict[str, Any]] = []

    def notify_trade(self, trade):
        if not getattr(trade, "isclosed", False):
            return

        try:
            dt = getattr(self.data.datetime, "date", lambda _: datetime.now().date())(0)
            if isinstance(dt, datetime):
                dt = dt.date()
        except Exception:
            dt = datetime.now().date()

        size = getattr(trade, "size", None)
        price = getattr(trade, "price", None)
        pnl = getattr(trade, "pnl", None)
        commission = getattr(trade, "commission", None)
        side = "BUY" if (size and size > 0) else "SELL"

        self._trades.append({
            "date": dt,
            "side": side,
            "price": price,
            "size": size,
            "commission": commission,
            "pnl": pnl
        })

    def next(self):
        try:
            dt = getattr(self.data.datetime, "date", lambda _: datetime.now().date())(0)
            if isinstance(dt, datetime):
                dt = dt.date()
        except Exception:
            dt = datetime.now().date()

        self._equity.append({
            "date": dt,
            "equity": float(self.broker.getvalue()),
            "cash": float(self.broker.getcash())
        })

    @property
    def trades(self):
        return self._trades

    @property
    def equity_curve(self):
        return self._equity
