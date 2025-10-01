from app.db.session import SessionLocal
from app.db.models import Symbol


def seed_symbols():
    session = SessionLocal()
    try:
        symbols = [
            # Ajuste ou amplie a lista conforme necessário
            {"ticker": "PETR4.SA", "name": "Petrobras PN", "exchange": "B3", "currency": "BRL"},
            {"ticker": "VALE3.SA", "name": "Vale ON", "exchange": "B3", "currency": "BRL"},
        ]
        for s in symbols:
            if not session.query(Symbol).filter_by(ticker=s["ticker"]).first():
                session.add(Symbol(**s))
        session.commit()
        print("Seed executado com sucesso.")
    finally:
        session.close()


if __name__ == "__main__":
    seed_symbols()
