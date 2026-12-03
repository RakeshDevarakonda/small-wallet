from contextlib import closing
from pathlib import Path
from sqlite3 import Connection, IntegrityError, connect
from typing import Generator
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

DB_PATH = Path(__file__).resolve().parent.parent / "wallet.db"
app = FastAPI(title="Small Wallet API", version="1.0.0")


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "small-wallet-api", "status": "ok", "docs": "/docs"}


@app.get("/json/version")
def json_version() -> dict[str, str]:
    """Return basic metadata for browser probes that request this conventional URL."""
    return {"Browser": "small-wallet-api", "Version": "1.0.0", "webSocketDebuggerUrl": ""}


def connection() -> Generator[Connection, None, None]:
    db = connect(DB_PATH, timeout=10, isolation_level=None)
    db.row_factory = __import__("sqlite3").Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    with closing(connect(DB_PATH)) as db:
        db.execute("PRAGMA journal_mode = WAL")
        db.execute("CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY, balance_paise INTEGER NOT NULL CHECK(balance_paise >= 0))")
        db.commit()


@app.on_event("startup")
def startup() -> None:
    init_db()


class AccountResponse(BaseModel):
    id: UUID
    balance_paise: int


class MoneyRequest(BaseModel):
    amount_paise: int = Field(gt=0)


class TransferRequest(BaseModel):
    from_account_id: UUID
    to_account_id: UUID
    amount_paise: int = Field(gt=0)


def account_or_404(db: Connection, account_id: UUID):
    row = db.execute("SELECT id, balance_paise FROM accounts WHERE id = ?", (str(account_id),)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="account not found")
    return row


@app.post("/accounts", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
def create_account(db: Connection = Depends(connection)) -> AccountResponse:
    account_id = uuid4()
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT INTO accounts(id, balance_paise) VALUES (?, 0)", (str(account_id),))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return AccountResponse(id=account_id, balance_paise=0)


@app.get("/accounts/{account_id}/balance", response_model=AccountResponse)
def get_balance(account_id: UUID, db: Connection = Depends(connection)) -> AccountResponse:
    row = account_or_404(db, account_id)
    return AccountResponse(id=UUID(row["id"]), balance_paise=row["balance_paise"])


@app.post("/accounts/{account_id}/deposit", response_model=AccountResponse)
def deposit(account_id: UUID, request: MoneyRequest, db: Connection = Depends(connection)) -> AccountResponse:
    account_or_404(db, account_id)
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE accounts SET balance_paise = balance_paise + ? WHERE id = ?", (request.amount_paise, str(account_id)))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return get_balance(account_id, db)


@app.post("/transfers", response_model=dict)
def transfer(request: TransferRequest, db: Connection = Depends(connection)):
    if request.from_account_id == request.to_account_id:
        raise HTTPException(status_code=400, detail="source and destination must differ")
    try:
        db.execute("BEGIN IMMEDIATE")
        source = account_or_404(db, request.from_account_id)
        account_or_404(db, request.to_account_id)
        if source["balance_paise"] < request.amount_paise:
            db.rollback()
            raise HTTPException(status_code=409, detail="insufficient funds")
        db.execute("UPDATE accounts SET balance_paise = balance_paise - ? WHERE id = ?", (request.amount_paise, str(request.from_account_id)))
        db.execute("UPDATE accounts SET balance_paise = balance_paise + ? WHERE id = ?", (request.amount_paise, str(request.to_account_id)))
        db.commit()
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise
    return {"from_account_id": request.from_account_id, "to_account_id": request.to_account_id, "amount_paise": request.amount_paise}
