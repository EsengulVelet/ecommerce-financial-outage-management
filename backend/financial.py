"""Reproducible scenario projection, independent of individual basket amounts."""
from decimal import Decimal, ROUND_HALF_UP

from pydantic import Field, model_validator

from .models import Contract, Money


class Assumptions(Contract):
    currency: str = Field(default="TRY", pattern=r"^TRY$")
    aov_minor: Money = 200000
    visits_per_minute: Decimal = Field(default=Decimal("100"), ge=0, le=1_000_000, allow_inf_nan=False)
    baseline_conversion: Decimal = Field(default=Decimal("0.03"), ge=0, le=1, allow_inf_nan=False)
    incident_conversion: Decimal = Field(default=Decimal("0"), ge=0, le=1, allow_inf_nan=False)
    duration_minutes: Decimal = Field(default=Decimal("10"), ge=0, le=10080, allow_inf_nan=False)
    affected_fraction: Decimal = Field(default=Decimal("1"), ge=0, le=1, allow_inf_nan=False)
    sla_grace_minutes: Decimal = Field(default=Decimal("5"), ge=0, le=10080, allow_inf_nan=False)
    sla_penalty_minor_per_minute: Money = 10000

    @model_validator(mode="after")
    def conversions(self):
        if self.incident_conversion > self.baseline_conversion:
            raise ValueError("Incident conversion cannot exceed baseline")
        return self


def estimate(a: Assumptions) -> dict:
    orders = a.visits_per_minute * a.duration_minutes * a.affected_fraction * (a.baseline_conversion - a.incident_conversion)
    revenue = orders * a.aov_minor
    penalty = max(Decimal(0), a.duration_minutes - a.sla_grace_minutes) * a.sla_penalty_minor_per_minute
    rounded = lambda value: int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return {"model_version": "stage2-v1", "currency": a.currency,
            "estimated_lost_orders": str(orders), "revenue_loss_minor": rounded(revenue),
            "sla_penalty_minor": rounded(penalty), "total_loss_minor": rounded(revenue) + rounded(penalty),
            "assumptions": a.model_dump(mode="json"), "is_projection": True}
