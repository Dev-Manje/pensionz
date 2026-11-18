"""Bulk member upload and application form (FR-MEM-006, FR-MEM-007)."""
import io
from datetime import date
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from app.models.member import ImportStatus, Member, MemberImport, MemberSalary
from app.services.io import member_import
from tests.factories import auth_headers
from tests.test_members import approve, body, checker, create, maker, setup  # noqa: F401 — fixtures


def _filled(client, user, scheme, rows: list[dict]) -> bytes:
    response = client.get("/api/v1/members/import-template", headers=auth_headers(user), params={"scheme_id": str(scheme.id)})
    assert response.status_code == 200
    wb = load_workbook(io.BytesIO(response.content))
    ws = wb["Members"]
    headers = [c.value.replace(" *", "") for c in ws[1]]
    for r, row in enumerate(rows, start=2):
        for key, value in row.items():
            label = next(c.label for c in member_import.COLUMNS if c.key == key)
            ws.cell(row=r, column=headers.index(label) + 1, value=value)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _upload(client, user, scheme, content, name="members.xlsx"):
    return client.post("/api/v1/members/imports", headers=auth_headers(user), data={"scheme_id": str(scheme.id)},
                       files={"file": (name, content, "application/octet-stream")})


GOOD = {"first_name": "Alinafe", "last_name": "Zulu", "gender": "F", "date_of_birth": date(1992, 4, 3), "id_type": "National ID",
        "id_number": "IMP-001", "category_code": "STF", "date_joined_fund": "2025-01-01", "basic_salary": "450,000",
        "bank_name": "National Bank of Malawi", "next_of_kin_relationship": "Spouse", "nationality": "Malawi"}


def test_template_lists_categories_and_guide(client, maker, setup):
    fund, scheme, category = setup
    content = client.get("/api/v1/members/import-template", headers=auth_headers(maker), params={"scheme_id": str(scheme.id)}).content
    wb = load_workbook(io.BytesIO(content))
    assert wb.sheetnames == ["Members", "Guide", "Lists"]
    assert wb["Lists"].sheet_state == "hidden"
    assert wb["Members"]["E1"].value == "First name *"
    guide = [c.value for c in wb["Guide"]["A"]]
    assert "Category code — allowed values" in guide and "STF" in guide


def test_template_has_drop_downs_for_nationality_and_bank(client, maker, setup):
    """UAT-012: nationality and bank are picked from a list, not guessed."""
    fund, scheme, category = setup
    wb = load_workbook(io.BytesIO(client.get("/api/v1/members/import-template", headers=auth_headers(maker),
                                             params={"scheme_id": str(scheme.id)}).content))
    members_ws, lists = wb["Members"], wb["Lists"]
    headers = [c.value.replace(" *", "") for c in members_ws[1]]
    by_column = {}
    for dv in members_ws.data_validations.dataValidation:
        column = str(dv.sqref).split(":")[0].rstrip("0123456789")
        by_column[headers[members_ws[f"{column}1"].column - 1]] = dv.formula1
    for label in ("Nationality", "Bank", "Gender", "Title", "ID type", "Category code"):
        assert label in by_column, label
        assert by_column[label].startswith("Lists!$")
    nationality_col = by_column["Nationality"].split("$")[1]
    countries = [c.value for c in lists[nationality_col][1:] if c.value]
    assert "Malawi" in countries


def test_dash_only_cells_and_rows_count_as_empty(client, db, maker, setup):
    """UAT-011: a stray "-" doesn't make an empty row a member, nor break an optional date."""
    fund, scheme, category = setup
    rows = [{**GOOD, "date_joined_employer": "-", "maiden_name": "—"}, {}, {}, {"date_joined_fund": "-"}]
    response = _upload(client, maker, scheme, _filled(client, maker, scheme, rows))
    assert response.status_code == 201, response.text
    batch = response.json()
    assert (batch["total_rows"], batch["valid_rows"]) == (1, 1), batch["rows"]


