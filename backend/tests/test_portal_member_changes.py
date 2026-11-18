"""Principal officer: viewing a member's details, correcting them and cancelling a member added in
error — all applied at once, without a checker, and recorded in the audit trail (UAT 2026-11-18)."""
from datetime import date

from app.models.audit import AuditEvent
from app.models.contribution import ContributionSchedule, ContributionScheduleLine, ScheduleSource
from app.models.member import Member, MemberStatus, MemberStatusChange
from app.models.reference import Bank
from app.services import arrears, schedules
from tests.factories import auth_headers
from tests.test_members import body, checker, create, maker, setup  # noqa: F401 — fixtures
from tests.test_portal_members import PO, member, new_member_body, officer  # noqa: F401 — fixtures


def _form(detail: dict, **changes) -> dict:
    """The correction form as the screen sends it: every field, current values, plus the changes."""
    p = detail["person"]
    keys = ("salutation", "first_name", "other_names", "last_name", "maiden_name", "gender", "date_of_birth", "nationality", "id_type",
            "id_number", "employee_no", "civil_status_current", "date_joined_employer", "mobile", "telephone", "email", "physical_address",
            "postal_address", "bank_id", "bank_branch_id", "bank_account_name", "next_of_kin_name", "next_of_kin_relationship",
            "next_of_kin_phone")
    return {**{k: p[k] for k in keys}, **changes}


def _detail(client, officer, member) -> dict:
    response = client.get(f"{PO}/members/{member.id}", headers=auth_headers(officer))
    assert response.status_code == 200, response.text
    return response.json()


def test_officer_sees_the_details_with_the_account_number_masked(client, db, officer, member):
    bank = db.query(Bank).first()
    member.bank_id, member.bank_account_number, member.mobile = bank.id, "1002003004", "+265 999 000 111"
    db.flush()
    detail = _detail(client, officer, member)
    p = detail["person"]
    assert p["first_name"] == member.first_name and p["id_number"] == member.id_number and p["mobile"] == "+265 999 000 111"
    assert p["bank_label"] == bank.name and p["bank_account_number_masked"] == "•••• 3004"
    assert "bank_account_number" not in p and "balance" not in detail
    assert detail["can_correct"] and detail["can_cancel"] and detail["cannot_cancel_reason"] is None


def test_correction_applies_at_once_and_is_audited(client, db, officer, member):
    bank = db.query(Bank).first()
    member.bank_id, member.bank_account_number = bank.id, "1002003004"
    db.flush()
    detail = _detail(client, officer, member)
    response = client.put(f"{PO}/members/{member.id}", headers=auth_headers(officer),
                          json=_form(detail, last_name="Banda-Phiri", mobile="+265 888 222 333", id_number="NEW-123"))
    assert response.status_code == 200, response.text
    db.refresh(member)
    assert (member.last_name, member.mobile, member.id_number) == ("Banda-Phiri", "+265 888 222 333", "NEW-123")
    assert member.id_number_key == "NEW123"
    assert member.bank_account_number == "1002003004"  # number left out: kept
    event = db.query(AuditEvent).filter_by(entity_type="member", entity_id=str(member.id), action="updated").one()
    assert event.actor_user_id == officer.id and event.after["last_name"] == "Banda-Phiri" and "first_name" not in event.after
    # Nothing changed → refused; a bad value → a plain message.
    again = client.put(f"{PO}/members/{member.id}", headers=auth_headers(officer), json=_form(response.json()))
    assert again.status_code == 400 and again.json()["detail"] == "Nothing has changed"
    bad = client.put(f"{PO}/members/{member.id}", headers=auth_headers(officer), json=_form(response.json(), gender="x"))
    assert bad.status_code == 400 and "female or male" in bad.json()["detail"]


def test_new_bank_number_replaces_the_old_one(client, db, officer, member):
    bank = db.query(Bank).first()
    detail = _detail(client, officer, member)
    response = client.put(f"{PO}/members/{member.id}", headers=auth_headers(officer),
                          json=_form(detail, bank_id=str(bank.id), bank_account_name="T Phiri", bank_account_number="5556667778"))
    assert response.status_code == 200, response.text
    db.refresh(member)
    assert member.bank_account_number == "5556667778"
    assert response.json()["person"]["bank_account_number_masked"] == "•••• 7778"


