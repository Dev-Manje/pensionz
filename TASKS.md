# Pensionz — Task List

Master task list, built 2026-11-01 from `docs/REQUIREMENTS.md`. Each item cites the FR IDs it
delivers. Tick (`[x]`) only after verifying with `pz-verify`, with a short note/date.
Say "next task" or "work on [item]" — the `pz-task` skill drives the loop.

| Skill | Use for |
|---|---|
| `pz-task` | Pick → build → verify → tick loop over this file |
| **Domain** | |
| `pz-pension-domain` | DC/DB/umbrella/personal, bonus & units, benefits, Pension Act 2023, legacy vocabulary |
| `pz-scheme-config` | Fund/scheme/category/parameter setup — the build chain |
| `pz-accounting` | Fund ledgers, chart of accounts, posting recipes, reconciliation, period close |
| `pz-banking` | Receipts, payments, payroll, bank details/fraud, bank reconciliation |
| `pz-kyc-compliance` | Corporate/group/individual KYC, documents, PEP/EDD, AML, data protection |
| **Backend** | `pz-backend-feature`, `pz-backend-architecture`, `pz-notifications` |
| **Frontend** | `pz-frontend-architecture`, `pz-ui-conventions`, `pz-cross-device`, `pz-portal-self-service` |
| **Quality** | `pz-testing`, `pz-verify` |

---

## Open decisions

Answered:
- [x] **Employer onboarding by the officer** — 2026-11-03 (user accepted the defaults): (a) the administrator invites an
      officer to one or more funds; the officer can only apply into those funds; (b) the officer proposes categories and
      rates, scheme setup may change them before approving (the officer sees the final terms); (c) two checks — compliance
      approves the KYC, a scheme-setup checker approves the employer — the employer goes live only when both are done;
      (d) fees and investment options are set by staff, not the officer; (e) staff can still create employers directly.
- [x] **Bonus calculation method** — 2026-11-03 (user accepted the default): opening balance × rate × days/365 plus each
      contribution × rate × days-in-period-from-allocation/365; applies to EE+ER+AVC+transfer-in; interim rate for
      mid-period exits with final true-up; 2 dp half-up per member per component.
- [x] **UAT scripts format** — 2026-11-03 (user): a Word document in user-story format with the steps and a way to
      record results.
- [x] **Stack** — 2026-11-01: same as Money Market (FastAPI/SQLAlchemy/Alembic/Postgres,
      React/TS/Vite/MUI, Docker Compose). Ports 5178 / 8002 / 8026.
