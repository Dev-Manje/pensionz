"""Dashboards: the management overview and the contributions team's month view for
staff, and the history series behind the officer and member portal charts.

Everything here is read-only and worked out from the same sources as the screens
it summarises — the member sub-ledger (assets under administration, bonus), the
fund ledger (unallocated money in 2100), the arrears calculation (expected vs
paid per contribution month) and the receipt / schedule queues — so a figure on
a dashboard always agrees with the screen behind it."""
import uuid
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.approval import ApprovalStatus
from app.models.contribution import (
    AllocationStatus, ContributionAllocation, ContributionReceipt, ContributionSchedule, ReceiptStatus, ScheduleStatus,
)
from app.models.fund import Fund
from app.models.identity import User
from app.models.kyc import Party
from app.models.ledger import MemberTransaction
from app.models.member import Member, MemberStatus
from app.models.reference import TransactionEffect
from app.models.scheme import Scheme, SchemeStatus
from app.services import approvals, arrears, fund_access, ledger, periods, portal
from app.services.bonus import BONUS_CODES

ZERO = Decimal("0.00")
HISTORY_MONTHS = 12
KYC_SOON_DAYS = 60
TOP_EMPLOYERS = 5


def _visible_funds(db: Session, user: User, fund_id: uuid.UUID | None) -> list[Fund]:
    if fund_id is not None:
        return [fund_access.require_fund_access(db, user, fund_id)]
    allowed = fund_access.fund_ids_for(db, user)
    q = select(Fund).order_by(Fund.code)
    if allowed is not None:
        q = q.where(Fund.id.in_(allowed or [uuid.UUID(int=0)]))
    return list(db.execute(q).scalars())


def last_months(as_at: date, n: int = HISTORY_MONTHS) -> list[date]:
    """The n contribution months ending with last month (this month's money isn't due yet)."""
    m = periods.month_start(as_at)
    out = []
    for _ in range(n):
        m = periods.month_start(m - timedelta(days=1))
        out.append(m)
    return out[::-1]


def _series(results: list[arrears.SchemeArrears], months: list[date]) -> list[dict]:
    by = {m: {"month": m, "expected": ZERO, "paid": ZERO, "members": 0} for m in months}
    for r in results:
        for row in r.months:
            if row.month in by:
                b = by[row.month]
                b["expected"] += row.expected
                b["paid"] += row.paid
                b["members"] += row.members_expected
    return [by[m] for m in months]


def _rate(paid: Decimal, expected: Decimal) -> Decimal | None:
    return (paid / expected * 100).quantize(Decimal("0.1")) if expected > 0 else None


def _signed():
    from sqlalchemy import case

    return case((MemberTransaction.effect == TransactionEffect.credit, MemberTransaction.amount), else_=-MemberTransaction.amount)


def scheme_history(result: arrears.SchemeArrears, as_at: date) -> list[dict]:
    return _series([result], last_months(as_at))


# ---- management overview ------------------------------------------------------------------


