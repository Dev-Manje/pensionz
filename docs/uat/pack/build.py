"""Builds the UAT pack from cases.py:

  docs/uat/Pensionz-UAT-Guide.docx     — the testers' guide (user stories, steps, pass criteria, result boxes, sign-off)
  docs/uat/Pensionz-UAT-Tracker.xlsx   — results, defects, scoring dashboard, bonus check, sign-off
  docs/uat/sample-files/*.pdf          — dummy documents to upload (marked SAMPLE — FOR TESTING ONLY)

Run:  python docs/uat/pack/build.py   (needs python-docx, openpyxl, PyMuPDF)
Open the .docx in Word once and update fields (Ctrl+A, F9) if the contents list is empty.
"""
import importlib.util
import pathlib
import sys
from datetime import date

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HERE = pathlib.Path(__file__).resolve().parent
UAT = HERE.parent
spec = importlib.util.spec_from_file_location("cases", HERE / "cases.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

VERSION = "1.1"
ISSUED = date.today()
TEAL = RGBColor(0x0B, 0x5C, 0x68)
TEAL_HEX = "0B5C68"
LIGHT_HEX = "E6F0F1"
FONT = "Arial"

RESULTS = [("Pass", "Every \"Pass if\" point is true."),
           ("Fail", "At least one \"Pass if\" point is not true. Log a defect and put its ID against the test."),
           ("Blocked", "The test couldn't be run because something before it failed or the environment was down. Note why."),
           ("Not tested", "Not run yet, or not applicable in this round (say why in the remarks).")]
SEVERITY = [("Critical", "Wrong money, balances, units or tax; a security or access breach; data lost; or a scenario blocked with no workaround."),
            ("High", "A main function fails or gives a wrong result, and there is a workaround."),
            ("Medium", "A secondary function, message, layout or reminder is wrong but the task can be completed."),
            ("Low", "Cosmetic: spelling, alignment, colour.")]
ACCEPTANCE = [
    "Every test has been run: none is left Not tested without an agreed reason, and none is Blocked.",
    "Every Critical test passes.",
    "At least 95% of High tests pass, and each High failure has an agreed fix date.",
    "No Critical or High defect is still open (Open, In progress, or Fixed — ready to retest).",
    "The weighted score is at least 95% (Critical tests count 3, High 2, Medium 1).",
    "Medium and Low defects that remain open are listed on the sign-off with their agreed fix dates.",
]
LOGINS = [
    ("admin@pensionz.dev / admin2@pensionz.dev", "Administrators (one makes, the other approves user changes)"),
    ("config.maker@ / config.checker@", "Scheme setup and its checker: funds, employers, fees, officers, regulatory"),
    ("members@ / members.checker@", "Member administration and member checker"),
    ("contributions@ / contributions.checker@", "Contributions officer and checker"),
    ("finance@ / finance.checker@", "Finance (processing months, bonus) and its checker"),
    ("compliance@", "KYC review"),
    ("rm@", "Relationship manager (captures KYC for clients)"),
    ("auditor@", "Read-only"),
    ("po@ / po2@", "Sample principal officers (code by email at every sign-in)"),
    ("individual@", "Sample personal-pension holder"),
    ("tamanda.banda@uat.pensionz.dev", "Principal officer created in scenario 3"),
    ("chifundo.phiri@ / limbani.mvula@ (uat.pensionz.dev)", "Members who get portal access in scenario 10"),
]
SAMPLE_FILES = [
    ("certificate-of-incorporation-SAMPLE.pdf", "Certificate of incorporation", "Organisation identification"),
    ("utility-bill-SAMPLE.pdf", "Utility bill (dated this month)", "Proof of physical address"),
    ("articles-of-association-SAMPLE.pdf", "Articles of association", "Supporting document"),
    ("director-national-id-SAMPLE.pdf", "National ID of a director / individual", "Director ID, identity document"),
    ("bank-statements-SAMPLE.pdf", "Bank statements (3 months)", "Source of funds"),
    ("bank-confirmation-letter-SAMPLE.pdf", "Bank confirmation letter", "Proof of bank account"),
    ("proof-of-payment-SAMPLE.pdf", "Proof of payment (EFT advice)", "Payment notices"),
]


# ============================================================ Word


def _shade(cell, hex_color):
    tc = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc.append(shd)


def _borders(table, color="BFC9CC"):
    tbl = table._tbl
    pr = tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), color)
        b.append(e)
    pr.append(b)


def _widths(table, widths_cm):
    """Word ignores cell widths unless the table width and grid say the same."""
    tbl = table._tbl
    pr = tbl.tblPr
    for old in pr.findall(qn("w:tblW")) + pr.findall(qn("w:tblLayout")):
        pr.remove(old)
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(widths_cm) * 567)))
    tw.set(qn("w:type"), "dxa")
    pr.append(tw)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    pr.append(lay)
    grid = tbl.tblGrid
    for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths_cm[i] * 567)))
    for row in table.rows:
        for i, w in enumerate(widths_cm):
            row.cells[i].width = Cm(w)


def _fonts(style):
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for att in list(rf.attrib):
        if "Theme" in att or "theme" in att:
            del rf.attrib[att]
    for att in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(att), FONT)


def _no_split(row):
    trPr = row._tr.get_or_add_trPr()
    c = OxmlElement("w:cantSplit")
    trPr.append(c)


def _header_row(row):
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader")
    trPr.append(h)


