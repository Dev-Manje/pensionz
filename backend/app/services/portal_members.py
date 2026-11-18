"""Members from the principal officer portal (FR-PRT-001, FR-PRT-005).

The officer sees the member's details as the employer gave them (name, ID, contact,
bank with the account number masked, next of kin), status, dates and salary — never
balances or beneficiaries. New members (one at a time or by upload) are added at once,
without a checker (decided 2026-11-08, UAT): the same checks apply, a possible duplicate
is refused, and the audit trail records the officer. Corrections to those details apply
at once too, and a member added in error can be cancelled at once while nothing has been
posted for them (decided 2026-11-18, UAT); both are in the audit trail. Salary changes and exit notices
are requests a member checker approves (`member_records.propose_salary`,
`members.propose_status`). Each request is tagged with the employer (`_scheme_id`) and shown
back to the officers as "Requests" with its outcome.

Exit notice: the employer tells us a member has left (or died). It is a status
request — inactive from the last working day, or deceased — with the reason;
the benefit claim itself starts from it in Phase 8.
"""
import uuid
from datetime import date, timedelta
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.approval import ApprovalRequest, ApprovalStatus
from app.models.bonus import BonusRunLine
from app.models.contribution import ContributionScheduleLine
from app.models.ledger import LedgerLine, MemberTransaction
from app.models.category import BenefitCategory, CategoryStatus
from app.models.fund import Fund
from app.models.identity import User
from app.models.member import Member, MemberImport, MemberSalary, MemberStatus, MemberStatusChange
from app.models.scheme import Scheme
from pydantic import ValidationError

from app.schemas.member import MemberCreateIn, MemberDetailsIn, SalaryIn, StatusChangeIn
from app.schemas.portal import MemberCorrectionIn
from app.services import audit, member_records, members, notifications, portal
from app.services.io import member_import

KIND_LABELS = {members.KIND_NEW: "New member", members.KIND_STATUS: "Exit notice", member_records.KIND_SALARY: "Salary change",
               member_import.KIND: "Bulk upload of new members"}
EXIT_REASONS = {
    "resigned": "Resigned", "dismissed": "Dismissed", "retrenched": "Retrenched / redundant", "contract_ended": "Contract ended",
    "retired": "Retired", "ill_health": "Left because of ill health", "died": "Died", "other": "Other",
}
PORTAL_TAG = "Employer portal (principal officer)"


def require_member(db: Session, user: User, member_id: uuid.UUID) -> Member:
    member = db.get(Member, member_id)
    if member is None or member.scheme_id is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    portal.require_officer_scheme(db, user, member.scheme_id)
    return member


def _tag(db: Session, request: ApprovalRequest, scheme: Scheme) -> ApprovalRequest:
    """Marks a request as made from the portal for this employer (shown to the checker too)."""
    request.payload = {**request.payload, "requested_from": PORTAL_TAG, "_scheme_id": str(scheme.id)}
    db.commit()
    db.refresh(request)
    return request


# ---- what the officer sees


def _categories(db: Session, scheme_ids: set[uuid.UUID | None]) -> dict[uuid.UUID, str]:
    ids = {i for i in scheme_ids if i}
    if not ids:
        return {}
    return dict(db.execute(select(BenefitCategory.id, BenefitCategory.name).where(BenefitCategory.scheme_id.in_(ids))).all())


def row(db: Session, m: Member, category_names: dict, pending: set[uuid.UUID], as_at: date) -> dict:
    salary = member_records.salary_on(db, m.id, as_at)
    return {"id": m.id, "account_code": m.account_code, "employee_no": m.employee_no, "full_name": m.full_name, "gender": m.gender,
            "date_of_birth": m.date_of_birth, "category": category_names.get(m.category_id), "status": m.status,
            "status_label": members.STATUS_LABELS[m.status], "status_effective": m.status_effective,
            "date_joined_fund": m.date_joined_fund, "date_joined_employer": m.date_joined_employer,
            "salary": salary.pensionable_salary if salary else None, "salary_from": salary.effective_from if salary else None,
            "has_pending_request": m.id in pending}


