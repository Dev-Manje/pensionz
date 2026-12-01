// Styled "magazine" Pension+ proposal. usage: node build.js <out.docx>
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType,
  BorderStyle, AlignmentType, HeadingLevel, Header, Footer, PageNumber, LevelFormat, SectionType,
  VerticalAlign, HorizontalPositionRelativeFrom, VerticalPositionRelativeFrom, TextWrappingType, PageBreak,
  TableLayoutType, HeightRule,
} = require("docx");

const OUT = process.argv[2];
const REPO = "c:/x/htdocs/pensionz";
const IMG = `${REPO}/docs/proposal/images`;
const HERE = __dirname;

// brand
const INDIGO = "262A6E", INDIGO_DK = "1A1D52", INDIGO_LT = "4B5096", GOLD = "D39A0C", GOLD_LT = "FBF3DF";
const INK = "2B2E3A", MUTED = "6B6F80", TINT = "F4F5F8", TINT2 = "E9EBF4", LINE = "DFE2EC", WHITE = "FFFFFF";
const FONT = "Calibri", FONT_LIGHT = "Calibri Light";

// A4, 0.8in margins
const PAGE_W = 11906, PAGE_H = 16838, MARGIN = 1152;
const CW = PAGE_W - 2 * MARGIN; // 9602
const PX = (dxa) => Math.round(dxa / 15); // 96 dpi: 1px = 15 dxa
const CW_PX = PX(CW);

const pngSize = (file) => { const b = fs.readFileSync(file); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
function img(file, maxW, maxH = 900, opts = {}) {
  const data = fs.readFileSync(file);
  let [w, h] = pngSize(file);
  const s = Math.min(maxW / w, maxH / h, 1);
  return new ImageRun({ type: "png", data, transformation: { width: Math.round(w * s), height: Math.round(h * s) }, ...opts });
}

// ---------- text helpers ----------
// "**bold** plain" -> runs
function runs(text, base = {}) {
  const out = [];
  text.split(/(\*\*[^*]+\*\*)/).forEach((part) => {
    if (!part) return;
    if (part.startsWith("**")) out.push(new TextRun({ text: part.slice(2, -2), bold: true, color: base.boldColor || INDIGO, ...strip(base) }));
    else out.push(new TextRun({ text: part, ...strip(base) }));
  });
  return out;
}
const strip = (b) => { const { boldColor, ...r } = b; return r; };
const P = (text, o = {}) => new Paragraph({ children: runs(text, o.run || {}), spacing: { after: 140, line: 288 }, ...o.para });
const bullet = (text, level = 0) => new Paragraph({ numbering: { reference: "dots", level }, children: runs(text), spacing: { after: 80, line: 276 } });
const spacer = (after = 120) => new Paragraph({ spacing: { after, before: 0 }, children: [] });

// kicker + big heading (each main section starts a new page)
let sectionNo = 0;
function sectionTitle(title, kicker, { newPage = true } = {}) {
  sectionNo += 1;
  const n = String(sectionNo).padStart(2, "0");
  return [
    new Paragraph({
      pageBreakBefore: newPage,
      spacing: { before: 0, after: 40 },
      children: [wmRun(), new TextRun({ text: `${n}  ·  ${kicker.toUpperCase()}`, font: FONT, size: 18, bold: true, color: GOLD, characterSpacing: 40 })],
    }),
    new Paragraph({
      heading: HeadingLevel.HEADING_1,
      children: [new TextRun({ text: title })],
      border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: GOLD, space: 8 } },
    }),
  ];
}
const h2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });

// lead paragraph: larger, indigo-ish
const lead = (text) => new Paragraph({ children: runs(text, { size: 26, color: INDIGO_DK }), spacing: { after: 200, line: 312 } });

// ---------- table helpers ----------
const NONE = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: NONE, bottom: NONE, left: NONE, right: NONE, insideHorizontal: NONE, insideVertical: NONE };
const thin = { style: BorderStyle.SINGLE, size: 4, color: LINE };

function cell(children, width, o = {}) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    shading: o.fill ? { type: ShadingType.CLEAR, color: "auto", fill: o.fill } : undefined,
    margins: { top: o.pad ?? 100, bottom: o.pad ?? 100, left: o.padX ?? 140, right: o.padX ?? 140 },
    verticalAlign: o.vAlign || VerticalAlign.TOP,
    borders: o.borders,
    columnSpan: o.span,
    children: Array.isArray(children) ? children : [children],
  });
}
const cellText = (text, o = {}) => new Paragraph({ children: runs(text, o.run || { size: 20 }), spacing: { after: 0, line: 264 }, alignment: o.align });

