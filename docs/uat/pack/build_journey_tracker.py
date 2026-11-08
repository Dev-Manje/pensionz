"""Builds docs/uat/Pensionz-UAT-Main-Journey-Tracker.xlsx: the results sheet for the main journey guide.

Tests, figures and logins come from build_journey.py, so the tracker and the guide can't drift apart.

Run:  python docs/uat/pack/build_journey_tracker.py   (needs python-docx, openpyxl)
"""
import importlib.util
import pathlib
from datetime import date

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

spec = importlib.util.spec_from_file_location("uat_journey", pathlib.Path(__file__).resolve().parent / "build_journey.py")
J = importlib.util.module_from_spec(spec)
spec.loader.exec_module(J)
B = J.B

GUIDE = "Pensionz-UAT-Main-Journey.docx"
SCENARIOS = (("Scenario 1: new officer to printed statements", J.SCENARIO_1), ("Scenario 2: statements and reports on existing data", J.SCENARIO_2),
             ("Scenario 3: the member portal", J.SCENARIO_3))
RESULT_COLOURS = {"Pass": "C6EFCE", "Fail": "FFC7CE", "Blocked": "FFEB9C", "Not tested": "EDEDED"}
SEVERITIES = ("Critical", "High", "Medium", "Low")
DEFECT_ROWS = 60
# (id, raised, raised by, test, title, expected, actual, severity, status, fixed on, notes).
D7, D8 = date(2026, 11, 7), date(2026, 11, 8)
RTR = "Fixed - ready to retest"
FIXED = (
    ("UAT-003", D7, "Dry run", "Test 1.13", "Statement of contributions showed amounts before fees as credited",
     "Credited to members: Kapiri 177,300.00, Chifundo Phiri 73,875.00.", "180,000.00 and 75,000.00.", "High", RTR, D7, "Also re-tested by Test 2.5 (Nkhata Bay)."),
    ("UAT-002", D7, "Dry run", "Test 2.5", "\"Age of the overdue amount\" repeated on the arrears statement", "It appears once.",
     "It repeated after each \"Not due yet\" line.", "Medium", RTR, D7, ""),
    ("UAT-004", D7, "Dry run", "Test 1.14", "Reference split across two lines on the client statement", "KAPIR01-202610 on one line.",
     "KAPIR01-20261 / 0.", "Low", RTR, D7, "The transaction trail had the same narrow column."),
    ("UAT-005", D8, "Tester", "Test 1.3", "First contribution month and due day weren't date pickers",
     "Both picked from a calendar; due date defaults to the last day of the following month.", "A month box and a day number 1-28.",
     "Medium", "Closed", D8, "Re-tested in Test 1.3 on 08/11/2026."),
    ("UAT-006", D8, "Tester", "Test 1.6", "Approve showed no error when the approval failed",
     "A visible error message.", "The button showed Saving… then nothing; the error was below the fold.", "Medium", RTR, D8, ""),
    ("UAT-007", D8, "Tester", "Test 1.6", "Approving the employer failed: due day 31 not allowed in the database",
     "Employer created.", "Server error.", "High", "Closed", D8, "Re-tested in Test 1.6 on 08/11/2026."),
    ("UAT-008", D8, "Tester", "", "Screens didn't use the full width", "Pages fill the screen.", "Empty space on the right of most pages.",
     "Low", RTR, D8, "Change requested by the tester."),
    ("UAT-009", D8, "Tester", "", "Dates not in dd/mm/yyyy", "dd/mm/yyyy on screens, PDFs and emails.", "e.g. 14 Nov 2026.",
     "Low", RTR, D8, "Change requested by the tester."),
    ("UAT-010", D8, "Tester", "Test 1.5", "KYC review: details and documents side by side", "Details left, documents right.",
     "Documents above the details.", "Low", RTR, D8, "Change requested by the tester."),
)


def cell(ws, row, col, value=None, *, bold=False, size=9, fill=None, fmt=None, box=True):
    c = ws.cell(row=row, column=col, value=value)
    c.font, c.alignment = B.F(size=size, bold=bold), B.WRAP
    if box:
        c.border = B.BOX
    if fill:
        c.fill = fill
    if fmt:
        c.number_format = fmt
    return c


def table(ws, row, headers, rows):
    B._head(ws, row, headers)
    for r, values in enumerate(rows, row + 1):
        for col, v in enumerate(values, 1):
            cell(ws, r, col, v)
    return row + len(rows) + 2


