from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.indicators import update_indicators

router = APIRouter()


@router.post('/update')
def update_indicator(ticker: str, db: Session = Depends(get_db)):
    try:
        update_indicators(db, ticker)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Failed to update indicators: {e}')
    return {'status': 'ok', 'ticker': ticker}
