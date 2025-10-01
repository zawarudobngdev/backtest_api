# Backtest API – Trading Algorítmico

API REST para backtests de estratégias de trading em ações, com execução assíncrona, persistência de resultados e endpoints para consulta de métricas, trades e posições diárias.

## Funcionalidades

- Execução de **backtests** com o framework [Backtrader](https://www.backtrader.com/).
- Suporte a múltiplas estratégias (ex.: `sma_cross`, `bollinger_breakout`, etc.).
- **Banco de dados** (PostgreSQL) com migrações via Alembic.
- **Seed mínimo** de tickers para facilitar o start.
- API com endpoints:
  - `POST /api/backtests/run` – executa um novo backtest.
  - `GET /api/backtests/` - recupera todos os backtests.
  - `GET /api/backtests/{backtest_id}/results` – recupera resultados e métricas.
  - `POST /api/data/indicator/update` - atualiza indicators.
- **Testes automáticos** com cobertura (pytest + coverage).
- **Visualização**: notebook com gráficos de preço + sinais de compra/venda, curva de equity, distribuição de retornos e drawdown.

---

## 1. Requisitos

- Docker e Docker Compose (recomendado).
- Ou Python 3.11+ com `pip` e PostgreSQL (opcional, se não usar Docker).

---

## 2. Instalação e Execução

### Via Docker (recomendado)

```bash
git clone https://github.com/zawarudobngdev/backtest_api.git
cd backtest-api
docker-compose build --no-cache
docker-compose up
```

API estará disponível em: **http://localhost:8000/docs**

### Ambiente local (opcional)

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/Mac
# .venv\Scripts\activate    # Windows
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

---

## 3. Banco de Dados e Seed

A aplicação usa Alembic para migrações.

Rodar migrações:

```bash
docker-compose exec app alembic upgrade head
```

Rodar seed mínimo (ex.: cadastro de tickers básicos):

```bash
docker-compose exec app python -m scripts.seed_minimo
```

O script insere tickers como `PETR4.SA` e `VALE3.SA` para testes iniciais.

---

## 4. Uso da API
Coleção de requisições para Postman/Thunder Client disponível em  `/collections/backtest_api_collection.json`.

### Exemplo de Payload (POST /api/backtests/run)

```json
{
  "ticker": "PETR4.SA",
  "start_date": "2021-01-01",
  "end_date": "2024-12-31",
  "strategy_type": "sma_cross",
  "strategy_params": {
    "fast": 50,
    "slow": 200
  },
  "initial_cash": 100000,
  "commission": 0.001,
  "timeframe": "1d"
}
```

### Exemplo de Resposta (GET /api/backtests/{id})

```json
{
  "backtest_id": 1,
  "backtest": {
    "ticker": "PETR4.SA",
    "start_date": "2021-01-01",
    "end_date": "2021-12-31",
    "strategy_type": "sma_cross",
    "status": "finished"
  },
  "metrics": {
    "total_return": 0.15,
    "win_rate": 0.42,
    "sharpe": 1.1,
    "max_drawdown": 0.10,
    "avg_trade_return": 0.02
  },
  "trades": [
    {
      "entry_date": "2021-02-10",
      "exit_date": "2021-03-05",
      "entry_price": 22.5,
      "exit_price": 25.0
    }
  ],
  "daily_positions": [
    {
      "date": "2021-02-11",
      "equity": 102500.0,
      "cash": 100000.0,
      "drawdown": 0.0
    }
  ]
}
```

> **Nota:** Se a estratégia não gerar trades no período escolhido, métricas dependentes de operações podem retornar `null` ou `0.0` e a lista de trades estará vazia.
> Isso é esperado e indica que a estratégia não encontrou sinais de entrada.

---

## 5. Testes e Cobertura

Rodar os testes:

```bash
docker-compose exec app pytest --maxfail=1 -q
```

Rodar com relatório de cobertura (gera HTML em `htmlcov`):

```bash
docker-compose exec app pytest --cov=app --cov-report=html
```

Abra `htmlcov/index.html` no navegador para visualizar.

---

## 6. Visualização

Na pasta `notebooks/` há o notebook que gera:

- Gráfico de preço com sinais de compra/venda.
- Curva de equity.
- Distribuição de retornos.
- Drawdown ao longo do tempo.

Execute com:

```bash
docker-compose exec app jupyter notebook --ip 0.0.0.0 --port 8888 --no-browser --allow-root
```

Ou localmente:

```bash
jupyter notebook notebooks/visualization_example.ipynb
```

---

## 7. Estrutura do Projeto

```
backtest-api/
├─ app/
│   ├─ api/                 # Endpoints FastAPI
│   ├─ core/                # Lógica de backtest, estratégias, serviços
│   ├─ db/                  # Models, Base, Migrations
│   └─ main.py              # Ponto de entrada FastAPI
│
├─ tests/                   # Testes pytest
├─ notebooks/               # Notebook de visualização
├─ collections/             # Coleção Postman/Thunder Client
├─ scripts/seed_minimo.py   # Seed de tickers
├─ alembic/                 # Migrações
└─ docker-compose.yml
```

---

## 8. Observações Importantes

- A API busca dados no Yahoo Finance. Se não houver preços locais, o backtest tentará baixar online.
- Certifique-se de rodar o seed para que o ticker exista no banco antes de iniciar um backtest.
- Métricas podem retornar `null` se não houver operações ou se os dados não permitirem cálculo (ex.: Sharpe com apenas um dia).

---
