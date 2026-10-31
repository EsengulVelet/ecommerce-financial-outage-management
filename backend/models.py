"""Validated Stage 1 wire format. Browser amounts are checked against this catalog."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

PRICES = {"headphones": 249900, "lamp": 159900, "speaker": 129900, "keyboard": 189900}
Money = Annotated[int, Field(strict=True, ge=0, le=100_000_000)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)


class Item(Contract):
    product_id: Literal["headphones", "lamp", "speaker", "keyboard"]
    quantity: Annotated[int, Field(strict=True, ge=1, le=10)]
    unit_price_minor: Money


class PaymentError(Contract):
    code: str = Field(pattern=r"^[A-Z][A-Z0-9_]{0,63}$")
    message: str = Field(max_length=1000)
    http_status: Annotated[int, Field(strict=True, ge=400, le=599)]


class Event(Contract):
    schema_version: Literal["0.1"]
    event_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,100}$")
    occurred_at: datetime
    source: Literal["checkout-simulator"]
    operation: Literal["payment"]
    synthetic: StrictBool
    scenario: Literal["success", "user_error", "systemic_error"]
    status: Literal["succeeded", "failed"]
    amount_minor: Money
    currency: Literal["TRY"]
    items: list[Item] = Field(min_length=1, max_length=4)
    error: PaymentError | None
    delivery_option: Literal["standard", "pickup"] = "standard"

    @model_validator(mode="after")
    def validate_checkout(self):
        if not self.synthetic:
            raise ValueError("Only synthetic events are accepted")
        if self.occurred_at.tzinfo is None or self.occurred_at.utcoffset() is None:
            raise ValueError("Timestamp must include a timezone")
        if len({i.product_id for i in self.items}) != len(self.items):
            raise ValueError("Duplicate products")
        if any(i.unit_price_minor != PRICES[i.product_id] for i in self.items):
            raise ValueError("Catalog price mismatch")
        if self.amount_minor != sum(PRICES[i.product_id] * i.quantity for i in self.items):
            raise ValueError("Cart amount mismatch")
        if (self.status == "succeeded") != (self.error is None):
            raise ValueError("Status and error disagree")
        if (self.scenario == "success") != (self.status == "succeeded"):
            raise ValueError("Scenario and status disagree")
        return self