// branded data table: indigo header row, banded body
function dataTable(header, rows, widths) {
  const total = widths.reduce((a, b) => a + b, 0);
  const hdr = new TableRow({
    tableHeader: true,
    children: header.map((h, i) => cell(cellText(h, { run: { bold: true, color: WHITE, size: 19 } }), widths[i], { fill: INDIGO })),
  });
  const body = rows.map((r, ri) => new TableRow({
    cantSplit: true,
    children: r.map((t, i) => cell(cellText(t, { run: { size: 20, color: INK, bold: i === 0 && !t.includes("**"), boldColor: INDIGO } }), widths[i], { fill: ri % 2 ? TINT : WHITE })),
  }));
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths, layout: TableLayoutType.FIXED,
    borders: { top: NONE, left: NONE, right: NONE, bottom: { style: BorderStyle.SINGLE, size: 8, color: INDIGO }, insideHorizontal: thin, insideVertical: NONE },
    rows: [hdr, ...body],
  });
}

// gold-edged callout
function callout(label, text, fill = GOLD_LT, edge = GOLD) {
  return new Table({
    width: { size: CW, type: WidthType.DXA }, columnWidths: [CW], layout: TableLayoutType.FIXED,
    borders: { top: NONE, bottom: NONE, right: NONE, left: { style: BorderStyle.SINGLE, size: 36, color: edge }, insideHorizontal: NONE, insideVertical: NONE },
    rows: [new TableRow({ children: [cell([
      new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: label.toUpperCase(), bold: true, size: 17, color: edge === GOLD ? "9A6F00" : edge, characterSpacing: 30 })] }),
      new Paragraph({ spacing: { after: 0, line: 288 }, children: runs(text, { size: 21, color: INK }) }),
    ], CW, { fill, pad: 180, padX: 260 })] })],
  });
}

// pull quote
const quote = (text) => new Paragraph({
  spacing: { before: 240, after: 280, line: 300 },
  indent: { left: 360 },
  border: { left: { style: BorderStyle.SINGLE, size: 30, color: GOLD, space: 14 } },
  children: [new TextRun({ text, font: FONT_LIGHT, size: 34, italics: true, color: INDIGO })],
});

// row of big stat tiles
function stats(items) {
  const gap = 160, w = Math.floor((CW - gap * (items.length - 1)) / items.length);
  const widths = []; items.forEach((_, i) => { widths.push(w); if (i < items.length - 1) widths.push(gap); });
  widths[widths.length - 1] += CW - widths.reduce((a, b) => a + b, 0);
  const cells = [];
  items.forEach(([num, label], i) => {
    cells.push(cell([
      new Paragraph({ alignment: AlignmentType.LEFT, spacing: { after: 0, line: 240 }, children: [new TextRun({ text: num, font: FONT_LIGHT, size: 64, color: WHITE })] }),
      new Paragraph({ spacing: { after: 0, line: 252 }, children: [new TextRun({ text: label, size: 19, color: "D9DBEE" })] }),
    ], w, { fill: INDIGO, pad: 200, padX: 200 }));
    if (i < items.length - 1) cells.push(cell(spacer(0), gap, {}));
  });
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: widths, layout: TableLayoutType.FIXED, borders: noBorders, rows: [new TableRow({ children: cells })] });
}

// grid of cards (title + text)
function cards(items, cols = 2, { fill = TINT, titleColor = INDIGO, topBar = GOLD } = {}) {
  const gap = 200, w = Math.floor((CW - gap * (cols - 1)) / cols);
  const widths = []; for (let i = 0; i < cols; i++) { widths.push(w); if (i < cols - 1) widths.push(gap); }
  widths[widths.length - 1] += CW - widths.reduce((a, b) => a + b, 0);
  const rows = [];
  for (let r = 0; r < items.length; r += cols) {
    const cells = [];
    for (let c = 0; c < cols; c++) {
      const it = items[r + c];
      const body = it ? [
        new Paragraph({ spacing: { after: 80, line: 264 }, children: [new TextRun({ text: it[0], bold: true, size: 23, color: titleColor })] }),
        ...[].concat(it[1]).map((t) => new Paragraph({ spacing: { after: 60, line: 276 }, children: runs(t, { size: 20, color: INK }) })),
      ] : [spacer(0)];
      cells.push(cell(body, w, { fill: it ? fill : undefined, pad: 180, padX: 200, borders: it ? { top: { style: BorderStyle.SINGLE, size: 18, color: topBar }, bottom: NONE, left: NONE, right: NONE } : undefined }));
      if (c < cols - 1) cells.push(cell(spacer(0), gap));
    }
    rows.push(new TableRow({ cantSplit: true, children: cells }));
    if (r + cols < items.length) rows.push(new TableRow({ height: { value: gap, rule: HeightRule.EXACT }, children: widths.map((ww) => cell(spacer(0), ww, { pad: 0 })) }));
  }
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: widths, layout: TableLayoutType.FIXED, borders: noBorders, rows });
}

