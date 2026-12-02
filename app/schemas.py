from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class TransactionInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    description: str = Field(min_length=2, max_length=100)
    category: str = Field(min_length=2, max_length=40)
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    spent_on: date


class TransactionOut(BaseModel):
    id: int
    description: str
    category: str
    amount: float
    spent_on: date


class CategoryTotal(BaseModel):
    category: str
    total: float


class MonthlySummary(BaseModel):
    month: str
    total: float
    transaction_count: int
    categories: list[CategoryTotal]
