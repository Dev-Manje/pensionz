"""The officer's combined contribution submission (remittance redesign, UAT 2026-11-08/18): schedule(s) →
payment + proof → new members' documents → one code → one acknowledgement. Employer EMP01 (joined the fund
07/2026) has two members on 5% / 10% of 200,000 and 100,000; GLA 1%, brokerage 0.5%, admin 2% of salary."""
from datetime import date
from decimal import Decimal

import pytest

from app.models.contribution import ContributionReceipt, ContributionSchedule, ReceiptStatus, RemittanceSubmission, ScheduleStatus
from app.models.fee import FeeBasis, FeeFrequency, FeePayer, FeeRule, FeeType
from app.models.identity import UserRole
from app.models.notification import UserNotification
from app.services import receipts
from app.services.io import receipt_document
from tests.factories import auth_headers, make_user
from tests.test_arrears import staff, world  # noqa: F401 — fixtures
from tests.test_portal_remittances import PDF, PO, code_for, contributions, memory_storage, officer, scheme  # noqa: F401 — fixtures

D = Decimal
OCT, SEP, AUG = "2026-10-01", "2026-09-01", "2026-08-01"


@pytest.fixture(autouse=True)
def charges(db, scheme):
    for code, ftype, rate in (("GLA", FeeType.risk_premium, "1"), ("BRK", FeeType.brokerage, "0.5"), ("ADM", FeeType.administration, "2")):
        db.add(FeeRule(fund_id=scheme.fund_id, scheme_id=scheme.id, code=code, name=code, fee_type=ftype, basis=FeeBasis.pct_salary,
                       rate=D(rate), payer=FeePayer.employer, frequency=FeeFrequency.per_contribution, effective_from=date(2026, 1, 1)))
    db.flush()


@pytest.fixture(autouse=True)
def today(monkeypatch):
    monkeypatch.setattr(receipts, "today", lambda: date(2026, 11, 18))  # the month due is October 2026


def start(client, user, scheme, kind="normal", months=(OCT,)):
    return client.post(f"{PO}/schemes/{scheme.id}/submissions", headers=auth_headers(user), json={"kind": kind, "months": list(months)})


def pay(client, user, sid, amount="52500.00"):
    r = client.put(f"{PO}/submissions/{sid}/payment", headers=auth_headers(user),
                   json={"amount": amount, "payment_date": "2026-11-10", "payment_method": "eft", "payer_reference": "EMP01-OCT"})
    assert r.status_code == 200, r.text
    r = client.post(f"{PO}/submissions/{sid}/proof", headers=auth_headers(user), files={"file": ("slip.pdf", PDF, "application/pdf")})
    assert r.status_code == 200, r.text
    return r.json()


def test_normal_submission_end_to_end(client, db, scheme, officer, contributions):
    r = start(client, officer, scheme)
    assert r.status_code == 201, r.text
    sub = r.json()
    assert sub["status"] == "draft" and sub["kind"] == "normal" and len(sub["schedules"]) == 1
    # 45,000 contributions + (2,000 + 1,000 + 4,000) + (1,000 + 500 + 2,000) charges
    assert (D(sub["contributions"]), D(sub["charges"]), D(sub["due"])) == (D("45000.00"), D("10500.00"), D("55500.00"))
    assert sub["new_members"] == [] and sub["problems"] == ["Give the payment details: amount, date and how it was paid",
                                                            "Attach the proof of payment"]
    # The draft's own spreadsheet: rates row, the employer's charges.
    xl = client.get(f"{PO}/schedules/{sub['schedules'][0]['id']}/spreadsheet", headers=auth_headers(officer))
    assert xl.status_code == 200 and xl.content[:2] == b"PK"
    # Not ready yet: refused before the code is asked for.
    early = client.post(f"{PO}/submissions/{sub['id']}/submit", headers=auth_headers(officer), json={"code": "123456"})
    assert early.status_code == 400 and "Attach the proof of payment" in early.json()["detail"]

    sub = pay(client, officer, sub["id"], "55500.00")
    assert sub["problems"] == [] and sub["proof_filename"] == "slip.pdf"
    sent = client.post(f"{PO}/submissions/{sub['id']}/submit", headers=auth_headers(officer), json={"code": code_for(client, db, officer)})
    assert sent.status_code == 200, sent.text
    out = sent.json()
    assert out["status"] == "submitted" and "-N" in out["notice_number"] and out["problems"] == []
    receipt = db.get(ContributionReceipt, out["receipt_id"])
    assert receipt.status == ReceiptStatus.notified and receipt.notified_amount == D("55500.00")
    assert receipt.contribution_month == date(2026, 10, 1) and receipt.proof_filename == "slip.pdf" and receipt.proof_storage_key
    schedule = db.get(ContributionSchedule, out["schedules"][0]["id"])
    assert schedule.status == ScheduleStatus.ready and schedule.submission_id == db.get(RemittanceSubmission, out["id"]).id
    # Staff see it on the payment notice, and are told.
    staff_view = client.get(f"/api/v1/receipts/{receipt.id}", headers=auth_headers(contributions)).json()
    assert staff_view["submission"]["kind"] == "normal" and D(staff_view["submission"]["due"]) == D("55500.00")
    assert [s["reference"] for s in staff_view["submission"]["schedules"]] == [schedule.reference]
    assert db.query(UserNotification).filter_by(user_id=contributions.id, event="submission.received").count() == 1
    # One acknowledgement that lists what was sent.
    sent_with = receipt_document.sent_with(db, receipt)
    assert sent_with["schedules"][0][:3] == (schedule.reference, "Oct 2026", 2) and sent_with["due"] == D("55500.00")
    pdf = client.get(f"{PO}/remittances/{receipt.id}/document", headers=auth_headers(officer))
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    # Sent: nothing can change any more.
    assert client.post(f"{PO}/submissions/{out['id']}/cancel", headers=auth_headers(officer)).status_code == 409