def _field(paragraph, code):
    run = paragraph.add_run()
    for tag, text in (("begin", None), (None, code), ("separate", None), (None, ""), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
            run._r.append(el)
        elif text is not None and code == text:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = f" {code} "
            run._r.append(it)
    return run


class Doc:
    def __init__(self):
        self.d = Document()
        sec = self.d.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.orientation = WD_ORIENT.PORTRAIT
        for side in ("left_margin", "right_margin"):
            setattr(sec, side, Cm(2.0))
        sec.top_margin, sec.bottom_margin = Cm(1.8), Cm(1.8)
        self.width = Cm(17.0)
        st = self.d.styles
        normal = st["Normal"]
        normal.font.name, normal.font.size = FONT, Pt(10)
        _fonts(normal)
        normal.paragraph_format.space_after = Pt(4)
        normal.paragraph_format.line_spacing = 1.1
        for name, size, before, after in (("Title", 26, 0, 6), ("Heading 1", 16, 16, 6), ("Heading 2", 13, 12, 4), ("Heading 3", 11, 10, 3)):
            s = st[name]
            s.font.name, s.font.size, s.font.bold = FONT, Pt(size), True
            s.font.color.rgb = TEAL if name != "Heading 3" else RGBColor(0x1F, 0x2A, 0x30)
            _fonts(s)
            s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(before), Pt(after)
            s.paragraph_format.keep_with_next = True
        for name in ("List Bullet", "List Bullet 2"):
            st[name].font.name, st[name].font.size = FONT, Pt(10)
            _fonts(st[name])
        footer = sec.footer.paragraphs[0]
        footer.text = f"Pensionz — UAT guide, Phases 0–7 · version {VERSION} · page "
        _field(footer, "PAGE")
        footer.add_run(" of ")
        _field(footer, "NUMPAGES")
        for r in footer.runs:
            r.font.size, r.font.name = Pt(8), FONT
            r.font.color.rgb = RGBColor(0x60, 0x6B, 0x70)

    def h(self, text, level):
        return self.d.add_heading(text, level)

    def p(self, text="", bold=False, italic=False, size=None, color=None, after=None, keep=False):
        para = self.d.add_paragraph()
        if text:
            r = para.add_run(text)
            r.bold, r.italic = bold, italic
            if size:
                r.font.size = Pt(size)
            if color:
                r.font.color.rgb = color
        if after is not None:
            para.paragraph_format.space_after = Pt(after)
        if keep:
            para.paragraph_format.keep_with_next = True
        return para

    def rich(self, parts, after=None, keep=False):
        para = self.d.add_paragraph()
        for text, bold in parts:
            para.add_run(text).bold = bold
        if after is not None:
            para.paragraph_format.space_after = Pt(after)
        if keep:
            para.paragraph_format.keep_with_next = True
        return para

    def bullet(self, text, keep=False):
        para = self.d.add_paragraph(text, style="List Bullet")
        para.paragraph_format.space_after = Pt(2)
        if keep:
            para.paragraph_format.keep_with_next = True
        return para

    def step(self, n, text, keep=True):
        para = self.d.add_paragraph()
        pf = para.paragraph_format
        pf.left_indent, pf.first_line_indent, pf.space_after = Cm(0.8), Cm(-0.6), Pt(2)
        pf.keep_with_next = keep
        para.add_run(f"{n}.\t").bold = True
        para.add_run(text)
        pf.tab_stops.add_tab_stop(Cm(0.8))
        return para

    def table(self, header, rows, widths_cm, font_size=9, shade_first_col=False):
        if header is None:
            return self._kv(rows, widths_cm, font_size)
        t = self.d.add_table(rows=1, cols=len(header))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        _borders(t)
        for i, text in enumerate(header):
            c = t.rows[0].cells[i]
            c.text = ""
            r = c.paragraphs[0].add_run(text)
            r.bold, r.font.size = True, Pt(font_size)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            _shade(c, TEAL_HEX)
        _header_row(t.rows[0])
        for row in rows:
            cells = t.add_row().cells
            _no_split(t.rows[-1])
            for i, text in enumerate(row):
                cells[i].text = ""
                par = cells[i].paragraphs[0]
                r = par.add_run(str(text))
                r.font.size = Pt(font_size)
                if shade_first_col and i == 0:
                    r.bold = True
                    _shade(cells[i], LIGHT_HEX)
        _widths(t, widths_cm)
        for row in t.rows:
            for c in row.cells:
                for par in c.paragraphs:
                    par.paragraph_format.space_after = Pt(1)
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    def _kv(self, rows, widths_cm, font_size):
        t = self.d.add_table(rows=0, cols=2)
        t.autofit = False
        _borders(t)
        for k, v in rows:
            cells = t.add_row().cells
            _no_split(t.rows[-1])
            for i, text in enumerate((k, v)):
                lines = str(text).split(chr(10))
                cells[i].text = ""
                r = cells[i].paragraphs[0].add_run(lines[0])
                r.font.size, r.bold = Pt(font_size), i == 0
                for extra in lines[1:]:
                    cells[i].add_paragraph().add_run(extra).font.size = Pt(font_size)
            _shade(cells[0], LIGHT_HEX)
        _widths(t, widths_cm)
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    def box(self, label, text):
        t = self.d.add_table(rows=1, cols=1)
        t.autofit = False
        _borders(t, TEAL_HEX)
        c = t.rows[0].cells[0]
        _widths(t, [17.0])
        _shade(c, LIGHT_HEX)
        par = c.paragraphs[0]
        par.add_run(label + "  ").bold = True
        par.add_run(text).italic = True
        self.d.add_paragraph().paragraph_format.space_after = Pt(0)

    def result_box(self, test_id):
        t = self.d.add_table(rows=3, cols=4)
        t.autofit = False
        _borders(t)
        a, b_ = t.rows[2].cells[1], t.rows[2].cells[3]
        a.merge(b_)
        content = [("Result", "☐ Pass    ☐ Fail    ☐ Blocked    ☐ Not tested", "Defect ID", ""),
                   ("Tester", "", "Date", ""), ("Remarks", "", None, None)]
        for row, vals in zip(t.rows, content):
            _no_split(row)
            for i, v in enumerate(vals):
                if v is None:
                    continue
                cell = row.cells[i]
                cell.text = ""
                r = cell.paragraphs[0].add_run(v)
                r.font.size, r.bold = Pt(8.5), i in (0, 2)
                cell.paragraphs[0].paragraph_format.space_after = Pt(1)
                if i in (0, 2) and v:
                    _shade(cell, LIGHT_HEX)
        t.rows[2].height = Cm(1.0)
        for row in t.rows[:2]:  # keep the box in one piece and on the page of its test
            for cell in row.cells:
                for par in cell.paragraphs:
                    par.paragraph_format.keep_with_next = True
        _widths(t, [1.8, 8.0, 2.0, 5.2])
        self.d.add_paragraph().paragraph_format.space_after = Pt(4)

    def page_break(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def build_word(path):
    D = Doc()
    tests = list(C.all_tests())
    # ---- title page
    D.p("", after=60)
    D.p("Pensionz", bold=True, size=14, color=TEAL)
    D.d.add_paragraph("User Acceptance Testing guide", style="Title")
    D.p("Phases 0–7: setup, onboarding, members, contributions, bonus, statements and the member portal", size=13, after=24)
    D.table(None, [("Version", VERSION), ("Issued", f"{ISSUED:%d %B %Y}"),
                       ("Scope", f"{len(C.SCENARIOS)} scenarios, {len(tests)} tests"),
                       ("Results recorded in", "Pensionz-UAT-Tracker.xlsx (same test IDs); the boxes in this guide are for paper use"),
                       ("Sign-off", "Section 7 — Phase 8 starts only after written sign-off")], [4.5, 12.5])
    D.p("All people, employers, funds and documents in this guide and in the test system are invented.", italic=True, size=9)
    D.page_break()
    # ---- contents
    D.p("Contents", bold=True, size=16, color=TEAL, after=8)
    D.p("If the list below is empty, right-click it and choose Update field (or press Ctrl+A, then F9).", italic=True, size=8.5,
        color=RGBColor(0x60, 0x6B, 0x70))
    _field(D.d.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u')
    D.page_break()

    # ---- 1
    D.h("1. About this UAT", 1)
    D.p("User acceptance testing (UAT) is where the people who will run Pensionz check that it does their real work correctly, "
        "before the next phase is built. The tests follow a member's whole story in the order it happens in real life: the "
        "administrator sets up users and rules; the fund is set up; a principal officer is invited and onboards their employer; "
        "members are added; old contributions are migrated; the officer remits a month; the bonus is declared; and the member "
        "sees it all on the portal.")
    D.h("In scope", 2)
    for s in C.SCENARIOS:
        D.bullet(f"{s['id']} — {s['title']}")
    D.h("Not in this round", 2)
    for text in ("Benefit claims and payments (Phases 8–9), finance reports and reconciliation (Phase 10), and loading data "
                 "from the legacy system (Phase 11).",
                 "SMS: one-time codes and messages go by email for now (to Mailpit in the test system).",
                 "Unit-priced investment options, actuarial valuations and defined-benefit administration."):
        D.bullet(text)

    # ---- 2
    D.h("2. How to run the tests", 1)
    for text in (
        "Work through the scenarios in order. Later scenarios use what earlier ones created (the fund, the officer, the employer, the members).",
        "Use two logins side by side, because every change needs a second person to approve it (maker-checker). Use two browsers, or a normal window and a private window.",
        "Emails never leave the test system. Open Mailpit to read them: invitations, 6-digit codes, reminders, notifications. Open the newest message to the address you are testing. A code works once, for 10 minutes.",
        "Password for every sample login: Pensionz2026. Logins you create yourselves get their password from the invitation email.",
        "Follow the steps, then check every \"Pass if\" point. Record the result in the tracker (Test cases sheet) straight away, with anything unexpected in the remarks.",
        "If something fails, log it on the tracker's Defects sheet (section 6) and put the defect ID against the test. Carry on with the next test if you can; mark tests that can't run as Blocked.",
        "Dates in square brackets, like [H1], are filled in on the Dates table in section 4 (and on the tracker's Setup sheet) before the session.",
    ):
        D.bullet(text)

    # ---- 3
    D.h("3. Pass/fail criteria", 1)
    D.h("3.1 Result of a test", 2)
    D.table(["Result", "Use when"], RESULTS, [3.0, 14.0], shade_first_col=True)
    D.p("A test passes only when every \"Pass if\" point is true. There is no partial pass: if the result is right but something "
        "around it is wrong (for example a misleading message), record Pass, describe it in the remarks and log a Low or Medium defect.")
    D.h("3.2 Test priority", 2)
    D.table(["Priority", "Meaning", "Weight"], [(k, v, str(C.WEIGHTS[k])) for k, v in C.PRIORITIES.items()], [3.0, 12.0, 2.0], shade_first_col=True)
    D.h("3.3 Defect severity", 2)
    D.table(["Severity", "Definition"], SEVERITY, [3.0, 14.0], shade_first_col=True)
    D.h("3.4 Acceptance criteria (when UAT is passed)", 2)
    D.p("UAT is passed, and Phase 8 can start, when all of the following are true. The tracker's Dashboard checks each one automatically.", keep=True)
    for text in ACCEPTANCE:
        D.bullet(text)
    D.h("3.5 Scoring", 2)
    D.p("The tracker counts each test's final result (the retest result if there was one). Execution = tests run ÷ all tests. "
        "Pass rate = passed ÷ tests run. Weighted score = the weights of the passed tests ÷ the weights of all tests, so a failed "
        "Critical test costs three times as much as a failed Medium one. It shows these per scenario, per priority and overall.")

    # ---- 4
    D.h("4. Before you start", 1)
    D.h("4.1 Test system", 2)
    D.table(["What", "Address"], [
        ("Pensionz", "http://<test PC address>:5278 (the coordinator gives the address; the UAT server guide is UAT.md)"),
        ("Mailpit (emails and codes)", "http://<test PC address>:8026"),
        ("Data", "The full sample data (UAT.md section 4), loaded at least one day before the session — needed for the bonus scenario"),
        ("Sample documents", "docs/uat/sample-files (section 4.5)"),
    ], [4.5, 12.5], shade_first_col=True)
    D.h("4.2 Logins", 2)
    D.p("All sample logins end in @pensionz.dev and use the password Pensionz2026. The full list is in UAT.md section 3.", keep=True)
    D.table(["Login", "Role in the tests"], LOGINS, [6.5, 10.5])
    D.h("4.3 Dates used in the tests", 2)
    D.p("The coordinator fills this in before the session (the tracker's Setup sheet works them out from the session date).", keep=True)
    D.table(["Placeholder", "Means", "Value for this session"], [
        ("[M]", "The current processing month", ""),
        ("[R]", "Last month — sent live by the officer in scenario 7", ""),
        ("[H1] [H2] [H3]", "The three months before [R] — old contributions migrated in scenario 6", ""),
        ("[L]", "The date the full sample data was loaded (date of the sample members' contribution transactions)", ""),
        ("[Y]", "Yesterday", ""),
    ], [3.0, 9.5, 4.5], shade_first_col=True)
    D.h("4.4 Test data you will create", 2)
    D.table(["Item", "Details"], C.NEW_DATA, [3.6, 13.4], shade_first_col=True)
    D.h("Known answers for the new employer", 3)
    D.p("These figures follow from the test data above. A different figure on screen is a failure.", keep=True)
    D.table(["What", "Expected"], C.KNOWN, [6.0, 11.0], shade_first_col=True)
    D.h("4.5 Sample documents", 2)
    D.table(["File", "What it stands for", "Use it for"], SAMPLE_FILES, [6.2, 5.4, 5.4])

    # ---- 5
    D.page_break()
    D.h("5. Scenarios and tests", 1)
    for k, s in enumerate(C.SCENARIOS):
        if k:
            D.page_break()
        D.h(f"{s['id']} — {s['title']}", 2)
        D.box("User story", s["story"])
        if s.get("note"):
            D.box("Note", s["note"])
        D.table(["Test", "Title", "Login(s)", "Priority"], [(t["id"], t["title"], t["login"], t["priority"]) for t in s["tests"]],
                [1.8, 8.2, 4.9, 2.1])
        for t in s["tests"]:
            D.h(f"{t['id']}  {t['title']}", 3)
            D.rich([("Login: ", True), (t["login"] + "    ", False), ("Priority: ", True), (t["priority"] + "    ", False),
                    ("Covers: ", True), (t["refs"], False)], after=3, keep=True)
            D.p("Steps", bold=True, after=1, keep=True)
            for i, text in enumerate(t["steps"], 1):
                D.step(i, text)
            D.p("Pass if", bold=True, after=1, keep=True)
            for text in t["expect"]:
                D.bullet(text, keep=True)
            D.result_box(t["id"])

    # ---- 6
    D.h("6. Logging defects", 1)
    D.p("Log every failure, and anything else that is wrong, on the tracker's Defects sheet:")
    for text in ("Defect ID — the next number (UAT-002, UAT-003 …); UAT-001 is already there.",
                 "Test ID — the test where you found it; the scenario fills in by itself.",
                 "What you did (steps), what you expected, what happened. Add a screenshot to the shared folder named after the defect ID.",
                 "Severity — from section 3.3. The development team may propose a different severity; the UAT lead decides.",
                 "Status — Open when raised. The developers set Fixed — ready to retest; the tester who raised it retests and sets Closed (or back to Open)."):
        D.bullet(text)
    D.p("After a fix, rerun the test and enter the retest result and date on the Test cases sheet. The Dashboard uses the retest result.")

    # ---- 7
    D.page_break()
    D.h("7. Sign-off", 1)
    D.p("We have run the tests in this guide and reviewed the results recorded in Pensionz-UAT-Tracker.xlsx.")
    D.table(None, [("Tracker result (Dashboard)", "☐ READY FOR SIGN-OFF    ☐ NOT READY"),
                       ("Tests run / passed", "            /            "), ("Weighted score", "           %"),
                       ("Open defects (ID, severity, agreed fix date)", "\n\n\n"),
                       ("Decision", "☐ Accepted    ☐ Accepted with the conditions below    ☐ Not accepted"),
                       ("Conditions", "\n\n\n")], [6.0, 11.0], shade_first_col=True)
    D.table(["Name", "Role", "Signature", "Date"], [("", "UAT lead", "", ""), ("", "Business owner", "", ""), ("", "Pension administration", "", ""),
                                                   ("", "Development lead", "", "")], [4.5, 4.5, 5.0, 3.0])

    # ---- appendix
    D.h("Appendix A — Working out the bonus", 1)
    D.p("Pensionz credits the declared rate per account (employee, employer, voluntary, transfer in) and rounds each to 2 "
        "decimals (half up):")
    D.bullet("bonus = opening balance × rate × days in the period ÷ 365 + each contribution × rate × days from its posting date to the end ÷ 365")
    D.bullet("days count both ends: a contribution posted on the last day earns 1 day")
    D.bullet("for a leaver the end is the exit date; a final run deducts what an interim run already credited for the same period")
    D.p("In the sample data every contribution was posted on [L], so for each account: bonus = balance × rate × ([end] − [L] + 1) ÷ 365. "
        "The tracker's Bonus check sheet does this for you.")
    D.p("Worked example (from the system's automated tests): 100,000.00 posted before a period of 120 days to the exit date at an "
        "interim 5% gives 100,000 × 5% × 120 ÷ 365 = 1,643.84. The final rate of 6.5% gives 2,136.99, so the final run credits "
        "2,136.99 − 1,643.84 = 493.15.", italic=True)
    settings = D.d.settings.element
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    settings.append(upd)
    D.d.save(path)


# ============================================================ Excel

THIN = Side(style="thin", color="BFC9CC")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD_FILL = PatternFill("solid", fgColor=TEAL_HEX)
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")
LIGHT_FILL = PatternFill("solid", fgColor=LIGHT_HEX)
WRAP = Alignment(wrap_text=True, vertical="top")
F = lambda **kw: Font(name=FONT, size=kw.pop("size", 10), **kw)  # noqa: E731


def _head(ws, row, headers, widths=None):
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=row, column=i, value=h)
        c.font, c.fill, c.alignment, c.border = F(bold=True, color="FFFFFF"), HEAD_FILL, Alignment(wrap_text=True, vertical="center"), BOX
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w


def _title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = F(bold=True, size=14, color=TEAL_HEX)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = F(italic=True, color="606B70")


def build_excel(path):
    wb = Workbook()
    tests = list(C.all_tests())
    n = len(tests)
    first, last = 4, 3 + n

    # ---- Read me
    ws = wb.active
    ws.title = "Read me"
    _title(ws, "Pensionz UAT tracker — Phases 0–7", f"Version {VERSION}, {ISSUED:%d %B %Y}. Goes with Pensionz-UAT-Guide.docx (same test IDs).")
    rows = [
        ("How to use", ""),
        ("1", "Setup: fill in the yellow cells (session date, sample data load date, testers). The test months are worked out for you."),
        ("2", "Test cases: for each test fill in Tester, Date, Result (drop-down), Remarks and Defect ID. After a fix, fill in Retest result and date."),
        ("3", "Defects: one row per defect; pick Severity and Status from the drop-downs."),
        ("4", "Dashboard: scores and the acceptance criteria update by themselves. Don't type on it."),
        ("5", "Bonus check: enter balances and dates to get the expected bonus for scenario S09."),
        ("6", "Sign-off: complete when the Dashboard says READY FOR SIGN-OFF (or with agreed conditions)."),
        ("", ""),
        ("Cells you fill in", "Yellow cells, and the Tester … Retest date columns of Test cases and every column of Defects."),
        ("Results", "; ".join(f"{k}: {v}" for k, v in RESULTS)),
        ("Priority weights", "; ".join(f"{k} = {C.WEIGHTS[k]}" for k in C.WEIGHTS)),
        ("Severity", "; ".join(f"{k}: {v}" for k, v in SEVERITY)),
        ("", ""),
        ("Acceptance criteria", ""),
    ] + [(str(i), t) for i, t in enumerate(ACCEPTANCE, 1)]
    for i, (a, b) in enumerate(rows, 4):
        ws.cell(row=i, column=1, value=a).font = F(bold=bool(a) and not a.isdigit())
        c = ws.cell(row=i, column=2, value=b)
        c.font, c.alignment = F(), WRAP
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 20, 120

    # ---- Setup
    su = wb.create_sheet("Setup")
    _title(su, "Session setup", "Yellow cells are inputs. Months follow from the session date.")
    setup_rows = [
        ("Session date", "=TODAY()", "Overwrite with the first UAT day to freeze the months.", "dd/mm/yyyy"),
        ("Sample data loaded on [L]", None, "Date of the sample members' contribution transactions (must be before the session date).", "dd/mm/yyyy"),
        ("[M] current processing month", "=DATE(YEAR(B4),MONTH(B4),1)", "", "mmmm yyyy"),
        ("[R] last month", "=EDATE(B6,-1)", "Sent live by the officer (S07).", "mmmm yyyy"),
        ("[H3]", "=EDATE(B6,-2)", "Migrated (S06).", "mmmm yyyy"),
        ("[H2]", "=EDATE(B6,-3)", "Migrated (S06).", "mmmm yyyy"),
        ("[H1]", "=EDATE(B6,-4)", "Migrated (S06); the employer's first contribution month; members 1–3 join on the 1st.", "mmmm yyyy"),
        ("[Y] yesterday", "=B4-1", "End of the bonus period in S09.", "dd/mm/yyyy"),
        ("Bonus days for stayers", '=IF(B5="","",B11-B5+1)', "([Y] − [L] + 1), used in S09-04.", "0"),
        ("", None, "", None),
        ("Pensionz address", "http://<test PC>:5278", "", None),
        ("Mailpit address", "http://<test PC>:8026", "", None),
        ("High pass-rate target", 0.95, "Acceptance criterion 3.", "0%"),
        ("Weighted score target", 0.95, "Acceptance criterion 5.", "0%"),
    ]
    for i, (label, value, note, fmt) in enumerate(setup_rows, 4):
        su.cell(row=i, column=1, value=label).font = F(bold=True)
        c = su.cell(row=i, column=2, value=value)
        c.font, c.border = F(), BOX
        if fmt:
            c.number_format = fmt
        if label in ("Session date", "Sample data loaded on [L]", "Pensionz address", "Mailpit address", "High pass-rate target", "Weighted score target"):
            c.fill = INPUT_FILL
        su.cell(row=i, column=3, value=note).font = F(italic=True, color="606B70")
    su["A19"] = "Priority"
    su["B19"] = "Weight"
    for cc in ("A19", "B19"):
        su[cc].font, su[cc].fill = F(bold=True, color="FFFFFF"), HEAD_FILL
    for i, (k, w) in enumerate(C.WEIGHTS.items(), 20):
        su.cell(row=i, column=1, value=k).font = F()
        su.cell(row=i, column=2, value=w).font = F()
    su["A24"] = "Testers"
    su["A24"].font, su["A24"].fill = F(bold=True, color="FFFFFF"), HEAD_FILL
    su["B24"] = "Organisation / role"
    su["B24"].font, su["B24"].fill = F(bold=True, color="FFFFFF"), HEAD_FILL
    for r in range(25, 33):
        for col in (1, 2):
            su.cell(row=r, column=col).fill = INPUT_FILL
            su.cell(row=r, column=col).border = BOX
    su.column_dimensions["A"].width, su.column_dimensions["B"].width, su.column_dimensions["C"].width = 32, 24, 80

    # ---- Test cases
    tc = wb.create_sheet("Test cases")
    _title(tc, "Test cases", "Fill in columns J–P. Final result = retest result if there is one, else result. Placeholders like [H1] are on the Setup sheet.")
    headers = ["Test ID", "Scenario", "Test", "Login(s)", "Steps", "Pass if", "Priority", "Weight", "Covers", "Tester", "Date tested",
               "Result", "Actual result / remarks", "Defect ID", "Retest result", "Retest date", "Final result"]
    _head(tc, 3, headers, [9, 22, 30, 20, 60, 50, 9, 7, 16, 14, 11, 11, 40, 10, 11, 11, 11])
    for r, (s, t) in enumerate(tests, first):
        vals = [t["id"], f"{s['id']} {s['title']}", t["title"], t["login"],
                "\n".join(f"{i}. {x}" for i, x in enumerate(t["steps"], 1)), "\n".join(f"• {x}" for x in t["expect"]),
                t["priority"], f"=IFERROR(VLOOKUP(G{r},Setup!$A$20:$B$22,2,FALSE),0)", t["refs"]]
        for col, v in enumerate(vals, 1):
            c = tc.cell(row=r, column=col, value=v)
            c.font, c.alignment, c.border = F(size=9), WRAP, BOX
        for col in range(10, 17):
            c = tc.cell(row=r, column=col)
            c.font, c.alignment, c.border, c.fill = F(size=9), WRAP, BOX, INPUT_FILL
        tc.cell(row=r, column=11).number_format = "dd/mm/yyyy"
        tc.cell(row=r, column=16).number_format = "dd/mm/yyyy"
        c = tc.cell(row=r, column=17, value=f'=IF(O{r}<>"",O{r},IF(L{r}="","Not tested",L{r}))')
        c.font, c.alignment, c.border = F(size=9, bold=True), WRAP, BOX
        tc.cell(row=r, column=1).font = F(size=9, bold=True)
    tc.freeze_panes = "D4"
    tc.auto_filter.ref = f"A3:Q{last}"
    dv = DataValidation(type="list", formula1='"Pass,Fail,Blocked,Not tested"', allow_blank=True)
    tc.add_data_validation(dv)
    dv.add(f"L{first}:L{last}")
    dv.add(f"O{first}:O{last}")
    colors = {"Pass": "C6EFCE", "Fail": "FFC7CE", "Blocked": "FFEB9C", "Not tested": "EDEDED"}
    for col in ("L", "O", "Q"):
        for k, fill in colors.items():
            tc.conditional_formatting.add(f"{col}{first}:{col}{last}",
                                          CellIsRule(operator="equal", formula=[f'"{k}"'], fill=PatternFill("solid", fgColor=fill)))
    tc.cell(row=2, column=10).comment = Comment("Example: Tester 'G. Phiri', Date 12/11/2026, Result Fail, Remarks 'Fee shows 2,600.00', Defect ID UAT-002.", "UAT")

    # ---- Defects
    df = wb.create_sheet("Defects")
    _title(df, "Defect log", "One row per defect. Severity and Status from the drop-downs. UAT-001 is a real, closed example.")
    dh = ["Defect ID", "Date raised", "Raised by", "Test ID", "Scenario", "Title", "Steps to reproduce", "Expected", "Actual",
          "Severity", "Status", "Fixed in (version / date)", "Retested by", "Retest date", "Notes"]
    _head(df, 3, dh, [10, 11, 14, 9, 24, 30, 40, 30, 30, 10, 18, 16, 13, 11, 30])
    example = ["UAT-001", date(2026, 11, 3), "User", None, None, "Sign-in returned a principal officer to a leftover staff page",
               "Sign out as staff on one tab, sign in as a principal officer.", "The officer lands on My schemes.",
               "A staff page address from the earlier session opened (with no access).", "High", "Closed", "2026-11-03", "User", date(2026, 11, 3),
               "Found before this guide existed, so no test ID. Fixed before the Phase 7 round (see docs/uat/defects.md)."]
    DEF_ROWS = 150
    for r in range(4, 4 + DEF_ROWS):
        for col in range(1, 16):
            c = df.cell(row=r, column=col)
            c.font, c.alignment, c.border = F(size=9), WRAP, BOX
            if col != 5:
                c.fill = INPUT_FILL
        df.cell(row=r, column=5, value=f'=IF(D{r}="","",IFERROR(INDEX(\'Test cases\'!$B${first}:$B${last},MATCH(D{r},\'Test cases\'!$A${first}:$A${last},0)),"Unknown test ID"))')
        df.cell(row=r, column=2).number_format = "dd/mm/yyyy"
        df.cell(row=r, column=14).number_format = "dd/mm/yyyy"
    for col, v in enumerate(example, 1):
        if v is not None:
            df.cell(row=4, column=col, value=v)
    dv_sev = DataValidation(type="list", formula1='"Critical,High,Medium,Low"', allow_blank=True)
    dv_st = DataValidation(type="list", formula1='"Open,In progress,Fixed - ready to retest,Closed,Rejected,Deferred"', allow_blank=True)
    df.add_data_validation(dv_sev)
    df.add_data_validation(dv_st)
    dv_sev.add(f"J4:J{3 + DEF_ROWS}")
    dv_st.add(f"K4:K{3 + DEF_ROWS}")
    df.freeze_panes = "B4"
    df.auto_filter.ref = f"A3:O{3 + DEF_ROWS}"

    # ---- Dashboard
    db = wb.create_sheet("Dashboard", 1)
    _title(db, "Dashboard", "Updates by itself from Test cases and Defects. Don't type here.")
    R = lambda col: f"'Test cases'!${col}${first}:${col}${last}"  # noqa: E731
    ID, PR, WT, FIN = R("A"), R("G"), R("H"), R("Q")
    _head(db, 4, ["Scenario", "Tests", "Passed", "Failed", "Blocked", "Not tested", "Executed", "Pass rate", "Weighted score"],
          [52, 8, 8, 8, 8, 10, 10, 10, 14])
    row = 5
    for s in C.SCENARIOS:
        key = f'"{s["id"]}-*"'
        db.cell(row=row, column=1, value=f"{s['id']} {s['title']}")
        db.cell(row=row, column=2, value=f"=COUNTIF({ID},{key})")
        for col, res in ((3, "Pass"), (4, "Fail"), (5, "Blocked"), (6, "Not tested")):
            db.cell(row=row, column=col, value=f'=COUNTIFS({ID},{key},{FIN},"{res}")')
        db.cell(row=row, column=7, value=f"=IF(B{row}=0,0,(B{row}-F{row})/B{row})")
        db.cell(row=row, column=8, value=f"=IF(B{row}-F{row}=0,0,C{row}/(B{row}-F{row}))")
        db.cell(row=row, column=9, value=f'=IFERROR(SUMIFS({WT},{ID},{key},{FIN},"Pass")/SUMIFS({WT},{ID},{key}),0)')
        row += 1
    total = row
    db.cell(row=total, column=1, value="All tests")
    for col in range(2, 7):
        L_ = get_column_letter(col)
        db.cell(row=total, column=col, value=f"=SUM({L_}5:{L_}{total - 1})")
    db.cell(row=total, column=7, value=f"=IF(B{total}=0,0,(B{total}-F{total})/B{total})")
    db.cell(row=total, column=8, value=f"=IF(B{total}-F{total}=0,0,C{total}/(B{total}-F{total}))")
    db.cell(row=total, column=9, value=f'=IFERROR(SUMIFS({WT},{FIN},"Pass")/SUM({WT}),0)')
    for r in range(5, total + 1):
        for col in range(1, 10):
            c = db.cell(row=r, column=col)
            c.border, c.font = BOX, F(bold=(r == total))
            if col >= 7:
                c.number_format = "0%"
        if r == total:
            for col in range(1, 10):
                db.cell(row=r, column=col).fill = LIGHT_FILL
    # by priority
    pr0 = total + 2
    _head(db, pr0, ["Priority", "Tests", "Passed", "Failed", "Blocked", "Not tested", "Executed", "Pass rate", ""])
    for i, p in enumerate(C.WEIGHTS, pr0 + 1):
        db.cell(row=i, column=1, value=p)
        db.cell(row=i, column=2, value=f'=COUNTIF({PR},"{p}")')
        for col, res in ((3, "Pass"), (4, "Fail"), (5, "Blocked"), (6, "Not tested")):
            db.cell(row=i, column=col, value=f'=COUNTIFS({PR},"{p}",{FIN},"{res}")')
        db.cell(row=i, column=7, value=f"=IF(B{i}=0,0,(B{i}-F{i})/B{i})")
        db.cell(row=i, column=8, value=f"=IF(B{i}-F{i}=0,0,C{i}/(B{i}-F{i}))")
        for col in range(1, 9):
            c = db.cell(row=i, column=col)
            c.border, c.font = BOX, F()
            if col >= 7:
                c.number_format = "0%"
    crit_row, high_row = pr0 + 1, pr0 + 2
    # defects
    d0 = pr0 + 5
    _head(db, d0, ["Defects", "Critical", "High", "Medium", "Low", "All", "", "", ""])
    SEV, ST = "Defects!$J$4:$J$153", "Defects!$K$4:$K$153"
    open_states = ("Open", "In progress", "Fixed - ready to retest")
    for i, (label, states) in enumerate((("Open (incl. in progress, ready to retest)", open_states), ("Closed", ("Closed",)),
                                         ("Rejected / deferred", ("Rejected", "Deferred"))), d0 + 1):
        db.cell(row=i, column=1, value=label)
        for col, sev in enumerate(("Critical", "High", "Medium", "Low"), 2):
            db.cell(row=i, column=col, value="=" + "+".join(f'COUNTIFS({SEV},"{sev}",{ST},"{st}")' for st in states))
        db.cell(row=i, column=6, value=f"=SUM(B{i}:E{i})")
        for col in range(1, 7):
            db.cell(row=i, column=col).border, db.cell(row=i, column=col).font = BOX, F()
    open_row = d0 + 1
    # acceptance
    a0 = d0 + 6
    _head(db, a0, ["Acceptance criterion", "Status", "", "", "", "", "", "", ""])
    checks = [
        (ACCEPTANCE[0], f"=IF(AND(F{total}=0,E{total}=0),\"Met\",\"Not met\")"),
        (ACCEPTANCE[1], f"=IF(C{crit_row}=B{crit_row},\"Met\",\"Not met\")"),
        (ACCEPTANCE[2], f"=IF(IF(B{high_row}=0,1,C{high_row}/B{high_row})>=Setup!$B$16,\"Met\",\"Not met\")"),
        (ACCEPTANCE[3], f"=IF(B{open_row}+C{open_row}=0,\"Met\",\"Not met\")"),
        (ACCEPTANCE[4], f"=IF(I{total}>=Setup!$B$17,\"Met\",\"Not met\")"),
    ]
    for i, (text, formula) in enumerate(checks, a0 + 1):
        db.cell(row=i, column=1, value=text).alignment = WRAP
        db.cell(row=i, column=2, value=formula)
        for col in (1, 2):
            db.cell(row=i, column=col).border, db.cell(row=i, column=col).font = BOX, F()
    verdict = a0 + len(checks) + 1
    db.cell(row=verdict, column=1, value="Overall")
    db.cell(row=verdict, column=2, value=f'=IF(COUNTIF(B{a0 + 1}:B{verdict - 1},"Met")={len(checks)},"READY FOR SIGN-OFF","NOT READY")')
    db.cell(row=verdict, column=1).font = F(bold=True)
    db.cell(row=verdict, column=2).font = F(bold=True)
    db.cell(row=verdict + 1, column=1, value=ACCEPTANCE[5] + " (checked on the Sign-off sheet)").font = F(italic=True, color="606B70")
    green, red = PatternFill("solid", fgColor="C6EFCE"), PatternFill("solid", fgColor="FFC7CE")
    rng = f"B{a0 + 1}:B{verdict}"
    db.conditional_formatting.add(rng, FormulaRule(formula=[f'OR(B{a0 + 1}="Met",B{a0 + 1}="READY FOR SIGN-OFF")'], fill=green))
    db.conditional_formatting.add(rng, FormulaRule(formula=[f'OR(B{a0 + 1}="Not met",B{a0 + 1}="NOT READY")'], fill=red))
    db.column_dimensions["A"].width, db.column_dimensions["B"].width = 78, 22

    # ---- Bonus check
    bc = wb.create_sheet("Bonus check")
    _title(bc, "Bonus check (scenario S09)", "Per account: balance × rate × days ÷ 365, rounded to 2 decimals; days = end − posting date + 1. Yellow cells are inputs.")
    blocks = [("S09-03 Interim for the leaver (Tadala Ngwira)", 6, "=Setup!B5", 0),
              ("S09-04 Final — stayer (Thoko Mwale)", 8, "=Setup!B11", 0),
              ("S09-04 Final — leaver (Tadala Ngwira): less the interim credited", 8, "=Setup!B5", 1)]
    r = 4
    first_block_calc = None
    for title, rate, end, less_interim in blocks:
        bc.cell(row=r, column=1, value=title).font = F(bold=True, color=TEAL_HEX, size=11)
        bc.cell(row=r + 1, column=1, value="Rate % a year")
        bc.cell(row=r + 1, column=2, value=rate)
        bc.cell(row=r + 2, column=1, value="Calculate to (end)")
        bc.cell(row=r + 2, column=2, value=end)
        bc.cell(row=r + 3, column=1, value="Balances posted on [L]")
        bc.cell(row=r + 3, column=2, value="=Setup!B5")
        for rr in (r + 1, r + 2, r + 3):
            bc.cell(row=rr, column=2).fill, bc.cell(row=rr, column=2).border = INPUT_FILL, BOX
        bc.cell(row=r + 2, column=2).number_format = bc.cell(row=r + 3, column=2).number_format = "dd/mm/yyyy"
        hr = r + 5
        _head(bc, hr, ["Account", "Balance (MWK)", "Days", "Calculated", "Already credited", "Bonus to credit"])
        for i, acct in enumerate(("Employee", "Employee voluntary (AVC)", "Employer", "Transfer in"), hr + 1):
            bc.cell(row=i, column=1, value=acct)
            bc.cell(row=i, column=2).fill = INPUT_FILL
            bc.cell(row=i, column=3, value=f'=IF(OR($B${r + 2}="",$B${r + 3}=""),"",$B${r + 2}-$B${r + 3}+1)')
            bc.cell(row=i, column=4, value=f'=IF(OR(B{i}="",C{i}=""),"",ROUND(B{i}*$B${r + 1}/100*C{i}/365,2))')
            if less_interim:
                bc.cell(row=i, column=5, value=f"=IF(D{first_block_calc + (i - hr - 1)}=\"\",0,D{first_block_calc + (i - hr - 1)})")
            else:
                bc.cell(row=i, column=5, value=0)
            bc.cell(row=i, column=6, value=f'=IF(D{i}="","",D{i}-E{i})')
            for col in range(1, 7):
                c = bc.cell(row=i, column=col)
                c.border, c.font = BOX, F()
                if col in (2, 4, 5, 6):
                    c.number_format = "#,##0.00"
        if first_block_calc is None:
            first_block_calc = hr + 1
        tot = hr + 5
        bc.cell(row=tot, column=1, value="Total").font = F(bold=True)
        for col in (4, 5, 6):
            L_ = get_column_letter(col)
            c = bc.cell(row=tot, column=col, value=f"=SUM({L_}{hr + 1}:{L_}{hr + 4})")
            c.font, c.number_format, c.border = F(bold=True), "#,##0.00", BOX
        r = tot + 3
    bc.cell(row=r - 3 + 3, column=1)
    bc.cell(row=4, column=8, value="Note").font = F(bold=True)
    bc.cell(row=5, column=8, value="Enter Tadala's balances in the first block; the third block reuses the first block's figures as already credited. "
                                    "Enter the same balances in the third block. Balances: Enquiries → Main information (employee lines; employer lines).").alignment = WRAP
    bc.column_dimensions["H"].width = 50
    chk = r
    bc.cell(row=chk, column=1, value="Calculator self-check (from the system's automated tests)").font = F(bold=True, color=TEAL_HEX, size=11)
    bc.cell(row=chk + 1, column=1, value="100,000.00 × 5% × 120 days ÷ 365 should be 1,643.84 →")
    bc.cell(row=chk + 1, column=4, value="=ROUND(100000*5/100*120/365,2)").number_format = "#,##0.00"
    bc.cell(row=chk + 2, column=1, value="at 6.5% should be 2,136.99 →")
    bc.cell(row=chk + 2, column=4, value="=ROUND(100000*6.5/100*120/365,2)").number_format = "#,##0.00"
    for col, w in zip("ABCDEF", (34, 16, 8, 14, 16, 16)):
        bc.column_dimensions[col].width = w

    # ---- Sign-off
    so = wb.create_sheet("Sign-off")
    _title(so, "Sign-off", "Complete when the Dashboard shows READY FOR SIGN-OFF, or record the agreed conditions.")
    items = [("Dashboard result", f"=Dashboard!B{verdict}"), ("Tests run / all", f"=Dashboard!B{total}-Dashboard!F{total}&\" / \"&Dashboard!B{total}"),
             ("Weighted score", f"=Dashboard!I{total}"), ("Open Medium/Low defects and agreed fix dates", None),
             ("Decision (Accepted / Accepted with conditions / Not accepted)", None), ("Conditions", None)]
    for i, (label, value) in enumerate(items, 4):
        so.cell(row=i, column=1, value=label).font = F(bold=True)
        c = so.cell(row=i, column=2, value=value)
        c.border, c.alignment = BOX, WRAP
        if value is None:
            c.fill = INPUT_FILL
        if label == "Weighted score":
            c.number_format = "0%"
    dv_dec = DataValidation(type="list", formula1='"Accepted,Accepted with conditions,Not accepted"', allow_blank=True)
    so.add_data_validation(dv_dec)
    dv_dec.add("B8")
    _head(so, 12, ["Name", "Role", "Signature", "Date"])
    for i, role in enumerate(("UAT lead", "Business owner", "Pension administration", "Development lead"), 13):
        so.cell(row=i, column=2, value=role)
        for col in (1, 3, 4):
            so.cell(row=i, column=col).fill = INPUT_FILL
        for col in range(1, 5):
            so.cell(row=i, column=col).border = BOX
        so.row_dimensions[i].height = 28
    so.column_dimensions["A"].width, so.column_dimensions["B"].width = 48, 60
    so.column_dimensions["C"].width, so.column_dimensions["D"].width = 24, 14

    for sheet in wb.worksheets:
        sheet.sheet_view.showGridLines = sheet.title in ("Test cases", "Defects")
        sheet.page_setup.orientation, sheet.page_setup.paperSize = "landscape", sheet.PAPERSIZE_A4
        sheet.page_setup.fitToWidth, sheet.page_setup.fitToHeight = 1, 0
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_margins.left = sheet.page_margins.right = 0.4
        if sheet.title in ("Test cases", "Defects"):
            sheet.print_title_rows = "3:3"
        for rw in sheet.iter_rows():
            for c in rw:
                if c.font and c.font.name != FONT:
                    c.font = Font(name=FONT, size=c.font.size or 10, bold=c.font.bold, italic=c.font.italic, color=c.font.color)
    wb.save(path)


# ============================================================ sample files


def build_samples(folder):
    import fitz
    folder.mkdir(exist_ok=True)
    for name, what, _ in SAMPLE_FILES:
        doc = fitz.open()
        page = doc.new_page(width=595, height=842)
        page.insert_text((60, 90), "SAMPLE — FOR TESTING ONLY", fontsize=22, color=(0.75, 0.1, 0.1))
        page.insert_text((60, 130), what, fontsize=16)
        lines = ["Pensionz user acceptance testing — invented document, no real person or organisation.",
                 "Kapiri Grain Millers Ltd (fictitious) · P.O. Box 000, Lilongwe",
                 f"Issued {ISSUED:%d %B %Y}"]
        for i, line in enumerate(lines):
            page.insert_text((60, 170 + i * 20), line, fontsize=11)
        page.draw_rect(fitz.Rect(60, 260, 535, 700), color=(0.6, 0.6, 0.6), dashes="[4] 0")
        page.insert_text((200, 480), "(no real content)", fontsize=14, color=(0.6, 0.6, 0.6))
        doc.save(folder / name)


if __name__ == "__main__":
    build_word(UAT / "Pensionz-UAT-Guide.docx")
    build_excel(UAT / "Pensionz-UAT-Tracker.xlsx")
    build_samples(UAT / "sample-files")
    print("built", UAT / "Pensionz-UAT-Guide.docx", UAT / "Pensionz-UAT-Tracker.xlsx", UAT / "sample-files")
