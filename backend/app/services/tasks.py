"""“My tasks”: what is waiting for the signed-in person, whoever they are (UAT 2026-11-18).

Everyone lands on a page that opens with this list — staff Home, the principal officer's My schemes, the
member's My pension. Each task says what to do, why, and links straight to the screen that does it.

- **action**: the person has to do something (confirm a payment, review a KYC, send this month's contributions);
- **waiting**: something of theirs is with someone else (a request awaiting a checker);
- **info**: worth knowing, nothing to do (a request turned down, with the reason).

Sources, by role (fund access applies to staff):
- any checker: approval requests they can approve (not their own);
- contributions officer: payment notices to confirm against the bank; schedules sent and waiting to be allocated;
  money confirmed but not yet placed with an employer;
- compliance: KYC applications to review; administrator: high-risk KYC awaiting senior approval;
- scheme setup: employer applications to set final terms for;
- principal officer: the month's contributions to send (or the submission in progress), schedules sent back for
  correction, declined payment notices, overdue contributions, KYC / employer applications to finish, member uploads
  not imported;
- member: beneficiaries to nominate, KYC to finish, own requests waiting or turned down.
"""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.approval import ApprovalRequest, ApprovalStatus
from app.models.contribution import (
    AllocationStatus, ContributionAllocation, ContributionReceipt, ContributionSchedule, ReceiptStatus, RemittanceSubmission,
    ScheduleSource, ScheduleStatus, SubmissionStatus,
)
from app.models.identity import User, UserRole
from app.models.kyc import ApplicationStatus, KycApplication
from app.models.member import BeneficiaryNomination, ImportStatus, MemberImport, MemberStatus
from app.models.scheme import EmployerApplication, EmployerApplicationStatus, Scheme
from app.services import approvals, fund_access, member_portal, periods, portal, receipts

LIMIT = 50
RECENT = timedelta(days=30)


def _money(d: Decimal | None) -> str:
    return f"MWK {d or 0:,.2f}"


def _task(kind: str, group: str, title: str, detail: str, link: str, action: str, *, state: str = "action",
          when: date | None = None, ref: str | None = None) -> dict:
    return {"id": f"{kind}:{ref or link}", "kind": kind, "group": group, "title": title, "detail": detail, "link": link,
            "action": action, "state": state, "date": when}


def _in_funds(column, funds):
    return True if funds is None else column.in_(funds)


# ---- staff


def _approvals(db: Session, user: User) -> list[dict]:
    out = []
    rows = db.execute(approvals.visible_query(db, user, ApprovalStatus.pending).limit(200)).scalars()
    for r in rows:
        if r.initiated_by_user_id == user.id:
            out.append(_task("approval.mine", "Your requests", f"Waiting for a checker: {r.summary}",
                             f"Sent {r.created_at:%d/%m/%Y}.", "/approvals?tab=mine", "View", state="waiting",
                             when=r.created_at.date(), ref=str(r.id)))
        elif approvals.can_review(db, user, r):
            out.append(_task("approval.review", "Approvals", r.summary, f"Sent {r.created_at:%d/%m/%Y} — needs your approval.",
                             "/approvals", "Review", when=r.created_at.date(), ref=str(r.id)))
    return out