// screenshot with frame + caption
function shot(file, title, text, maxH = 820, { wm = false } = {}) {
  return [
    new Paragraph({ keepNext: true, spacing: { before: 120, after: 60 }, children: [...(wm ? [wmRun()] : []), new TextRun({ text: title, bold: true, size: 24, color: INDIGO })] }),
    new Paragraph({ keepNext: true, spacing: { after: 140, line: 276 }, children: runs(text, { size: 20, color: MUTED }) }),
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { after: 280 },
      border: { top: thin, bottom: thin, left: thin, right: thin },
      children: [img(file, CW_PX - 12, maxH)],
    }),
  ];
}

// numbered feature module (used inside two-column section)
function moduleBlock(n, title, items, { wm = false } = {}) {
  return [
    new Paragraph({ keepNext: true, keepLines: true, spacing: { before: 200, after: 0 }, children: [...(wm ? [wmRun()] : []), new TextRun({ text: String(n).padStart(2, "0"), font: FONT_LIGHT, size: 44, color: GOLD })] }),
    new Paragraph({ keepNext: true, spacing: { before: 0, after: 100 }, border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: LINE, space: 4 } }, children: [new TextRun({ text: title, bold: true, size: 24, color: INDIGO })] }),
    ...items.map((t) => new Paragraph({ numbering: { reference: "dots", level: 0 }, children: runs(t, { size: 19 }), spacing: { after: 70, line: 264 } })),
  ];
}

// big numbered steps
function steps(items) {
  const nw = 900, tw = CW - nw;
  return new Table({
    width: { size: CW, type: WidthType.DXA }, columnWidths: [nw, tw], layout: TableLayoutType.FIXED,
    borders: { ...noBorders, insideHorizontal: thin },
    rows: items.map((t, i) => new TableRow({ cantSplit: true, children: [
      cell(new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: String(i + 1), font: FONT_LIGHT, size: 52, color: GOLD })] }), nw, { vAlign: VerticalAlign.CENTER, pad: 120 }),
      cell(new Paragraph({ spacing: { after: 0, line: 276 }, children: runs(t, { size: 22, color: INK }) }), tw, { vAlign: VerticalAlign.CENTER, pad: 120 }),
    ] })),
  });
}

// ---------- header / footer ----------
// "CONFIDENTIAL" watermark: transparent PNG floated behind the text, centred on the page (body pages only)
const WM = 640; // px
const EMU = 9525;
// Word draws header content behind the body, so table fills and screenshots would hide a header watermark.
// Instead it is anchored (in front, ~7% opaque) on the first paragraph of every body page: section titles
// plus the continuation pages marked { wm: true }. Positioned relative to the page, so it lands centred.
const wmRun = () => new ImageRun({
  type: "png", data: fs.readFileSync(path.join(HERE, "watermark.png")),
  transformation: { width: WM, height: WM },
  floating: {
    horizontalPosition: { relative: HorizontalPositionRelativeFrom.PAGE, offset: Math.round((794 - WM) / 2) * EMU },
    verticalPosition: { relative: VerticalPositionRelativeFrom.PAGE, offset: Math.round((1123 - WM) / 2) * EMU },
    // in front: table cell fills would hide it behind the text; the PNG is ~7% opaque so text stays readable
    wrap: { type: TextWrappingType.NONE }, behindDocument: false, allowOverlap: true,
  },
});
const header = new Header({ children: [new Paragraph({
  spacing: { after: 0 },
  border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: LINE, space: 6 } },
  tabStops: [{ type: "right", position: CW }],
  children: [img(`${IMG}/pensionplus-logo.png`, 96, 30), new TextRun({ text: "\tPension administration platform  ·  Proposal", size: 16, color: MUTED })],
})] });
const footer = new Footer({ children: [new Paragraph({
  tabStops: [{ type: "right", position: CW }],
  children: [
    new TextRun({ text: "Pension+ by  ", size: 16, color: MUTED }),
    img(`${REPO}/docs/start_logo/Start_logo_3.png`, 58, 12, { altText: { name: "Start", description: "Start logo", title: "Start" } }),
    new TextRun({ text: "   ·   Confidential", size: 16, color: MUTED }),
    new TextRun({ text: "\t", size: 16 }),
    new TextRun({ children: [PageNumber.CURRENT], size: 18, bold: true, color: INDIGO }),
  ],
})] });

