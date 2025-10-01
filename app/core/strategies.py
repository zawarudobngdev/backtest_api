import backtrader as bt


class PositionSizingMixin:
    params = (("risk_pct", 0.01),)

    def size_from_stop(self, price, stop_price):
        risk_per_share = abs(price - stop_price)
        if risk_per_share <= 0:
            return 0
        equity = self.broker.getvalue()
        max_loss = equity * self.p.risk_pct
        size = int(max_loss / risk_per_share)
        return size


class ATRStopMixin:
    params = (("atr_period", 14), ("atr_mult", 3),)

    def __init__(self):
        self.atr = bt.ind.ATR(self.data, period=self.p.atr_period)

    def stop_from_atr(self, price, direction='long'):
        atr = self.atr[0]
        if atr is None:
            return None
        if direction == 'long':
            return price - self.p.atr_mult * atr
        else:
            return price + self.p.atr_mult * atr


class SMACross(bt.Strategy, PositionSizingMixin, ATRStopMixin):
    params = (("fast", 50), ("slow", 200), ("risk_pct", 0.01), ("atr_period", 4), ("atr_mult", 3),)

    def __init__(self):
        PositionSizingMixin.__init__(self)
        ATRStopMixin.__init__(self)
        self.sma_fast = bt.ind.SMA(self.data.close, period=self.p.fast)
        self.sma_slow = bt.ind.SMA(self.data.close, period=self.p.slow)
        self.crossover = bt.ind.CrossOver(self.sma_fast, self.sma_slow)
        self.order = None

    def next(self):
        if not self.position and self.crossover > 0:
            price = self.data.close[0]
            stop = self.stop_from_atr(price, 'long')
            size = self.size_from_stop(price, stop) if stop else 0
            if size > 0:
                self.buy(size=size)
                if stop:
                    self.sell(exectype=bt.Order.Stop, price=stop)
        elif self.position and self.crossover < 0:
            self.close()


class DonchianBreakout(bt.Strategy, PositionSizingMixin, ATRStopMixin):
    params = (("period", 20), ("risk_pct", 0.01), ("atr_period", 14), ("atr_mult", 3),)

    def __init__(self):
        PositionSizingMixin.__init__(self)
        ATRStopMixin.__init__(self)
        self.highest = bt.ind.Highest(self.data.high, period=self.p.period)
        self.lowest = bt.ind.Lowest(self.data.low, period=self.p.period)

    def next(self):
        price = self.data.close[0]
        if not self.position and price > self.highest[-1]:
            stop = self.stop_from_atr(price, 'long')
            size = self.size_from_stop(price, stop) if stop else 0
            if size > 0:
                self.buy(size=size)
                if stop:
                    self.sell(exectype=bt.Order.Stop, price=stop)
        elif self.position and price < self.lowest[-1]:
            self.close()


class MomentumStrategy(bt.Strategy, PositionSizingMixin, ATRStopMixin):
    params = (("lookback", 10), ("threshold", 0.02), ("risk_pct", 0.01), ("atr_period", 14), ("atr_mult", 3),)

    def __init__(self):
        PositionSizingMixin.__init__(self)
        ATRStopMixin.__init__(self)
        self.ret = (self.data.close / self.data.close(-self.p.lookback)) - 1

    def next(self):
        price = self.data.close[0]
        momentum = (price / self.data.close[-self.p.lookback]) - 1 if len(self.data) > self.p.lookback else 0
        if not self.position and momentum > self.p.threshold:
            stop = self.stop_from_atr(price, 'long')
            size = self.size_from_stop(price, stop) if stop else 0
            if size > 0:
                self.buy(size=size)
                if stop:
                    self.sell(exectype=bt.Order.Stop, price=stop)
        elif self.position and momentum < 0:
            self.close()


STRATEGY_MAP = {
    'sma_cross': SMACross,
    'donchian': DonchianBreakout,
    'momentum': MomentumStrategy,
}