def _pending_member_ids(db: Session, scheme: Scheme) -> set[uuid.UUID]:
    rows = db.execute(select(ApprovalRequest.entity_id).where(
        ApprovalRequest.status == "pending", ApprovalRequest.entity_type == "member", ApprovalRequest.entity_id.is_not(None),
        ApprovalRequest.payload["_scheme_id"].astext == str(scheme.id),
    )).scalars()
    return {uuid.UUID(r) for r in rows}


def member_list(db: Session, scheme: Scheme, as_at: date, q: str | None, current_only: bool) -> list[dict]:
    query = select(Member).where(Member.scheme_id == scheme.id)
    if current_only:
        query = query.where(Member.status.in_((MemberStatus.active, MemberStatus.inactive)))
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        query = query.where(or_(func.lower(Member.first_name + " " + Member.last_name).like(like), func.lower(Member.account_code).like(like),
                                func.lower(func.coalesce(Member.employee_no, "")).like(like)))
    found = list(db.execute(query.order_by(Member.last_name, Member.first_name).limit(500)).scalars())
    names = _categories(db, {scheme.id})
    pending = _pending_member_ids(db, scheme)
    return [row(db, m, names, pending, as_at) for m in found]


def member_detail(db: Session, member: Member, as_at: date) -> dict:
    scheme = db.get(Scheme, member.scheme_id)
    base = row(db, member, _categories(db, {scheme.id}), _pending_member_ids(db, scheme), as_at)
    salaries = db.execute(select(MemberSalary).where(MemberSalary.member_id == member.id)
                          .order_by(MemberSalary.effective_from.desc())).scalars()
    requests = [request_row(db, r) for r in db.execute(select(ApprovalRequest).where(
        ApprovalRequest.entity_type == "member", ApprovalRequest.entity_id == str(member.id),
        ApprovalRequest.payload["_scheme_id"].astext == str(scheme.id),
    ).order_by(ApprovalRequest.created_at.desc()).limit(20)).scalars()]
    open_ = member.status != MemberStatus.cancelled
    why_not = cancel_problem(db, member)
    return {**base, "scheme_id": scheme.id, "scheme_name": scheme.name,
            "salaries": [{"effective_from": s.effective_from, "basic_salary": s.basic_salary, "pensionable_salary": s.pensionable_salary}
                         for s in salaries],
            "requests": requests,
            "can_change_salary": open_ and member.status in member_records.SALARIED,
            "can_give_notice": member.status in (MemberStatus.active, MemberStatus.inactive),
            "person": person(db, member), "can_correct": member.status in CORRECTABLE,
            "can_cancel": open_ and why_not is None, "cannot_cancel_reason": why_not if open_ else None}


def person(db: Session, m: Member) -> dict:
    names = members.labels(db, members.values_of(m))
    return {
        **{f: getattr(m, f) for f in ("salutation", "first_name", "other_names", "last_name", "maiden_name", "gender", "date_of_birth",
                                      "nationality", "id_type", "id_number", "employee_no", "civil_status_current", "date_joined_employer",
                                      "mobile", "telephone", "email", "physical_address", "postal_address", "bank_id", "bank_branch_id",
                                      "bank_account_name", "next_of_kin_name", "next_of_kin_relationship", "next_of_kin_phone")},
        "nationality_label": names["nationality"], "id_type_label": names["id_type"], "bank_label": names["bank_id"],
        "bank_branch_label": names["bank_branch_id"], "bank_account_number_masked": members.mask(m.bank_account_number),
        "next_of_kin_relationship_label": names["next_of_kin_relationship"],
    }


# ---- corrections and cancelling (applied at once — UAT 2026-11-18)

CORRECTABLE = frozenset({MemberStatus.active, MemberStatus.inactive, MemberStatus.deferred, MemberStatus.pensioner})


def _pending_member_request(db: Session, member: Member) -> bool:
    return db.execute(select(ApprovalRequest.id).where(
        ApprovalRequest.entity_type == "member", ApprovalRequest.entity_id == str(member.id),
        ApprovalRequest.status == ApprovalStatus.pending).limit(1)).first() is not None


