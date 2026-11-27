"""Contribution schedule spreadsheet and reader (FR-CON-003).

Layout (the employer's own sample, UAT 2026-11-08): a title row, a **rates row**
(EE / ER from the category terms; GLA / brokerage / admin from the employer's
"% of monthly salary" fee rules), then the headings:

Ser No | Member number | Employee no | Member | Scheme | Monthly salary | EE | ER | AVC | GLA | Brokerage | Admin | Total | Status

It is prefilled with the employer's active members (or the draft's lines) at the
expected amounts, so an employer usually only corrects the exceptions. Total is a
formula and Status (NEW / AMEND / ACTIVE) is worked out by the system: both are
ignored on reading. Reading finds the heading row itself, accepts the earlier
layout's headings ("Account code", "Employee contribution", …) and .csv files."""
import csv
import io
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException, status
from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.core.config import settings

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
SHEET = "Schedule"
HEADER_ROW = 3


@dataclass(frozen=True)
class Column:
    key: str
    label: str
    required: bool
    width: int
    help: str
    # Other headings accepted on reading (the earlier layout).
    aliases: tuple[str, ...] = ()
    # Written by us, ignored on reading.
    computed: bool = False


COLUMNS = [
    Column("ser_no", "Ser No", False, 7, "Row number, for your reference.", computed=True),
    Column("account_code", "Member number", True, 16, "The member's number with us (prefilled). Add a row for a member who is missing.",
           ("account code",)),
    Column("employee_no", "Employee no", False, 12, "Your payroll number for the employee — used when the member number is blank."),
    Column("member_name", "Member", False, 28, "The member's name, for your reference; not used to match the member.", ("member name",)),
    Column("category", "Scheme", False, 16, "The member's benefit category, for your reference.", computed=True),
    Column("pensionable_salary", "Monthly salary", False, 16, "Monthly pensionable salary the contributions and charges are worked out on.",
           ("pensionable salary",)),
    Column("employee", "EE", False, 14, "Employee contribution, deducted from pay (MWK).", ("employee contribution",)),
    Column("employer", "ER", False, 14, "Employer contribution (MWK).", ("employer contribution",)),
    Column("voluntary", "AVC", False, 12, "Additional voluntary contributions by the employee, if any.", ("voluntary (avc)", "voluntary")),
    Column("gla", "GLA", False, 12, "Group life assurance premium, % of monthly salary — paid by you on top, to the insurer."),
    Column("brokerage", "Brokerage", False, 12, "Brokerage, % of monthly salary — paid by you on top, to the broker."),
    Column("admin", "Admin", False, 12, "Administration fee, % of monthly salary — paid by you on top, to the administrator."),
    Column("total", "Total", False, 15, "EE + ER + AVC + GLA + Brokerage + Admin (worked out by the sheet).", computed=True),
    Column("change", "Status", False, 10, "NEW: joined this month. AMEND: salary or details changed this month. ACTIVE: no change. "
                                          "Worked out by us — you don't need to fill it in.", computed=True),
]
# Read only (not in the new layout): an employer may still send severance.
EXTRA = [Column("severance", "Severance", False, 14, "Severance allowance paid into the fund, if any.")]
BY_LABEL = {name: c for c in (*COLUMNS, *EXTRA) for name in (c.label.lower(), *c.aliases)}
MONEY_KEYS = ("pensionable_salary", "employee", "employer", "voluntary", "severance", "gla", "brokerage", "admin")
SUMMED = ("employee", "employer", "voluntary", "gla", "brokerage", "admin")
RATE_KEYS = {"employee": "employee", "employer": "employer", "gla": "gla", "brokerage": "brokerage", "admin": "admin"}


def label(key: str) -> str:
    return next(c.label for c in (*COLUMNS, *EXTRA) if c.key == key)


def _bad(message: str) -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, message)