// ---------- cover ----------
const cover = [
  new Paragraph({ children: [new ImageRun({
    type: "png", data: fs.readFileSync(path.join(HERE, "cover-bg.png")),
    transformation: { width: 794, height: 1123 },
    floating: {
      horizontalPosition: { relative: HorizontalPositionRelativeFrom.PAGE, offset: 0 },
      verticalPosition: { relative: VerticalPositionRelativeFrom.PAGE, offset: 0 },
      wrap: { type: TextWrappingType.NONE }, behindDocument: true, allowOverlap: true,
    },
  })] }),
  spacer(1400),
  new Paragraph({ spacing: { after: 700 }, children: [img(`${REPO}/docs/brand/png/pensionplus-logo-on-dark.png`, 330, 90)] }),
  new Paragraph({ spacing: { after: 120 }, children: [new TextRun({ text: "PROPOSAL", bold: true, size: 22, color: "F2C94C", characterSpacing: 120 })] }),
  new Paragraph({ spacing: { after: 0, line: 228 }, children: [new TextRun({ text: "One platform for", font: FONT_LIGHT, size: 76, color: WHITE })] }),
  new Paragraph({ spacing: { after: 0, line: 228 }, children: [new TextRun({ text: "every fund you run", font: FONT_LIGHT, size: 76, color: WHITE })] }),
  new Paragraph({ spacing: { before: 360, after: 0, line: 300 }, children: [new TextRun({ text: "Pension administration from employer onboarding to pensioner payroll: contributions, earnings, benefits and annuities in one ledger, with full controls.", size: 26, color: "D9DBEE" })] }),
  spacer(1900),
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "Prepared for", size: 20, color: "A9ACD0" })] }),
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "Press Corporation plc", bold: true, size: 28, color: WHITE })] }),
  new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: "P.O. Box 1227, Blantyre", size: 20, color: "D9DBEE" })] }),
  new Paragraph({ spacing: { after: 360 }, children: [new TextRun({ text: "Malawi, Central Africa", size: 20, color: "D9DBEE" })] }),
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "December 2026", size: 20, color: "A9ACD0" })] }),
];

