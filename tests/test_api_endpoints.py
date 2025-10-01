import app.api.backtests as backtests_module
from app.db import models as dbmodels


def fake_run(db_session_param, ticker, strategy_type, params, start_date, end_date, initial_cash, commission):
    bt = dbmodels.Backtest(ticker=ticker, start_date=None, end_date=None, strategy_type=strategy_type,
                           strategy_params_json=params, initial_cash=initial_cash, commission=commission,
                           status='finished')
    db_session_param.add(bt)
    db_session_param.commit()
    db_session_param.refresh(bt)
    m = dbmodels.Metric(backtest_id=bt.id, total_return=0.1, sharpe=1.0, max_drawdown=-0.05, win_rate=0.5)
    db_session_param.add(m)
    db_session_param.commit()
    return bt.id, {'total_return': 0.1}


def test_backtests_run_and_list_and_results(client, db_session, monkeypatch):
    monkeypatch.setattr(backtests_module, 'run_backtest_job', fake_run)
    payload = {
        'ticker': 'TEST',
        'start_date': '2021-01-01',
        'end_date': '2021-02-01',
        'strategy_type': 'sma_cross',
        'strategy_params': {'fast': 5, 'slow': 10},
        'initial_cash': 10000,
        'commission': 0.0
    }
    resp = client.post('/api/backtests/run', json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data['status'] == 'queued'
    b = db_session.query(dbmodels.Backtest).filter_by(ticker='TEST').first()
    assert b is not None
    resp2 = client.get('/api/backtests/')
    assert resp2.status_code == 200
    j = resp2.json()
    assert j['total'] >= 1
    resp3 = client.get(f'/api/backtests/{b.id}/results')
    assert resp3.status_code == 200
    jr = resp3.json()
    print(jr)
    assert jr['backtest_id'] == b.id
    assert 'metrics' in jr


def test_backtest_run_invalid_payload(client):
    resp = client.post('/api/backtests/run', json={'ticker': ''})
    assert resp.status_code == 422
