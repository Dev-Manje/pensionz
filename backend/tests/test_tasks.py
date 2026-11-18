"""My tasks (UAT 2026-11-18): every signed-in person lands on a list of what is waiting for them."""
from datetime import date

import pytest

from app.models.identity import UserRole
from app.services import receipts
from tests.factories import auth_headers, make_user
from tests.test_arrears import staff, world  # noqa: F401 — fixtures
from tests.test_portal_remittances import PDF, PO, code_for, contributions, memory_storage, officer, scheme  # noqa: F401 — fixtures


@pytest.fixture(autouse=True)
def today(monkeypatch):
    monkeypatch.setattr(receipts, "today", lambda: date(2026, 11, 18))  # October 2026 is due


def tasks(client, user):
    r = client.get("/api/v1/me/tasks", headers=auth_headers(user))
    assert r.status_code == 200, r.text
    return r.json()


def test_officer_is_asked_to_send_then_continue_and_staff_to_confirm(client, db, scheme, officer, contributions):
    first = tasks(client, officer)
    send = next(t for t in first if t["kind"] == "remittance.send")
    assert send["title"] == "Send Oct 2026 contributions" and send["state"] == "action" and send["link"] == f"/po/schemes/{scheme.id}"
    assert send["group"] == scheme.name

    sub = client.post(f"{PO}/schemes/{scheme.id}/submissions", headers=auth_headers(officer), json={"kind": "normal", "months": ["2026-10-01"]}).json()
    cont = next(t for t in tasks(client, officer) if t["kind"] == "submission.continue")
    assert cont["link"] == f"/po/submissions/{sub['id']}" and "Attach the proof of payment" in cont["detail"]
    assert not any(t["kind"] == "remittance.send" for t in tasks(client, officer))

    client.put(f"{PO}/submissions/{sub['id']}/payment", headers=auth_headers(officer),
               json={"amount": "45000.00", "payment_date": "2026-11-10", "payment_method": "eft"})
    client.post(f"{PO}/submissions/{sub['id']}/proof", headers=auth_headers(officer), files={"file": ("slip.pdf", PDF, "application/pdf")})
    sent = client.post(f"{PO}/submissions/{sub['id']}/submit", headers=auth_headers(officer), json={"code": code_for(client, db, officer)})
    assert sent.status_code == 200, sent.text

    staff_tasks = tasks(client, contributions)
    confirm = next(t for t in staff_tasks if t["kind"] == "receipt.confirm")
    assert confirm["title"].startswith("Confirm payment notice") and scheme.name in confirm["title"]
    assert "with 1 schedule(s)" in confirm["detail"] and confirm["link"] == f"/contributions/receipts/{sent.json()['receipt_id']}"
    allocate = next(t for t in staff_tasks if t["kind"] == "schedule.allocate")
    assert allocate["state"] == "waiting" and "confirm the payment first" in allocate["detail"]  # money not confirmed yet
    # Actions come before things that are waiting.
    states = [t["state"] for t in staff_tasks]
    assert states == sorted(states, key=["action", "waiting", "info"].index)


def test_checker_sees_requests_to_approve_and_maker_sees_their_own(client, db, scheme, officer):
    from app.services import fund_access

    checker_user = make_user(db, UserRole.member_checker)
    fund_access.grant(db, checker_user.id, scheme.fund_id, None)
    db.flush()
    outsider = make_user(db, UserRole.member_checker)  # no access to this fund
    salary = client.post(f"{PO}/members/{_member_id(db, scheme)}/salary", headers=auth_headers(officer),
                         json={"effective_from": "2026-11-01", "basic_salary": "250000"})
    assert salary.status_code == 202, salary.text
    review = [t for t in tasks(client, checker_user) if t["kind"] == "approval.review"]
    assert review and review[0]["link"] == "/approvals"
    assert not [t for t in tasks(client, outsider) if t["kind"] == "approval.review"]
    mine = [t for t in tasks(client, officer) if t["kind"] == "request.waiting"]
    assert mine and mine[0]["state"] == "waiting"


def _member_id(db, scheme):
    from app.models.member import Member

    return str(db.query(Member).filter_by(scheme_id=scheme.id).order_by(Member.account_code).first().id)


def test_member_is_asked_to_nominate_beneficiaries(client, db, scheme):
    from app.models.member import Member

    member_user = make_user(db, UserRole.member)
    m = db.query(Member).filter_by(scheme_id=scheme.id).first()
    m.portal_user_id = member_user.id
    db.flush()
    nominate = [t for t in tasks(client, member_user) if t["kind"] == "beneficiaries"]
    assert nominate and nominate[0]["link"] == f"/member/{m.id}/beneficiaries" and nominate[0]["state"] == "action"


def test_nothing_to_do_is_an_empty_list(client, db):
    assert tasks(client, make_user(db, UserRole.auditor)) == []