// ---------- content ----------
const body1 = [
  ...sectionTitle("Executive summary", "Overview", { newPage: false }),
  lead("Pension+ is a web-based pension administration platform that takes a fund from employer onboarding through contributions, earnings, benefits, annuities and pensioner payroll, in one system with full controls."),
  P("It replaces desktop systems with a back office, an employer portal and a member portal, all working from the same ledger."),
  spacer(80),
  stats([["12", "modules on one ledger"], ["5", "fund types supported"], ["3", "portals: staff, employer, member"], ["2", "people on every money change"]]),
  spacer(200),
  h2("What it gives your organisation"),
  cards([
    ["Employers do their own admin", "Principal officers onboard their scheme, add members, upload contribution schedules and report payments online, so staff check work rather than key it in."],
    ["Money ties out every day", "Every contribution, bonus, benefit and fee posts to a double-entry fund ledger. Member balances always agree with the books."],
    ["Members serve themselves", "Members see balances, statements and beneficiaries, and request changes, from a phone or a desktop."],
    ["Built for the Pension Act 2023", "Contribution minimums, the lump-sum maximum, retirement ages and tax bands are dated settings. Changing one needs approval, so a rule change never needs new software."],
    ["Every action is controlled", "Money and member changes need a second person to approve them, and every change is recorded with who made it, when and from where."],
    ["Retirement income in one place", "Members can buy an annuity, take a programmed withdrawal, or split between the two. The fund runs pensioner payroll, including pensioner bonuses paid through payroll."],
  ], 2),

  ...sectionTitle("What it means for each of you", "Your team"),
  P("Pension+ changes the day-to-day work of three groups, and each gets something different from it."),
  spacer(60),
  cards([
    ["Finance", ["**Funding the purchase**", "**What changes:** employers capture their own schedules and payments. Every posting goes to a balanced fund ledger. Employer charges (group life, brokerage, admin fees) are separated at allocation.", "**What you get:** less staff time spent keying and correcting. Fewer unreconciled items at month end. Fee income and insurer premiums are visible, not buried in suspense. A predictable licence and support cost instead of custom fixes for each rule change."]],
    ["Administration staff", ["**Running the funds**", "**What changes:** work arrives as tasks on your home page: payments to confirm, schedules to allocate, KYC to review, approvals to give. A matching payment confirms in one step.", "**What you get:** fewer spreadsheets and emails. Statements, invoices and arrears letters are one click away. Members and employers answer their own balance questions in the portals."]],
    ["Administration managers", ["**Overseeing the work**", "**What changes:** a management dashboard shows contributions collected against expected, arrears ageing, unallocated money and work waiting, per fund.", "**What you get:** oversight without chasing reports. Maker-checker and the audit trail prove control to trustees, auditors and the Registrar. Rule changes are dated settings, not IT projects."]],
  ], 3),
  quote("“Staff check work rather than key it in.”"),

  ...sectionTitle("The challenge", "Why change"),
  lead("Most pension administrators still run on desktop systems built for a back office that keys in everything itself. That model is now costly and risky."),
  dataTable(["Pain point", "What it costs today"], [
    ["Contribution schedules arrive by email and spreadsheet", "Staff re-key every schedule; errors surface months later as member queries"],
    ["Payments and schedules are matched by hand", "Unallocated money sits in suspense; arrears are hard to prove to employers"],
    ["Statements are produced on request", "Members and employers wait; staff time goes on printing, not service"],
    ["Regulatory figures are built into the software", "Each change to rates, limits or tax needs a vendor change and retesting"],
    ["Controls depend on procedure", "Approvals and audit trails sit outside the system, which makes audits slow"],
    ["Retirement income is handled outside the system", "Annuity purchases, drawdown income and pensioner payroll run on separate spreadsheets"],
  ], [4000, CW - 4000]),
  spacer(240),
  callout("The Pension Act 2023", "The Act raised the bar further: higher minimum contributions, a **50% lump-sum maximum**, the residual taken as an annuity or programmed withdrawal, and closer oversight by the Registrar."),

  ...sectionTitle("The solution at a glance", "Pension+"),
  lead("One platform covers every fund type you run. Three groups of users work from the same records and the same ledger."),
  h2("Fund types supported"),
  dataTable(["Fund type", "What Pension+ handles"], [
    ["DC employer funds", "Single-employer schemes with benefit categories, rates and vesting"],
    ["DC umbrella funds", "Many participating employers in one fund, each with its own terms and charges"],
    ["Personal pensions", "Individual members with their own KYC, contributions and top-ups"],
    ["Defined benefit schemes", "Salary and service records, factor tables, pensions in payment"],
    ["Minors' trust accounts", "Death benefits held for children, paid out in instalments"],
  ], [3000, CW - 3000]),
  spacer(200),
  h2("Who uses it"),
  dataTable(["User", "Where", "What they do"], [
    ["Administrator staff", "Back office", "Set up funds, review KYC, confirm money, approve changes, run bonuses, claims and payroll"],
    ["Principal officers (employer HR or finance)", "Employer portal", "Onboard the scheme, add and update members, submit monthly schedules and payments, download statements and invoices"],
    ["Members and pensioners", "Member portal", "See balances, statements and payslips, keep beneficiaries and contact details current, upload life certificates"],
    ["Trustees and auditors", "Trustee portal (read-only)", "Reports, the audit trail, bonus and benefit decisions"],
  ], [2700, 1900, CW - 4600]),
  spacer(200),
  callout("Secure by default", "Each user signs in with a password and a one-time code, and sees only their own fund, employer or account.", TINT2, INDIGO),

  ...sectionTitle("What it looks like", "The product"),
  lead("These screens come from the working system with sample data. Every figure comes from the live ledger and contribution records."),
  ...shot(`${IMG}/management-overview.png`, "Management overview", "Assets under administration, members, contributions collected against what employers owe, the collection rate, arrears by age and by employer, and the work waiting, across all funds or for one fund.", 700),
  ...shot(`${IMG}/contributions-overview.png`, "Contributions team", "This month's remittance for every employer, the queues to work through (payments to confirm, schedules to allocate, money without an employer), and money confirmed each month.", 640, { wm: true }),
  ...shot(`${IMG}/employer-portal.png`, "Employer portal", "The principal officer sees what is due, what was received, arrears, and 12 months of contributions credited against expected.", 640, { wm: true }),
  new Paragraph({ keepNext: true, spacing: { before: 120, after: 60 }, children: [wmRun(), new TextRun({ text: "Member portal", bold: true, size: 24, color: INDIGO })] }),
  new Paragraph({ keepNext: true, spacing: { after: 140, line: 276 }, children: runs("Members see their savings, how they have grown, and their employee and employer accounts, on a desktop or a phone.", { size: 20, color: MUTED }) }),
  (() => {
    const wl = Math.round(CW * 0.7), wr = CW - wl - 200;
    return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [wl, 200, wr], layout: TableLayoutType.FIXED, borders: noBorders, rows: [new TableRow({ cantSplit: true, children: [
      cell(new Paragraph({ border: { top: thin, bottom: thin, left: thin, right: thin }, children: [img(`${IMG}/member-portal.png`, PX(wl) - 12, 700)] }), wl, { pad: 0, padX: 0, vAlign: VerticalAlign.TOP }),
      cell(spacer(0), 200, { pad: 0, padX: 0 }),
      cell(new Paragraph({ alignment: AlignmentType.CENTER, border: { top: thin, bottom: thin, left: thin, right: thin }, children: [img(`${IMG}/member-portal-phone.png`, PX(wr) - 12, 640)] }), wr, { pad: 0, padX: 0, vAlign: VerticalAlign.TOP }),
    ] })] });
  })(),
  spacer(200),
  (() => {
    const wl = 3400, wr = CW - wl - 300;
    return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [wl, 300, wr], layout: TableLayoutType.FIXED, borders: noBorders, rows: [new TableRow({ cantSplit: true, children: [
      cell(new Paragraph({ border: { top: thin, bottom: thin, left: thin, right: thin }, children: [img(`${IMG}/sign-in.png`, PX(wl) - 12, 400)] }), wl, { pad: 0, padX: 0 }),
      cell(spacer(0), 300, { pad: 0, padX: 0 }),
      cell([
        new Paragraph({ spacing: { before: 400, after: 80 }, children: [new TextRun({ text: "Secure sign-in", bold: true, size: 24, color: INDIGO })] }),
        new Paragraph({ spacing: { after: 0, line: 288 }, children: runs("Everyone signs in on one page; employers and members also enter a one-time code sent by email.", { size: 21, color: MUTED }) }),
      ], wr, { pad: 0, padX: 0, vAlign: VerticalAlign.CENTER }),
    ] })] });
  })(),

  ...sectionTitle("Features in detail", "Twelve modules"),
  lead("Pension+ is organised in twelve modules that share one ledger, one set of controls and one audit trail."),
];

