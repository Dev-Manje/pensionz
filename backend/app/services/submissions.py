"""The officer's combined contribution submission (remittance redesign — decided 2026-11-08, UAT 1.8/1.9;
details 2026-11-18). FR-PRT-001, FR-CON-001/003/004.

One submission, three steps, one code, one acknowledgement:
1. **Schedule** — *normal*: the month due (or any earlier month without a schedule); *arrears*: one or more
   earlier months at once. A draft schedule per month, prefilled with the members at the expected EE/ER and
   GLA/brokerage/admin, edited by spreadsheet or on screen with every line checked (`schedules`).
2. **Payment** — amount, date, method, the payer's reference and the **proof of payment** (required).
3. **New members' documents** — application forms and IDs, one combined file is fine; **required** when any line
   is NEW (decided 2026-11-18), otherwise there is no step 3.

Submitting checks everything first, then the one-time code (purpose `remit`), then in one transaction: the
payment notice (stage 1 of a receipt, with the proof) is created, every schedule is handed over for allocation,
and the submission is linked to both. Staff then confirm the payment against the bank and allocate each schedule
as before; the payment-only notice stays for odd cases (one payment for several months, a late part payment).
"""
import uuid
from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import storage
from app.models.contribution import (
    ContributionReceipt, ContributionSchedule, PaymentMethod, RemittanceSubmission, ScheduleSource, ScheduleStatus, SubmissionKind, SubmissionStatus,
)
from app.models.fund import Fund
from app.models.identity import User
from app.models.mixins import utcnow
from app.models.scheme import Scheme
from app.services import audit, fund_access, notifications, otp, periods, portal, receipts, remittances, schedules
from app.services.remittances import REMIT

ZERO = Decimal("0.00")
MAX_DOCUMENT_BYTES = 20 * 1024 * 1024
MAX_ARREARS_MONTHS = 24


def _bad(message: str, code: int = status.HTTP_400_BAD_REQUEST) -> HTTPException:
    return HTTPException(code, message)


def require(db: Session, user: User, submission_id: uuid.UUID) -> RemittanceSubmission:
    sub = db.get(RemittanceSubmission, submission_id)
    if sub is None:
        raise _bad("Submission not found", status.HTTP_404_NOT_FOUND)
    portal.require_officer_scheme(db, user, sub.scheme_id)
    return sub


def require_staff(db: Session, user: User, submission_id: uuid.UUID) -> RemittanceSubmission:
    sub = db.get(RemittanceSubmission, submission_id)
    if sub is None:
        raise _bad("Submission not found", status.HTTP_404_NOT_FOUND)
    fund_access.require_fund_access(db, user, sub.fund_id)
    return sub


def _require_draft(sub: RemittanceSubmission) -> None:
    if sub.status != SubmissionStatus.draft:
        raise _bad("This submission has been sent — it can't be changed now", status.HTTP_409_CONFLICT)


# ---- step 1: what is being paid for


def start(db: Session, user: User, scheme: Scheme, kind: SubmissionKind, months: list[date]) -> RemittanceSubmission:
    """A draft submission with a prefilled draft schedule for each month."""
    due = portal.remittance_month(receipts.today())
    months = sorted({periods.month_start(m) for m in months})
    if not months:
        raise _bad("Choose the month the contributions are for")
    if kind == SubmissionKind.normal and len(months) != 1:
        raise _bad("A normal submission is for one month — choose Arrears to send several months at once")
    if kind == SubmissionKind.arrears and len(months) > MAX_ARREARS_MONTHS:
        raise _bad(f"Up to {MAX_ARREARS_MONTHS} months in one arrears submission")
    for m in months:
        if m > periods.month_start(receipts.today()):
            raise _bad(f"{periods.label(m)} hasn't started yet")
        if kind == SubmissionKind.arrears and m >= due:
            raise _bad(f"Arrears are months before {periods.label(due)} — send {periods.label(m)} as a normal submission")
    open_draft = db.execute(select(RemittanceSubmission).where(
        RemittanceSubmission.scheme_id == scheme.id, RemittanceSubmission.status == SubmissionStatus.draft)).scalars().first()
    if open_draft is not None:
        raise _bad(f"There is a submission in progress for {_months_label(open_draft)} — continue it or cancel it first", status.HTTP_409_CONFLICT)
    fund = db.get(Fund, scheme.fund_id)
    sub = RemittanceSubmission(fund_id=fund.id, scheme_id=scheme.id, kind=kind, status=SubmissionStatus.draft, created_by_user_id=user.id)
    db.add(sub)
    db.flush()
    for m in months:
        # Refuses a month that already has a schedule (409, naming it) — the whole start is undone.
        try:
            schedule = schedules.create(db, user, fund, scheme.id, m, supplementary=False, source=ScheduleSource.portal, prefill=True,
                                        commit=False)
        except HTTPException:
            db.rollback()
            raise
        schedule.submission_id = sub.id
    db.flush()
    audit.record(db, user.id, "remittance_submission", sub.id, "started",
                 after={"kind": kind.value, "months": [periods.label(m) for m in months]}, fund_id=fund.id)
    db.commit()
    db.refresh(sub)
    return sub


