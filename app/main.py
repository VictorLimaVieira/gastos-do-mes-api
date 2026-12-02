from contextlib import asynccontextmanager
from datetime import date
import sqlite3
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status

from app.database import get_connection, initialize_database
from app.schemas import CategoryTotal, MonthlySummary, TransactionInput, TransactionOut


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Gastos do Mês API",
    description="Registro de despesas e resumo mensal usando SQLite.",
    version="1.0.0",
    lifespan=lifespan,
)


def to_transaction(row: sqlite3.Row) -> TransactionOut:
    return TransactionOut(
        id=row["id"],
        description=row["description"],
        category=row["category"],
        amount=row["amount_cents"] / 100,
        spent_on=date.fromisoformat(row["spent_on"]),
    )


def month_range(month: str) -> tuple[str, str]:
    year, number = (int(part) for part in month.split("-"))
    if not 1 <= year <= 9999 or (year == 9999 and number == 12):
        raise HTTPException(status_code=422, detail="Mês fora do intervalo permitido.")
    start = date(year, number, 1)
    if number == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, number + 1, 1)
    return start.isoformat(), end.isoformat()


def as_cents(amount) -> int:
    return int(amount * 100)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/transactions",
    response_model=TransactionOut,
    status_code=status.HTTP_201_CREATED,
)
def create_transaction(
    payload: TransactionInput,
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
) -> TransactionOut:
    cursor = connection.execute(
        """
        INSERT INTO transactions (description, category, amount_cents, spent_on)
        VALUES (?, ?, ?, ?)
        """,
        (
            payload.description,
            payload.category,
            as_cents(payload.amount),
            payload.spent_on.isoformat(),
        ),
    )
    connection.commit()
    row = connection.execute(
        "SELECT * FROM transactions WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    return to_transaction(row)


@app.get("/transactions", response_model=list[TransactionOut])
def list_transactions(
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
    month: str | None = Query(
        default=None,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
        description="Mês no formato AAAA-MM.",
    ),
    category: str | None = Query(default=None, min_length=1, max_length=40),
) -> list[TransactionOut]:
    clauses: list[str] = []
    parameters: list[object] = []

    if month:
        start, end = month_range(month)
        clauses.append("spent_on >= ? AND spent_on < ?")
        parameters.extend((start, end))

    if category:
        clauses.append("category = ?")
        parameters.append(category.strip())

    where_clause = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = connection.execute(
        f"""
        SELECT * FROM transactions
        {where_clause}
        ORDER BY spent_on DESC, id DESC
        """,
        parameters,
    ).fetchall()
    return [to_transaction(row) for row in rows]


@app.get("/transactions/{transaction_id}", response_model=TransactionOut)
def get_transaction(
    transaction_id: int,
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
) -> TransactionOut:
    row = connection.execute(
        "SELECT * FROM transactions WHERE id = ?", (transaction_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Despesa não encontrada.")
    return to_transaction(row)


@app.put("/transactions/{transaction_id}", response_model=TransactionOut)
def update_transaction(
    transaction_id: int,
    payload: TransactionInput,
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
) -> TransactionOut:
    cursor = connection.execute(
        """
        UPDATE transactions
        SET description = ?, category = ?, amount_cents = ?, spent_on = ?
        WHERE id = ?
        """,
        (
            payload.description,
            payload.category,
            as_cents(payload.amount),
            payload.spent_on.isoformat(),
            transaction_id,
        ),
    )
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Despesa não encontrada.")
    connection.commit()
    row = connection.execute(
        "SELECT * FROM transactions WHERE id = ?", (transaction_id,)
    ).fetchone()
    return to_transaction(row)


@app.delete("/transactions/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: int,
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
) -> Response:
    cursor = connection.execute(
        "DELETE FROM transactions WHERE id = ?", (transaction_id,)
    )
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Despesa não encontrada.")
    connection.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/summary", response_model=MonthlySummary)
def get_monthly_summary(
    connection: Annotated[sqlite3.Connection, Depends(get_connection)],
    month: str = Query(
        ...,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
        description="Mês no formato AAAA-MM.",
    ),
) -> MonthlySummary:
    start, end = month_range(month)
    totals = connection.execute(
        """
        SELECT category, SUM(amount_cents) AS total_cents
        FROM transactions
        WHERE spent_on >= ? AND spent_on < ?
        GROUP BY category
        ORDER BY total_cents DESC, category COLLATE NOCASE
        """,
        (start, end),
    ).fetchall()

    total_cents = sum(row["total_cents"] for row in totals)
    transaction_count = connection.execute(
        "SELECT COUNT(*) FROM transactions WHERE spent_on >= ? AND spent_on < ?",
        (start, end),
    ).fetchone()[0]
    return MonthlySummary(
        month=month,
        total=total_cents / 100,
        transaction_count=transaction_count,
        categories=[
            CategoryTotal(category=row["category"], total=row["total_cents"] / 100)
            for row in totals
        ],
    )
