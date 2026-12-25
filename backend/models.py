"""What the API takes and returns."""

from datetime import date, datetime
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, Field, model_validator

Status = Literal["waiting", "in_progress", "awaiting_sign_off", "decided"]
Outcome = Literal["approve", "decline", "refer"]
Money = Annotated[
    float,
    Field(ge=0, allow_inf_nan=False),
    AfterValidator(lambda amount: round(amount, 2)),
]
Text = Annotated[str, Field(min_length=1)]


class Item(BaseModel):
    description: str
    category: str
    amount: float


class Document(BaseModel):
    name: str
    type: str
    content: str


class Decision(BaseModel):
    decision: Outcome
    payout: float
    section: str
    reason: str
    decided_at: datetime


class Payment(BaseModel):
    amount: float
    paid_at: datetime
    signed_off_by: str | None


class ClaimSummary(BaseModel):
    claim_id: str
    customer_name: str
    claim_type: str
    summary: str
    submitted_on: date
    amount_claimed: float
    status: Status
    decision: Decision | None


class Claim(ClaimSummary):
    incident_date: date
    incident_location: str
    story: str
    items: list[Item]
    documents: list[Document]
    payment: Payment | None


class Plan(BaseModel):
    plan: str
    name: str
    trip_cancellation_max: float
    trip_delay_waiting_hours: int
    trip_delay_max: float
    baggage_delay_waiting_hours: int
    baggage_delay_max: float
    baggage_max: float
    per_item_limit: float
    passport_max: float
    emergency_medical_max: float
    deductible: float


class AddOn(BaseModel):
    add_on: str
    name: str
    effect: str
    electronics_per_item_limit: float | None = None


class Trip(BaseModel):
    destination: str
    departs_on: date
    returns_on: date
    trip_cost: float


class Policy(BaseModel):
    policy_id: str
    plan: Plan
    add_ons: list[AddOn]
    purchased_on: date
    trip: Trip
    travelers: list[str]
    status: str


class PreviousClaim(BaseModel):
    claim_id: str
    filed_on: date
    incident_date: date
    claim_type: str
    summary: str
    outcome: str
    amount_paid: float


class ClaimHistory(BaseModel):
    customer_name: str
    customer_since: date
    previous_claims: list[PreviousClaim]


class Handler(BaseModel):
    handler_id: str
    name: str
    role: str
    can_approve_over_limit: bool


class Instructions(BaseModel):
    text: str


class Step(BaseModel):
    title: str
    detail: str
    created_at: datetime


class NewStep(BaseModel):
    title: Text
    detail: str


class NewDecision(BaseModel):
    decision: Outcome
    payout: Money
    section: Text
    reason: Text

    @model_validator(mode="after")
    def payout_matches_decision(self) -> Self:
        """Only an approval pays, and it always pays something."""
        if (self.decision == "approve") != (self.payout > 0):
            raise ValueError(
                "An approval needs a payout above 0. "
                "A decline or a referral has a payout of 0."
            )
        return self


class NewPayment(BaseModel):
    amount: Money


class SignOff(BaseModel):
    handler_id: str