const modules = [
  ["Fund setup and regulatory settings", [
    "Funds with codes, addresses, tax numbers, trustees, collection bank accounts and financial year-end.",
    "Investment options, fee rules (fixed, % of contribution or % of salary; paid by the member, the employer or the fund) and the employer charges for group life, brokerage and administration.",
    "Regulatory figures held as dated settings: contribution minimums, lump-sum maximum, retirement ages, unemployment access, PAYE bands. Changes take effect from a date, after approval."]],
  ["Employer onboarding and KYC", [
    "Corporate, group and individual KYC forms with document uploads, PEP declarations and risk rating.",
    "Higher-risk clients get enhanced due diligence and a senior approval. Reviews fall due by risk level.",
    "The principal officer applies online: scheme details, benefit categories, contribution rates and KYC. Compliance approves the KYC, scheme setup approves the employer, and the employer goes live when both are done."]],
  ["Membership", [
    "Members added one by one or by spreadsheet upload. Every row is checked and possible duplicates are refused.",
    "Beneficiary nominations, salary history, category moves, exits and status changes, all with history.",
    "Staff corrections go through maker-checker. Principal officers maintain their own members directly."]],
  ["Contributions and remittances", [
    "**One monthly submission in three steps:** the schedule (upload or on screen), the payment with proof, and the new members' documents. One code, one acknowledgement.",
    "The schedule is prefilled with each member's salary and rates. It also works out each member's status: new, amended or unchanged.",
    "**Arrears submissions** can cover several earlier months at once.",
    "The contributions team confirms the money against the bank. A matching payment confirms at once; a difference goes to a checker. Then the official receipt is issued.",
    "Allocation credits employee, employer and voluntary contributions to members. Group life premiums, brokerage and admin fees go to their own payable and income accounts.",
    "Arrears are aged automatically, with due-date and arrears reminders to employers."]],
  ["Bonus and investment earnings", [
    "Interim and final bonus rates declared per fund, approved by a finance checker.",
    "Calculation is day-weighted: opening balance plus each contribution, from the date it was allocated. Interim bonus for leavers is trued up when the final rate is declared.",
    "Preview before posting, posting in one run, and reversal of a whole run or individual members.",
    "Unit-priced portfolios, investment switches and life-stage options for funds that offer investment choice."]],
  ["Enquiries and statements", [
    "Account enquiry and a full member view: balances by component, transactions, contributions, beneficiaries and arrears.",
    "PDF member benefit statements one at a time or in bulk, plus the client statement and transaction, contribution and voluntary-contribution trails.",
    "Employers download contribution statements, invoices and arrears statements."]],
  ["Portals", [
    "**Employer portal:** dashboard, members, monthly submissions, remittance history, receipts, statements and requests.",
    "**Member portal:** invitation or self-registration, balances by component, transactions, statements, beneficiaries, and contact, bank and KYC updates.",
    "Both portals work on phones and desktops."]],
  ["Benefits and claims", [
    "Claim types: normal, early, late and ill-health retirement; death; withdrawal; unemployment access; partial access before retirement; transfer out.",
    "Claims can start from staff, the employer's exit notice or the member portal, each with its own document checklist.",
    "The benefit quote shows balances, vesting, interim bonus, the lump-sum split under the regulatory maximum, and tax.",
    "Approval levels set by amount. Unvested money goes to the reserve. Death claims follow a trustee decision workflow, with minors' shares held in trust accounts.",
    "Claims can be tracked in both portals."]],
  ["Payments", [
    "Payment entry with allocations across members, and a payment voucher PDF.",
    "Payments only to verified bank details. Bank-detail changes need approval and a cooling-off period.",
    "Payment batches with a second approval, and EFT or cheque output. Returned payments are reversed and queued again."]],
  ["Annuities, programmed withdrawal and pensioner payroll", [
    "**Split election at retirement:** after the lump sum, the remaining balance can buy an annuity, go to a programmed withdrawal, or be **split between the two** by percentage or amount.",
    "**Annuity purchase:** a register of insurers, quotes from several insurers (level, escalating, joint-life, guaranteed period), the member's choice, and the purchase price paid to the insurer. The policy is recorded on the member.",
    "**Programmed withdrawal:** the balance stays invested in the fund. The pensioner picks an income within the yearly minimum and maximum, reviewed each year.",
    "**Pensioner payroll:** a monthly run with preview and approval, PAYE, payslips and a bank file. Payments can be suspended, resumed or stopped.",
    "**Pensioner bonus:** the fund declares a bonus rate for pensioners, the system calculates each pensioner's bonus on their balance, and it is **paid through payroll** as its own payslip line.",
    "**Life certificates:** yearly proof of life, with reminders. Payroll suspends automatically when one is overdue.",
    "Pensioners see their payslips, tax certificates and bonus in the member portal."]],
  ["Accounting, reconciliation and reports", [
    "Double-entry ledger per fund. Administrator fee income is kept in a separate ledger.",
    "Reconciliation of member balances to the control accounts, bank statement import and matching, and a month-end close checklist.",
    "Trial balance, net assets statement, operational reports, and Excel and PDF export."]],
  ["Migration from your current system", [
    "Extract and map funds, members, KYC, beneficiaries and full transaction history from the legacy database. Legacy codes and numbers are kept.",
    "Repeatable trial loads, plus a reconciliation report proving every member's balance matches, signed off before go-live."]],
];
const featureCols = modules.flatMap(([t, items], i) => moduleBlock(i + 1, t, items, { wm: i === 5 })); // 06 opens page 2 of the features