def test_upload_reports_row_errors_and_in_file_duplicates(client, db, maker, setup):
    fund, scheme, category = setup
    rows = [GOOD,
            {**GOOD, "id_number": "IMP-002"},  # same name + DOB as row 2
            {**GOOD, "first_name": "Bad", "gender": "X", "date_of_birth": "31/31/1990", "id_number": "IMP-003"},
            {**GOOD, "first_name": "NoCat", "category_code": "ZZZ", "id_number": "IMP-004"},
            {**GOOD, "first_name": "Child", "date_of_birth": date(2015, 1, 1), "id_number": "IMP-005"}]
    response = _upload(client, maker, scheme, _filled(client, maker, scheme, rows))
    assert response.status_code == 201, response.text
    batch = response.json()
    assert (batch["total_rows"], batch["valid_rows"]) == (5, 1)
    errors = {r["row"]: r["errors"] for r in batch["rows"]}
    assert errors[2] == []
    assert errors[3] == ["Same name and date of birth as row 2"]
    assert any("Gender" in e for e in errors[4]) and any("isn't a date" in e for e in errors[4])
    assert errors[5] == ["Category “ZZZ” isn't a category of this employer"]
    assert "accepts members from age 18" in errors[6][0]

    sheet = load_workbook(io.BytesIO(client.get(f"/api/v1/members/imports/{batch['id']}/errors", headers=auth_headers(maker)).content))["Members"]
    assert sheet.max_row == 5 and sheet.cell(row=2, column=len(member_import.COLUMNS) + 1).value.startswith("Row 3:")


def test_valid_rows_import_after_approval_with_salary(client, db, maker, checker, setup):
    fund, scheme, category = setup
    rows = [GOOD, {**GOOD, "first_name": "Tamanda", "id_number": "IMP-010", "basic_salary": None, "account_code": "LEG0042"},
            {**GOOD, "first_name": "Broken", "gender": None, "id_number": "IMP-011"}]
    batch = _upload(client, maker, scheme, _filled(client, maker, scheme, rows)).json()
    request = client.post(f"/api/v1/members/imports/{batch['id']}/submit", headers=auth_headers(maker))
    assert request.status_code == 202, request.text
    assert request.json()["payload"]["members_to_import"] == 2
    assert client.post(f"/api/v1/members/imports/{batch['id']}/submit", headers=auth_headers(maker)).status_code == 409
    assert approve(client, checker, request.json()["id"]).status_code == 200

    created = db.query(Member).filter_by(fund_id=fund.id).order_by(Member.first_name).all()
    assert [m.first_name for m in created] == ["Alinafe", "Tamanda"]
    assert created[1].account_code == "LEG0042"
    salary = db.query(MemberSalary).filter_by(member_id=created[0].id).one()
    assert salary.pensionable_salary == Decimal("450000.00") and salary.effective_from == date(2025, 1, 1)
    stored = db.query(MemberImport).filter_by(scheme_id=scheme.id).one()
    db.refresh(stored)
    assert (stored.status, stored.imported_rows) == (ImportStatus.imported, 2)


def test_row_that_became_invalid_is_skipped_on_approval(client, db, maker, checker, setup):
    fund, scheme, category = setup
    batch = _upload(client, maker, scheme, _filled(client, maker, scheme, [GOOD])).json()
    request = client.post(f"/api/v1/members/imports/{batch['id']}/submit", headers=auth_headers(maker)).json()
    # The same person is added one by one while the upload waits.
    create(client, db, maker, checker, fund, body(scheme, category, id_number="IMP-001", first_name="Alinafe", last_name="Zulu"))
    assert approve(client, checker, request["id"]).status_code == 200
    stored = db.query(MemberImport).filter_by(scheme_id=scheme.id).one()
    db.refresh(stored)
    assert stored.imported_rows == 0 and stored.rows[0]["errors"][0].startswith("Not imported:")


def test_upload_refuses_bad_files_and_wrong_roles(client, db, maker, setup):
    fund, scheme, category = setup
    assert _upload(client, maker, scheme, b"hello", name="members.txt").status_code == 400
    assert _upload(client, maker, scheme, b"first name,last name\nA,B\n", name="m.csv").status_code == 400  # missing columns
    from app.models.identity import UserRole
    from tests.factories import make_user
    viewer = make_user(db, UserRole.contributions_officer)
    assert _upload(client, viewer, scheme, b"x", name="m.xlsx").status_code == 403
    outsider = make_user(db, UserRole.member_admin)
    assert _upload(client, outsider, scheme, b"x", name="m.xlsx").status_code == 404


def test_application_form_pdf(client, maker, setup):
    fund, scheme, category = setup
    response = client.get("/api/v1/members/application-form", headers=auth_headers(maker), params={"scheme_id": str(scheme.id)})
    assert response.status_code == 200 and response.content.startswith(b"%PDF")
    assert client.get("/api/v1/members/application-form", headers=auth_headers(maker)).content.startswith(b"%PDF")


