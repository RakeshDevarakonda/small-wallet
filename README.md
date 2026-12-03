# Small Wallet API

A small FastAPI wallet service. Balances are stored as integer paise and all transfers are atomic in SQLite.

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Run tests with `pytest`.

Endpoints: `POST /accounts`, `POST /accounts/{id}/deposit`, `GET /accounts/{id}/balance`, and `POST /transfers`.

Given more time, I would add idempotency keys and a concurrent-transfer integration test.
