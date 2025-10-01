from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
import logging

from app.schemas.backtest import BacktestRequest
from app.db.session import get_db
from app.core.runner.job import run_backtest_job
from app.db import models

logger = logging.getLogger("backtest")
router = APIRouter()


@router.post("/run")
async def run_backtest(req: BacktestRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    payload = req.model_dump()
    ticker = payload.get("ticker")
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker inválido")

    def job():
        try:
            run_backtest_job(
                db,
                ticker,
                payload["strategy_type"],
                payload.get("strategy_params") or {},
                payload["start_date"],
                payload["end_date"],
                payload.get("initial_cash", 100000),
                payload.get("commission", 0.0),
            )
        except ValueError as e:
            logger.warning(f"Backtest inválido: {e}")
        except Exception:
            logger.exception("Erro inesperado no backtest")

    background_tasks.add_task(job)
    return {"status": "queued"}


@router.get("/")
def list_backtests(page: int = Query(1, ge=1), size: int = Query(20, le=200),
                   ticker: Optional[str] = None, strategy_type: Optional[str] = None,
                   db: Session = Depends(get_db)):
    q = db.query(models.Backtest)
    if ticker:
        q = q.filter(models.Backtest.ticker == ticker)
    if strategy_type:
        q = q.filter(models.Backtest.strategy_type == strategy_type)

    total = q.count()
    items = q.order_by(models.Backtest.created_at.desc()).offset((page - 1) * size).limit(size).all()

    return {
        "total": total,
        "page": page,
        "size": size,
        "items": [{"id": b.id, "ticker": b.ticker, "strategy_type": b.strategy_type,
                   "created_at": b.created_at.isoformat() if b.created_at else None, "status": b.status}
                  for b in items]
    }


@router.get("/{backtest_id}/results")
def get_results(backtest_id: int, db: Session = Depends(get_db)):
    bt = db.query(models.Backtest).filter_by(id=backtest_id).first()
    if not bt:
        raise HTTPException(status_code=404, detail="Backtest not found")

    metrics = db.query(models.Metric).filter_by(backtest_id=backtest_id).first()
    trades = db.query(models.Trade).filter_by(backtest_id=backtest_id).all()
    positions = db.query(models.DailyPosition).filter_by(backtest_id=backtest_id).all()

    return {
        'backtest_id': backtest_id,
        'backtest': {
            'ticker': bt.ticker,
            'start_date': bt.start_date.isoformat() if bt.start_date else None,
            'end_date': bt.end_date.isoformat() if bt.end_date else None, 'strategy_type': bt.strategy_type,
            'status': bt.status
        },
        'metrics': {k: v for k, v in metrics.__dict__.items() if not k.startswith('_')} if metrics else {},
        'trades': [
            {
                'date': t.date.isoformat() if t.date else None,
                'side': t.side,
                'price': t.price,
                'pnl': t.pnl
            } for t in trades
        ],
        'daily_positions': [
            {
                'date': p.date.isoformat() if p.date else None,
                'equity': p.equity,
                'cash': p.cash,
                'drawdown': p.drawdown
            } for p in positions
        ]
    }