def _contributions(db: Session, user: User, funds) -> list[dict]:
    out = []
    for r in db.execute(select(ContributionReceipt).where(
            ContributionReceipt.status == ReceiptStatus.notified, _in_funds(ContributionReceipt.fund_id, funds))
            .order_by(ContributionReceipt.created_at).limit(LIMIT)).scalars():
        scheme = db.get(Scheme, r.scheme_id) if r.scheme_id else None
        from app.services import submissions

        sub = submissions.for_receipt(db, r.id)
        sent = f" with {len(submissions.live_schedules(sub))} schedule(s)" if sub else ""
        out.append(_task("receipt.confirm", "Money received", f"Confirm payment notice {r.notice_number}"
                         + (f" from {scheme.name}" if scheme else ""),
                         f"{_money(r.notified_amount)} paid {r.payment_date:%d/%m/%Y}{sent} — check it against the bank statement.",
                         f"/contributions/receipts/{r.id}", "Confirm", when=r.created_at.date(), ref=str(r.id)))
    for r in db.execute(select(ContributionReceipt).where(
            ContributionReceipt.status == ReceiptStatus.confirmed, ContributionReceipt.scheme_id.is_(None),
            _in_funds(ContributionReceipt.fund_id, funds)).limit(LIMIT)).scalars():
        out.append(_task("receipt.identify", "Money received", f"Identify receipt {r.receipt_number}",
                         f"{_money(r.amount)} received {r.value_date:%d/%m/%Y} without an employer — place it with one.",
                         f"/contributions/receipts/{r.id}", "Identify", when=r.value_date, ref=str(r.id)))
    live = select(ContributionAllocation.schedule_id).where(
        ContributionAllocation.status.in_((AllocationStatus.pending_approval, AllocationStatus.posted)))
    for s in db.execute(select(ContributionSchedule).where(
            ContributionSchedule.status == ScheduleStatus.ready, ContributionSchedule.id.not_in(live),
            _in_funds(ContributionSchedule.fund_id, funds)).order_by(ContributionSchedule.submitted_at).limit(LIMIT)).scalars():
        scheme = db.get(Scheme, s.scheme_id)
        from app.services import allocations

        available = sum((a for _, a in allocations.candidate_receipts(db, s)), Decimal("0"))
        due = s.total + s.total_charges
        ready = available >= due
        out.append(_task("schedule.allocate", "Schedules", f"Allocate schedule {s.reference} — {scheme.name}",
                         f"{periods.label(s.contribution_month)}, {s.line_count} members, {_money(due)}. "
                         + ("Confirmed money covers it." if ready else f"Confirmed money so far {_money(available)} — confirm the payment first."),
                         f"/contributions/schedules/{s.id}", "Allocate" if ready else "Open", state="action" if ready else "waiting",
                         when=s.submitted_at.date() if s.submitted_at else None, ref=str(s.id)))
    return out


def _kyc_reviews(db: Session, user: User) -> list[dict]:
    statuses = []
    if user.has_role(UserRole.compliance):
        statuses += [ApplicationStatus.submitted, ApplicationStatus.in_review]
    if user.has_role(UserRole.admin):
        statuses.append(ApplicationStatus.awaiting_senior_approval)
    if not statuses:
        return []
    out = []
    for a in db.execute(select(KycApplication).where(KycApplication.status.in_(statuses)).order_by(KycApplication.updated_at).limit(LIMIT)).scalars():
        senior = a.status == ApplicationStatus.awaiting_senior_approval
        name = a.display_name or a.reference
        out.append(_task("kyc.review", "KYC", f"{'Approve high-risk' if senior else 'Review'} KYC: {name}",
                         "High risk — needs an administrator's approval." if senior else f"Sent {a.updated_at:%d/%m/%Y}.",
                         f"/kyc/{a.id}", "Review", when=a.updated_at.date(), ref=str(a.id)))
    return out


def _employer_applications(db: Session, user: User) -> list[dict]:
    if not user.has_role(UserRole.scheme_config_maker):
        return []
    out = []
    for a in db.execute(select(EmployerApplication).where(EmployerApplication.status == EmployerApplicationStatus.submitted)
                        .order_by(EmployerApplication.updated_at).limit(LIMIT)).scalars():
        out.append(_task("employer.review", "Onboarding", f"Set final terms: {(a.details.get("name") or a.reference)}",
                         f"Employer application sent {a.updated_at:%d/%m/%Y}.", f"/onboarding/applications/{a.id}", "Open",
                         when=a.updated_at.date(), ref=str(a.id)))
    return out


# ---- principal officer