def test_correction_that_matches_another_member_is_refused(client, db, setup, officer, member):
    _, scheme, category = setup
    other = client.post(f"{PO}/schemes/{scheme.id}/members", headers=auth_headers(officer), json=new_member_body(category)).json()
    detail = _detail(client, officer, member)
    response = client.put(f"{PO}/members/{member.id}", headers=auth_headers(officer), json=_form(detail, id_number="PO-7781"))
    assert response.status_code == 409 and other["account_code"] in response.json()["detail"]


def test_cancel_added_in_error_then_add_again(client, db, setup, officer, member):
    fund, scheme, category = setup
    response = client.post(f"{PO}/members/{member.id}/cancel", headers=auth_headers(officer), json={"note": "wrong person"})
    assert response.status_code == 200, response.text
    out = response.json()
    assert out["status"] == "cancelled" and out["status_label"] == "Cancelled (added in error)"
    assert not out["can_cancel"] and not out["can_correct"] and not out["can_change_salary"] and not out["can_give_notice"]
    db.refresh(member)
    change = db.query(MemberStatusChange).filter_by(member_id=member.id, to_status=MemberStatus.cancelled).one()
    assert "wrong person" in change.reason and change.requested_by_user_id == officer.id
    assert db.query(AuditEvent).filter_by(entity_type="member", entity_id=str(member.id), action="cancelled").one().actor_user_id == officer.id
    # Gone from the current list, schedules and arrears; still found when former members are shown.
    current = client.get(f"{PO}/schemes/{scheme.id}/members", headers=auth_headers(officer)).json()
    assert all(r["id"] != str(member.id) for r in current)
    everyone = client.get(f"{PO}/schemes/{scheme.id}/members", headers=auth_headers(officer), params={"current_only": "false"}).json()
    assert any(r["id"] == str(member.id) for r in everyone)
    assert member not in schedules.expected_members(db, scheme, member.date_joined_fund)
    assert not arrears.in_service(member, member.date_joined_fund)
    # The same person can be added again: the cancelled record doesn't count as a duplicate.
    again = client.post(f"{PO}/schemes/{scheme.id}/members", headers=auth_headers(officer),
                        json=new_member_body(category, first_name=member.first_name, last_name=member.last_name,
                                             date_of_birth=str(member.date_of_birth), id_number=member.id_number, employee_no="E-300"))
    assert again.status_code == 201, again.text
    # Can't cancel twice or correct a cancelled member.
    assert client.post(f"{PO}/members/{member.id}/cancel", headers=auth_headers(officer), json={}).status_code == 409
    assert client.put(f"{PO}/members/{member.id}", headers=auth_headers(officer), json=_form(out, mobile="1")).status_code == 409


def test_cancel_refused_once_anything_is_scheduled(client, db, setup, officer, member):
    fund, scheme, _ = setup
    assert _detail(client, officer, member)["can_cancel"]
    schedule = ContributionSchedule(fund_id=fund.id, scheme_id=scheme.id, contribution_month=date(2026, 10, 1), reference="S10",
                                    source=ScheduleSource.upload)
    db.add(schedule)
    db.flush()
    db.add(ContributionScheduleLine(schedule_id=schedule.id, row_no=1, member_id=member.id, account_code=member.account_code))
    db.flush()
    detail = _detail(client, officer, member)
    assert not detail["can_cancel"] and "is on a contribution schedule" in detail["cannot_cancel_reason"]
    response = client.post(f"{PO}/members/{member.id}/cancel", headers=auth_headers(officer), json={})
    assert response.status_code == 409 and "Has left" in response.json()["detail"]
    db.refresh(member)
    assert member.status == MemberStatus.active


def test_other_employers_officer_cannot_change_or_cancel(client, db, setup, member, maker):
    from tests.factories import make_user
    from app.models.identity import UserRole
    stranger = make_user(db, UserRole.principal_officer)
    detail_put = client.put(f"{PO}/members/{member.id}", headers=auth_headers(stranger), json={"first_name": "X", "last_name": "Y",
                                                                                                  "gender": "male", "date_of_birth": "1990-01-01"})
    assert detail_put.status_code in (403, 404)
    assert client.post(f"{PO}/members/{member.id}/cancel", headers=auth_headers(stranger), json={}).status_code in (403, 404)
    assert client.post(f"{PO}/members/{member.id}/cancel", headers=auth_headers(maker), json={}).status_code == 403
    assert db.get(Member, member.id).status == MemberStatus.active