def _months_label(sub: RemittanceSubmission) -> str:
    months = [s.contribution_month for s in sub.schedules if s.status != ScheduleStatus.cancelled]
    return ", ".join(periods.label(m) for m in months) or "no month"


def live_schedules(sub: RemittanceSubmission) -> list[ContributionSchedule]:
    return [s for s in sub.schedules if s.status != ScheduleStatus.cancelled]


# ---- step 2: the payment


def set_payment(db: Session, user: User, sub: RemittanceSubmission, *, amount: Decimal | None, payment_date: date | None,
                payment_method: PaymentMethod | None, payer_reference: str | None, notes: str | None) -> RemittanceSubmission:
    _require_draft(sub)
    if amount is not None and amount <= 0:
        raise _bad("The amount paid must be more than zero")
    if payment_date is not None and payment_date > receipts.today():
        raise _bad("The payment date can't be in the future")
    sub.amount = amount
    sub.payment_date = payment_date
    sub.payment_method = payment_method
    sub.payer_reference = (payer_reference or "").strip()[:80] or None
    sub.notes = (notes or "").strip() or None
    db.commit()
    db.refresh(sub)
    return sub


def _store(content: bytes, limit: int, what: str, key_prefix: str) -> tuple[str, str]:
    if len(content) > limit:
        raise _bad(f"The {what} is larger than {limit // (1024 * 1024)} MB")
    content_type = storage.evidence_type(content)
    if content_type is None:
        raise _bad(f"Attach the {what} as a PDF or a photo (JPEG, PNG or WebP)")
    return storage.upload_file(content, content_type, key_prefix), content_type


def attach_proof(db: Session, user: User, sub: RemittanceSubmission, filename: str, content: bytes) -> RemittanceSubmission:
    _require_draft(sub)
    sub.proof_storage_key, sub.proof_content_type = _store(content, storage.MAX_EVIDENCE_BYTES, "proof of payment", f"submissions/{sub.id}/proof")
    sub.proof_filename = (filename or "proof")[:200]
    audit.record(db, user.id, "remittance_submission", sub.id, "proof_attached", after={"filename": sub.proof_filename}, fund_id=sub.fund_id)
    db.commit()
    db.refresh(sub)
    return sub


def attach_documents(db: Session, user: User, sub: RemittanceSubmission, filename: str, content: bytes) -> RemittanceSubmission:
    _require_draft(sub)
    sub.documents_storage_key, sub.documents_content_type = _store(content, MAX_DOCUMENT_BYTES, "documents file", f"submissions/{sub.id}/documents")
    sub.documents_filename = (filename or "documents")[:200]
    audit.record(db, user.id, "remittance_submission", sub.id, "documents_attached", after={"filename": sub.documents_filename},
                 fund_id=sub.fund_id)
    db.commit()
    db.refresh(sub)
    return sub


# ---- what it adds up to


def new_members(sub: RemittanceSubmission) -> list[str]:
    """“UMB01000017 Thoko Mwale” for every NEW line (step 3 is needed when there are any)."""
    out = []
    for s in live_schedules(sub):
        for l in sorted(s.lines, key=lambda l: l.row_no):
            if l.change == "NEW":
                out.append(" ".join(x for x in (l.account_code, l.member_name) if x))
    return list(dict.fromkeys(out))


def totals(sub: RemittanceSubmission) -> dict:
    live = live_schedules(sub)
    contributions = sum((s.total for s in live), ZERO)
    charges = sum((s.total_charges for s in live), ZERO)
    return {"contributions": contributions, "charges": charges, "due": contributions + charges,
            "errors": sum(s.error_count for s in live), "lines": sum(s.line_count for s in live)}


def problems(sub: RemittanceSubmission) -> list[str]:
    """Everything still stopping the submission, in the order of the steps (empty: ready to send)."""
    out = []
    live = live_schedules(sub)
    if not live:
        out.append("Add the schedule")
    for s in live:
        if not s.lines:
            out.append(f"{periods.label(s.contribution_month)}: the schedule has no members")
        elif s.error_count:
            out.append(f"{periods.label(s.contribution_month)}: fix the {s.error_count} row(s) with errors")
    if sub.amount is None or sub.payment_date is None or sub.payment_method is None:
        out.append("Give the payment details: amount, date and how it was paid")
    if sub.proof_storage_key is None:
        out.append("Attach the proof of payment")
    if new_members(sub) and sub.documents_storage_key is None:
        out.append("Attach the new members' documents")
    return out


# ---- send


def _staff(db: Session, fund_id: uuid.UUID) -> list[User]:
    return [u for u in notifications.users_with_roles(db, set(schedules.MAKERS)) if fund_access.can_access(db, u, fund_id)]