def _officer(db: Session, user: User, today: date) -> list[dict]:
    out = []
    for scheme, _ in portal.officer_schemes(db, user):
        name = scheme.name
        draft = db.execute(select(RemittanceSubmission).where(RemittanceSubmission.scheme_id == scheme.id,
                                                              RemittanceSubmission.status == SubmissionStatus.draft)).scalars().first()
        if draft is not None:
            from app.services import submissions

            left = submissions.problems(draft)
            out.append(_task("submission.continue", name, f"Finish sending contributions ({', '.join(periods.label(s.contribution_month) for s in submissions.live_schedules(draft))})",
                             ("Still to do: " + "; ".join(left)) if left else "Ready — check and send it with the emailed code.",
                             f"/po/submissions/{draft.id}", "Continue", ref=str(draft.id)))
        else:
            now = portal.current_remittance(db, scheme, today)
            if now["stage"] in ("not_started", "payment_only"):
                days = now["days_to_due"]
                when = f"due {now['due_date']:%d/%m/%Y}" + (f" — {-days} days overdue" if days < 0 else "")
                out.append(_task("remittance.send", name, f"Send {periods.label(now['month'])} contributions",
                                 f"Schedule, payment and proof, {when}.", f"/po/schemes/{scheme.id}", "Send contributions",
                                 when=now["due_date"], ref=str(scheme.id)))
        for s in db.execute(select(ContributionSchedule).where(
                ContributionSchedule.scheme_id == scheme.id, ContributionSchedule.status == ScheduleStatus.draft,
                ContributionSchedule.source == ScheduleSource.portal, ContributionSchedule.submission_id.is_(None))).scalars():
            sent_back = s.submitted_at is None and s.updated_at.date() >= today - RECENT
            out.append(_task("schedule.fix", name, f"Schedule {s.reference} not sent",
                             f"{periods.label(s.contribution_month)}: {s.error_count} row(s) to fix." if s.error_count else
                             f"{periods.label(s.contribution_month)}: check it and send it.",
                             f"/po/schedules/{s.id}", "Open", ref=str(s.id)) if sent_back else None)
        for r in db.execute(select(ContributionReceipt).where(
                ContributionReceipt.scheme_id == scheme.id, ContributionReceipt.status == ReceiptStatus.rejected,
                ContributionReceipt.updated_at >= _since(today))).scalars():
            out.append(_task("receipt.declined", name, f"Payment notice {r.notice_number} declined",
                             r.rejection_reason or "The money wasn't found in the fund's bank account.",
                             f"/po/remittances/{r.id}", "Open", state="info", when=r.updated_at.date(), ref=str(r.id)))
        owed = portal.arrears_summary(db, scheme, today)
        if owed["total"] > 0:
            out.append(_task("arrears", name, f"Overdue contributions: {_money(owed['total'])}",
                             f"{owed['overdue_months']} month(s) not fully paid, the oldest {periods.label(owed['oldest_month'])}. "
                             "Send them as an arrears submission.", f"/po/schemes/{scheme.id}?tab=statements", "See arrears",
                             ref=str(scheme.id)))
        for i in db.execute(select(MemberImport).where(MemberImport.scheme_id == scheme.id, MemberImport.uploaded_by_user_id == user.id,
                                                       MemberImport.status == ImportStatus.validated)).scalars():
            out.append(_task("import.finish", name, f"Member upload {i.filename} not imported",
                             f"{i.valid_rows} of {i.total_rows} rows ready.", f"/po/member-imports/{i.id}", "Open", ref=str(i.id)))
    for a in db.execute(select(EmployerApplication).where(
            EmployerApplication.officer_user_id == user.id,
            EmployerApplication.status.in_((EmployerApplicationStatus.draft, EmployerApplicationStatus.returned)))).scalars():
        returned = a.status == EmployerApplicationStatus.returned
        out.append(_task("application.finish", "Applications", f"{'Returned: ' if returned else 'Finish '}employer application {(a.details.get("name") or a.reference)}",
                         "Sent back to you — see the note, correct it and send it again." if returned else "Not sent yet.",
                         f"/po/applications/{a.id}", "Open", ref=str(a.id)))
    out += _own_kyc(db, user, "/po/kyc/{id}")
    return [t for t in out if t]