def correct(db: Session, user: User, member: Member, data: MemberCorrectionIn) -> Member:
    """Applies the officer's correction at once. Same checks as a staff correction; a change that makes the
    member look like someone already on record is refused; bank changes notify the member as usual."""
    if member.status not in CORRECTABLE:
        raise HTTPException(status.HTTP_409_CONFLICT, f"The member is {members.STATUS_LABELS[member.status].lower()}, so the details can't be changed here — contact us")
    if _pending_member_request(db, member):
        raise HTTPException(status.HTTP_409_CONFLICT, "A change to this member is being checked — wait for it to be decided, then correct the details")
    fund = db.get(Fund, member.fund_id)
    before = members.values_of(member)
    given = data.model_dump()
    if given["bank_account_number"] is None and given["bank_id"] == member.bank_id:
        given["bank_account_number"] = member.bank_account_number  # left out: keep the number on record
    try:
        details = MemberDetailsIn(**{**{f: getattr(member, f) for f in members.DETAIL_FIELDS}, **given})
    except ValidationError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "; ".join(err["msg"].replace("Value error, ", "") for err in e.errors()))
    d = details.model_dump()
    changed = [k for k in members.DETAIL_FIELDS if audit._jsonable(d.get(k)) != before.get(k)]
    if not changed:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nothing has changed")
    members._check_details(db, fund, d, member)
    if {"id_number", "first_name", "last_name", "date_of_birth"} & set(changed):
        dups = members.find_duplicates(db, id_number=d["id_number"], first_name=d["first_name"], last_name=d["last_name"],
                                       date_of_birth=d["date_of_birth"], exclude_id=member.id)
        if dups:
            raise HTTPException(status.HTTP_409_CONFLICT, "With these details the member looks like someone already on record: "
                                + "; ".join(members._duplicate_lines(dups)) + ". Contact us if this is right.")
    old_email = member.email
    for field in changed:
        setattr(member, field, d[field])
    member.id_number_key = members.id_key(member.id_number)
    db.flush()
    after = members.values_of(member)
    audit.record(db, user.id, "member", member.id, "updated", before={k: before.get(k) for k in changed},
                 after={**{k: after.get(k) for k in changed}, "by": PORTAL_TAG}, fund_id=member.fund_id)
    if any(before.get(f) != after.get(f) for f in members.BANK_FIELDS):
        notifications.notify_member_bank_changed(db, member, [member.email, old_email])
    db.commit()
    db.refresh(member)
    return member


def cancel_problem(db: Session, member: Member) -> str | None:
    """Why the member can't be cancelled as added in error (None: they can). Only while nothing has been
    posted or scheduled for them: after that the record is part of the books and 'Has left' applies."""
    if member.status != MemberStatus.active:
        return f"The member is {members.STATUS_LABELS[member.status].lower()}"
    for model, what in ((ContributionScheduleLine, "is on a contribution schedule"), (MemberTransaction, "has transactions"),
                        (LedgerLine, "has entries in the books"), (BonusRunLine, "has had a bonus calculated")):
        if db.execute(select(model.id).where(model.member_id == member.id).limit(1)).first():
            return f"The member {what}, so the record must stay. If they have left, use “Has left”; otherwise contact us"
    if _pending_member_request(db, member):
        return "A change to this member is being checked — wait for it to be decided"
    return None


def cancel(db: Session, user: User, member: Member, note: str | None) -> Member:
    member = db.execute(select(Member).where(Member.id == member.id).with_for_update()).scalar_one()
    problem = cancel_problem(db, member)
    if problem:
        raise HTTPException(status.HTTP_409_CONFLICT, problem)
    when = date.today()
    reason = "Added in error — cancelled by the employer" + (f": {note.strip()}" if note and note.strip() else "")
    db.add(MemberStatusChange(member_id=member.id, from_status=member.status, to_status=MemberStatus.cancelled, effective_date=when,
                              reason=reason[:1000], requested_by_user_id=user.id, approved_by_user_id=user.id))
    before = member.status
    member.status, member.status_effective = MemberStatus.cancelled, when
    db.flush()
    audit.record(db, user.id, "member", member.id, "cancelled", before={"status": before.value},
                 after={"status": MemberStatus.cancelled.value, "reason": reason, "by": PORTAL_TAG}, fund_id=member.fund_id)
    db.commit()
    db.refresh(member)
    return member


