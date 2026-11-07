"""The Audit screen's API, the IP on audit events, the new-administrator alert and the password policy."""
import pytest
from fastapi import HTTPException

from app.models.audit import AuditEvent
from app.models.identity import UserRole
from app.models.notification import NotificationOutbox, UserNotification
from app.services import audit, passwords
from tests.factories import auth_headers, make_user

NEW_USER = {"email": "new.officer@test.dev", "full_name": "New Officer", "roles": ["contributions_officer"]}
NEW_ADMIN = {"email": "new.admin@test.dev", "full_name": "New Admin", "roles": ["admin"]}


def _audit(client, user, **params):
    return client.get("/api/v1/audit", headers=auth_headers(user), params=params)


@pytest.mark.parametrize("role, allowed", [
    (UserRole.admin, True), (UserRole.auditor, True), (UserRole.contributions_officer, False),
    (UserRole.compliance, False), (UserRole.principal_officer, False), (UserRole.member, False),
])
def test_only_admins_and_auditors_read_the_audit_trail(client, db, role, allowed):
    user = make_user(db, role)
    assert _audit(client, user).status_code == (200 if allowed else 403)
    assert client.get("/api/v1/audit/filters", headers=auth_headers(user)).status_code == (200 if allowed else 403)


def test_audit_trail_cannot_be_changed_through_the_api(client, db):
    admin = make_user(db, UserRole.admin)
    client.post("/api/v1/users", headers=auth_headers(admin), json=NEW_USER)
    event = db.query(AuditEvent).filter_by(action="created", entity_type="user").one()
    for method in (client.post, client.put, client.delete):
        assert method(f"/api/v1/audit/{event.id}", headers=auth_headers(admin)).status_code in (404, 405)
    assert client.delete("/api/v1/audit", headers=auth_headers(admin)).status_code == 405


def test_new_user_shows_who_added_them_from_where(client, db):
    admin = make_user(db, UserRole.admin)
    auditor = make_user(db, UserRole.auditor)
    client.post("/api/v1/users", headers={**auth_headers(admin), "X-Forwarded-For": "10.1.2.3"}, json=NEW_USER)
    page = _audit(client, auditor, entity_type="user", action="created").json()
    assert page["total"] == 1
    event = page["items"][0]
    assert event["actor_email"] == admin.email
    assert event["entity_label"] == NEW_USER["email"]
    assert event["ip_address"] == "10.1.2.3"
    assert event["after"]["roles"] == ["contributions_officer"]


def test_person_filter_finds_events_by_and_about_someone(client, db):
    admin = make_user(db, UserRole.admin)
    bystander = make_user(db, UserRole.admin)
    client.post("/api/v1/users", headers=auth_headers(admin), json=NEW_USER)
    assert _audit(client, bystander, person="new.officer", action="created").json()["total"] == 1
    assert _audit(client, bystander, person=admin.email, action="created").json()["total"] == 1
    assert _audit(client, bystander, person=bystander.email, action="created").json()["total"] == 0


def test_date_filter_and_paging(client, db):
    admin = make_user(db, UserRole.admin)
    for n in range(3):
        audit.record(db, admin.id, "fund", f"x{n}", "paging_test")
    db.commit()
    assert _audit(client, admin, action="paging_test", date_to="2000-01-01").json()["total"] == 0
    page = _audit(client, admin, action="paging_test", limit=2).json()
    assert page["total"] == 3 and len(page["items"]) == 2
    assert len(_audit(client, admin, action="paging_test", limit=2, offset=2).json()["items"]) == 1
    filters = client.get("/api/v1/audit/filters", headers=auth_headers(admin)).json()
    assert "paging_test" in filters["actions"] and "fund" in filters["entity_types"]


def test_secrets_are_hidden_and_id_and_bank_numbers_masked(client, db):
    admin = make_user(db, UserRole.admin)
    audit.record(db, admin.id, "member", "not-a-uuid", "mask_test", before={"bank": {"account_number": "1000200300"}},
                 after={"national_id": "KGM-UAT-001", "password_hash": "abc", "code": "UMB01", "accounts": [{"account_number": "99887766"}]})
    db.commit()
    event = _audit(client, admin, action="mask_test").json()["items"][0]
    assert event["before"]["bank"]["account_number"] == "••••0300"
    assert event["after"]["national_id"] == "••••-001"
    assert event["after"]["password_hash"] == "••••"
    assert event["after"]["code"] == "UMB01"
    assert event["after"]["accounts"][0]["account_number"] == "••••7766"


def test_all_administrators_are_told_when_an_administrator_is_added(client, db):
    actor = make_user(db, UserRole.admin)
    other = make_user(db, UserRole.admin)
    finance = make_user(db, UserRole.finance)
    assert client.post("/api/v1/users", headers=auth_headers(actor), json=NEW_ADMIN).status_code == 201
    for admin in (actor, other):
        assert db.query(UserNotification).filter_by(user_id=admin.id, event="security.admin_added").count() == 1
        assert db.query(NotificationOutbox).filter_by(recipient_address=admin.email, event="security.admin_added").count() == 1
    assert db.query(NotificationOutbox).filter_by(recipient_address=NEW_ADMIN["email"], event="security.admin_added").count() == 0
    assert db.query(NotificationOutbox).filter_by(recipient_address=finance.email, event="security.admin_added").count() == 0


def test_no_alert_for_other_new_users(client, db):
    actor = make_user(db, UserRole.admin)
    assert client.post("/api/v1/users", headers=auth_headers(actor), json=NEW_USER).status_code == 201
    assert db.query(NotificationOutbox).filter_by(event="security.admin_added").count() == 0


@pytest.mark.parametrize("password", [
    "Short1aA",  # too short
    "alllowercase123",  # no capital
    "ALLUPPERCASE123",  # no small letter
    "NoNumbersInThisOne",  # no number
    "Password1234",  # common word and digits
    "P@ssw0rd2026!",  # the same, disguised
    "Welcome12345",
    "Pensionz2026",
    "Qwertyuiop12",  # keyboard row
    "Abcdefghij12",  # alphabet
    "Aaaaaaaaaaa1",  # hardly any different characters
    "A1234567890b",  # nearly all digits
    "Mercy-Lake-Sun-42",  # contains the name in the email
])
def test_weak_passwords_are_refused(password):
    with pytest.raises(HTTPException) as refused:
        passwords.check_policy(password, "mercy.tester@test.dev")
    assert refused.value.status_code == 400


@pytest.mark.parametrize("password", ["Blue-Kettle-Runs-42", "Tg7mQ2xLp9Zr", "Str0ng!Passw0rd"])
def test_strong_passwords_are_accepted(password):
    passwords.check_policy(password, "mercy.tester@test.dev")
