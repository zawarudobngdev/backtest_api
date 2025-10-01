from app.core.strategies import PositionSizingMixin


def test_size_from_stop_zero_risk():
    class Dummy:
        def __init__(self):
            self.p = type('P', (), {'risk_pct': 0.01})()
            self.broker = type('B', (), {'getvalue': lambda self: 100000})()

    d = Dummy()
    size = PositionSizingMixin.size_from_stop(d, price=50, stop_price=50)
    assert size == 0
