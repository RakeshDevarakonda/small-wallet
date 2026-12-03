# Small Wallet API

A small wallet service built with FastAPI and SQLite. It models accounts with balances in integer paise and supports deposits and atomic transfers between accounts.

## Features

- Create accounts with a zero balance
- Deposit positive amounts in paise
- Read the current balance
- Transfer money between two different accounts
- Reject transfers that would make an account balance negative
- Persist data in SQLite (`wallet.db`)
- Use explicit SQLite transactions for account creation, deposits, and transfers
- Interactive API documentation at `/docs`

## Requirements

- Python 3.10 or newer

## Installation

From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run the API

```powershell
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`.

Open `http://127.0.0.1:8000/docs` for Swagger UI.

## Run tests

```powershell
python -m pytest -q
```

The test suite covers service probes, successful transfers, and transfers refused for insufficient funds.

## API reference

### `GET /`

Returns a service health response.

### `POST /accounts`

Creates an account.

Example response:

```json
{
  "id": "8c5f9c3b-7f77-4d29-95a0-9abf8b4e2a17",
  "balance_paise": 0
}
```

### `GET /accounts/{account_id}/balance`

Returns the account ID and current balance. Unknown accounts return `404`.

### `POST /accounts/{account_id}/deposit`

Deposits money into an account.

Request body:

```json
{
  "amount_paise": 1000
}
```

Amounts must be greater than zero.

### `POST /transfers`

Transfers money atomically from one account to another.

Request body:

```json
{
  "from_account_id": "source-account-uuid",
  "to_account_id": "destination-account-uuid",
  "amount_paise": 400
}
```

An insufficient-funds transfer returns `409 Conflict` and leaves both balances unchanged. Invalid amounts are rejected with `422`; unknown accounts return `404`.

### `GET /json/version`

Returns basic metadata for browser probes that request this conventional URL.

## Example workflow

With the API running, create two accounts and use their returned IDs in subsequent requests:

```powershell
$base = "http://127.0.0.1:8000"
$source = (Invoke-RestMethod -Method Post -Uri "$base/accounts").id
$destination = (Invoke-RestMethod -Method Post -Uri "$base/accounts").id

Invoke-RestMethod -Method Post `
  -Uri "$base/accounts/$source/deposit" `
  -ContentType "application/json" `
  -Body '{"amount_paise":1000}'

Invoke-RestMethod -Method Post `
  -Uri "$base/transfers" `
  -ContentType "application/json" `
  -Body (@{from_account_id=$source; to_account_id=$destination; amount_paise=400} | ConvertTo-Json)
```

## Design notes

Balances are integers rather than floating-point values, avoiding rounding errors when representing paise. Mutating operations use SQLite `BEGIN IMMEDIATE`, followed by `COMMIT` on success or `ROLLBACK` on failure. This prevents a transfer from partially applying.

## Future improvements

- Add idempotency keys for safely retrying transfer requests
- Add a concurrent-transfer integration test
- Add authentication and authorization
- Add migration tooling for schema evolution