const body3 = [
  ...sectionTitle("Controls, security and compliance", "Built-in control", { newPage: false }),
  lead("The platform's controls are part of the software itself, so they run without relying on staff to follow a procedure."),
  dataTable(["Control", "How it works"], [
    ["Maker-checker", "Money, member data, bank details and configuration changes need a second person to approve them. Nobody can approve their own request."],
    ["Audit trail", "Every change records who made it, when, from which address, and the before and after values. Administrators and auditors search it on screen."],
    ["Access scoping", "Staff see only the funds assigned to them, officers only their employers, members only their own account."],
    ["Sign-in", "A strong password policy (at least 12 characters), lockout after repeated failures, and a one-time code by email at every portal sign-in. SMS codes will follow once a gateway is chosen."],
    ["Sensitive data", "ID numbers and bank accounts are masked in lists, exports and messages. A bank change needs a one-time code."],
    ["KYC and AML", "Risk rating, PEP and enhanced due diligence, review dates by risk level, and document expiry tracking."],
    ["Regulatory change", "Rates, limits and tax tables are dated settings changed through approval, so history is kept and back-dated calculations stay correct."],
    ["Period control", "Postings go to the open processing month. Closed months stay closed."],
  ], [2400, CW - 2400]),

  ...sectionTitle("Technology and deployment", "Under the hood"),
  lead("Pension+ runs in a web browser, with nothing to install on staff, employer or member machines."),
  dataTable(["Layer", "Technology"], [
    ["Web application", "React and TypeScript, responsive for phones, tablets and desktops"],
    ["Application server", "Python (FastAPI), with a background worker for runs, reminders and emails"],
    ["Database", "PostgreSQL, with versioned schema migrations"],
    ["Documents", "S3-compatible object storage for KYC files, proofs of payment and statements"],
    ["Packaging", "Docker containers, deployable on your own servers or in a private cloud"],
  ], [2600, CW - 2600]),
  spacer(240),
  cards([
    ["Deployment options", "On-premises in your data centre, or hosted in a private cloud in the region of your choice. Data residency and staff single sign-on (for example Active Directory) are agreed during implementation."],
    ["Integrations", "Bank payment files (EFT and cheque), bank statement import, email notifications, SMS (gateway to be chosen), insurer annuity quotes and purchases, and an export to your general ledger."],
  ], 2),

  ...sectionTitle("Implementation approach", "Getting live"),
  lead("Pension+ is implemented in five stages, from discovery to a pilot go-live, with your team signing off each one before the next begins."),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 80 }, children: [img(`${IMG}/implementation-plan.png`, CW_PX, 500)] }),
  P("Each stage closes only after your team signs it off. User acceptance testing follows scripted real-life journeys with a results tracker and a defect log. Migration is rehearsed in trial loads until every member's balance matches your current system."),

  ...sectionTitle("Commercials", "Investment"),
  lead("Pricing will be agreed with you after a discovery session that sizes your funds, members and migration. The proposal is structured as follows."),
  dataTable(["Item", "Basis", "Amount"], [
    ["Implementation", "Fixed fee: configuration, data migration, training, UAT support", "To be quoted"],
    ["Licence", "Annual, by number of active members and pensioners", "To be quoted"],
    ["Hosting", "Optional: managed private-cloud hosting, or your own servers", "To be quoted"],
    ["Support and maintenance", "Annual, including regulatory setting updates and new releases", "To be quoted"],
    ["Change requests", "Day rate for work outside the agreed scope", "To be quoted"],
  ], [2500, CW - 4300, 1800]),
  spacer(240),
  callout("Internal note: remove before sending", "Open question: licence by member band, a flat fee per fund, or a mix?", "FFF4CC", "B7791F"),

  ...sectionTitle("Why Pension+ and next steps", "Next steps"),
  cards([
    ["Built for this market", "Designed around the Pension Act 2023, PAYE on pensions, local banks and the way principal officers remit today."],
    ["Proven on real journeys", "Tested end to end on real employer-to-member journeys, from onboarding to statements."],
    ["Less work for your staff", "Employers and members do their own capture, and staff check instead of key."],
    ["One system for retirement income", "Annuity purchase, programmed withdrawal, split elections, pensioner payroll and pensioner bonuses in the same ledger."],
  ], 2),
  spacer(300),
  h2("Proposed next steps"),
  steps([
    "A live demonstration of the employer and member journeys, using your own sample data.",
    "A discovery session: fund types, member numbers, current system and data, integrations.",
    "A tailored quote and delivery plan.",
    "A pilot on one fund, then a phased rollout.",
  ]),

  ...sectionTitle("About Start and contact", "Who we are"),
  new Paragraph({ spacing: { before: 120, after: 240 }, children: [img(`${IMG}/start-logo.png`, 220, 60)] }),
  lead("Pension+ is designed, built and supported by Start."),
  (() => {
    const lw = 2200, rw = CW - lw;
    const rows = [
      ["Company", "Start"],
      ["Email", "enamanja@start-mw.com  ·  eneahmhone@start-mw.com"],
      ["Phone", "+265 992 098 182  ·  +265 996 980 183"],
      ["Website", "start-mw.com"],
      ["Address", "Fatima Arcade, Second Floor, Room 8, Haile Selassie Road, Blantyre CBD, Malawi"],
    ];
    return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [lw, rw], layout: TableLayoutType.FIXED,
      borders: { ...noBorders, insideHorizontal: thin, top: { style: BorderStyle.SINGLE, size: 12, color: GOLD }, bottom: thin },
      rows: rows.map(([k, v]) => new TableRow({ children: [
        cell(cellText(k, { run: { bold: true, size: 20, color: INDIGO } }), lw, { pad: 140 }),
        cell(cellText(v, { run: { size: 21, color: INK } }), rw, { pad: 140 }),
      ] })) });
  })(),
];

