"""Request and response shapes. They follow docs/CONTRACT.md exactly."""
from typing import Literal, Optional

from pydantic import BaseModel, Field


class Draft(BaseModel):
    kind: Literal["work", "payment"]
    date: str
    contractor: Optional[str] = None
    site: Optional[str] = None
    shift: Optional[Literal["full", "half"]] = None
    rate: Optional[int] = None
    advance: Optional[int] = None
    amount: Optional[int] = None
    added_later: bool = False


class Choice(BaseModel):
    label: str
    value: str


class Summary(BaseModel):
    contractor: str
    earned: int
    advances: int
    payments: int
    balance: int


class TurnRequest(BaseModel):
    device_id: str
    today: str
    text: str = ""
    alternatives: list[str] = Field(default_factory=list)
    source: Literal["voice", "typed", "tap"] = "voice"
    action: Optional[Literal["confirm", "cancel", "repeat", "fail"]] = None
    fields: Optional[dict] = None


class TurnResponse(BaseModel):
    state: Literal["idle", "need_field", "choose", "confirm", "saved", "answer", "error"]
    say: str
    show: str
    draft: Optional[Draft] = None
    missing: Optional[Literal["contractor", "rate", "shift", "amount"]] = None
    choices: list[Choice] = Field(default_factory=list)
    summary: Optional[Summary] = None
    rows: list[dict] = Field(default_factory=list)
    show_form: bool = False
