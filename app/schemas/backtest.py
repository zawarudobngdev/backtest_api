from pydantic import BaseModel
from typing import Optional, Dict


class BacktestRequest(BaseModel):
    ticker: str
    start_date: str
    end_date: str
    strategy_type: str
    strategy_params: Optional[Dict] = None
    initial_cash: Optional[float] = 100000
    commission: Optional[float] = 0.0
    timeframe: Optional[str] = '1d'