// ---------- document ----------
const pageProps = { page: { size: { width: PAGE_W, height: PAGE_H }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN, header: 560, footer: 560 } } };
const doc = new Document({
  creator: "Start", title: "Pension+ proposal", description: "Pension administration platform proposal",
  styles: {
    default: { document: { run: { font: FONT, size: 21, color: INK } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT_LIGHT, size: 52, color: INDIGO },
        paragraph: { spacing: { before: 0, after: 280 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true, color: INDIGO },
        paragraph: { spacing: { before: 200, after: 120 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "dots", levels: [
    { level: 0, format: LevelFormat.BULLET, text: "■", alignment: AlignmentType.LEFT,
      style: { run: { color: GOLD, size: 14 }, paragraph: { indent: { left: 300, hanging: 240 } } } },
    { level: 1, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT,
      style: { run: { color: MUTED }, paragraph: { indent: { left: 640, hanging: 240 } } } },
  ] }] },
  sections: [
    { properties: { ...pageProps, page: { ...pageProps.page, margin: { ...pageProps.page.margin, left: 1300, right: 1300 } } }, children: cover },
    { properties: { ...pageProps, type: SectionType.NEXT_PAGE }, headers: { default: header }, footers: { default: footer }, children: body1 },
    { properties: { ...pageProps, type: SectionType.CONTINUOUS, column: { count: 2, space: 520 } }, headers: { default: header }, footers: { default: footer }, children: featureCols },
    { properties: { ...pageProps, type: SectionType.NEXT_PAGE }, headers: { default: header }, footers: { default: footer }, children: body3 },
  ],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(OUT, b); console.log("wrote", OUT, b.length); });