def management(db: Session, user: User, as_at: date, fund_id: uuid.UUID | None = None) -> dict:
    funds = _visible_funds(db, user, fund_id)
    ids = [f.id for f in funds] or [uuid.UUID(int=0)]
    months = last_months(as_at)

    status_counts = dict(db.execute(
        select(Member.status, func.count()).where(Member.fund_id.in_(ids), Member.status != MemberStatus.cancelled)
        .group_by(Member.status)).all())
    employers = db.execute(select(func.count()).select_from(Scheme).where(
        Scheme.fund_id.in_(ids), Scheme.status != SchemeStatus.exited)).scalar()

    by_fund, results = [], []
    aua = unallocated = ZERO
    for f in funds:
        fr = arrears.fund_arrears(db, f.id, as_at)
        results += fr
        f_aua = ledger.members_total(db, f.id)
        f_unalloc = ledger.gl_balance(db, f.id, ledger.UNALLOCATED)
        aua += f_aua
        unallocated += f_unalloc
        members = db.execute(select(func.count()).select_from(Member).where(
            Member.fund_id == f.id, Member.status.in_((MemberStatus.active, MemberStatus.inactive)))).scalar()
        by_fund.append({"fund_id": f.id, "code": f.code, "name": f.name, "fund_type": f.fund_type, "active_members": members,
                        "assets": f_aua, "arrears": sum((r.total_arrears for r in fr), ZERO), "unallocated": f_unalloc})

    series = _series(results, months)
    latest = next((s for s in reversed(series) if s["expected"] > 0), None)
    year_start = as_at.replace(month=1, day=1)
    contributions_ytd = sum((s["paid"] for s in series if s["month"] >= year_start), ZERO)
    bonus_ytd = Decimal(db.execute(select(func.coalesce(func.sum(_signed()), 0)).where(
        MemberTransaction.fund_id.in_(ids), MemberTransaction.transaction_code.in_(BONUS_CODES),
        MemberTransaction.transaction_date >= year_start)).scalar())

    total_arrears = sum((r.total_arrears for r in results), ZERO)
    top = sorted((r for r in results if r.total_arrears > 0), key=lambda r: r.total_arrears, reverse=True)[:TOP_EMPLOYERS]
    fund_names = {f.id: f.name for f in funds}

    pending_approvals = sum(1 for r in db.execute(approvals.visible_query(db, user, ApprovalStatus.pending).limit(500)).scalars()
                            if r.initiated_by_user_id != user.id and approvals.can_review(db, user, r))
    notices = db.execute(select(func.count(), func.coalesce(func.sum(ContributionReceipt.notified_amount), 0)).where(
        ContributionReceipt.fund_id.in_(ids), ContributionReceipt.status == ReceiptStatus.notified)).one()
    to_allocate = db.execute(select(func.count()).select_from(ContributionSchedule).where(
        ContributionSchedule.fund_id.in_(ids), ContributionSchedule.status == ScheduleStatus.ready)).scalar()
    scheme_parties = select(Scheme.party_id).where(Scheme.fund_id.in_(ids), Scheme.party_id.is_not(None))
    kyc_due = db.execute(select(func.count()).select_from(Party).where(
        Party.id.in_(scheme_parties), Party.kyc_review_due <= as_at + timedelta(days=KYC_SOON_DAYS))).scalar()

    return {
        "as_at": as_at,
        "fund_count": len(funds),
        "employers": employers,
        "members": {
            "active": status_counts.get(MemberStatus.active, 0) + status_counts.get(MemberStatus.inactive, 0),
            "deferred": status_counts.get(MemberStatus.deferred, 0),
            "pensioners": status_counts.get(MemberStatus.pensioner, 0),
            "exited": status_counts.get(MemberStatus.exited, 0) + status_counts.get(MemberStatus.deceased, 0),
        },
        "assets": aua,
        "unallocated": unallocated,
        "contributions_ytd": contributions_ytd,
        "bonus_ytd": bonus_ytd,
        "collection": {"month": latest["month"], "expected": latest["expected"], "paid": latest["paid"],
                       "rate": _rate(latest["paid"], latest["expected"])} if latest else None,
        "history": series,
        "total_arrears": total_arrears,
        "ageing": arrears.ageing(results),
        "top_arrears": [{"scheme_id": r.scheme.id, "employer": r.scheme.name, "fund_name": fund_names.get(r.scheme.fund_id, ""),
                         "amount": r.total_arrears, "months": sum(1 for m in r.months if m.days_overdue > 0 and m.arrears > 0)}
                        for r in top],
        "by_fund": by_fund,
        "work": {"approvals": pending_approvals, "notices": notices[0], "notices_amount": Decimal(notices[1]),
                 "schedules_to_allocate": to_allocate, "kyc_reviews_due": kyc_due},
    }


# ---- contributions team ---------------------------------------------------------------------

STAGES = ("allocated", "awaiting_allocation", "payment_only", "draft", "not_started")


