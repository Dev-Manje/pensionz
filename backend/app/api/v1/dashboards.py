"""Staff dashboards: the management overview and the contributions team's month view."""
import uuid
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import require_staff
from app.core.database import get_db
from app.models.identity import User
from app.services import dashboards

router = APIRouter(prefix="/dashboards", tags=["dashboards"])


class MonthPoint(BaseModel):
    month: date
    expected: Decimal
    paid: Decimal
    members: int


class MemberCounts(BaseModel):
    active: int
    deferred: int
    pensioners: int
    exited: int


class Collection(BaseModel):
    month: date
    expected: Decimal
    paid: Decimal
    rate: Decimal | None


class Bucket(BaseModel):
    label: str
    amount: Decimal


class TopArrears(BaseModel):
    scheme_id: uuid.UUID
    employer: str
    fund_name: str
    amount: Decimal
    months: int


class FundRow(BaseModel):
    fund_id: uuid.UUID
    code: str
    name: str
    fund_type: str
    active_members: int
    assets: Decimal
    arrears: Decimal
    unallocated: Decimal


class Work(BaseModel):
    approvals: int
    notices: int
    notices_amount: Decimal
    schedules_to_allocate: int
    kyc_reviews_due: int


class ManagementOut(BaseModel):
    as_at: date
    fund_count: int
    employers: int
    members: MemberCounts
    assets: Decimal
    unallocated: Decimal
    contributions_ytd: Decimal
    bonus_ytd: Decimal
    collection: Collection | None
    history: list[MonthPoint]
    total_arrears: Decimal
    ageing: list[Bucket]
    top_arrears: list[TopArrears]
    by_fund: list[FundRow]
    work: Work


class EmployerMonth(BaseModel):
    scheme_id: uuid.UUID
    employer: str
    code: str
    fund_name: str
    stage: str
    due_date: date
    days_to_due: int
    expected: Decimal
    schedule_total: Decimal | None
    received: Decimal
    notified: Decimal
    allocated: Decimal
    arrears: Decimal


class Queue(BaseModel):
    count: int
    amount: Decimal


class Queues(BaseModel):
    to_confirm: Queue
    confirm_checker: Queue
    unidentified: Queue
    to_allocate: Queue
    allocation_checker: Queue


class ReceiptMonth(BaseModel):
    month: date
    amount: Decimal


class ContributionsOut(BaseModel):
    as_at: date
    month: date
    employers: list[EmployerMonth]
    stage_counts: dict[str, int]
    expected: Decimal
    allocated: Decimal
    rate: Decimal | None
    queues: Queues
    receipts_by_month: list[ReceiptMonth]


@router.get("/management", response_model=ManagementOut)
def management(fund_id: uuid.UUID | None = None, db: Session = Depends(get_db), user: User = Depends(require_staff)):
    return dashboards.management(db, user, date.today(), fund_id)


@router.get("/contributions", response_model=ContributionsOut)
def contributions(fund_id: uuid.UUID | None = None, db: Session = Depends(get_db), user: User = Depends(require_staff)):
    return dashboards.contributions(db, user, date.today(), fund_id)