def template(title: str, month: date, rows: list[dict], rates: dict[str, str] | None = None) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    letter = {c.key: get_column_letter(i) for i, c in enumerate(COLUMNS, start=1)}
    head_fill, req_fill, rate_fill = PatternFill("solid", fgColor="DCE9EC"), PatternFill("solid", fgColor="F6D7B0"), PatternFill("solid", fgColor="FFF4CE")
    thin = Side(style="thin", color="BFC9CC")

    ws.cell(row=1, column=1, value=f"Contribution schedule — {title} — {month:%B %Y}").font = Font(bold=True, size=13)
    ws.cell(row=2, column=1, value="Rates").font = Font(bold=True)
    for key, rate_key in RATE_KEYS.items():
        cell = ws.cell(row=2, column=COLUMNS.index(next(c for c in COLUMNS if c.key == key)) + 1, value=(rates or {}).get(rate_key, "—"))
        cell.font, cell.fill, cell.alignment = Font(bold=True), rate_fill, Alignment(horizontal="right")
    for i, col in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=HEADER_ROW, column=i, value=col.label + (" *" if col.required else ""))
        cell.font, cell.fill = Font(bold=True), req_fill if col.required else head_fill
        cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="center")
        cell.border = Border(bottom=thin)
        cell.comment = Comment(col.help, settings.brand_name, width=260, height=90)
        ws.column_dimensions[get_column_letter(i)].width = col.width

    r = HEADER_ROW
    for n, row in enumerate(rows, start=1):
        r += 1
        for i, col in enumerate(COLUMNS, start=1):
            if col.key == "ser_no":
                value = n
            elif col.key == "total":
                value = "=" + "+".join(f"{letter[k]}{r}" for k in SUMMED)
            else:
                value = row.get(col.key)
                if col.key in MONEY_KEYS and value is not None:
                    value = float(value)
            ws.cell(row=r, column=i, value=value)
    # Room to add members, with the Total formula already in place.
    for extra in range(r + 1, r + 21):
        ws.cell(row=extra, column=COLUMNS.index(next(c for c in COLUMNS if c.key == "total")) + 1,
                value="=" + "+".join(f"{letter[k]}{extra}" for k in SUMMED))
    last = r + 20
    for row_cells in ws.iter_rows(min_row=HEADER_ROW + 1, max_row=last, min_col=6, max_col=13):
        for cell in row_cells:
            cell.number_format = "#,##0.00"
    # Totals row.
    total_row = last + 1
    ws.cell(row=total_row, column=4, value="Total").font = Font(bold=True)
    for key in ("pensionable_salary", *SUMMED, "total"):
        cell = ws.cell(row=total_row, column=COLUMNS.index(next(c for c in COLUMNS if c.key == key)) + 1,
                       value=f"=SUM({letter[key]}{HEADER_ROW + 1}:{letter[key]}{last})")
        cell.font, cell.number_format, cell.border = Font(bold=True), "#,##0.00", Border(top=thin)
    ws.freeze_panes = f"A{HEADER_ROW + 1}"

    guide = wb.create_sheet("Guide")
    guide["A1"] = f"Contribution schedule — {title} — {month:%B %Y}"
    guide["A1"].font = Font(bold=True, size=13)
    guide["A2"] = ("One row per member. The sheet is prefilled with your active members and what we expect from their salary on "
                   "record — change any that differ and add members who are missing (the Total formula is ready on the empty rows). "
                   "Don't rename the headings. Hover over a heading to read what goes in it.")
    guide.append([])
    guide.append(["Column", "Required", "What to enter"])
    for c in guide[4]:
        c.font = Font(bold=True)
    for col in COLUMNS:
        guide.append([col.label, "Yes" if col.required else "", col.help])
    guide.column_dimensions["A"].width, guide.column_dimensions["B"].width, guide.column_dimensions["C"].width = 18, 10, 100
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _text(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    return s or None


def parse_money(v) -> Decimal | None:
    """Blank → None; "1,250.5" / 1250.5 → Decimal; anything else raises ValueError."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, str) and v.strip().strip("-–— ") == "":
        return None
    try:
        d = Decimal(str(v).replace(",", "").replace("MWK", "").strip())
    except InvalidOperation:
        raise ValueError(f"“{v}” isn't an amount")
    if not d.is_finite():
        raise ValueError(f"“{v}” isn't an amount")
    return d


def _header_index(table: list[list]) -> int:
    """The heading row: the first of the top rows naming the member number (or the earlier "Account code")."""
    for i, row in enumerate(table[:10]):
        names = {str(h or "").replace("*", "").strip().lower() for h in row}
        if names & {"member number", "account code"}:
            return i
    raise _bad("The heading row wasn't found — it needs a “Member number” column. Use the template and keep its headings.")


def read(filename: str, content: bytes) -> list[tuple[int, dict]]:
    """[(spreadsheet row number, {key: raw value})] for rows naming a member or with amounts."""
    if len(content) > MAX_BYTES:
        raise _bad("The file is larger than 5 MB — split it into smaller files")
    name = (filename or "").lower()
    if name.endswith(".csv"):
        table = list(csv.reader(io.StringIO(content.decode("utf-8-sig", errors="replace"))))
    elif name.endswith(".xlsx"):
        try:
            wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        except Exception:
            raise _bad("That file couldn't be read as an Excel workbook (.xlsx)")
        ws = wb[SHEET] if SHEET in wb.sheetnames else wb.worksheets[0]
        table = [list(r) for r in ws.iter_rows(values_only=True)]
    else:
        raise _bad("Upload the schedule as .xlsx (or .csv)")
    if not table:
        raise _bad("The file is empty")
    h = _header_index(table)
    header = [str(x or "").replace("*", "").strip().lower() for x in table[h]]
    columns = [BY_LABEL.get(x) for x in header]
    keys = [c.key if c is not None and not c.computed else None for c in columns]
    if not any(k in keys for k in ("employee", "employer", "voluntary", "severance")):
        raise _bad("The file has no contribution columns (EE, ER, AVC) — use the template")
    rows = []
    for n, raw in enumerate(table[h + 1:], start=h + 2):
        values = {k: v for k, v in zip(keys, raw) if k}
        # Skip empty rows, rows with only the Total formula, and the totals row.
        if not (_text(values.get("account_code")) or _text(values.get("employee_no"))):
            name = _text(values.get("member_name"))
            if name and name.lower() == "total":
                continue
            if not name and all(_text(v) is None or (k in MONEY_KEYS and _zero(v)) for k, v in values.items()):
                continue
        rows.append((n, {k: (_text(v) if k not in MONEY_KEYS else v) for k, v in values.items()}))
    if not rows:
        raise _bad("There are no members in the file")
    if len(rows) > MAX_ROWS:
        raise _bad(f"Up to {MAX_ROWS} rows per file — this one has {len(rows)}")
    return rows


def _zero(v) -> bool:
    try:
        return parse_money(v) in (None, Decimal("0"))
    except ValueError:
        return False

