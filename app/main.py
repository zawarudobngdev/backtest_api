from fastapi import FastAPI
from app.api import backtests, indicators
from app.core.logging_config import configure_logging
from app.core.scheduler import start_scheduler

configure_logging()
app = FastAPI(title='Backtest API')
app.include_router(backtests.router, prefix='/api/backtests')
app.include_router(indicators.router, prefix='/api/data/indicators')

start_scheduler()


@app.get('/health')
def health():
    return {'status': 'ok'}