def submit(db: Session, user: User, sub: RemittanceSubmission, code: str) -> RemittanceSubmission:
    _require_draft(sub)
    live = live_schedules(sub)
    for s in live:
        schedules.recheck(db, s)
    left = problems(sub)
    if left:
        raise _bad("Not ready to send: " + "; ".join(left))
    otp.verify(db, user, REMIT, code)
    scheme = db.get(Scheme, sub.scheme_id)
    months = [s.contribution_month for s in live]
    t = totals(sub)
    receipt = receipts.submit_notice(
        db, user, scheme, amount=sub.amount, payment_date=sub.payment_date, payment_method=sub.payment_method,
        payer_reference=sub.payer_reference, contribution_month=months[0] if len(months) == 1 else None,
        notes="; ".join(x for x in (f"{'Arrears' if sub.kind == SubmissionKind.arrears else 'Contributions'} for "
                                    + ", ".join(periods.label(m) for m in months), sub.notes) if x), commit=False)
    receipt.proof_storage_key, receipt.proof_filename, receipt.proof_content_type = sub.proof_storage_key, sub.proof_filename, sub.proof_content_type
    for s in live:
        schedules.submit(db, user, s, commit=False)
    sub.status, sub.receipt_id, sub.submitted_by_user_id, sub.submitted_at = SubmissionStatus.submitted, receipt.id, user.id, utcnow()
    audit.record(db, user.id, "remittance_submission", sub.id, "submitted",
                 after={"notice": receipt.notice_number, "months": [periods.label(m) for m in months], "due": t["due"], "paid": sub.amount},
                 fund_id=sub.fund_id)
    what = f"{'arrears for ' if sub.kind == SubmissionKind.arrears else ''}{', '.join(periods.label(m) for m in months)}"
    for officer in _staff(db, sub.fund_id):
        notifications._notify(db, officer, "submission.received", f"Contributions from {scheme.name}",
                              f"{what}: {t['lines']} member lines, {receipts.money_label(t['due'])} due; payment notice {receipt.notice_number} "
                              f"for {receipts.money_label(sub.amount)} with proof of payment"
                              + (" and new members' documents" if sub.documents_storage_key else "") + ". Confirm the payment, then allocate.",
                              link=f"/contributions/receipts/{receipt.id}", entity_type="contribution_receipt", entity_id=receipt.id, email=False)
    others = [o.user for o in scheme.officers if o.user_id != user.id]
    notifications.notify_officers(
        db, [user, *others], "submission.acknowledged", f"Contributions received — {receipt.notice_number}",
        f"We have received {scheme.name}'s contributions for {what}: {t['lines']} member lines and a payment of "
        f"{receipts.money_label(sub.amount)}, sent by {user.full_name}. Received — pending confirmation: members are credited "
        "once the money is confirmed in the fund's bank account and matched to the schedule.",
        link=f"/po/submissions/{sub.id}", entity_type="remittance_submission", entity_id=sub.id)
    db.commit()
    db.refresh(sub)
    return sub


def cancel(db: Session, user: User, sub: RemittanceSubmission) -> RemittanceSubmission:
    _require_draft(sub)
    for s in live_schedules(sub):
        s.status = ScheduleStatus.cancelled
        audit.record(db, user.id, "contribution_schedule", s.id, "cancelled", fund_id=s.fund_id)
    sub.status = SubmissionStatus.cancelled
    audit.record(db, user.id, "remittance_submission", sub.id, "cancelled", fund_id=sub.fund_id)
    db.commit()
    db.refresh(sub)
    return sub


def draft_for(db: Session, scheme: Scheme) -> RemittanceSubmission | None:
    return db.execute(select(RemittanceSubmission).where(
        RemittanceSubmission.scheme_id == scheme.id, RemittanceSubmission.status == SubmissionStatus.draft)).scalars().first()


def for_receipt(db: Session, receipt_id: uuid.UUID) -> RemittanceSubmission | None:
    return db.execute(select(RemittanceSubmission).where(RemittanceSubmission.receipt_id == receipt_id)).scalars().first()


def detail(db: Session, sub: RemittanceSubmission) -> dict:
    scheme = db.get(Scheme, sub.scheme_id)
    receipt = db.get(ContributionReceipt, sub.receipt_id) if sub.receipt_id else None
    return {
        "id": sub.id, "scheme_id": scheme.id, "scheme_name": scheme.name, "kind": sub.kind, "status": sub.status,
        "months": [s.contribution_month for s in live_schedules(sub)],
        "schedules": [remittances.schedule_row(db, s) | {"warning_count": s.warning_count} for s in live_schedules(sub)],
        **totals(sub), "amount": sub.amount, "payment_date": sub.payment_date, "payment_method": sub.payment_method,
        "payer_reference": sub.payer_reference, "notes": sub.notes, "proof_filename": sub.proof_filename,
        "documents_filename": sub.documents_filename, "new_members": new_members(sub), "problems": problems(sub) if sub.status == SubmissionStatus.draft else [],
        "receipt_id": sub.receipt_id, "notice_number": receipt.notice_number if receipt else None,
        "submitted_at": sub.submitted_at, "created_at": sub.created_at,
    }
