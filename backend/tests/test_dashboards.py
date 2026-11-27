"""Staff dashboards and the portal history series — as at 2 Nov 2026 (October's
contributions due 14 Nov). The world: one umbrella employer from 1 Jul 2026, two
members expected to pay 30,000 + 15,000 = 45,000 a month."""
from datetime import date
from decimal import Decimal

from app.models.contribution import ContributionReceipt, PaymentMethod, ReceiptSource, ReceiptStatus
from app.models.identity import UserRole
from app.models.member import MemberStatus
from app.services import dashboards
from tests.factories import auth_headers, make_fund, make_user
from tests.test_arrears import AS_AT, paid, staff, world  # noqa: F401 — fixtures

D = Decimal


def test_last_months_end_with_last_month():
    months = dashboards.last_months(AS_AT)
    assert len(months) == 12 and months[0] == date(2025, 11, 1) and months[-1] == date(2026, 10, 1)


def test_management_figures(db, world, staff):
    fund, scheme, people = world
    paid(db, fund, scheme, date(2026, 8, 1), [(people[0], D("10000"), D("20000")), (people[1], D("5000"), D("10000"))])
    paid(db, fund, scheme, date(2026, 10, 1), [(people[0], D("10000"), D("20000"))])
    people[1].status = MemberStatus.deferred
    db.flush()
    out = dashboards.management(db, staff, AS_AT)
    assert out["fund_count"] == 1 and out["employers"] == 1
    assert out["members"] == {"active": 1, "deferred": 1, "pensioners": 0, "exited": 0}
    by_month = {h["month"]: (h["expected"], h["paid"]) for h in out["history"]}
    assert by_month[date(2026, 6, 1)] == (D("0"), D("0"))
    assert by_month[date(2026, 8, 1)] == (D("45000"), D("45000"))
    # Arrears count a member in service until their exit date, so October expects 45,000 and got 30,000.
    assert out["collection"]["month"] == date(2026, 10, 1) and out["collection"]["rate"] == D("66.7")
    assert out["contributions_ytd"] == D("75000")
    assert out["total_arrears"] == sum((a["amount"] for a in out["ageing"]), D("0")) > 0
    assert out["top_arrears"][0]["employer"] == "Employer Ltd"


def test_management_only_counts_the_users_funds(db, world):
    other = make_user(db, UserRole.contributions_officer)
    make_fund(db, other)
    out = dashboards.management(db, other, AS_AT)
    assert out["fund_count"] == 1 and out["employers"] == 0 and out["history"][-1]["expected"] == 0


def test_contributions_month_view(db, world, staff):
    fund, scheme, people = world
    paid(db, fund, scheme, date(2026, 10, 1), [(people[0], D("10000"), D("20000")), (people[1], D("5000"), D("10000"))])
    db.add(ContributionReceipt(fund_id=fund.id, scheme_id=scheme.id, status=ReceiptStatus.notified, source=ReceiptSource.portal_notice,
                               notice_number="N1", payment_method=PaymentMethod.eft, notified_amount=D("1000"),
                               payment_date=date(2026, 11, 1), contribution_month=date(2026, 10, 1)))
    db.flush()
    out = dashboards.contributions(db, staff, AS_AT)
    row = out["employers"][0]
    assert (out["month"], row["stage"], row["expected"], row["allocated"]) == (date(2026, 10, 1), "allocated", D("45000"), D("45000"))
    assert out["rate"] == D("100.0") and out["stage_counts"]["allocated"] == 1
    assert out["queues"]["to_confirm"] == {"count": 1, "amount": D("1000")}


def test_dashboard_endpoints_access(client, db, world, staff):
    fund, _, _ = world
    assert client.get("/api/v1/dashboards/management", headers=auth_headers(staff)).status_code == 200
    assert client.get("/api/v1/dashboards/contributions", headers=auth_headers(staff)).status_code == 200
    officer = make_user(db, UserRole.principal_officer)
    assert client.get("/api/v1/dashboards/management", headers=auth_headers(officer)).status_code == 403
    assert client.get("/api/v1/dashboards/management").status_code == 401
    # A fund the user hasn't been given looks like it doesn't exist.
    outsider = make_user(db, UserRole.contributions_officer)
    r = client.get(f"/api/v1/dashboards/management?fund_id={fund.id}", headers=auth_headers(outsider))
    assert r.status_code == 404


def test_member_history_has_24_month_ends(db, world):
    _, _, people = world
    rows = dashboards.member_history(db, people[0], AS_AT)
    assert len(rows) == 24 and rows[-1]["month"] == date(2026, 11, 1) and rows[-1]["balance"] == D("0")


def test_po_dashboard_carries_history(db, world):
    from app.models.scheme import SchemeOfficer
    from app.services import portal

    fund, scheme, people = world
    officer = make_user(db, UserRole.principal_officer)
    db.add(SchemeOfficer(scheme_id=scheme.id, user_id=officer.id))
    paid(db, fund, scheme, date(2026, 9, 1), [(people[0], D("10000"), D("20000"))])
    db.flush()
    history = portal.dashboard(db, officer, AS_AT)["schemes"][0]["history"]
    sept = next(h for h in history if h["month"] == date(2026, 9, 1))
    assert (sept["expected"], sept["paid"], sept["members"]) == (D("45000"), D("30000"), 2)
