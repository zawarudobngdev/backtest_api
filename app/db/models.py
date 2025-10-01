from sqlalchemy import Column, Integer, String, DateTime, Float, JSON, ForeignKey, UniqueConstraint, Date
from sqlalchemy.sql import func
from .base import Base


class Symbol(Base):
    __tablename__ = 'symbols'
    id = Column(Integer, primary_key=True)
    ticker = Column(String, unique=True, nullable=False)
    name = Column(String)
    exchange = Column(String)
    currency = Column(String)
    created_at = Column(DateTime, server_default=func.now())


class Price(Base):
    __tablename__ = 'prices'
    id = Column(Integer, primary_key=True)
    symbol_id = Column(Integer, ForeignKey('symbols.id'))
    date = Column(Date)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)
    __table_args__ = (UniqueConstraint('symbol_id', 'date', name='_symbol_date_uc'),)


class Indicator(Base):
    __tablename__ = 'indicators'
    id = Column(Integer, primary_key=True)
    symbol_id = Column(Integer, ForeignKey('symbols.id'))
    date = Column(Date)
    name = Column(String)
    value = Column(Float)
    params_hash = Column(String)
    __table_args__ = (UniqueConstraint('symbol_id', 'date', 'name', 'params_hash', name='_ind_uc'),)


class Backtest(Base):
    __tablename__ = 'backtests'
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, server_default=func.now())
    ticker = Column(String, nullable=False)
    start_date = Column(Date)
    end_date = Column(Date)
    strategy_type = Column(String)
    strategy_params_json = Column(JSON)
    initial_cash = Column(Float)
    commission = Column(Float)
    status = Column(String, default='queued')


class Trade(Base):
    __tablename__ = 'trades'
    id = Column(Integer, primary_key=True)
    backtest_id = Column(Integer, ForeignKey('backtests.id'))
    date = Column(Date)
    side = Column(String)
    price = Column(Float)
    size = Column(Float)
    commission = Column(Float)
    pnl = Column(Float)


class DailyPosition(Base):
    __tablename__ = 'daily_positions'
    id = Column(Integer, primary_key=True)
    backtest_id = Column(Integer, ForeignKey('backtests.id'))
    date = Column(Date)
    position_size = Column(Float)
    cash = Column(Float)
    equity = Column(Float)
    drawdown = Column(Float)


class Metric(Base):
    __tablename__ = 'metrics'
    id = Column(Integer, primary_key=True)
    backtest_id = Column(Integer, ForeignKey('backtests.id'))
    total_return = Column(Float)
    sharpe = Column(Float)
    max_drawdown = Column(Float)
    win_rate = Column(Float)
    avg_trade_return = Column(Float)


class JobRun(Base):
    __tablename__ = 'job_runs'
    id = Column(Integer, primary_key=True)
    job_name = Column(String)
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    status = Column(String)
    message = Column(String)