def categories(db: Session, scheme: Scheme) -> list[dict]:
    return [{"id": c.id, "code": c.code, "name": c.name} for c in db.execute(
        select(BenefitCategory).where(BenefitCategory.scheme_id == scheme.id, BenefitCategory.status == CategoryStatus.active)
        .order_by(BenefitCategory.name)).scalars()]


# ---- requests


def new_member(db: Session, user: User, scheme: Scheme, data: dict, basic_salary: Decimal | None) -> Member:
    fund = db.get(Fund, scheme.fund_id)
    payload = MemberCreateIn(**{**data, "scheme_id": scheme.id, "account_code": None})
    return members.add_now(db, user, fund, payload, first_salary=basic_salary, source=f"Joined the fund (added by the employer, {PORTAL_TAG})")


def salary_change(db: Session, user: User, member: Member, data: SalaryIn) -> ApprovalRequest:
    request = member_records.propose_salary(db, user, member, data)
    return _tag(db, request, db.get(Scheme, member.scheme_id))


def exit_notice(db: Session, user: User, member: Member, *, last_day: date, reason: str, note: str | None) -> ApprovalRequest:
    if reason not in EXIT_REASONS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Choose why the member left")
    if member.status not in (MemberStatus.active, MemberStatus.inactive):
        raise HTTPException(status.HTTP_409_CONFLICT, f"The member is {members.STATUS_LABELS[member.status].lower()} — no notice is needed")
    if reason == "other" and not (note or "").strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Say why the member left")
    to = MemberStatus.deceased if reason == "died" else MemberStatus.inactive
    if to == member.status:
        raise HTTPException(status.HTTP_409_CONFLICT, "The member is already recorded as not contributing — ask us to start the claim")
    words = f"Employer exit notice: {EXIT_REASONS[reason].lower()}" + (" on " if reason == "died" else ", last working day ") + \
        f"{last_day:%d/%m/%Y}" + (f". {note.strip()}" if note and note.strip() else "")
    request = members.propose_status(db, user, member, StatusChangeIn(to_status=to, effective_date=last_day, reason=words[:1000]))
    request.payload = {**request.payload, "exit_reason": EXIT_REASONS[reason], "_exit_reason": reason,
                       "next_step": "Start the benefit claim"}
    return _tag(db, request, db.get(Scheme, member.scheme_id))


def request_row(db: Session, r: ApprovalRequest) -> dict:
    member_id = uuid.UUID(r.entity_id) if r.entity_type == "member" and r.entity_id else None
    return {"id": r.id, "kind": r.kind, "kind_label": KIND_LABELS.get(r.kind, r.kind), "summary": r.summary, "status": r.status,
            "created_at": r.created_at, "decided_at": r.reviewed_at, "comment": r.review_comment, "member_id": member_id,
            "requested_by": db.get(User, r.initiated_by_user_id).full_name if r.initiated_by_user_id else None}


def scheme_requests(db: Session, scheme: Scheme) -> list[dict]:
    since = date.today() - timedelta(days=365)
    rows = db.execute(select(ApprovalRequest).where(
        ApprovalRequest.payload["_scheme_id"].astext == str(scheme.id), ApprovalRequest.created_at >= since,
    ).order_by(ApprovalRequest.created_at.desc()).limit(200)).scalars()
    return [request_row(db, r) for r in rows]


def require_request(db: Session, user: User, request_id: uuid.UUID) -> ApprovalRequest:
    request = db.get(ApprovalRequest, request_id)
    scheme_id = (request.payload or {}).get("_scheme_id") if request else None
    if not scheme_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Request not found")
    portal.require_officer_scheme(db, user, uuid.UUID(scheme_id))
    return request


# ---- bulk upload


def require_import(db: Session, user: User, import_id: uuid.UUID) -> MemberImport:
    batch = db.get(MemberImport, import_id)
    if batch is None or batch.scheme_id is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Upload not found")
    portal.require_officer_scheme(db, user, batch.scheme_id)
    return batch


def submit_import(db: Session, user: User, batch: MemberImport) -> MemberImport:
    return member_import.import_now(db, user, batch)