def contributions(db: Session, user: User, as_at: date, fund_id: uuid.UUID | None = None) -> dict:
    funds = _visible_funds(db, user, fund_id)
    ids = [f.id for f in funds] or [uuid.UUID(int=0)]
    fund_names = {f.id: f.name for f in funds}
    month = portal.remittance_month(as_at)

    rows = []
    for s in db.execute(select(Scheme).where(Scheme.fund_id.in_(ids), Scheme.status == SchemeStatus.active)
                        .order_by(Scheme.name)).scalars():
        result = arrears.scheme_arrears(db, s, as_at)
        current = portal.current_remittance(db, s, as_at)
        this = next((m for m in result.months if m.month == month), None)
        rows.append({
            "scheme_id": s.id, "employer": s.name, "code": s.code, "fund_name": fund_names.get(s.fund_id, ""),
            "stage": current["stage"], "due_date": current["due_date"], "days_to_due": current["days_to_due"],
            "expected": this.expected if this else ZERO, "schedule_total": current["schedule_total"],
            "received": current["confirmed_amount"], "notified": current["notified_amount"],
            "allocated": this.paid if this else ZERO,
            "arrears": result.total_arrears,
        })
    stage_counts = {k: sum(1 for r in rows if r["stage"] == k) for k in STAGES}

    def _count_sum(column, *where):
        c, total = db.execute(select(func.count(), func.coalesce(func.sum(column), 0)).where(*where)).one()
        return {"count": c, "amount": Decimal(total)}

    queues = {
        "to_confirm": _count_sum(ContributionReceipt.notified_amount, ContributionReceipt.fund_id.in_(ids),
                                 ContributionReceipt.status == ReceiptStatus.notified),
        "confirm_checker": _count_sum(ContributionReceipt.amount, ContributionReceipt.fund_id.in_(ids),
                                      ContributionReceipt.status == ReceiptStatus.pending_approval),
        "unidentified": _count_sum(ContributionReceipt.amount, ContributionReceipt.fund_id.in_(ids),
                                   ContributionReceipt.status == ReceiptStatus.confirmed, ContributionReceipt.scheme_id.is_(None)),
        "to_allocate": _count_sum(ContributionSchedule.total, ContributionSchedule.fund_id.in_(ids),
                                  ContributionSchedule.status == ScheduleStatus.ready),
        "allocation_checker": _count_sum(ContributionAllocation.amount, ContributionAllocation.fund_id.in_(ids),
                                         ContributionAllocation.status == AllocationStatus.pending_approval),
    }

    months = last_months(as_at)
    received = {m: ZERO for m in months}
    for value_date, amount in db.execute(select(ContributionReceipt.value_date, ContributionReceipt.amount).where(
            ContributionReceipt.fund_id.in_(ids), ContributionReceipt.status == ReceiptStatus.confirmed,
            ContributionReceipt.value_date >= months[0])).all():
        key = periods.month_start(value_date)
        if key in received:
            received[key] += amount or ZERO
    expected_total = sum((r["expected"] for r in rows), ZERO)
    allocated_total = sum((r["allocated"] for r in rows), ZERO)
    return {
        "as_at": as_at, "month": month, "employers": rows, "stage_counts": stage_counts,
        "expected": expected_total, "allocated": allocated_total, "rate": _rate(allocated_total, expected_total),
        "queues": queues,
        "receipts_by_month": [{"month": m, "amount": received[m]} for m in months],
    }


# ---- member balance history -----------------------------------------------------------------


def member_history(db: Session, member: Member, as_at: date, n: int = 24) -> list[dict]:
    """Balance at each month end: contributions (everything except bonus) and bonus. A contribution
    counts in the month it belongs to (its contribution month), anything else in its posting period."""
    months = last_months(periods.next_month(periods.month_start(as_at)), n)  # ends with this month
    rows = db.execute(select(func.coalesce(MemberTransaction.contribution_month, MemberTransaction.period),
                             MemberTransaction.transaction_code, _signed()).where(MemberTransaction.member_id == member.id)).all()
    out = []
    for m in months:
        contributions = sum((Decimal(a) for p, code, a in rows if p <= m and code not in BONUS_CODES), ZERO)
        bonus = sum((Decimal(a) for p, code, a in rows if p <= m and code in BONUS_CODES), ZERO)
        out.append({"month": m, "contributions": contributions, "bonus": bonus, "balance": contributions + bonus})
    return out