- [x] **Scope** — 2026-11-01: DC employer, umbrella, personal pensions, DB (+ minors' trust from legacy).
- [x] **Portals at go-live** — 2026-11-01: **member portal** and **principal officer portal**
      (the scheme/fund officer who remits contributions) are both must-have.
- [x] **Branding** — 2026-11-01: Pensionz is an **independent product**; Old Mutual/PCL documents are
      reference only. Neutral brand in `frontend/src/brand.ts` + `BRAND_*` settings, re-themeable later.
- [x] **Fund access on approval** — 2026-11-01: the maker *and* the checker of a new fund are
      granted access to it (confirmed by the user).
- [x] **Fund setup details** — 2026-11-01: fund code free text ≤ 10 chars (legacy codes kept);
      bank/branch picked from a seeded Malawi bank list (pulled forward from FR-CFG-010); trustees are
      a list (no logins until the trustee portal); optional financial year-end month on the fund;
      fund logo deferred to statements (Phase 7).
- [x] **Local dev runs outside Docker** — 2026-11-01: API, worker and Vite run on the host
      (`backend/.venv`, `backend/.env`, `frontend/.env`); only Postgres :5433, MinIO and Mailpit
      stay in Docker. Full Docker build revisited later (network too slow for image builds).

- [x] **Receipts & allocation rules** — 2026-11-02 (user): receipts are two-stage — the principal officer's payment
      notice gets an acknowledgement "received, pending confirmation"; the official receipt is issued only after staff
      confirm the money in the bank and a checker approves (posts Dr 1000 / Cr 2100 — cash to suspense, no receivable
      billing). Schedule ≠ money received → **hold until resolved** (allocate only when they agree). **Changed 2026-11-18 (user, UAT):** when the amount received equals the notice, the officer's entry confirms it at once (receipt issued, no checker); a different amount, a staff capture or unidentified money still needs a contributions checker; allocation keeps its checker. %-of-contribution
      fees follow the rule's **payer** (member → deducted from the member; employer → on top, to 2500/2400; fund → fee run).
- [x] **Portal access & one-time codes** — 2026-11-02 (user): sign-in codes go by **email now, SMS later** (when a gateway
      is chosen); portal users (no staff role) enter a code at **every sign-in**; principal officers are **invited from the
      employer screen** (part of the employer approval). One officer may act for several employers in several funds — an
      email that already belongs to a principal officer links that login, never a second account.

Open — the default in *italics* is what we build to until answered (from REQUIREMENTS §10):
- [ ] **Legacy system & extract** — PFS on Oracle XE identified 2026-11-01 (`docs/legacy/PFS-analysis.md`);
      still need DB access/export, volumes, history depth. Needed by Phase 11.
- [ ] **Ageing buckets** on member screen — *age of employer contributions receivable (arrears).*
- [ ] **UPID / BI UPID, Regulatory Authority Data tab, KYC 1–4 tabs, "Share" account type** —
      *store UPID/BI UPID as optional text fields; regulatory tab = free key/value fields until the
      field list is known; "Share" account type seeded but unused.*
- [ ] **Individual KYC items 28–32** — *next of kin.*
- [ ] **KYC review periods & risk rules** — *high risk every 1 year, medium 2, low 3 (effective-dated
      parameters); high risk if any PEP (entity, director, signatory, self or related); medium for
      unregistered groups, foreign nationals and business/cash income; EDD + second approval by an
      administrator for high risk.* Sanctions screening provider still open (FR-ONB-102, not in Phase 2).
- [ ] **Regulatory figures** — *EE 5% / ER 10% minimums, lump sum max 50%, retirement 50–70,
      unemployment access after 3 months, 50% access within 5 years of NRA; all editable
      effective-dated parameters.* — built 2026-11-01 (Regulatory screen); production values are
      entered there through approval. Also to confirm with MRA: **PAYE bands on pensions** (dev seed:
      0/25/30/35% at 150k/500k/2.55m) and **tax on lump sums** (no table yet). Small-balance threshold
      and late-payment interest have no default.
- [ ] **Chart of accounts & posting recipes** (`pz-accounting`) — *build as proposed; finance to
      confirm.* Needed by Phase 4.
- [ ] **Banks, payment file formats, mobile money** — *cheque + generic EFT CSV export.* Phase 9.
- [ ] **Minors' trust payout rules** — *instalments on approved request; balance at 18.* Phase 8.
- [ ] **Hosting, staff SSO, OTP channel** — *local accounts + email OTP; SSO later.*
- [x] **Pensioner bonus basis** — 2026-11-27 (user accepted the default): rate × programmed-withdrawal balance,
      time-weighted like the member bonus (opening × rate × days/365, less drawdowns × rate × days/365), paid in cash
      in the chosen payroll month, not credited to the balance.
- [ ] **Annuities & pensioner payroll** (REQUIREMENTS §10 Q18, added 2026-11-27) — *drawdown limits
      as parameters (no default); no minimum for either part of a split; monthly payroll; yearly life certificate with
      60-day grace.* Phase 9A.


---

## Phase 0 — Foundation

- [ ] Repo scaffold: `docker-compose.yml` (db :5433, minio :9002/9003, mailpit :8026, backend :8002,
      worker, frontend :5178), `.env.example`, `start-servers.bat` / `stop-servers.bat`, `.gitignore`.
      — 2026-11-01: db/minio/mailpit containers verified; backend/worker/frontend **images not yet
      built** (network too slow) and start/stop scripts still Docker-only → add host-mode scripts.
- [x] Backend skeleton: FastAPI app, config, DB session, Alembic, structured logging, health endpoint,
      error handling. — done 2026-11-01 (host-run): initial migration `b1e58cad77d5` reviewed + applied,
      `/health` ok.
- [x] Auth: users, roles (all §3 roles, multi-role), JWT access/refresh, password reset, lockout;
      `require_roles`. FR-SEC-004 — done 2026-11-01: pytest + curl (401 no token, 403 wrong role,
      423 after 5 bad passwords). `user_fund_access` scoping (FR-SEC-001) **moved to Phase 1 fund setup**.
- [x] Audit trail (`audit_event`, before/after JSON) + maker-checker base (`ApprovalRequest` engine,
      approver ≠ initiator). FR-SEC-002, FR-SEC-003 — done 2026-11-01: own approval 400, non-checker
      403, double approve 409, second admin approves 200.
- [x] Worker + `job_run` runner + `notification_outbox` delivery (email via Mailpit). FR-NOT-001
      — done 2026-11-01: invite email delivered to Mailpit by the host-run worker.
- [x] Frontend skeleton: Vite/React/TS/MUI, theme, `api/client.ts`, auth context + login, `RoleRouter`
      SECTIONS (staff / member `/member` / principal officer `/po`), shared components
      (PageHeader, ResponsiveTable, StatusChip, TableStateRow, FeedbackProvider, ConfirmDialog).
      — done 2026-11-01: `tsc -b` clean, screenshots of login, home, approvals, users, `/po`,
      `/member` at 1440 + 390 viewed, no JS exceptions.
- [x] Test harness: pytest (`pensionz_test` DB, rollback fixture, factories), Vitest; `TEST_USERS.md`;
      seed script with one user per role. — done 2026-11-01: pytest 26/26, vitest 31/31; seed now
      marks seeded users' passwords as set (they showed "Invitation sent").
- [x] Admin: user management screen (create/invite, roles, deactivate). — done 2026-11-01: list +
      Add user dialog screenshotted at both widths; create → approve → invite verified via API.
      Fund-access assignment comes with `user_fund_access` in Phase 1 fund setup.

## Phase 1 — Setup & reference data (FR-CFG)

- [x] Fund/company setup: code, name, address 1–5, phone, fax, TPIN, email, website, contact
      person (name, email, phone, alt phone), fund type, registration no., trustees, bank
      accounts; maker-checker. FR-CFG-001 — done 2026-11-01, see `services/funds.py`,
      `routes/staff/funds/`, migration `c47e2a91f0d3`:
  - [x] Banks & branches reference table + seeded Malawi banks (part of FR-CFG-010) — 8 banks × 4
        main-town branches (starter list, no SWIFT/branch codes); `GET /reference/banks`.
  - [x] `fund` (+ status, financial year-end month), `fund_trustee`, `fund_bank_account` models +
        hand-written migration (`alembic check` clean).
  - [x] `user_fund_access` scoping: admin/auditor see all, other staff assigned funds only, else 404;
        maker **and checker** auto-granted on approval of a new fund (checker added so the fund's later
        edits can be approved without an admin grant); assigned in Users via `user_access` approval.
        Approval engine is fund-scoped too (visibility, notifications, deciding). FR-SEC-001
  - [x] Approval kind "Fund setup" (one snapshot incl. trustees/bank accounts); code/type lock once
        members exist (hook returns False until Phase 3); account numbers masked for roles that don't
        need them. FR-CFG-011, FR-SEC-002, FR-SEC-005
  - [x] Screens: Funds list, fund page (Details / Trustees / Bank accounts tabs), sectioned
        create/edit form; Approvals diff now shows only changed fields. Screenshots at 1440 + 390 viewed.
  - [x] Tests: `tests/test_funds.py` (17) + `DiffView.test.tsx`; API smoke 17/17 incl. 401/403/404/
        409/422; seed has four invented funds.
- [ ] Bank & branch codes / SWIFT codes for the seeded banks (needs a confirmed list). FR-CFG-010
      — maintenance screen done 2026-11-01 (Setup → Banks / Bank branches); the codes themselves still
      need a confirmed list from the banks or finance.
- [x] Processing month per fund: open period, close with checklist stub, re-open with approval;
      `periods.require_open`. FR-CFG-002 — done 2026-11-01, see `services/periods.py`,
      `routes/staff/funds/FundPeriodsTab.tsx`, migration `d81f6b2c9a40`. Finance opens/closes; re-open of
      the latest closed month → finance checker; checklist items are "not checked yet" until their
      phases fill them in (FR-ACC-006). pytest 10 new, smoke 14/14, screenshots viewed.
- [x] Participating employers / schemes under a fund (umbrella), with contribution day and contacts;
      link principal officers to schemes. FR-CFG-003 — done 2026-11-01, see `services/schemes.py`,
      `routes/staff/funds/schemes/`, migration `e5a3c7d10b62`. Approval kind `scheme_setup` covers details
      + principal-officer links; code unique per fund; due day 1–28 of the following month; new employers
      only in active funds. pytest 9 new, smoke 14/14, screenshots viewed. Shared `FormLayout` /
      `DetailSection` components extracted.
- [x] Benefit categories: DC design, EE/ER rates, salary basis, NRA, eligibility, vesting scale,
      default option. FR-CFG-004 — done 2026-11-01, see `services/categories.py`,
      `routes/staff/funds/categories/`, migration `b6d2e8f40a19`. Category identity + effective-dated
      **terms** (new terms only after the latest); validated on their date against regulatory minimums and
      retirement band; DC needs an active default option of the fund, DB needs 1/N accrual + final-salary
      months; group life multiple; raising a regulatory minimum lists categories that would fall below.
      pytest 9 new, smoke 12/12, screenshots viewed.
- [x] Account types (Pension Fund, Member, Company, Reserve, Share) and transaction types
      (codes 1–6 with effect + paired reversal + GL mapping). FR-CFG-005, FR-CFG-006 — done 2026-11-01,
      Setup → Ledger (generic `services/system_lists.py`, migration `c3f9a7d25e81`). Seeded from the legacy
      list; GL codes from the *proposed* chart (confirm in Phase 4); code/effect fixed, reversal pairs
      kept both ways with opposite effects. Legacy extra codes (2 Contributions Received, 7, 14, 68 —
      `docs/legacy/PFS-analysis.md`) clash with code 2 → resolve during migration mapping (Phase 11).
- [x] Investment options: declared-rate pools (unit-priced placeholder). FR-CFG-007 — done 2026-11-01,
      see `services/investment_options.py`, `routes/staff/funds/FundOptionsTab.tsx`, migration `a93e1f5b7c28`.
      Uses the new shared per-fund maker-checker `services/config_changes.FundConfig` (kind
      `investment_option`); pricing method fixed once set; none for DB funds. pytest 5 new, smoke 9/9,
      screenshots viewed.
- [x] Fee rules. FR-CFG-008 — done 2026-11-01, see `services/fee_rules.py`, `routes/staff/funds/FundFeesTab.tsx`,
      migration `d4a8b2c61f93`. Fee type, basis (% contributions / % assets p.a. / flat per member), rate, payer,
      frequency, dates; whole fund or one employer (employer rule overrides — `rules_in_force`); no overlaps for
      the same type and scope. Charging/posting comes with the ledger (Phase 4). pytest 5 new, smoke 7/7,
      screenshots viewed.
- [x] Regulatory parameters & tax tables (effective-dated) with validation of category rates. FR-CFG-009
      — done 2026-11-01, see `services/regulatory.py`, `services/config_resolver.py`,
      `routes/staff/regulatory/`, migration `f2b8d4e61c07`. Ten parameters + PAYE/lump-sum tax tables as
      versions from a date (approval kinds `regulatory_parameter`, `tax_table`); back-dated changes are
      flagged; no figures in migrations (dev seed only). Category-rate validation itself lands with
      benefit categories (next item uses `config_resolver.regulatory`). pytest 9 new, smoke 15/15,
      screenshots viewed.
- [x] Reference data: banks/branches, districts/TAs/villages, countries/nationalities, relationships,
      ID & permit types, salutations. FR-CFG-010 — done 2026-11-01, Setup screen (one metadata-driven
      maker-checker for all lists, `routes/staff/setup/SetupPage.tsx`). Seeded: 28 districts, 245 ISO
      countries (nationality = country), permit types from FR-ONB-I08, relationships/ID types/salutations.
      TAs and villages are entered in Setup (no reliable source list). pytest 8 new, smoke 12/12,
      screenshots viewed.
- [x] Config diff view + effective dates on approval. FR-CFG-011 — done 2026-11-01 across Phase 1: every
      configuration change is an approval whose diff shows only changed fields in readable form; rates and
      rules are effective-dated (regulatory parameters, tax tables, category terms, fee rules); identity/contact
      records (fund, employer, options, Setup lists) take effect on approval.

## Phase 2 — Onboarding & KYC (FR-ONB)

- [x] Party model (corporate / group / individual), documents (MinIO, type, issue/expiry dates),
      declarations with versioned text. FR-ONB-001…008 — done 2026-11-02, see `services/kyc.py`,
      `services/kyc_forms.py`, migration `e7b3c9a14d52`: `kyc_application` (draft → submitted → in review →
      returned / awaiting senior approval → approved / rejected; reference KYC-YYYY-NNNNNN), `kyc_document`
      in MinIO (sniffed PDF/JPEG/PNG/WebP ≤ 10 MB, re-upload supersedes, every view audit-logged),
      `declaration_version` (neutral v1 per client type, acceptance stored with name/time/IP/version),
      `party` on approval; product list = Setup list "KYC products" (neutral defaults).
- [x] Corporate KYC form (stepper, draft/resume, uploads, directors repeatable, PEP). FR-ONB-C01…C09
      — done 2026-11-02: one data-driven stepper (`routes/staff/kyc/kycSchema.ts`); document slots follow
      the answers (ID per director, permit only for foreign residents); freshness checks (bills ≤ 3 months,
      rates ≤ 12 months), expiry checks, "Other (type it)" on every list.
- [x] Group KYC form (unlimited signatories with ID + proof of address each). FR-ONB-G01…G05 — done 2026-11-02.
- [x] Individual KYC form. FR-ONB-I01…I13 — done 2026-11-02 (next of kin for items 28–32 per the default).
- [x] Staff capture on behalf + compliance review queue (accept/reject per document, re-upload loop),
      risk rating, EDD flag, approval → employer / member. FR-ONB-101, 103, 105 — done 2026-11-02 except the
      employer/member link (see Phase 3 item below): capturer ≠ reviewer, reject needs a reason, return →
      applicant re-uploads → back to the same reviewer; rule-based risk with reasons, override needs a note;
      high risk → compliance recommends, an administrator who took no part approves. Staff-side duplicate
      matching only (never shown to applicants). pytest 12 new, smoke 12/12 against real MinIO.
- [x] KYC expiry dates + reminders job. FR-ONB-104 — done 2026-11-02: review due date from the risk rating
      (regulatory parameters `kyc_review_years_*`), daily job `kyc_expiry_reminders` (07:00; 30/7/0 days,
      weekly when overdue) → compliance digest + applicant notice for expiring documents; KYC tab "Expiring".
- [ ] Portal KYC (principal officer for the organisation — done in Phase 5; individual self-service in Phase 7) — the API already lets
      portal users own their drafts; screens come with Phases 5 and 7. Portal users also need read access to
      the reference lists the form uses (currently staff-only `/setup/lists`).

## Phase 3 — Membership (FR-MEM)

- [x] Member record with legacy tabs: Main information, Member information, Company info, KYC,
      Regulatory Authority Data. FR-MEM-001…004 — done 2026-11-02, see `services/members.py`, migration
      `a1c4e8f27b93`, `routes/staff/members/`: maker-checker (`member_new` / `member_update`, member checker,
      fund-scoped); generated account code `<fund code><6 digits>` unless given; eligibility against the
      category terms on the join date (entry ages); no employer/category for personal pension & minors' trust;
      ID number and bank account masked for roles outside `SENSITIVE_ROLES`; 6-step capture stepper with
      browser draft; regulatory tab = UPID / BI UPID + free name/value pairs (default until the field list is known).
- [x] Member status lifecycle (Active, Inactive, Deceased + Deferred, Pensioner, Exited) with
      audited transitions. FR-MEM-005 — done 2026-11-02: `TRANSITIONS` (exited/deceased final), approval kind
      `member_status`, effective date + reason, exit date / date of death set, `member_status_change` history,
      `members.allows(status, activity)` for later phases (contributions only when active).
- [x] Beneficiaries (shares = 100%, guardians for minors, history). FR-MEM-008 — done 2026-11-02, see
      `services/member_records.py`, migration `b7d2f5a39c16`: approval kind `beneficiary_nomination` (whole signed
      form replaces the current one, versions kept), shares exactly 100.00%, under-18s need guardian name /
      relationship / phone, not for exited or deceased members; contacts hidden and IDs masked outside
      `SENSITIVE_ROLES`. Member tab "Beneficiaries" with earlier versions.
- [x] Salary & service history. FR-MEM-009 — done 2026-11-02: `member_salary` versions (kind `member_salary`, same
      date = correction, pensionable defaults to basic, active/inactive only, `salary_on`); `member_service_period`
      (kind `member_service`, whole list, no overlaps, one open period, part-time factor, `period_years` = whole
      months ÷ 12 + days ÷ 365.25 × factor). Member tab "Salary & service". pytest 13 new, smoke 12/12, screenshots viewed.
- [x] **Bulk member upload template** (design, download, validate, row errors, maker-checker
      import) + printable new-member application form. FR-MEM-006, FR-MEM-007 — done 2026-11-02, see
      `services/io/member_import.py`, `services/io/member_forms.py`, `routes/staff/members/MemberImportPage.tsx`:
      per-employer .xlsx template (31 columns, required marked *, drop-downs, Guide sheet with allowed codes); .xlsx/.csv
      upload ≤ 2,000 rows / 5 MB checked with the single-member rules plus duplicates within the file (cross-fund matches
      are warnings); errors workbook with the reason per row; only valid rows go to the checker (kind `member_import`),
      approval re-checks each row, skips any now invalid, creates members and the first salary. Printable A4 application
      form (blank or per employer, with its categories). pytest 6 new, smoke 7/7, screenshots and PDF viewed.
- [x] Category moves, employer transfers, data corrections via change requests. FR-MEM-010 — done 2026-11-02:
      corrections = `member_update` (slice 1); moves = approval kind `member_move` (active/inactive members, effective
      after the current assignment started and not in the future, target category active with terms in force; another
      employer only within an umbrella fund — sets the employer join date and optional new employee number); the open
      `member_assignment` row is closed the day before. "Move / transfer" dialog on the member page. pytest 3 new,
      smoke 5/5, screenshots viewed.
- [x] Duplicate detection. FR-MEM-011 — done 2026-11-02: same ID number (normalised) or same name + date of
      birth across all funds; live warning in the form, listed for the checker; same ID in the same fund (or a
      pending new member) → 409.
- [x] Link approved KYC parties: corporate → participating employer (scheme), individual → member /
      personal-pension holder; block benefit payments against expired KYC. FR-ONB-105 — done 2026-11-02:
      `scheme.party_id` in the employer snapshot (corporate only), `member.party_id` (individual only, one
      membership per client per fund, required for personal pensions), "Fill in from KYC" prefill;
      `members.kyc_status` / `payment_block` (no KYC, review overdue, accepted document expired) for Phases 8/9.
      pytest 20 new, smoke 16/16, screenshots viewed.

## Phase 4 — Ledger & contributions (FR-ACC core, FR-CON)

- [x] GL accounts per fund (seed proposed chart), `ledger.post` balanced per fund, member
      transactions with transaction types, reversals. FR-ACC-001…003 — done 2026-11-02, see `services/ledger.py`,
      `routes/staff/funds/FundLedgerTab.tsx`, `routes/staff/members/MemberTransactionsTab.tsx`: chart created per fund,
      immutable rows (DB triggers), open-month guard, exact reversals, GL 2000 tie-out live in the month-end checklist.
      pytest 12 new (168 total), vitest 33/33, tsc clean, API 200/403 smoke, screenshots 1440 + 390 viewed.
- [x] Receipts (bank, value date, reference, payer) + unallocated suspense. FR-CON-004 — done 2026-11-02, see
      `services/receipts.py`, `routes/staff/contributions/`: two-stage (principal officer payment notice → staff confirm
      against the bank → contributions checker approves → Dr 1000 / Cr 2100 + receipt number), staff capture without a
      notice, unidentified money + identify (reclass inside 2100), proof of payment upload, suspense ageing.
      pytest 9 new, API smoke (self-approve 400, member admin 403, PO 403, future value date 400), screenshots viewed.
- [x] Contribution schedules: Excel/CSV template upload + manual capture, row validation, rates ≥
      minimum. FR-CON-001, FR-CON-003 — done 2026-11-02, see `services/schedules.py`, `services/io/contribution_schedule.py`,
      `routes/staff/contributions/Schedule*.tsx`: draft per employer-month (+ supplementary), template prefilled with
      expected amounts, upload/replace, line add/edit/remove, errors block submit, warnings for rate/salary differences.
      pytest 9 new, API smoke (409 duplicate main, checker 403), screenshots 1440 + 390 viewed.
- [x] Reconcile schedule ↔ receipt, over/under-payment rules, **Initial Allocation** posting net of
      fees, maker-checker. FR-CON-005, FR-CON-006 — done 2026-11-02, see `services/allocations.py`,
      `routes/staff/contributions/AllocationPanel.tsx`: hold until resolved (receipts must cover schedule + employer fees
      exactly; excess stays on the receipt), fees by payer, pending allocations hold receipt money, re-checks at approval.
      pytest 8 new (known answers), live run on dev UMB01 (ledger ties), screenshots 1440 + 390 viewed.
      Gaps: DB-fund contributions (Dr 1000 / Cr 4000) refused until DB administration; per-employer mismatch rules
      (refund / carry forward / bill arrears) not configurable yet — "hold" is the only rule.
- [x] Allocation reversals. FR-CON-007 — done 2026-11-02, see `allocations.propose_reversal` / `_apply_reversal`,
      `AllocationPanel.tsx`: maker-checker (kind `allocation_reversal`), mirrors the entry with type 2 per member,
      money back to the receipts, schedule back to ready; refused if a member no longer holds the money. pytest 4 new,
      live reversal on dev UMB01 (books back to the pre-allocation position), screenshots viewed.
- [x] Expected schedules, arrears per employer/month, late-payment interest, ageing buckets.
      FR-CON-002, FR-CON-008, FR-MEM-012 — done 2026-11-02, see `services/arrears.py`, `api/v1/arrears.py`,
      `routes/staff/contributions/ArrearsTab.tsx`, arrears block on the member Transactions tab: expected (rates × salary
      on record) vs paid (allocated schedules) per employer-month, due = contribution day of next month, ageing
      1–30…over 150 days, interest at `late_payment_interest_pct` in force on the due date (calculated, not posted).
      pytest 6 new (known answers), dev UMB01 figures checked, screenshots 1440 + 390 viewed.
- [ ] Contributions follow-ups (found while building Phase 4): post late-payment interest (Dr 1200 / Cr 4300) once
      finance confirms the recipe; arrears reminders/escalation to POs (done in Phase 5); Registrar report of
      non-compliant employers (Phase 10 reports); trace employer transfers in expected contributions
      (`member_assignment`); configurable per-employer mismatch rules (refund / carry forward / bill) beyond "hold";
      DB-fund contribution posting.
- [x] Contribution receipt/acknowledgement PDF. FR-CON-010 — done 2026-11-02, see `services/io/receipt_document.py`,
      `GET /receipts/{id}/document`: acknowledgement of a payment notice ("received — pending confirmation, not a receipt")
      and the official receipt after confirmation (amount in words). pytest 2 new, both PDFs viewed. Portal download
      comes with the PO portal (Phase 5).

## Phase 5 — Principal officer portal (FR-PRT-001, 005, 006)

- [x] Portal access: staff invite principal officers, OTP first login, officer ↔ scheme links
      (one officer, many schemes; many officers per scheme). FR-PRT-006 — done 2026-11-02, see `services/otp.py`,
      `services/portal.py`, `api/v1/po.py`, `auth/SignInCodeStep.tsx`, `routes/po/PoHome.tsx`. Employer form "Invite a new
      principal officer" (login + invitation on approval; existing officer's email → linked, told by bell/email); emailed
      6-digit code at every portal sign-in and after accepting an invitation; `GET /po/schemes` (all employers, any fund).
      pytest 19 new (`test_portal_access.py`), curl smoke incl. 401/403, screenshots 1440/820/390 viewed.
      Follow-ups: SMS channel for codes (gateway open); code before money-affecting portal actions (service ready —
      purpose = action — wire in with remittances); approval dialog diff table overflows at 390px (staff, pre-existing).
- [x] PO dashboard: schemes, current month remittance status, arrears, recent activity. — done 2026-11-02, see
      `services/portal.dashboard`, `GET /po/dashboard`, `routes/po/PoHome.tsx`. Per employer (grouped by fund): last
      month's contributions (due this month) — stage, due date / days left or overdue, schedule, money noted/received,
      next step; arrears totals (overdue months, oldest, interest); activity feed (90 days, 12 items) across all the
      officer's employers. pytest 12 new (`test_po_dashboard.py`), vitest 2, curl incl. 403, screenshots 1440/820/390
      viewed. Follow-up: links from the cards/activity to remittance pages once those exist (next tasks).
- [x] Organisation KYC from the portal (reuse Phase 2 forms) and change requests. FR-PRT-001 — done 2026-11-02, see
      `kyc.start_for_scheme`, `portal.organisation`, `POST /po/schemes/{id}/kyc`, `routes/po/PoOrganisation.tsx`,
      `PoKycPage.tsx` (same stepper as staff): employer page `/po/schemes/<id>` with an "Organisation & KYC" tab —
      approved details, directors, documents with expiry, review due date, history; first KYC or "Change details"
      (prefilled from the approved answers, accepted documents carried over pending review, one open per employer, any
      officer of the employer can finish it); compliance sees "Changed since the last approval"; the employer's first
      approval links it to the client; risk rating hidden from applicants; KYC form lists readable by portal users.
      pytest 4 new, live smoke 22/22 (MinIO), screenshots 1440/390 viewed.
- [x] Remit contributions: upload/capture schedule, attach proof of payment, see validation errors per
      row, submit → staff allocation queue; history with allocation status. Payment notice = `receipts.submit_notice`
      (built in Phase 4; officer is told "received, pending confirmation"); links in notifications use `/po/remittances/<id>`.
      — done 2026-11-03, see `services/remittances.py`, `api/v1/po_remittances.py`, `routes/po/PoRemittances.tsx`,
      `PoSchedulePage.tsx`, `PoPaymentPage.tsx`, `RemitCodeDialog.tsx`: employer tab "Remittances" month by month
      (schedules + payments, stage, what's still to pay); portal draft prefilled with active members at expected amounts,
      spreadsheet download/upload (stays a portal draft), add/edit/remove rows, each row's errors and warnings (shared
      `ScheduleParts.tsx` with the staff screen); staff-prepared drafts read-only; sending a schedule or a payment notice
      needs an emailed one-time code (purpose `remit`, checked after the request is valid); sent schedule → ready in the
      contributions queue + bell to contributions officers; notice → proof upload, acknowledgement/receipt PDF; dashboard
      cards and activity link to these pages. pytest 7 new, vitest 1, live smoke 13/13, screenshots 1440/390 viewed.
- [x] Members: list (HR-level fields only), new member application + bulk upload, salary updates,
      exit notifications (start claim). FR-PRT-001, FR-PRT-005 — done 2026-11-03, see `services/portal_members.py`,
      `api/v1/po_members.py`, `routes/po/PoMembers.tsx`, `PoMemberPage.tsx`, `PoImportPage.tsx`, `PoRequests.tsx`:
      employer tabs "Members" (search, former members, salary on record, "change waiting") and "Requests" (everything sent
      from the portal for the employer in the last year, with the checker's note); new member with first salary
      (`members.propose_new(first_salary=…)` records it on approval), bulk upload through the Phase 3 import (template,
      row errors, errors workbook, send valid rows), printable application form, salary change, exit notice (reason +
      last day → inactive, death → deceased) — all member-checker approvals tagged `_scheme_id` / "Requested from:
      Employer portal"; decision emails link to `/po/requests/<id>`. No ID, bank, contact or balance fields in the
      portal. pytest 7 new, live smoke 13/13, screenshots 1440/390 viewed (import page covered by pytest only).
      Follow-up (Phase 8): an approved exit notice starts the withdrawal / retirement / death claim (`_exit_reason`).
- [x] Statements of contributions / invoices / arrears download. FR-PRT-001 — done 2026-11-03, see
      `services/io/employer_statements.py`, `GET /po/schemes/{id}/statements/{contributions|invoice|arrears}`,
      `routes/po/PoStatements.tsx` (tab "Statements"): A4 PDFs on the fund letterhead — statement of contributions for up
      to 24 months (per month: schedules, credited, paid incl. fees from the posted allocation; per-member credited totals),
      contribution invoice for a month (expected per member from salary × rates, employer-paid % fees in force at month
      end, due date, collection account, payment reference `<employer>-<YYYYMM>`; members without a salary listed as left
      out; "not a tax invoice"), arrears statement (overdue months, ageing, interest if a rate is set; months not due yet as
      a note). Downloads audit-logged. pytest 4 new (figures read from the PDFs), live PDFs for CTE01 read and checked,
      screenshots 1440/390 viewed. Follow-up: staff copies of the same documents on the employer screen.
- [x] Notifications to POs: schedule due, received/rejected, arrears. FR-NOT-003 — done 2026-11-03, see
      `jobs/employer_reminders.py` (daily 07:30), `notifications.notify_schedule_due / notify_arrears /
      notify_arrears_escalation / notify_officers`: schedule-due reminder 7 days before and on the due date while last
      month's schedule isn't sent (says what's missing); arrears reminder when a month is 1/30/60/90 days overdue (total,
      months, interest), escalated to contributions officers from 60 days (settings `employer_due_reminder_days`,
      `arrears_reminder_days`, `arrears_escalation_days`); schedule received (all the employer's officers), sent back /
      cancelled by staff, allocation reversed; payment confirmed / not confirmed and credited (Phase 4) now link into the
      portal. pytest 4 new, job run on dev (2 reminders by email, second run skipped), inbox screenshot viewed.

- [x] **Principal officer onboarding by the pension administrator** (decided by the user 2026-11-03: "POs will be
      onboarded by the Pension Admins"). FR-PRT-006 — done 2026-11-03, see `services/officers.py`, `api/v1/officers.py`,
      `routes/staff/onboarding/` (sidebar **Onboarding** → "Principal officers"): scheme-setup maker (or admin) adds an
      officer for one or more funds they administer (approval kind `officer_access`, checker scheme-setup checker; one fund →
      fund-scoped, several → any checker); on approval a principal-officer login + invitation email ("apply for your employer
      to join …"), emailed code at every sign-in as before; the funds are kept in `user_fund_access` (= "may apply into" for
      portal users; staff endpoints still need a staff role); change funds/name/phone later (officer told by bell + email when
      a fund is added); resend invitation / reset link; list scoped to the viewer's funds with employers, status, last
      sign-in. Officers linked from an employer screen count that employer's fund. pytest 8 new, live smoke 22/22 incl. 403s,
      screenshots 1440/390 viewed.
- [x] **Employer (scheme) onboarding by the principal officer** (user 2026-11-03: "PO will onboard their schemes";
      defaults accepted 2026-11-03). FR-PRT-001, FR-PRT-005, FR-ONB-101 — done 2026-11-03, see
      `services/employer_applications.py`, `api/v1/employer_applications.py`, migration `a6c1f9e38b20`,
      `routes/po/PoApplicationPage.tsx`, `routes/staff/onboarding/ApplicationReviewPage.tsx`: officer applies (dashboard
      "Employer applications" → "Apply for an employer") into a fund staff gave them — organisation, contact, first month, due
      day, categories with EE/ER % (checked against the statutory minimums and retirement band) — and starts the organisation
      KYC from it (the ordinary corporate stepper, prefilled); sending needs everything filled in and the KYC sent to
      compliance. Scheme setup reviews (Onboarding → "Employer applications"): return with a note (officer edits and sends
      again), reject, or **Set final terms** (employer code, join date, per category code/rates/salary basis/NRA/default
      investment option/waiting period/group life — prefilled from the proposal) → only once compliance approved the KYC →
      approval kind `employer_onboarding` (scheme-setup checker); approval creates the employer with the officer linked, the
      KYC client linked and its categories; checker rejection returns it to scheme setup. Officer sees status, notes and the
      final terms; bells/emails at each step (submitted / KYC approved → scheme setup; returned / rejected / approved →
      officer). Fees stay staff-set; staff can still create employers directly. pytest 5 new, live smoke 25/25 (full flow on
      dev: EMP-2026-000001 → LWW01), screenshots 1440/390 viewed.

## Phase 6 — Bonus / earnings (FR-EAR)

- [x] Bonus declarations per fund (period, rate, interim/final) with approval. FR-EAR-001 — done 2026-11-03, see
      `services/bonus.py`, `api/v1/bonus.py`, migration `b3d9e5a17c42`, fund tab **Bonus** (`FundBonusTab.tsx`): finance
      declares (kind interim/final, period ≤ 1 year, % a year, earning components — default EE/ER/AVC/transfer-in, trustee
      resolution), finance checker approves (kind `bonus_declaration`); no overlapping declaration of the same kind; DC funds only.
- [x] Bonus run: preview → approve → post Bonus (type 6) per member per component; idempotent batch. FR-EAR-002, 003 — done
      2026-11-03, `BonusRunPage.tsx`: method as decided (opening × rate × days/365 + each movement × rate × days to the end/365,
      days counted both ends, movements = every non-bonus transaction so withdrawals stop earning, exit date caps the period,
      2 dp half-up per member/component); lines keep the working (days, opening, movements, calculated, already credited);
      final run only after the period ended and one live final run per declaration (DB partial unique index); interim run for
      chosen leavers to their exit date or an as-at date; send → finance checker (kind `bonus_run`) recalculates and refuses
      if balances changed since the preview; one entry Dr 2600 / Cr 2000 per run in the open month; bonus rows carry the
      period (`contribution_month` = last month of the period) so the next period's opening balance includes it even when
      posted later. pytest 7 new with known answers (32,000.00 / 64,000.00; 3,387.12; 1,643.84 → 2,136.99 true-up 493.15),
      live run on dev UMB01 (BR-2026-00004 posted, ledger balanced and ties), screenshots 1440/390 viewed.
- [x] Bonus reversal (type 5) whole run / individual; interim → final true-up. FR-EAR-004 — done 2026-11-03: final run deducts
      bonus already credited for the period (interim) — positive difference posts type 6, negative type 5; reversal of the
      whole run or chosen members (kind `bonus_reversal`, reason required) posts the paired type per line; a fully reversed
      run frees the declaration to be run again. pytest (in the 7 above) incl. final below interim (−328.77) and partial
      then full reversal back to 2600 = 0.
      Follow-ups: member statements show bonus per period (Phase 7); posting investment income into 2600 so the reserve
      funds the bonus (Phase 10 accounting, finance to confirm); negative rates not supported (rate ≥ 0).

## Phase 7 — Enquiries, statements & member portal (FR-ENQ, FR-PRT-002)

Verified 2026-11-04: pytest 295/295, vitest 38/38, tsc clean, live API smoke 53/53 (scratchpad `smoke7.py`: staff, auditor,
member checker and a self-registered member; negatives below), 26 screenshots at 1440 + 390 viewed (no JS errors), PDFs viewed.

- [x] Account enquiry (main info, current-period transactions, history, statement, transaction trail,
      contributions, voluntary contributions; balance + status). FR-ENQ-001 — done 2026-11-04, see `api/v1/enquiries.py`,
      `routes/staff/enquiries/EnquiryPage.tsx`: balance = EE + ER by line from the sub-ledger, aged arrears, date range
      (start after end → 400, max ten years), any staff role reads (fund-scoped).
- [x] Comprehensive enquiry screen. FR-ENQ-002 — done 2026-11-04: member, employer & KYC, balances, beneficiaries, last 12
      months, link to the member record (claims come with Phase 8).
- [x] Member Benefit Statement PDF (single + bulk, legacy layout in `docs/legacy/PFS-analysis.md`). FR-ENQ-003 — done
      2026-11-04, see `services/io/member_documents.py`: as-at date, one page per current member in bulk (fund or one
      employer, ≤ 2,000), "Tell members it's ready" (member admin / admin; future date → 400, auditor → 403).
- [x] Client Statement (aged analysis), Transaction Trail, Contributions Trail, Voluntary Contributions Trail. FR-ENQ-008 —
      done 2026-11-04: closing = last running balance; PDF tables tightened (amounts and references no longer wrap; shared
      grid padding 3pt also used by employer statements).
- [x] Member portal access: invite or self-register (member no. + ID + DOB + OTP). FR-PRT-006 — done 2026-11-04,
      `services/member_portal.py`, `/register`: invite needs an email on record (400), second invite 409; registration gives
      the same answer whether or not the details match, code to the email on record, wrong code / dead challenge 400; code at
      every later sign-in. An email that already has a non-member login → 409 (invite) / silent no-op (register).
- [x] Member portal: balances by component, transactions, statements, beneficiaries, contact/bank
      change requests, KYC document updates. FR-PRT-002 — done 2026-11-04, `routes/member/MemberPortal.tsx`: ID and bank
      account masked, another member's id → 404, staff endpoints → 403 for members and vice versa; contact and bank changes
      go to the member checker (bank change needs an emailed code); KYC update starts / continues an individual application.
- [x] Notifications to members (joined, statement ready, bank details changed). FR-NOT-003 — done 2026-11-04: pytest for
      all three; "bank details changed" and "statement ready" delivered to Mailpit in the live smoke.
- [x] **Personal pension holders in the member portal** — fixed 2026-11-04: the web app sent the `individual` role to
      `/member` but the API answered 403; `/my/*` now accepts `member` or `individual` (pytest added; individual@pensionz.dev
      sees "not linked to a membership yet", screenshot viewed).
- [ ] **Invite / register a personal-pension holder who already has an `individual` login** — `member_portal._login_for`
      only accepts logins with the member role, so this answers 409 (invite) or does nothing (register). Accept the
      `individual` role there too, or add the member role. Check with Phase 8 personal-pension onboarding.

## UAT checkpoint — Phases 0–7 (user acceptance testing)

**Gate:** Phase 8 starts only after the user confirms in writing that this UAT has passed. *Re-planned 2026-11-03:*
the Phase 0–5 checkpoint was merged into this one so UAT can follow a member's whole story, member statements
included; Phases 6 and 7 are built first (the user tried the portal on 2026-11-03: "looking perfect").

- [ ] UAT environment: clean database rebuilt from migrations, start/stop script, one test login per role
      (`TEST_USERS.md`), Mailpit open for emails, reachable from the testers' machines. — running 2026-11-03 on the
      development PC (`uat-local.ps1`: own `pensionz_uat` database, web app on :5278, API :8002, Mailpit :8026; address
      from DHCP, so re-run `start` when it changes). Also `uat.sh` + `docker-compose.uat.yml` for a Linux server.
      Left: refresh for Phases 6–7 (member portal logins), testers confirm they can reach it.
- [ ] UAT data — **two starting points**:
      - [x] *Full sample* (`app/seed_uat.py`) — done 2026-11-03: dev seed + po2, 16 members with salaries, 4
        nominations, contribution history through the real services dated from today, loading notifications cleared;
        checked on a fresh database (98 schedules allocated, ledger balanced, arrears as intended, re-run adds nothing).
        Extend for Phases 6–7: a declared bonus, member portal logins linked to members.
      - [ ] *Clean start* for the end-to-end walk-through: users (one per role), reference lists, regulatory defaults
        only — no funds, employers or members — so testers set everything up themselves (e.g. `seed_uat --clean-start`,
        `uat-local.ps1 reset -CleanStart`).
- [ ] UAT scripts (`docs/uat/`), in the order things happen in real life (user's order, 2026-11-03): — **written 2026-11-04**:
      `docs/uat/Pensionz-UAT-Guide.docx` (user stories, steps, "Pass if" criteria, result boxes, defect rules, acceptance
      criteria, sign-off) and `docs/uat/Pensionz-UAT-Tracker.xlsx` (same test IDs, 73 since 2026-11-07; results, retests, defects, Dashboard with
      scores per scenario/priority and automatic acceptance checks, Bonus check calculator, sign-off), both built from
      `docs/uat/pack/cases.py` by `docs/uat/pack/build.py`; dummy upload files in `docs/uat/sample-files/`. Tracker formulas
      checked in Excel (496, no errors; scoring tested with sample results). Left: a dry run of the steps on the UAT
      environment (button names and known answers), user review of the pack. Note: the bonus test needs the full sample loaded
      ≥ 1 day earlier — allocations post on the day they're approved, so a bonus period ending before that credits nothing.
      1. Administrator: users and roles, fund access; regulatory figures.
      2. Setup: fund (bank account, trustees, processing month), investment options, fees — maker-checker.
      3. Pension administrator onboards the principal officer: portal login for the fund → invitation email → officer
         sets a password and signs in with the emailed code.
      4. Officer onboards the employer (scheme) in the portal: details, categories and rates, organisation KYC →
         compliance reviews the KYC (return, re-submit, approve) → scheme setup reviews and approves the employer → the
         officer takes over. (Also check staff can still create an employer and link an officer directly.)
      5. Members: officer adds members (one by one and bulk upload) → member checker approves; staff corrections,
         beneficiaries, salaries, moves.
      6. **Migration of old contributions** for those members (history before go-live): staff load past months'
         schedules and receipts (template upload per month, confirm, allocate) — books tie out, arrears clear.
         The full PFS migration (opening balances from the legacy database) stays Phase 11.
      7. Officer remits the current month: schedule (template, upload, row errors), payment notice + proof, emailed
         codes → staff confirm → checker → receipt → allocation → checker; reversal and correction.
      8. Officer views the results: dashboard, remittance history, receipts, statements / invoice / arrears PDFs,
         requests; reminders (due date, arrears).
      9. Bonus (Phase 6): declaration → preview → approve → post; reversal; interim → final true-up (known answers).
      10. Member (Phase 7): portal sign-up / invite + code, balances by component, transactions, **member statements**
          (benefit statement, trails), beneficiaries, contact/bank change requests; staff enquiries and bulk statements.
      11. Cross-cutting: maker-checker and "can't approve own", access limits (other fund / employer / member → no
          access), lockout and password reset, phone and desktop.
- [x] UAT defect log (`docs/uat/defects.md`): ID, scenario, steps, expected vs actual, severity, status. — started
      2026-11-03 (UAT-001 fixed: sign-in returned a principal officer to a leftover staff page).
- [x] **Decision 2026-11-07 (user, during S01-01):** adding a user, administrators included (confirmed by the user after the risk was raised), needs no maker-checker: it takes effect at once, is audited
      and emails the invitation. Changes to an existing user's roles, status or funds stay maker-checker. Guide and tracker S01-01 updated;
      both rebuilt 2026-11-07.
      The user relies on audit and a strong password policy as the controls for this. Built 2026-11-07 at their request: Audit
      screen for admins and auditors, IP on every audit event, 12-character password policy, alert to all administrators when
      one is added. Existing passwords aren't forced to change. Not built: staff sign-in codes (FR-SEC-004), database-level
      protection of `audit_event`. Tests S11-09 to S11-11 added to the guide and tracker.
- [x] **Decision 2026-11-08 (user, main journey 1.7):** principal officers add members (one by one and by upload)
      **without a checker**; a possible duplicate (same ID, or same name and date of birth) is refused, not warned.
      Staff additions, salary changes and exit notices stay maker-checker. "All the documentation regarding members is
      handled by the PO; only the contributions/remittance need to be checked."
- [x] **Remittance redesign (decided 2026-11-08, user, main journey 1.8/1.9)** — done 2026-11-18 (see slices below and `docs/design/implementation-status.md`); re-tested by the user in the new 1.8–1.11:
      - One submission in 3 steps: **schedule** (spreadsheet or on screen) → **payment** details + proof of payment →
        **new members' documents** (one combined file is fine); one code, one submission, one acknowledgement. A separate
        "payment only" notice stays for odd cases (one payment for several months, a late part-payment).
      - Submission **type**: *Normal* (the month due) or *Arrears* — arrears can cover **several earlier months** at once.
      - Schedule layout as the user's sample: Ser No, Member, Scheme, Monthly salary, EE, ER, AVC, **GLA, Brokerage,
        Admin** (each a % of monthly salary), Total, **Status**. Rates row above the headings.
      - GLA / brokerage / admin rates set **per employer** (effective-dated, maker-checker), prefilled like EE/ER.
      - **Status** worked out by the system: NEW = joined this month, AMEND = salary or details changed this month,
        ACTIVE = no change.
      - Checked by the **contributions team** (officer confirms against bank, checker approves), as in 1.10/1.11.
      - Allocation: only EE, ER and AVC credited to members; **GLA → premium owed to the insurer, brokerage → owed to
        the broker, admin → administrator's fee income**.
      - Decided 2026-11-18 (user): GLA, brokerage and admin are paid by the **employer on top** (Total = EE + ER + AVC +
        GLA + Brokerage + Admin; members get the full EE/ER/AVC). New members' documents are **required** when the
        schedule has NEW members (no NEW members → no step 3).
      - Slices (2026-11-18), all [x]: (1) charges config — fee basis "% of monthly salary", fee type brokerage, GL 2420
        Brokerage Payable; (2) schedule lines GLA/brokerage/admin + Status (NEW/AMEND/ACTIVE), prefilled and checked;
        allocation posts them to 2400/2420/2500; (3) spreadsheet in the sample layout with a rates row; (4)
        `remittance_submission` (normal / arrears over several months) → schedule(s) + payment + proof + documents, one
        code, one acknowledgement; staff see it on the receipt; (5) officer 3-step screen; (6) UAT guide 1.8–1.14 and S07
        rewritten, guide and trackers rebuilt. Verified: pytest 365 + 77 rerun (13 new: test_schedule_charges,
        test_submissions), vitest 43, tsc clean, UAT DB migrated (b7e3c1d94a52), screens checked live as po2@ at 1440/390.
- [x] **Dashboards for the sales proposal (2026-11-27, user)** — done 2026-11-27, see `services/dashboards.py`,
      `api/v1/dashboards.py`, `components/charts.tsx` (SVG kit on theme tokens, hover tooltips, screen-reader table):
      management overview on the staff home (assets under administration = member sub-ledger, active/deferred/pensioner
      members, contributions this year, bonus, arrears, money in 2100, 12 months allocated vs expected, collection rate,
      arrears by age and by employer, work waiting, by fund; fund filter, fund-scoped); contributions **Overview** tab
      (queues to confirm / check / allocate / identify, this month by employer and stage, money confirmed by month); officer
      home: 12-month credited vs expected per employer; member home: savings growth (contributions + bonus by contribution
      month, `/my/members/{id}/balance-history`). pytest 7 new (`test_dashboards.py`), tsc clean, vitest 43; screenshots at
      1440/390 on a separate `pensionz_demo` database (UAT sample, member@ linked to UMB01000001), no JS errors; copies in
      `docs/proposal/screenshots/`.
- [ ] Dashboard / arrears speed: the arrears calculation queries salary and terms per member per month (~4 s for the UAT
      sample on this PC), which the management and contributions dashboards repeat for every employer. Batch-load salaries
      and category terms per scheme before going live with real volumes.
- [ ] Arrears for employer charges: arrears count contributions only; unpaid GLA / brokerage / admin aren't tracked as
      arrears or interest yet (found 2026-11-18).
- [ ] UAT session(s) run with the user; every scenario marked pass / fail / not tested.
- [ ] Fix UAT defects (each fix verified with `pz-verify` and re-tested in its scenario).
- [ ] **UAT sign-off from the user** — only then start Phase 8.

## Phase 8 — Benefits & claims (FR-BEN)

- [ ] Claim types, intake (staff, PO exit notification, member portal), document checklists. FR-BEN-001, 002
- [ ] Benefit quote (balances, vesting, interim bonus, lump sum/residual split, tax). FR-BEN-003, 010
- [ ] Elections (lump sum + annuity / programmed withdrawal **or a split of the two**, small-balance rule). FR-BEN-004,
      FR-ANN-002 — the purchase and payroll themselves are Phase 9A.
- [ ] Approval levels by amount; Withdrawal (type 3) & reversal (type 4) postings; forfeiture to reserve.
      FR-BEN-005, 007, 008
- [ ] Death claims: trustee decision workflow, minors' shares to minors' trust accounts. FR-BEN-006
- [ ] Claim tracking in member portal + PO portal; claim notifications.

## Phase 9 — Payments (FR-PAY)

- [ ] Payment entry with multi-client allocations (legacy), payment voucher PDF. FR-PAY-001, 002
- [ ] Payee bank-detail verification, change maker-checker, cooling-off. FR-PAY-004
- [ ] Payment batches, second approval, cheque/EFT export, returns. FR-PAY-003, 005

## Phase 9A — Annuities, programmed withdrawal & pensioner payroll (FR-ANN)

Added 2026-11-27 (user), pulled forward from "Later phases"; needs Phase 8 (claims, elections) and Phase 9 (payment
batches, bank files). Open points with defaults: REQUIREMENTS §10 Q18.

- [ ] Annuity providers (insurers) register with verified bank details, maker-checker. FR-ANN-001
- [ ] Split election at retirement: residual after the lump sum split between annuity and programmed withdrawal
      (% or amount, parts = residual, either may be zero), on the claim and quote. FR-ANN-002, FR-BEN-004
- [ ] Annuity quotes: one or more insurer quotes (level / escalating / joint-life / guaranteed period, price, monthly
      income, expiry, document); member picks one. FR-ANN-003
- [ ] Annuity purchase: approval with the claim → payment to the insurer via a payment batch → ledger posting →
      annuity record on the member (insurer, policy no., income, start); annuitised part closed. FR-ANN-004
- [ ] Programmed withdrawal account: pensioner account in the fund, income choice within yearly min/max drawdown
      limits (effective-dated parameters), anniversary review, balance to beneficiaries on death. FR-ANN-005
- [ ] Pensioner payroll: monthly run preview → approve → post (pensioner account → benefits payable + PAYE) → payment
      batch and bank file; payslips PDF; suspend / resume / stop; missed-month arrears. FR-ANN-006, FR-PAY-006
- [ ] **Pensioner bonus**: declaration per fund (period, rate, interim/final, trustee resolution) with maker-checker →
      calculation per pensioner → preview → approve → **paid as its own line in the chosen payroll month** (PAYE,
      on the payslip); reversal whole run / individual. Reuse the Phase 6 bonus engine where it fits. FR-ANN-007
- [ ] Life certificates: yearly, reminders, automatic suspension when overdue, resume on receipt. FR-ANN-008, FR-PAY-007
- [ ] Pensioners in the member portal: income, payslips, tax certificate, bonus paid, life certificate upload, drawdown
      and bank change requests; annuitants see insurer/policy. FR-ANN-009
- [ ] Reports: pensioner/annuitant register, payroll and PAYE schedules, pensioner bonus schedule, purchases by insurer,
      life certificates due. FR-ANN-010

## Phase 10 — Accounting, reconciliation & reports

- [ ] Account reconciliation (sub-ledger vs control, schedule/receipt/allocation, ageing). FR-ACC-004
- [ ] Period close checklist & enforcement. FR-ACC-006
- [ ] Bank statement import & matching. FR-ACC-005
- [ ] Trial balance, net assets statements; operational reports; Excel/PDF export.
      FR-ACC-007, FR-ENQ-004, FR-ENQ-007

## UAT checkpoint — Phases 8–10 (user acceptance testing)

**Gate:** Phase 11 starts only after the user confirms in writing that this UAT has passed (decided 2026-11-02).

- [ ] Refresh the UAT environment and data set (claims of each type, payees with verified bank details, a bank statement file).
- [ ] UAT scripts (`docs/uat/`): claim intake from staff / PO / member portal, documents, benefit quote, elections,
      approval levels by amount, death claim and minors' trust; payments (voucher, bank-detail change with cooling-off,
      batches, second approval, EFT/cheque export, returns); annuities (split election, insurer quotes, purchase, programmed
      withdrawal, pensioner payroll, pensioner bonus paid in payroll, life certificates); reconciliation, period close, bank statement matching, trial
      balance and net assets reports; regression of the Phase 0–7 scripts.
- [ ] UAT session(s) run with the user; defects logged in `docs/uat/defects.md`.
- [ ] Fix UAT defects (each verified with `pz-verify` and re-tested).
- [ ] **UAT sign-off from the user** — only then start Phase 11.

## Phase 11 — Legacy data migration (FR-MIG)

- [ ] Get read access to the PFS Oracle XE database (or an export); document its tables.
- [ ] Mapping spec from legacy extract (sign flip, transaction codes, components); staging loads; keep legacy IDs. FR-MIG-001, 002, 004
- [ ] Balance reconciliation report & sign-off. FR-MIG-003

## Later phases (after go-live)

- [ ] Unit-priced portfolios, switches, life-stage. FR-EAR-005, 006
- [ ] Personal pensions + individual portal. FR-CON-009, FR-PRT-003
- [ ] DB administration. FR-BEN-009, FR-CFG-012
- [ ] Trustee portal. FR-PRT-004
- [ ] Regulatory returns, trustee packs, GL export, screening, integrations. FR-ENQ-005, 006, FR-ACC-008, FR-ONB-102

---

## Session log

- 2026-11-01 — Requirements written (`docs/REQUIREMENTS.md`), 15 `pz-*` skills installed, task list
  created. Principal officer + member portals confirmed as go-live. Next: Phase 0.
- 2026-11-01 — Analysed `PFS.docx` + member benefit statement → `docs/legacy/PFS-analysis.md`;
  requirements updated (severance component, statements FR-ENQ-008, Oracle XE legacy).
- 2026-11-01 — **Phase 0 code written, NOT yet verified** (nothing ticked). Backend: config, models
  (user/roles, audit_event, approval_request, job_run, notification outbox/inbox), services (passwords
  + lockout, approvals engine, users via maker-checker, notifications + delivery), API (auth, users,
  approvals, me/notifications), worker + job runner, seed, pytest suite. Frontend: brand/theme, auth
  pages, RoleRouter, Home, Approvals, Users, member + PO portal landing pages. Branding made
  independent (`frontend/src/brand.ts`).
  **Blocked by disk space** (C: had 0.5 GB free; Docker build died, daemon hung). Backend Dockerfile
  slimmed (no apt/gcc). Frontend `.npmrc` legacy-peer-deps added (npm peer resolution failed).
  **Resume here:** start Docker → `docker compose up -d --build` → generate initial Alembic migration
  (`alembic revision --autogenerate -m initial`, review it) → `alembic upgrade head` → `python -m app.seed`
  → `pytest -q` → host/frontend `npm install` → `tsc -b --noEmit` + `npm test` → screenshots (login,
  approvals, users, /member, /po at 1440 + 390) → tick Phase 0 items.
- 2026-11-01 — Disk freed. Docker image builds too slow on this network → switched to host-run dev
  (decision above). Frontend verified: vitest 31/31, `tsc -b` clean after fixing two MUI v9 icon
  imports (`CheckCircleOutlined`, `PersonOutlined`); `npm rebuild` restored missing `.bin` shims.
  `tests/conftest.py` now derives the test DB from settings (works on host and in Docker).
  Backend venv install in progress. `user_fund_access` was not built in Phase 0 → moved into fund
  setup. Fund setup plan agreed (sub-items under Phase 1).
- 2026-11-01 — **Phase 0 verified on the host** (7 of 8 ticked; repo scaffold waits on Docker images +
  host-mode start script). Initial migration generated/applied, pytest 26/26, API smoke 19/19
  (scratchpad script), 14 screenshots viewed. Next: Phase 1 fund setup, starting with banks & branches.
- 2026-11-01 — **Phase 1 fund setup verified and ticked** (banks/branches, funds + trustees + bank
  accounts via `fund_setup` approval, `user_fund_access` scoping incl. the approval engine, masking,
  Funds screens, fund picker in Users). pytest 43/43, vitest 33/33, tsc clean, API smoke 17/17,
  screenshots of list/detail/tabs/form/approval diff/users at 1440 + 390 viewed, no JS exceptions.
  Next: processing month per fund (FR-CFG-002).
- 2026-11-01 — **Phase 1 built and verified** (all items ticked except bank/branch/SWIFT code *data*): fund
  setup + fund scoping, processing months, employers + principal officers, regulatory parameters & tax
  tables, investment options, benefit categories (effective-dated terms), Setup lists (account &
  transaction types, banks, places, pick-lists), fee rules. Shared mechanisms: `FundConfig` (per-fund
  records) and `SystemList` (metadata-driven Setup). pytest 98/98, vitest 33/33, tsc clean, every screen
  screenshotted at 1440 + 390. Commits on branch `phase-1-setup`. Next: Phase 2 onboarding & KYC.
- 2026-11-02 — **Phase 2 built and verified** (onboarding & KYC): applications, documents in MinIO, versioned
  declarations, data-driven corporate/group/individual steppers, compliance review with risk/EDD/senior
  approval, parties, expiry reminders job. Also fixed: MinIO bucket now created at API start-up, `tzdata`
  pinned (worker jobs failed on Windows without it), sign-in survives a server blip instead of signing
  people out. Next: Phase 3 membership.
- 2026-11-02 — **Phase 4 built and verified** (ledger & contributions): per-fund chart + immutable journal + member
  transactions by component, exact reversals; two-stage receipts (PO notice → staff confirm → checker; unidentified money);
  schedules (prefilled template, upload, line checks incl. statutory minimum); allocation (hold until resolved, fees by
  payer, maker-checker) and its reversal; arrears/ageing/interest (calculated); receipt & acknowledgement PDFs. Decisions
  recorded under "Receipts & allocation rules". Follow-ups listed under Phase 4. Next: Phase 5 principal officer portal.
- 2026-11-02/03 — **Phase 5 built and verified** (principal officer portal): access + emailed codes, dashboard,
  organisation KYC & change of details, remittances (schedules, payment notices, proof, receipts), members & requests,
  statements/invoice/arrears PDFs, reminders. Pushed. UAT environment on the development PC (`uat-local.ps1`,
  `pensionz_uat`), sample data (`seed_uat`), `UAT.md`, defect log (UAT-001 fixed). **Re-planned:** UAT moved to after
  Phase 7 (one checkpoint for Phases 0–7, scenarios in real-life order incl. migration of old contributions and member
  statements). Added: officer onboarding by staff + employer onboarding by the officer (Phase 5). **Resume here:** ask the
  onboarding and bonus decisions, build the two onboarding tasks, then Phases 6 and 7, then the
  clean-start UAT data and scripts.
- 2026-11-03 — Decisions answered (employer onboarding defaults, bonus method, UAT doc = Word, user-story format). **Phase 5
  onboarding tasks and Phase 6 built, verified, committed and pushed** (`7fb6acf`). **Phase 7 started, NOT verified, not
  committed** (stopped on the user's request to change location): backend `services/member_statements.py`,
  `services/io/member_documents.py`, `services/member_portal.py`, `api/v1/enquiries.py`, `api/v1/member_portal.py`, migration
  `c8e2f4a61d07` (member.portal_user_id, applied to dev DB), member notifications (joined / bank changed / statement ready) —
  pytest 12 new pass; frontend Enquiries section (`routes/staff/enquiries/`), member portal (`routes/member/MemberPortal.tsx`,
  `MemberKycPage.tsx`), `/register` page — `tsc` clean. **Resume here:** run the full pytest + vitest, live smoke on a dev API
  (`--port 8012` without `--reload`; set `MSYS_NO_PATHCONV=1` for the screenshot script), screenshots of Enquiries, bulk
  statements, member portal tabs and /register at 1440 + 390, then tick the Phase 7 items, commit, push; then UAT prep
  (clean-start seed, UAT data refresh, Word UAT scripts in user-story format with result columns).
- 2026-11-04 — **Phase 7 verified and ticked**: full pytest 295/295, vitest 38/38, tsc clean, live smoke 53/53, screenshots
  of Enquiries (search, bulk, main, statement, contributions, comprehensive), member portal (all tabs) and /register at
  1440 + 390, PDFs viewed. Fixed while verifying: statement PDF columns (amounts/references wrapped), "Phase 8" wording on the
  comprehensive screen. Also fixed: personal-pension holders (`individual` role) got 403 in the member portal. Open: inviting an existing `individual` login. **Next:** UAT prep
  (clean-start seed, UAT data refresh with member portal logins and a declared bonus, Word UAT scripts).
- 2026-11-07 — **UAT pack written, session closed** (`4a9fb92`, not pushed): Word guide + Excel tracker + sample files, see
  the UAT scripts item above. Nothing is running (Docker, API, worker and web app are all stopped). **Resume here (new UAT
  session):** (1) start Docker Desktop; (2) extend `seed_uat` with member portal logins and a declared bonus, and add the
  clean-start option, or agree with the user to skip them for this round (the guide works on the full sample as it stands);
  (3) update `UAT.md`, which still calls the member portal a placeholder and says Phases 6-7 follow; (4) `uat-local.ps1 reset`
  **at least one day before the bonus scenario** (S09 needs [L] earlier than the test day); (5) dry-run the guide's steps on UAT
  and correct `docs/uat/pack/cases.py`, then `python docs/uat/pack/build.py`; (6) run the sessions with the user, log defects in
  the tracker, fix and retest; (7) written sign-off before Phase 8.
- 2026-11-07 — **UAT started.** Reset done (full sample, no seed additions, by agreement); UAT runs on localhost for the user alone. Changed at the user's
  request: adding a user needs no maker-checker; Audit screen, IP on audit events, 12-character passwords and a new-administrator alert added. **Second guide**
  `docs/uat/Pensionz-UAT-Main-Journey.docx` (`docs/uat/pack/build_journey.py`), the way the user wants to test: scenario 1 new officer to printed statements,
  scenario 2 reports on existing data. Its figures come from an API dry run on a throwaway copy of UAT; the screens weren't clicked through. Defects found:
  UAT-002, UAT-003, UAT-004. Main guide not dry-run (S07-01 says Continue where the button is Start). UAT-002, 003 and 004 fixed the same day at the user's request (pytest 329
  passed; both scenarios re-run through the API on a throwaway copy, PDFs read), awaiting the user's re-test; guide now version 1.1. **Decision (user, 2026-11-07):** the main journey guide stands on its own as a quick check; the 73-test guide
  and tracker stay, and remain the sign-off for Phase 8. Main journey tracker added: `docs/uat/Pensionz-UAT-Main-Journey-Tracker.xlsx` (`docs/uat/pack/build_journey_tracker.py`).
  Member portal checked against FR-PRT-002: built in Phase 7, except claims (Phase 8), life certificates (`FR-PAY-006/007` task) and projections (no task yet; raised with
  the user). Sample UAT members have no email, so they can't be invited or register; only members created in testing can (S10 / Chifundo). The 73-test tracker's
  status colours don't show (conditional fill uses fgColor; the new tracker uses bgColor), not yet fixed. The user asked for the member portal in the test for a 360 experience: Scenario 3 (10 tests) added to the main journey guide and tracker, clicked through on real
  screens on a throwaway copy of UAT with no defects. **Resume here:** rebuild the guide if it was open in Word (`python -X utf8 -B docs/uat/pack/build_journey.py`); run the sessions.
- 2026-11-08 — **UAT session 1 (main journey).** Docs fixed first: main journey guide v1.2 (Scenario 3), 73-test pack v1.2
  (tracker colours fixed: conditional fills use bgColor; S07-01 "Start", S07-02 proof after the notice). Claims stay in
  Phase 8 (user). **Tests 1.1–1.6 passed** (recorded by the user in the main journey tracker; 1.2: the first sign-in code
  wasn't seen, a second was requested). Defects/changes (all in `docs/uat/defects.md` and the tracker's Defects sheet):
  UAT-005 date pickers for first contribution month / due date, due date defaults to the last day of the following month
  (day 31 = last day) — live, re-tested; UAT-007 the scheme table still allowed due days 1–28 (migration `a3d91e5c7f20`,
  applied to UAT and dev) — live, re-tested; UAT-006 approval errors hidden below the fold; UAT-008 full-width screens;
  UAT-009 dd/mm/yyyy everywhere (screens, PDFs, emails, messages; months stay "Oct 2026"); UAT-010 KYC review split
  (details left, documents right). Decided: officers add members without a checker, duplicates refused (see the decision
  above), and the remittance redesign (see the task above). Host note: during UAT the web app is a Vite dev server on
  the main tree, so changes are built and tested in a worktree and applied when the tester pauses.
  **Not yet live — saved as `docs/uat/pending-uat-006-008-009-010-members.patch`** (UAT-006, 008, 009, 010 and officers
  adding members without approval; 45 files; pytest 330 + the member tests passed, vitest 43 passed, screens checked on a
  throwaway copy at 1920/1440/390). The UAT guides already describe the patched behaviour (test 1.7, S05-01..03, dates).
  **Resume here:** (1) start UAT if stopped (`C:\x\htdocs\pensionz\uat-local.ps1 start -Address localhost`); (2) with the
  tester's OK, `git apply docs/uat/pending-uat-006-008-009-010-members.patch`, delete the patch file, restart UAT
  (`uat-local.ps1 stop -Address localhost` then `start`), run pytest + vitest, commit, and mark UAT-006/008/009/010
  "Fixed — awaiting re-test" → live; (3) start the error watch (`docs/uat/pack/uat_watch.sh` as a Monitor); (4) the user
  continues at **main journey test 1.7** (Kapiri has no members yet; expect UMB01000017–019); (5) **stop after 1.7** —
  tests 1.8 onwards wait for the **remittance redesign** task above, which is the next build (needs migrations: per-employer
  GLA/brokerage/admin % of salary, schedule columns + status, submission type normal/arrears over several months, combined
  3-step submission, fee postings to insurer/broker/administrator), then rewrite tests 1.8–1.11 and S07 in both guides.
- 2026-11-13 — **UAT session 2.** Patch applied at the user's go-ahead (patch file deleted); UAT started on localhost
  (Docker Desktop had to be started first); pytest 331, vitest 43, tsc clean. UAT-006/008/009/010 marked "Fixed (live
  13/11/2026) — awaiting re-test" in `docs/uat/defects.md` (the tracker's Defects sheet still to update). Error watch
  running. User continues at **main journey test 1.7**; stop after 1.7, then the remittance redesign.
- 2026-11-18 — **UAT session 3.** Main journey **1.7 passed** (6 members uploaded for KAPIR01 after fixes). Built live and
  logged UAT-011–018: blank/dash rows skipped, template drop-downs from a hidden Lists sheet (nationality, bank), real
  date cells + lenient date reading, clearer join-date message, the template shows the employer's join-from date and
  entry ages, officers view/correct members and cancel one added in error (new status `cancelled`, no checker —
  decided with the user), stale employer page redirects, proof of payment on the notice form. UAT now runs on
  localhost (`-Address localhost`; 127.0.0.1 accepted) because the PC switches VPN. pytest 355, vitest 43, tsc clean.
  1.8 was run on the old two-step flow by mistake (provisional). **Next: the remittance redesign** (task above), then
  rewrite 1.8–1.11 and S07 and rebuild the UAT guide and tracker; the user resumes at the new 1.8.
