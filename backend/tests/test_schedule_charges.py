"""GLA, brokerage and admin charges on the schedule (remittance redesign, UAT 2026-11-08/18): each a % of the
member's monthly salary from the employer's "% of monthly salary" fee rules, paid by the employer on top of the
contributions, prefilled and checked per line, and posted to the insurer / broker / administrator accounts —
members are credited their full EE and ER. Each line carries a change status (NEW / AMEND / ACTIVE)."""
from datetime import date
from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.models.contribution import ScheduleSource
from app.models.fee import FeeBasis, FeeFrequency, FeePayer, FeeRule, FeeType
from app.models.ledger import GLAccount, LedgerLine
from app.models.member import Member, MemberSalary
from app.services import allocations, approvals, fee_rules, ledger, schedules
from app.services.io import contribution_schedule as io_schedule
from tests.test_allocations import MONTH, checker, confirmed_receipt, officer, ready_schedule, world  # noqa: F401 — fixtures

D = Decimal


def add_charges(db, fund, scheme, gla="1.2", brokerage="0.3", admin="2"):
    """Employer-specific % of salary rules. The admin rule replaces the fixture's fund-wide member-paid admin fee."""
    for code, ftype, rate in (("KGLA", FeeType.risk_premium, gla), ("KBRK", FeeType.brokerage, brokerage), ("KADM", FeeType.administration, admin)):
        if rate is None:
            continue
        db.add(FeeRule(fund_id=fund.id, scheme_id=scheme.id, code=code, name=f"{code} charge", fee_type=ftype, basis=FeeBasis.pct_salary,
                       rate=D(rate), payer=FeePayer.employer, frequency=FeeFrequency.per_contribution, effective_from=date(2020, 1, 1)))
    db.flush()


def test_prefilled_lines_carry_the_charges(db, officer, world):
    fund, scheme, people, _ = world
    add_charges(db, fund, scheme)
    s = schedules.create(db, officer, fund, scheme.id, MONTH, supplementary=False, source=ScheduleSource.manual, prefill=True)
    first = next(l for l in s.lines if l.member_id == people[0].id)  # salary 200,000
    assert (first.employee, first.employer) == (D("10000.00"), D("20000.00"))
    assert (first.gla, first.brokerage, first.admin) == (D("2400.00"), D("600.00"), D("4000.00"))
    assert first.grand_total == D("37000.00") and first.change == "ACTIVE"
    assert s.total == D("45000.00")  # contributions only: 30,000 + 15,000
    assert s.total_charges == D("10500.00")  # (2,400 + 600 + 4,000) + (1,200 + 300 + 2,000)
    assert all(not l.errors and not l.warnings for l in s.lines)


def test_charge_without_a_rule_is_an_error_and_a_wrong_amount_a_warning(db, officer, world):
    fund, scheme, people, _ = world
    add_charges(db, fund, scheme, brokerage=None)
    s = schedules.create(db, officer, fund, scheme.id, MONTH, supplementary=False, source=ScheduleSource.manual, prefill=True)
    line = next(l for l in s.lines if l.member_id == people[0].id)
    values = schedules.LineValues(line.account_code, None, None, line.pensionable_salary, line.employee, line.employer, D(0), D(0),
                                  gla=D("2000"), brokerage=D("500"), admin=D("4000"))
    s = schedules.update_line(db, s, line.id, values)
    line = next(l for l in s.lines if l.member_id == people[0].id)
    assert "No Brokerage rate is set up for this employer — leave Brokerage at 0 or ask us" in line.errors
    assert any(w.startswith("Expected GLA MWK 2,400.00 (1.2% of MWK 200,000.00)") for w in line.warnings)


def test_change_status_new_amend_active(db, officer, world):
    fund, scheme, people, _ = world
    people[0].date_joined_fund = MONTH  # joined this month
    db.add(MemberSalary(member_id=people[1].id, effective_from=MONTH, basic_salary=D("120000"), pensionable_salary=D("120000")))
    db.flush()
    s = schedules.create(db, officer, fund, scheme.id, MONTH, supplementary=False, source=ScheduleSource.manual, prefill=True)
    changes = {l.member_id: l.change for l in s.lines}
    assert changes == {people[0].id: "NEW", people[1].id: "AMEND"}