def test_documents_are_required_for_new_members(client, db, world, scheme, officer):
    world[2][0].date_joined_fund = date(2026, 10, 1)  # joins the fund in October → NEW
    db.flush()
    sub = start(client, officer, scheme).json()
    assert len(sub["new_members"]) == 1 and sub["new_members"][0].startswith("EMP010001")
    sub = pay(client, officer, sub["id"])
    assert sub["problems"] == ["Attach the new members' documents"]
    bad = client.post(f"{PO}/submissions/{sub['id']}/documents", headers=auth_headers(officer), files={"file": ("x.txt", b"hello", "text/plain")})
    assert bad.status_code == 400 and "PDF or a photo" in bad.json()["detail"]
    ok = client.post(f"{PO}/submissions/{sub['id']}/documents", headers=auth_headers(officer),
                     files={"file": ("forms.pdf", PDF, "application/pdf")})
    assert ok.status_code == 200 and ok.json()["problems"] == [] and ok.json()["documents_filename"] == "forms.pdf"
    got = client.get(f"{PO}/submissions/{sub['id']}/documents", headers=auth_headers(officer))
    assert got.status_code == 200 and got.content == PDF


def test_arrears_cover_several_earlier_months(client, db, scheme, officer):
    assert start(client, officer, scheme, "normal", (SEP, OCT)).status_code == 400
    assert "send Oct 2026 as a normal submission" in start(client, officer, scheme, "arrears", (OCT,)).json()["detail"]
    r = start(client, officer, scheme, "arrears", (SEP, AUG))
    assert r.status_code == 201, r.text
    sub = r.json()
    assert sub["months"] == [AUG, SEP] and [s["month"] for s in sub["schedules"]] == [AUG, SEP]
    assert D(sub["due"]) == D("111000.00")  # two months of 55,500
    # One submission at a time per employer.
    again = start(client, officer, scheme)
    assert again.status_code == 409 and "continue it or cancel it" in again.json()["detail"]
    draft = client.get(f"{PO}/schemes/{scheme.id}/submissions/draft", headers=auth_headers(officer)).json()
    assert draft["id"] == sub["id"]
    cancelled = client.post(f"{PO}/submissions/{sub['id']}/cancel", headers=auth_headers(officer))
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"
    assert {s.status for s in db.query(ContributionSchedule).filter_by(submission_id=sub["id"])} == {ScheduleStatus.cancelled}
    assert client.get(f"{PO}/schemes/{scheme.id}/submissions/draft", headers=auth_headers(officer)).json() is None


def test_a_month_that_already_has_a_schedule_is_refused_whole(client, db, scheme, officer):
    assert client.post(f"{PO}/schemes/{scheme.id}/schedules", headers=auth_headers(officer),
                       json={"contribution_month": SEP}).status_code == 201
    r = start(client, officer, scheme, "arrears", (AUG, SEP))
    assert r.status_code == 409 and "already has a schedule for Sep 2026" in r.json()["detail"]
    assert db.query(RemittanceSubmission).filter_by(scheme_id=scheme.id).count() == 0
    assert db.query(ContributionSchedule).filter_by(scheme_id=scheme.id, contribution_month=date(2026, 8, 1)).count() == 0


def test_other_employers_and_staff_are_kept_out(client, db, scheme, officer, contributions):
    sub = start(client, officer, scheme).json()
    stranger = make_user(db, UserRole.principal_officer)
    for method, path in (("get", f"{PO}/submissions/{sub['id']}"), ("post", f"{PO}/submissions/{sub['id']}/cancel")):
        assert getattr(client, method)(path, headers=auth_headers(stranger)).status_code == 404
    assert client.get(f"{PO}/submissions/{sub['id']}", headers=auth_headers(contributions)).status_code == 403
    assert start(client, stranger, scheme).status_code == 404


def test_cancelled_draft_does_not_shift_the_reference(client, db, scheme, officer):
    first = start(client, officer, scheme).json()
    assert first["schedules"][0]["reference"] == "EMP01-202610"
    client.post(f"{PO}/submissions/{first['id']}/cancel", headers=auth_headers(officer))
    again = start(client, officer, scheme).json()
    assert again["schedules"][0]["reference"] == "EMP01-202610"  # not "-S1": that means supplementary