def _since(today: date):
    from datetime import datetime, timezone

    return datetime.combine(today - RECENT, datetime.min.time(), tzinfo=timezone.utc)


def _own_kyc(db: Session, user: User, link: str) -> list[dict]:
    out = []
    for k in db.execute(select(KycApplication).where(
            KycApplication.applicant_user_id == user.id,
            KycApplication.status.in_((ApplicationStatus.draft, ApplicationStatus.returned)))).scalars():
        returned = k.status == ApplicationStatus.returned
        out.append(_task("kyc.finish", "KYC", "KYC returned to you" if returned else "Finish your KYC",
                         "Compliance sent it back — see what to change and send it again." if returned else "Not sent for review yet.",
                         link.format(id=k.id), "Open", ref=str(k.id)))
    return out


# ---- member


def _member(db: Session, user: User, today: date) -> list[dict]:
    out = []
    for m in member_portal.memberships(db, user):
        if m.status in (MemberStatus.exited, MemberStatus.deceased, MemberStatus.cancelled):
            continue
        has = db.execute(select(BeneficiaryNomination.id).where(BeneficiaryNomination.member_id == m.id,
                                                               BeneficiaryNomination.is_current.is_(True)).limit(1)).first()
        if not has:
            out.append(_task("beneficiaries", f"{m.account_code}", "Nominate your beneficiaries",
                             "Tell us who should receive your benefit if you die. It helps the trustees decide quickly.",
                             f"/member/{m.id}/beneficiaries", "Nominate", ref=str(m.id)))
    out += _own_kyc(db, user, "/member/kyc/{id}")
    return out


def _own_requests(db: Session, user: User, today: date) -> list[dict]:
    """A portal user's own requests: waiting for the administrator, or turned down recently (with the reason)."""
    out = []
    for r in db.execute(select(ApprovalRequest).where(
            ApprovalRequest.initiated_by_user_id == user.id,
            or_(ApprovalRequest.status == ApprovalStatus.pending,
                (ApprovalRequest.status == ApprovalStatus.rejected) & (ApprovalRequest.reviewed_at >= _since(today))))
            .order_by(ApprovalRequest.created_at.desc()).limit(LIMIT)).scalars():
        link = "/member" if user.has_any_role(UserRole.member, UserRole.individual) else f"/po/requests/{r.id}"
        if r.status == ApprovalStatus.pending:
            out.append(_task("request.waiting", "Your requests", r.summary, f"Sent {r.created_at:%d/%m/%Y} — being checked by your pension administrator.",
                             link, "View", state="waiting", when=r.created_at.date(), ref=str(r.id)))
        else:
            out.append(_task("request.rejected", "Your requests", f"Turned down: {r.summary}", r.review_comment or "No reason given.",
                             link, "View", state="info", when=r.reviewed_at.date() if r.reviewed_at else None, ref=str(r.id)))
    return out


def tasks_for(db: Session, user: User, today: date | None = None) -> list[dict]:
    today = today or receipts.today()
    out: list[dict] = []
    if user.is_staff:
        funds = fund_access.fund_ids_for(db, user)
        out += _approvals(db, user)
        if user.has_role(UserRole.contributions_officer):
            out += _contributions(db, user, funds)
        out += _kyc_reviews(db, user)
        out += _employer_applications(db, user)
    if user.has_role(UserRole.principal_officer):
        out += _officer(db, user, today)
        out += _own_requests(db, user, today)
    if user.has_any_role(UserRole.member, UserRole.individual):
        out += _member(db, user, today)
        out += _own_requests(db, user, today)
    order = {"action": 0, "waiting": 1, "info": 2}
    seen, unique = set(), []
    for t in sorted(out, key=lambda t: (order[t["state"]], t["date"] or date.max)):
        if t["id"] not in seen:
            seen.add(t["id"])
            unique.append(t)
    return unique