@pytest.mark.parametrize("value, expected", [
    (date(1992, 4, 3), date(1992, 4, 3)), ("03/04/1992", date(1992, 4, 3)), ("3/4/1992", date(1992, 4, 3)),
    ("1992-04-03", date(1992, 4, 3)), ("03-Apr-1992", date(1992, 4, 3)), ("3 April 1992", date(1992, 4, 3)),
    ("03.04.1992", date(1992, 4, 3)), (33697, date(1992, 4, 3)), ("33697", date(1992, 4, 3)), ("-", None), (None, None)])
def test_dates_in_every_common_form(value, expected):
    """UAT-013: real date cells, Excel day numbers and common day-first text all read the same."""
    assert member_import._date(value) == expected


def test_bad_date_names_the_column_and_template_dates_are_date_cells(client, maker, setup):
    fund, scheme, category = setup
    with pytest.raises(ValueError, match="^Date of birth: “31/31/1990” isn't a date"):
        member_import._date("31/31/1990", "Date of birth")
    ws = load_workbook(io.BytesIO(client.get("/api/v1/members/import-template", headers=auth_headers(maker),
                                             params={"scheme_id": str(scheme.id)}).content))["Members"]
    headers = [c.value.replace(" *", "") for c in ws[1]]
    dob = headers.index("Date of birth") + 1
    assert ws.cell(row=2, column=dob).number_format == "DD/MM/YYYY"
    assert any(dv.type == "date" for dv in ws.data_validations.dataValidation)


def test_errors_file_re_uploads_with_real_dates(client, db, maker, setup):
    """UAT-013: the errors workbook writes dates back as date cells, and ISO text with a time still reads."""
    fund, scheme, category = setup
    assert member_import._date("1989-09-14T00:00:00") == date(1989, 9, 14)
    rows = [{**GOOD, "gender": "X"}]
    batch = _upload(client, maker, scheme, _filled(client, maker, scheme, rows)).json()
    sheet = load_workbook(io.BytesIO(client.get(f"/api/v1/members/imports/{batch['id']}/errors", headers=auth_headers(maker)).content))["Members"]
    headers = [c.value.replace(" *", "") if c.value else c.value for c in sheet[1]]
    cell = sheet.cell(row=2, column=headers.index("Date of birth") + 1)
    assert cell.value.date() == date(1992, 4, 3) and cell.number_format == "DD/MM/YYYY"


def test_join_date_before_category_terms_says_when_they_start(client, db, maker, setup):
    fund, scheme, category = setup
    rows = [{**GOOD, "date_joined_fund": "01/01/2015"}]
    batch = _upload(client, maker, scheme, _filled(client, maker, scheme, rows)).json()
    assert "The join date 01/01/2015 is before category STF starts (01/01/2020)" in batch["rows"][0]["errors"][0], batch["rows"][0]["errors"]


def test_template_shows_when_members_can_join_and_refuses_earlier_dates(client, maker, setup):
    """UAT-015: the employer's own facts are on the sheet: join-from date and entry ages, as
    heading notes, a cell prompt, an Excel check and a box on the Guide."""
    fund, scheme, category = setup
    wb = load_workbook(io.BytesIO(client.get("/api/v1/members/import-template", headers=auth_headers(maker),
                                             params={"scheme_id": str(scheme.id)}).content))
    ws = wb["Members"]
    headers = [c.value.replace(" *", "") for c in ws[1]]
    joined = ws.cell(row=1, column=headers.index("Joined the fund") + 1)
    assert "on or after 01/01/2020" in joined.comment.text and "Joined the employer" in joined.comment.text
    assert ws.cell(row=1, column=headers.index("First name") + 1).comment is None  # no help, no note
    letter = joined.column_letter
    dv = next(d for d in ws.data_validations.dataValidation if str(d.sqref).startswith(f"{letter}2"))
    assert dv.type == "date" and dv.formula1 == "DATE(2020,1,1)" and "01/01/2020" in dv.prompt
    guide = [[c.value for c in row[:3]] for row in wb["Guide"].iter_rows()]
    assert ["Category", "Members can join the fund from", "Entry age on the join date"] in guide
    assert any(r[0] and r[0].startswith("STF — ") and r[1] == "01/01/2020" for r in guide)