def test_allocation_credits_full_contributions_and_posts_charges_to_payables(db, officer, checker, world):
    fund, scheme, people, account = world
    add_charges(db, fund, scheme)
    schedule = ready_schedule(db, officer, fund, scheme)
    plan = allocations.plan_for(db, schedule)
    # The fixture's fund-wide fees: member-paid admin 1% is replaced by the employer's own admin rule; the employer-paid
    # 2% % of contributions GLA by the employer's GLA rule (same fee types); fund-paid AUM isn't charged here.
    assert {f.code: f.amount for f in plan.fees} == {"KGLA": D("3600.00"), "KBRK": D("900.00"), "KADM": D("6000.00")}
    assert plan.member_fees == D("0.00") and plan.net_to_members == D("45000.00")
    assert plan.needed == D("55500.00")  # 45,000 contributions + 10,500 charges
    receipt = confirmed_receipt(db, officer, checker, fund, scheme, account, "55500")
    request = allocations.propose(db, officer, schedule, None)
    approvals.approve(db, request.id, checker)
    by_code = {}
    for code in ("2000", "2400", "2420", "2500"):
        acct = db.execute(select(GLAccount).where(GLAccount.fund_id == fund.id, GLAccount.code == code)).scalar_one()
        by_code[code] = sum((l.credit - l.debit for l in db.execute(select(LedgerLine).where(LedgerLine.gl_account_id == acct.id)).scalars()), D(0))
    assert by_code == {"2000": D("45000.00"), "2400": D("3600.00"), "2420": D("900.00"), "2500": D("6000.00")}
    db.refresh(receipt)
    assert receipt.allocated_amount == D("55500.00")


def test_receipts_must_cover_the_charges_too(db, officer, checker, world):
    fund, scheme, people, account = world
    add_charges(db, fund, scheme)
    schedule = ready_schedule(db, officer, fund, scheme)
    confirmed_receipt(db, officer, checker, fund, scheme, account, "45000")  # contributions only
    with pytest.raises(HTTPException) as e:
        allocations.propose(db, officer, schedule, None)
    assert e.value.status_code == 409 and "MWK 10,500.00 short" in e.value.detail


def test_salary_rule_must_be_employer_paid_on_each_contribution(db, world):
    fund, scheme, _, _ = world
    values = {"code": "X", "name": "X", "scheme_id": scheme.id, "fee_type": FeeType.brokerage, "basis": FeeBasis.pct_salary, "rate": D("1"),
              "payer": FeePayer.member, "frequency": FeeFrequency.per_contribution, "effective_from": date(2026, 1, 1), "effective_to": None}
    with pytest.raises(HTTPException) as e:
        fee_rules._validate(db, fund, values, None)
    assert "paid by the employer" in e.value.detail
    with pytest.raises(HTTPException) as e:
        fee_rules._validate(db, fund, {**values, "payer": FeePayer.employer, "frequency": FeeFrequency.monthly}, None)
    assert "% of monthly salary fee is charged on each contribution" in e.value.detail
    fee_rules._validate(db, fund, {**values, "payer": FeePayer.employer}, None)  # fine


def test_upload_reads_the_new_layout_and_the_old_headings(db, officer, world):
    fund, scheme, people, _ = world
    add_charges(db, fund, scheme)
    _, content = schedules.template_for(db, fund, scheme.id, MONTH)
    s = schedules.create(db, officer, fund, scheme.id, MONTH, supplementary=False, source=ScheduleSource.manual)
    s = schedules.upload(db, officer, s, "schedule.xlsx", content)  # the template as sent: totals row and spare rows skipped
    assert s.line_count == 2 and s.error_count == 0 and s.total_charges == D("10500.00")
    old = "Account code,Employee contribution,Employer contribution\nEMP010001,10000,20000\n".encode()
    rows = io_schedule.read("old.csv", old)
    assert rows == [(2, {"account_code": "EMP010001", "employee": "10000", "employer": "20000"})]