def build(path):
    wb = Workbook()
    all_tests = [(name, t) for name, items in SCENARIOS for t in items]
    first, last = 4, 3 + len(all_tests)

    # ---- Read me
    ws = wb.active
    ws.title = "Read me"
    B._title(ws, "Pensionz UAT tracker: main journey and reports", f"Goes with {GUIDE}, version {J.VERSION}, same test numbers. Built {date.today():%d %B %Y}.")
    notes = (
        ("What this is", "A quick check that the main journey works. It stands on its own and doesn't replace the 73-test guide and tracker, which remain the sign-off for Phase 8."),
        ("", ""),
        ("How to use", ""),
        ("1", "Test cases: for each test fill in Tester, Date, Result, Remarks and Defect ID (the yellow cells). After a fix, fill in Retest result and date."),
        ("2", "Defects: one row per problem. Those found so far are already listed; close each one when its test passes again."),
        ("3", "Dashboard: updates by itself. Don't type on it."),
        ("4", "Reference: logins, member details and the known answers from the guide."),
        ("5", "Result: complete it when you finish."),
        ("", ""),
        ("Codes", "One login can ask for 5 sign-in codes in 15 minutes. If you see You have asked for too many codes, wait 15 minutes. It isn't a defect."),
        ("Results", "Pass: every \"Pass if\" point is true. Fail: at least one isn't. Blocked: couldn't run because of another problem. Not tested: not run yet."),
        ("Severity", "Critical: wrong money, a security breach or lost data. High: blocks a step, or a wrong figure on a document. Medium: works with a workaround. Low: cosmetic or wording."),
        ("", ""),
        ("Dates in the figures", "The figures assume testing in November 2026, on data loaded on 7 November 2026, with October 2026 as last month."),
        ("", "After 9 November, Nkhata Bay's September arrears move to the 31–60 days band."),
        ("", "After 10 November, Nkhata Bay's October contributions also become overdue, taking its arrears to 520,500.00."),
        ("", "After 14 November, Lakeshore Sugar's October contributions of 193,800.00 become overdue."),
    )
    for i, (a, b) in enumerate(notes, 4):
        ws.cell(row=i, column=1, value=a).font = B.F(bold=not a.isdigit())
        c = ws.cell(row=i, column=2, value=b)
        c.font, c.alignment = B.F(), B.WRAP
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 22, 115

    # ---- Test cases
    tc = wb.create_sheet("Test cases")
    B._title(tc, "Test cases", "Fill in the yellow columns. Final result = retest result if there is one, else result.")
    B._head(tc, 3, ["Test", "Scenario", "Title", "Login", "Steps", "Pass if", "Tester", "Date tested", "Result", "Actual result / remarks", "Defect ID", "Retest result", "Retest date", "Final result"],
            [10, 18, 26, 20, 62, 56, 13, 11, 11, 36, 10, 11, 11, 11])
    for r, (name, t) in enumerate(all_tests, first):
        expect = list(t["expect"])
        if t.get("table"):
            expect.append(f"Figures: see Test {t['id']} on the Reference sheet.")
        values = (f"Test {t['id']}", name, t["title"], t["login"], "\n".join(f"{i}. {s}" for i, s in enumerate(t["steps"], 1)), "\n".join(f"• {x}" for x in expect))
        for col, v in enumerate(values, 1):
            cell(tc, r, col, v, bold=col == 1)
        for col in range(7, 14):
            cell(tc, r, col, fill=B.INPUT_FILL, fmt="dd/mm/yyyy" if col in (8, 13) else None)
        cell(tc, r, 14, f'=IF(L{r}<>"",L{r},IF(I{r}="","Not tested",I{r}))', bold=True)
    tc.freeze_panes = "D4"
    tc.auto_filter.ref = f"A3:N{last}"
    results = DataValidation(type="list", formula1='"Pass,Fail,Blocked,Not tested"', allow_blank=True)
    tc.add_data_validation(results)
    results.add(f"I{first}:I{last}")
    results.add(f"L{first}:L{last}")
    for col in "ILN":
        for k, colour in RESULT_COLOURS.items():
            tc.conditional_formatting.add(f"{col}{first}:{col}{last}", CellIsRule(operator="equal", formula=[f'"{k}"'], fill=PatternFill("solid", bgColor=colour)))

    # ---- Defects
    df = wb.create_sheet("Defects")
    B._title(df, "Defect log", "One row per problem. Pick the Test, Severity and Status from the drop-downs.")
    B._head(df, 3, ["Defect ID", "Date raised", "Raised by", "Test", "Title", "Steps to reproduce", "Expected", "Actual", "Severity", "Status", "Fixed on", "Retested by", "Retest date", "Notes"],
            [10, 11, 13, 10, 36, 36, 30, 30, 10, 20, 11, 13, 11, 34])
    def_last = 3 + DEFECT_ROWS
    for r in range(4, def_last + 1):
        for col in range(1, 15):
            cell(df, r, col, fill=B.INPUT_FILL, fmt="dd/mm/yyyy" if col in (2, 11, 13) else None)
    for r, (did, raised, by, test, title, expected, actual, severity, state, fixed_on, note) in enumerate(FIXED, 4):
        for col, v in ((1, did), (2, raised), (3, by), (4, test or None), (5, title), (7, expected), (8, actual), (9, severity), (10, state),
                       (11, fixed_on), (14, note or None)):
            df.cell(row=r, column=col, value=v)
    for formula, rng in ((f"='Test cases'!$A${first}:$A${last}", f"D4:D{def_last}"), ('"' + ",".join(SEVERITIES) + '"', f"I4:I{def_last}"),
                         ('"Open,In progress,Fixed - ready to retest,Closed,Rejected,Deferred"', f"J4:J{def_last}")):
        dv = DataValidation(type="list", formula1=formula, allow_blank=True)
        df.add_data_validation(dv)
        dv.add(rng)
    df.freeze_panes = "B4"
    df.auto_filter.ref = f"A3:N{def_last}"

    # ---- Dashboard
    db = wb.create_sheet("Dashboard", 1)
    B._title(db, "Dashboard", "Updates by itself from Test cases and Defects. Don't type here.")
    B._head(db, 4, ["Scenario", "Tests", "Passed", "Failed", "Blocked", "Not tested", "Run", "Pass rate of those run"], [56, 8, 8, 8, 9, 10, 8, 13])
    SCN, ID, FINAL = (f"'Test cases'!${c}${first}:${c}${last}" for c in "BAN")
    for r, (name, _) in enumerate(SCENARIOS, 5):
        db.cell(row=r, column=1, value=name)
        db.cell(row=r, column=2, value=f"=COUNTIF({SCN},A{r})")
        for col, res in ((3, "Pass"), (4, "Fail"), (5, "Blocked"), (6, "Not tested")):
            db.cell(row=r, column=col, value=f'=COUNTIFS({SCN},$A{r},{FINAL},"{res}")')
    total = 5 + len(SCENARIOS)
    db.cell(row=total, column=1, value="All tests")
    for col, letter in zip(range(2, 7), "BCDEF"):
        db.cell(row=total, column=col, value=f"=SUM({letter}5:{letter}{total - 1})")
    for r in range(5, total + 1):
        db.cell(row=r, column=7, value=f"=B{r}-F{r}")
        db.cell(row=r, column=8, value=f"=IF(G{r}=0,0,C{r}/G{r})")
        for col in range(1, 9):
            c = db.cell(row=r, column=col)
            c.border, c.font = B.BOX, B.F(bold=r == total)
            if r == total:
                c.fill = B.LIGHT_FILL
        db.cell(row=r, column=8).number_format = "0%"

    d0 = total + 2
    B._head(db, d0, ["Defects", *SEVERITIES, "All"])
    SEV, STATUS = f"Defects!$I$4:$I${def_last}", f"Defects!$J$4:$J${def_last}"
    groups = (("Open (incl. in progress, ready to retest)", ("Open", "In progress", "Fixed - ready to retest")), ("Closed", ("Closed",)), ("Rejected / deferred", ("Rejected", "Deferred")))
    for r, (label, states) in enumerate(groups, d0 + 1):
        db.cell(row=r, column=1, value=label)
        for col, sev in enumerate(SEVERITIES, 2):
            db.cell(row=r, column=col, value="=" + "+".join(f'COUNTIFS({SEV},"{sev}",{STATUS},"{s}")' for s in states))
        db.cell(row=r, column=6, value=f"=SUM(B{r}:E{r})")
        for col in range(1, 7):
            db.cell(row=r, column=col).border, db.cell(row=r, column=col).font = B.BOX, B.F()

    s0 = d0 + 5
    open_row = d0 + 1
    status = f'=IF(D{total}+E{total}>0,"PROBLEMS TO FIX",IF(F{total}>0,"IN PROGRESS",IF(F{open_row}>0,"ALL PASSED: CLOSE THE DEFECTS","ALL PASSED")))'
    next_test = f'=IFERROR(INDEX({ID},MATCH("Not tested",{FINAL},0)),"None")'
    for r, (label, formula) in enumerate((("Where we are", status), ("Next test to run", next_test), ("Tests that failed or are blocked", f"=D{total}+E{total}")), s0):
        a = db.cell(row=r, column=1, value=label)
        a.font, a.border = B.F(bold=True), B.BOX
        v = db.cell(row=r, column=2, value=formula)
        v.font, v.border, v.alignment = B.F(bold=True), B.BOX, Alignment(horizontal="left")
        db.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
    db.conditional_formatting.add(f"B{s0}", FormulaRule(formula=[f'LEFT($B${s0},10)="ALL PASSED"'], fill=PatternFill("solid", bgColor=RESULT_COLOURS["Pass"])))
    db.conditional_formatting.add(f"B{s0}", FormulaRule(formula=[f'$B${s0}="PROBLEMS TO FIX"'], fill=PatternFill("solid", bgColor=RESULT_COLOURS["Fail"])))
    db.conditional_formatting.add(f"B{s0}", FormulaRule(formula=[f'$B${s0}="IN PROGRESS"'], fill=PatternFill("solid", bgColor=RESULT_COLOURS["Blocked"])))
    note = db.cell(row=s0 + 4, column=1, value="A quick check only. Sign-off for Phase 8 stays with the 73-test tracker (Pensionz-UAT-Tracker.xlsx).")
    note.font = B.F(italic=True, color="606B70")

    # ---- Reference
    rf = wb.create_sheet("Reference")
    B._title(rf, "Reference", "From the guide, so you can test from this workbook. Password for every sample login: Pensionz2026.")
    r = 4
    sections = [("Where", ["What", "Where"], [("Pensionz", "http://localhost:5278"), ("Mailpit (emails and codes)", "http://localhost:8026"), ("Upload documents", "docs/uat/sample-files in the project folder")]),
                ("Logins", ["Login", "Used for"], J.LOGINS),
                ("Scenario 1: members to add at Test 1.7", ["Member", "Details", "National ID", "Emp. no.", "Salary", "Email"], J.MEMBERS),
                ("Scenario 3: members who get a login", ["Member", "Member no.", "How they get a login", "Email"], J.PORTAL_MEMBERS),
                ("Scenario 1: known answers for October 2026", ["Member", "Paid: employee / employer", "Fee: employee / employer", "Credited: employee", "Credited: employer", "Credited: total"], J.ANSWERS)]
    for _, t in all_tests:
        if t.get("table"):
            sections.append((f"Test {t['id']}: {t['title']}", t["table"][0], t["table"][1]))
    for title, headers, rows in sections:
        rf.cell(row=r, column=1, value=title).font = B.F(bold=True, size=11, color=B.TEAL_HEX)
        r = table(rf, r + 1, headers, rows)
    for col, width in zip("ABCDEF", (42, 44, 24, 22, 22, 34)):
        rf.column_dimensions[col].width = width

    # ---- Result
    so = wb.create_sheet("Result")
    B._title(so, "Result", "A quick check only: this doesn't sign off Phase 8, which stays with the 73-test tracker.")
    items = (*((f"Scenario {i} passed", f'=Dashboard!C{4 + i}&" of "&Dashboard!B{4 + i}') for i in range(1, len(SCENARIOS) + 1)), ("Where we are", f"=Dashboard!B{s0}"),
             ("Problems to fix", None), ("Are we on the right path? (Yes / Yes with the changes above / No)", None))
    for r, (label, value) in enumerate(items, 4):
        so.cell(row=r, column=1, value=label).font = B.F(bold=True)
        so.cell(row=r, column=1).alignment = B.WRAP
        c = so.cell(row=r, column=2, value=value)
        c.font, c.alignment, c.border = B.F(), B.WRAP, B.BOX
        if value is None:
            c.fill = B.INPUT_FILL
    problems_row, decision_row = 4 + len(items) - 2, 4 + len(items) - 1
    so.row_dimensions[problems_row].height = 70
    decision = DataValidation(type="list", formula1='"Yes,Yes with the changes above,No"', allow_blank=True)
    so.add_data_validation(decision)
    decision.add(f"B{decision_row}")
    sign = decision_row + 2
    B._head(so, sign, ["Name", "Role", "Signature", "Date"])
    for r, role in enumerate(("Tester", "Business owner"), sign + 1):
        so.cell(row=r, column=2, value=role).font = B.F()
        for col in range(1, 5):
            so.cell(row=r, column=col).border = B.BOX
            if col != 2:
                so.cell(row=r, column=col).fill = B.INPUT_FILL
        so.row_dimensions[r].height = 28
    for col, width in zip("ABCD", (44, 60, 24, 14)):
        so.column_dimensions[col].width = width

    for sheet in wb.worksheets:
        sheet.sheet_view.showGridLines = sheet.title in ("Test cases", "Defects")
        sheet.page_setup.orientation, sheet.page_setup.paperSize = "landscape", sheet.PAPERSIZE_A4
        sheet.page_setup.fitToWidth, sheet.page_setup.fitToHeight = 1, 0
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_margins.left = sheet.page_margins.right = 0.4
        if sheet.title in ("Test cases", "Defects"):
            sheet.print_title_rows = "3:3"
    wb.save(path)


if __name__ == "__main__":
    out = B.UAT / "Pensionz-UAT-Main-Journey-Tracker.xlsx"
    build(out)
    print("built", out)
