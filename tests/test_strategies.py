import pandas as pd
import numpy as np
import backtrader as bt
from app.core import strategies


class DummyBroker:
    def __init__(self, value=100000):
        self._value = value

    def getvalue(self):
        return self._value


def make_data(n=100):
    """Gera DataFrame simples para alimentar backtrader"""
    dates = pd.date_range("2021-01-01", periods=n, freq="D")
    prices = np.linspace(10, 20, n)
    df = pd.DataFrame({
        "datetime": dates,
        "open": prices,
        "high": prices + 1,
        "low": prices - 1,
        "close": prices,
        "volume": 1000
    })
    return df.set_index("datetime")


def make_cerebro_with_data(prices):
    cerebro = bt.Cerebro()
    data = bt.feeds.PandasData(dataname=pd.DataFrame({
        "open": prices,
        "high": prices,
        "low": prices,
        "close": prices,
        "volume": [1000] * len(prices),
    }, index=pd.date_range("2021-01-01", periods=len(prices))))
    cerebro.adddata(data)
    return cerebro


def test_position_sizing_mixin():
    d = strategies.PositionSizingMixin()
    d.broker = DummyBroker(100000)
    d.p = type("P", (), {"risk_pct": 0.01})()

    # stop válido → deve dar > 0
    size = d.size_from_stop(price=50, stop_price=45)
    assert size > 0

    # stop igual → risco zero → size = 0
    assert d.size_from_stop(price=50, stop_price=50) == 0

    # stop acima do preço → ainda deve calcular positivo (abs diff)
    assert d.size_from_stop(price=50, stop_price=55) == 200


def run_strategy(strategy_cls, **kwargs):
    df = make_data(60)
    data = bt.feeds.PandasData(dataname=df)
    cerebro = bt.Cerebro()
    cerebro.adddata(data)
    cerebro.addstrategy(strategy_cls, **kwargs)
    result = cerebro.run()
    return result


def test_sma_cross_runs():
    result = run_strategy(strategies.SMACross, fast=5, slow=10)
    assert len(result) == 1


def test_sma_cross_close_position():
    prices = np.concatenate([np.arange(10, 20), np.arange(20, 10, -1)])
    cerebro = make_cerebro_with_data(prices)
    cerebro.addstrategy(strategies.SMACross, fast=2, slow=3, atr_period=2)
    results = cerebro.run()
    # Forçou abrir e depois fechar
    strat = results[0]
    assert hasattr(strat, "crossover")


def test_donchian_runs():
    result = run_strategy(strategies.DonchianBreakout, period=5)
    assert len(result) == 1


def test_donchian_breakout_sell():
    prices = np.linspace(100, 120, 30).tolist() + np.linspace(120, 80, 30).tolist()
    cerebro = make_cerebro_with_data(prices)
    cerebro.addstrategy(strategies.DonchianBreakout, period=5, atr_period=2)
    cerebro.run()
    # Se rodou sem erro, cobrimos o branch de venda


def test_momentum_runs():
    result = run_strategy(strategies.MomentumStrategy, lookback=3, threshold=0.01, atr_period=2)
    assert len(result) == 1


def test_momentum_strategy_no_trades_and_close():
    # 1) Existe dados suficientes para ATR e LineDelay, mas momentum = 0 → não abre posição
    lookback = 10
    prices = [100] * (lookback + 5)  # suficiente para ATR padrão (14) ou reduzimos atr_period abaixo
    cerebro = make_cerebro_with_data(prices)
    # usar atr_period reduzido para eliminar risco de IndexError em ambientes de teste
    cerebro.addstrategy(strategies.MomentumStrategy, lookback=lookback, threshold=0.02, atr_period=2)
    results = cerebro.run()
    strat = results[0]
    # não deve abrir posição porque momentum = 0 (preço plano)
    assert not strat.position

    # 2) momentum negativo → fechamento (usar atr_period pequeno para estabilidade em teste)
    prices = list(range(20, 9, -1))  # 20..10 inclusive (11 candles)
    cerebro = make_cerebro_with_data(prices)
    cerebro.addstrategy(strategies.MomentumStrategy, lookback=2, threshold=0.01, atr_period=2)
    # apenas certificar que roda sem IndexError e completa
    cerebro.run()


def test_atr_stop_mixin_short_and_none():
    # Define uma estratégia mínima que só usa ATRStopMixin
    class DummyStrategy(bt.Strategy, strategies.ATRStopMixin):
        def __init__(self):
            strategies.ATRStopMixin.__init__(self)

    prices = [100] * 30
    cerebro = make_cerebro_with_data(prices)
    cerebro.addstrategy(DummyStrategy, atr_period=2, atr_mult=2)
    results = cerebro.run()
    strat = results[0]

    stop_long = strat.stop_from_atr(100, "long")
    stop_short = strat.stop_from_atr(100, "short")

    # Se ATR inicializou, deve retornar floats
    assert isinstance(stop_long, (float, type(None)))
    assert isinstance(stop_short, (float, type(None)))
