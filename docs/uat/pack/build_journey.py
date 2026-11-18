"""Builds docs/uat/Pensionz-UAT-Main-Journey.docx: the shorter, two-scenario UAT guide.

  Scenario 1  a new principal officer takes an employer from invitation to printed statements
  Scenario 2  statements and reports on the sample data already loaded
  Scenario 3  sample members use the member portal

Run:  python docs/uat/pack/build_journey.py   (needs python-docx)

Every figure comes from a dry run on a copy of the UAT data loaded on 7 November 2026. Check them again after
`uat-local.ps1 reset` in a later month, because the sample history is dated from the day it is loaded.
"""
import importlib.util
import pathlib
from datetime import date

spec = importlib.util.spec_from_file_location("uat_build", pathlib.Path(__file__).resolve().parent / "build.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

VERSION = "1.3"
OFFICER = "tamanda.banda@uat.pensionz.dev"

LOGINS = [
    ("config.maker@pensionz.dev", "Scheme setup: invites the officer, sets the employer's final terms"),
    ("config.checker@pensionz.dev", "Scheme setup checker: approves both"),
    ("compliance@pensionz.dev", "Compliance: reviews and approves the KYC"),
    ("members.checker@pensionz.dev", "Member checker: approves changes to member records"),
    ("contributions@pensionz.dev", "Pension administrator: confirms money, allocates"),
    ("contributions.checker@pensionz.dev", "Contributions checker: approves both"),
    ("members@pensionz.dev", "Member administration: enquiries and member statements"),
    ("auditor@pensionz.dev", "Read-only: ledger and Audit screen"),
    ("po@pensionz.dev", "Sample officer: Chikwawa Tea (CTE01) and Lakeshore Sugar (LSC01)"),
    ("po2@pensionz.dev", "Sample officer: Nkhata Bay Logistics (NBL01)"),
    (OFFICER, "The new officer you create in test 1.1; you choose the password in test 1.2"),
    ("thoko.mwale@uat.pensionz.dev", "Member: invited by staff in test 3.2"),
    ("mercy.chirwa@uat.pensionz.dev", "Member: registers online in test 3.10"),
]

FIXED_DEFECTS = [
    ("UAT-003", "1.13, 2.5", "Statement of contributions now shows what members were actually credited, after fees they pay. Before, it showed the amounts before fees."),
    ("UAT-002", "2.5", "\"Age of the overdue amount\" now appears once on the arrears statement. Before, it repeated after each \"Not due yet\" line."),
    ("UAT-004", "1.14", "References such as KAPIR01-202610 now stay on one line on the client statement and transaction trail."),
    ("UAT-011–015", "1.7", "Member upload: empty rows and lone dashes are ignored; Nationality and Bank are drop-downs; dates are date cells "
                           "(dd/mm/yyyy); the template shows the date members can join from and refuses earlier dates; clearer join-date message."),
    ("UAT-016", "1.7", "Officers see each member's details, correct them, and cancel a member added in error (no checker)."),
    ("UAT-018", "1.9", "Proof of payment goes with the payment. The remittance redesign (tests 1.8 and 1.9) sends the schedule, the payment with its "
                       "proof and the new members' documents together, with one code and one acknowledgement."),
]

MEMBERS = [
    ("Chifundo Phiri", "Male, born 12/03/1985", "KGM-UAT-001", "KG001", "500,000", "chifundo.phiri@uat.pensionz.dev"),
    ("Limbani Mvula", "Male, born 21/07/1990", "KGM-UAT-002", "KG002", "400,000", "limbani.mvula@uat.pensionz.dev"),
    ("Thandiwe Gondwe", "Female, born 02/11/1995", "KGM-UAT-003", "KG003", "300,000", "thandiwe.gondwe@uat.pensionz.dev"),
]

# GLA 1.2%, brokerage 0.3% and admin 1.5% of monthly salary, paid by Kapiri on top (test 1.8). Members are credited
# their full EE and ER: Kapiri's own admin rule replaces the fund's 1.5% member-paid administration fee.
ANSWERS = [
    ("Chifundo Phiri", "25,000.00 / 50,000.00", "6,000.00 / 1,500.00 / 7,500.00", "91,000.00", "25,000.00", "50,000.00", "75,000.00"),
    ("Limbani Mvula", "20,000.00 / 40,000.00", "4,800.00 / 1,200.00 / 6,000.00", "72,000.00", "20,000.00", "40,000.00", "60,000.00"),
    ("Thandiwe Gondwe", "15,000.00 / 30,000.00", "3,600.00 / 900.00 / 4,500.00", "54,000.00", "15,000.00", "30,000.00", "45,000.00"),
    ("Total", "60,000.00 / 120,000.00", "14,400.00 / 3,600.00 / 18,000.00", "216,000.00", "60,000.00", "120,000.00", "180,000.00"),
]

LEDGER = [
    ("1000 Fund Bank — Contributions Collection", "29,464,650.17", "+216,000.00", "29,680,650.17"),
    ("2000 Member Fund Credits", "29,080,923.75", "+180,000.00", "29,260,923.75"),
    ("2400 Risk Premiums Payable (GLA, to the insurer)", "0.00", "+14,400.00", "14,400.00"),
    ("2420 Brokerage Payable (to the broker)", "0.00", "+3,600.00", "3,600.00"),
    ("2500 Administration Fees Payable", "383,726.42", "+18,000.00", "401,726.42"),
]

SCENARIO_1 = [
    dict(id="1.1", title="Create the principal officer", login="config.maker@, then config.checker@",
         steps=["As config.maker@ open Onboarding → Principal officers → Add officer.",
                f"Full name Tamanda Banda, email {OFFICER}, phone +265 999 000 101, fund UMB01 Chitukuko Umbrella Pension Fund. Send for approval.",
                "Open Mailpit and look for an invitation to Tamanda.",
                "As config.checker@ open Approvals → To review → the request → Review → Approve.",
                "Open Mailpit again."],
         expect=["No invitation arrives until the checker approves; then one arrives with a link to set a password.",
                 "config.maker@ can't approve their own request."]),
    dict(id="1.2", title="Officer sets a password and signs in with a code", login=OFFICER,
         steps=["Open the invitation link. Try the password Password1234.",
                "Set the password Blue-Kettle-Runs-42.",
                "Sign in. Enter the 6-digit code from the newest Mailpit email to Tamanda."],
         expect=["Password1234 is refused with a clear reason; the strong password is accepted.",
                 "A code is asked for at sign-in. The officer lands on My schemes with Apply for an employer, and has no staff menus."]),
    dict(id="1.3", title="Officer adds the scheme (employer)", login=OFFICER,
         steps=["My schemes → Apply for an employer. Choose the fund.",
                "Organisation name Kapiri Grain Millers Ltd, registration number COY-UAT-001, TPIN 20000111, address Plot 5, Kanengo, town Lilongwe, phone 01700100, "
                "email info@kapiri.example, contact person Tamanda Banda.",
                "First contribution month: pick any day in October 2026. First due date: note that it fills in 30/11/2026, then change it to 14/11/2026.",
                "Category: name All staff, employee 5%, employer 10%, salary basis basic, normal retirement age 60.",
                "Save and continue."],
         expect=["The fund list offers only the fund the officer was invited to (UMB01).",
                 "Both dates use a calendar. After the month is picked, the help text says contributions start with Oct 2026, the first due date defaults to the last day of November and can only be a November date; after the change it says due by the 14th of the following month, every month.",
                 "The application is saved and asks for the organisation KYC. Send to your pension administrator isn't available yet."]),
    dict(id="1.4", title="Officer completes the KYC and sends the application", login=OFFICER,
         steps=["Start organisation KYC. The organisation name, registration number and TPIN are already filled in.",
                "Move through the steps with Next. Type of organisation: private limited company. Office phone 01700100, email info@kapiri.example, "
                "physical address Plot 5, Kanengo, Lilongwe. Contact person Tamanda Banda, +265 999 000 101, her email.",
                "Director: Peter Phiri, Managing Director, Malawian, not politically exposed. Organisation not politically exposed.",
                "At the last step, before uploading anything, look at Submit for review.",
                "Upload from docs/uat/sample-files, with today as the issue date and a future expiry date for the ID: certificate of incorporation (identification), utility bill "
                "(proof of address), articles of association (supporting document), director's national ID, bank statements (source of funds), bank letter (proof of bank account).",
                "Accept the declaration with the name Tamanda Banda. Submit for review.",
                "Go back to the application and choose Send to your pension administrator."],
         expect=["Submit for review isn't available while documents are missing, and the screen lists all 6 that are needed.",
                 "After submitting, the KYC shows as submitted and the application as sent."]),
    dict(id="1.5", title="Compliance authorises the KYC", login="compliance@",
         steps=["Open KYC → To review → the Kapiri application → Start review.",
                "Look at Approve before accepting anything.",
                "View each of the 6 documents and accept it. Approve."],
         expect=["Approve isn't available until every document is accepted.",
                 "The risk rating is Low, the KYC is approved, and the officer is told. The officer doesn't see the risk rating."]),
    dict(id="1.6", title="Scheme setup authorises the employer", login="config.maker@, then config.checker@",
         steps=["As config.maker@ open Onboarding → Employer applications → Kapiri Grain Millers. Set final terms.",
                "Check the suggested terms: employer code KAPIR01, category All staff, 5% and 10%, join date 01/10/2026. Send for approval.",
                "As config.checker@ approve it in Approvals.",
                "As the officer open My schemes → Kapiri Grain Millers."],
         expect=["The employer exists only after the checker approves.",
                 "The officer sees KAPIR01 with the tabs Remittances, Members, Requests, Statements and Organisation & KYC."]),
    dict(id="1.7", title="Officer adds the members", login=OFFICER,
         steps=["Members → Add a member. Enter the three members in the table above, all started and joined on 01/10/2026, category All staff, ID type national ID. Add member each time.",
                "Try adding the first member again with a different ID number.",
                "Open Members."],
         expect=["Each member is added at once, without an approval, and their page opens with the account number. On freshly loaded data the numbers are UMB01000017, 018 and 019.",
                 "The repeat is refused: \"This looks like a member already on record\", naming the member.",
                 "Members lists all three with their salaries."]),
    dict(id="1.8", title="Scheme setup sets Kapiri's GLA, brokerage and admin", login="config.maker@, then config.checker@",
         steps=["As config.maker@ open Funds → UMB01 → Fees → Add a fee rule. Code KGLA, name Kapiri GLA, applies to KAPIR01 — Kapiri Grain Millers, "
                "fee Risk premium (GLA), charged as % of monthly salary, rate 1.2, from 01/10/2026. Look at Paid by. Send for approval.",
                "Add two more the same way: KBRK Kapiri brokerage, fee Brokerage, rate 0.3; KADM Kapiri admin, fee Administration, rate 1.5.",
                "As config.checker@ approve the three requests in Approvals."],
         expect=["With % of monthly salary, Paid by offers only The employer, and Charged only On each contribution.",
                 "Nothing applies until the checker approves. Afterwards the Fees tab lists KGLA, KBRK and KADM for KAPIR01; KADM replaces the fund's "
                 "1.5% member-paid administration fee for Kapiri only."]),
    dict(id="1.9", title="Officer sends the October contributions", login=OFFICER,
         steps=["Remittances → Send contributions → Normal, October 2026 → Start.",
                "Step 1, Schedule: Download spreadsheet. Check the rates row and the three rows, then change one member number to UMB01999999, save and "
                "Upload spreadsheet. Then correct it and upload again.",
                "Step 2, Payment: amount 216,000.00, today, EFT, your reference KGM-OCT. Save payment details. Attach file: "
                "docs/uat/sample-files/proof-of-payment-SAMPLE.pdf.",
                "Open step 4, Check and send, and read what it still needs.",
                "Step 3, New members' documents: attach docs/uat/sample-files/director-national-id-SAMPLE.pdf (standing in for the application forms).",
                "Step 4: Send contributions. Enter the emailed code. Send. Then choose Acknowledgement (PDF)."],
         expect=["The spreadsheet has the headings Ser No, Member number, Employee no, Member, Scheme, Monthly salary, EE, ER, AVC, GLA, Brokerage, Admin, "
                 "Total, Status, and above them the rates 5%, 10%, 1.2%, 0.3%, 1.5%. Each row matches the known answers table and its Status is NEW.",
                 "The wrong number shows as a row error, \"No member of this fund has that member number\". After correcting: 3 rows, no errors.",
                 "Step 2 says due MWK 216,000.00: contributions 180,000.00 plus GLA, brokerage and admin 36,000.00.",
                 "Check and send lists \"Attach the new members' documents\" (all three are NEW) and Send contributions stays unavailable until it is attached.",
                 "After sending: one acknowledgement, Acknowledgement of payment notice with a notice number (UMB01-N…), saying it is not a receipt, "
                 "MWK 216,000.00, reference KGM-OCT, and under Sent with this notice: KAPIR01-202610, Oct 2026, 3 members, 180,000.00 + 36,000.00 = "
                 "216,000.00, the proof of payment and the documents file. Remittances shows October 2026 as being processed."]),
    dict(id="1.10", title="Pension administrator confirms the money", login="contributions@",
         steps=["As contributions@ open Contributions → fund UMB01 → Money received → the Kapiri notice. Look at Sent with this notice. "
                "View the proof of payment and the new members' documents.",
                "Confirm against bank: amount 216,000.00, value date today, the collections account, bank reference FT-KGM-OCT. Look at the button, then Confirm.",
                "As the officer open the payment and choose Download receipt (PDF)."],
         expect=["Sent with this notice shows schedule KAPIR01-202610 and due MWK 216,000.00 (contributions 180,000.00 + GLA, brokerage, admin "
                 "36,000.00); both files open.",
                 "Home shows the notice under Your tasks with a Confirm button. Because the amount matches the notice, the button says Confirm and saving "
                 "confirms it at once: no checker, receipt number issued, the officer told. (A different amount would say Send to a checker.)",
                 "The PDF is an Official receipt with a receipt number (UMB01-R…) different from the notice number. It shows MWK 216,000.00, "
                 "Two hundred and sixteen thousand kwacha only, and bank reference FT-KGM-OCT."]),
    dict(id="1.11", title="Pension administrator credits the members", login="contributions@, then contributions.checker@",
         steps=["As contributions@ open Contributions → Schedules → KAPIR01-202610. Check the GLA, Brokerage and Admin columns and the Allocation section. "
                "Send allocation for approval.",
                "As contributions.checker@ approve it in Approvals.",
                "As the officer open Remittances."],
         expect=["The allocation shows schedule total 180,000.00, fees from the employer 36,000.00 (Kapiri GLA 14,400.00, Kapiri brokerage 3,600.00, "
                 "Kapiri admin 18,000.00), no fees from members, 216,000.00 taken from the receipt and 180,000.00 credited to members.",
                 "The officer sees Done — members credited for October 2026."]),
    dict(id="1.12", title="The books agree", login="auditor@",
         steps=["Open Funds → UMB01 → Ledger. Compare with the ledger table in test 2.10."],
         expect=["The accounts have moved by exactly +216,000.00 (bank), +180,000.00 (member credits), +14,400.00 (2400 GLA to the insurer), "
                 "+3,600.00 (2420 brokerage) and +18,000.00 (2500 administration). Debits equal credits, and member credits equal the members' balances."]),
    dict(id="1.13", title="Officer prints the employer's statements", login=OFFICER,
         steps=["Statements → Download invoice for October 2026.",
                "Download statement from October 2026 to October 2026.",
                "Download arrears statement."],
         expect=["Invoice: MWK 216,000.00 due by 14/11/2026, payment reference KAPIR01-202610, with each member's salary and contributions, and the fees "
                 "Kapiri GLA 1.2%, Kapiri brokerage 0.3% and Kapiri admin 1.5% of salary (14,400.00, 3,600.00, 18,000.00).",
                 "Statement of contributions: credited to members 180,000.00; per member as in the known answers table, with no fees taken from members.",
                 "Arrears: MWK 0.00 overdue, and November 2026 not due yet (180,000.00 by 14/12/2026). Arrears count contributions only."]),
    dict(id="1.14", title="Staff print the member statements", login="members@",
         steps=["Enquiries → fund UMB01 → Chifundo Phiri. Check Main information. Choose Benefit statement.",
                "Open the Statement tab and choose Print (PDF).",
                "Enquiries → Bulk statements: fund UMB01, employer Kapiri Grain Millers, as at today. Print statements (PDF)."],
         expect=["Benefit statement: employee account 25,000.00, employer account 50,000.00, total MWK 75,000.00, contributions up to October 2026. Bonus lines are 0.00.",
                 "Client statement: two credits, 25,000.00 and 50,000.00, with no fees taken, current balance 75,000.00. The reference KAPIR01-202610 is on one line.",
                 "Bulk statements: 3 pages, one per member, with totals from the known answers table."]),
    dict(id="1.15", title="Others can't see this employer", login="po2@",
         steps=["As the officer, copy the address of the Kapiri Statements page. Sign in as po2@ and paste it."],
         expect=["po2@ gets \"not found\" or \"no access\", and no Kapiri data is shown."]),
]

SCENARIO_2 = [
    dict(id="2.1", title="Officer's dashboard", login="po@",
         steps=["Sign in as po@ with the emailed code. Look at My schemes."],
         expect=["Two employers: Chikwawa Tea Estates (October 2026: Done — members credited) and Lakeshore Sugar (October 2026: Not sent yet, due 14/11/2026). Neither shows arrears."]),
    dict(id="2.2", title="Chikwawa Tea: employer statements", login="po@",
         steps=["Chikwawa Tea Estates → Statements. Download statement from January 2026 to October 2026.",
                "Download invoice for October 2026. Download arrears statement."],
         expect=["Statement: January to June 668,250.00 a month and July to October 611,250.00 a month. Totals: on schedules and credited 6,454,500.00, paid including fees 6,535,181.30. This employer pays the fee on top, so nothing is taken from what members are credited.",
                 "Thoko Mwale in Credited per member: employee 675,000.00, employer 1,350,000.00, total 2,025,000.00.",
                 "Invoice: contributions 611,250.00 plus negotiated administration fee 7,640.63 (1.25%); total due MWK 618,890.63.",
                 "Arrears: MWK 0.00 overdue."]),
    dict(id="2.3", title="Chikwawa Tea: official receipt", login="po@",
         steps=["Chikwawa Tea Estates → Remittances → the October 2026 payment. Download receipt (PDF)."],
         expect=["Official receipt UMB01-R000034 for MWK 618,890.63, with the amount in words, bank reference FT2610CTE01 and contributions for October 2026."]),
    dict(id="2.4", title="Lakeshore Sugar: invoice for a month not yet sent", login="po@",
         steps=["Switch to Lakeshore Sugar → Statements. Download invoice for October 2026."],
         expect=["Total due MWK 193,800.00 by 14/11/2026, into the LSS01 collections account. Three members: Grace Kumwenda 81,600.00, Chikondi Zulu 62,050.00, Mphatso Kamanga 50,150.00. Patrick Mbewe (inactive) isn't listed."]),
    dict(id="2.5", title="Nkhata Bay: arrears statement and statement of contributions", login="po2@",
         steps=["Sign in as po2@. Nkhata Bay Logistics → Statements → Download arrears statement.",
                "Download statement from January 2026 to October 2026."],
         expect=["MWK 260,250.00 overdue, 1 month: September 2026, due 10/10/2026, 28 days overdue on 7 November. It shows \"No interest rate set\".",
                 "October 2026 shows as not due yet (260,250.00 by 10/11/2026).",
                 "The 190,000.00 part-payment notice doesn't reduce the arrears, because it hasn't been confirmed. \"Age of the overdue amount\" appears once.",
                 "Statement of contributions (members pay the fee here): 8 months, January to August 2026. Totals: on schedules 2,082,000.00, credited 2,050,770.00, paid 2,082,000.00, and a note that credited is after MWK 31,230.00 of fees.",
                 "Mercy Chirwa in Credited per member: employee 240,340.00, employer 480,680.00, total 721,020.00."]),
    dict(id="2.6", title="Member enquiry: an active member", login="members@",
         steps=["Enquiries → fund UMB01 → Thoko Mwale (UMB01000001). Open every tab.",
                "Choose Benefit statement. On Statement, Transaction trail, Contributions and Voluntary contributions, choose Print (PDF)."],
         expect=["Balance 6,885,000.00: employee 2,295,000.00, employer 4,590,000.00, contributions up to October 2026.",
                 "The benefit statement and the client statement's closing balance both equal 6,885,000.00.",
                 "Contributions trail: 67,500.00 and 135,000.00 a month. Voluntary trail: total 0.00."]),
    dict(id="2.7", title="Member enquiry: members in other situations", login="members@",
         steps=["Open each member in the table below and print their Benefit statement."],
         table=(["Member", "Situation", "Employee", "Employer", "Total", "Contributions up to"],
                [("UMB01000004 Kondwani Gondwe", "Deferred; left in June 2026", "570,000.00", "1,140,000.00", "1,710,000.00", "June 2026"),
                 ("UMB01000005 Mercy Chirwa", "Employer in arrears; member pays the fee", "931,317.50", "1,862,635.00", "2,793,952.50", "August 2026"),
                 ("LSS01000007 Grace Kumwenda", "Other fund; last month not sent", "792,000.00", "1,900,800.00", "2,692,800.00", "September 2026")],
                [4.6, 4.4, 2.0, 2.1, 2.1, 1.8]),
         expect=["Each screen and benefit statement matches the table."]),
    dict(id="2.8", title="Bulk benefit statements", login="members@",
         steps=["Enquiries → Bulk statements: fund UMB01, employer Chikwawa Tea Estates, as at today. Print statements (PDF). Don't choose Tell members it's ready."],
         expect=["7 pages, one per member, including Kondwani Gondwe (deferred). Thoko Mwale's page totals MWK 6,885,000.00."]),
    dict(id="2.9", title="Arrears report", login="contributions@",
         steps=["Contributions → fund UMB01 → Arrears. Open Nkhata Bay. Then choose fund LSS01."],
         expect=["UMB01: total 260,250.00, all with Nkhata Bay, in the 1–30 days band. Chikwawa Tea has none.",
                 "LSS01: total 0.00."]),
    dict(id="2.10", title="Fund ledger", login="auditor@",
         steps=["Funds → UMB01 → Ledger. Then Funds → LSS01 → Ledger."],
         table=(["UMB01 account", "Sample data only", "Scenario 1 adds", "After scenario 1"], LEDGER, [7.4, 3.3, 3.0, 3.3]),
         expect=["UMB01 matches the table, debits equal credits, and member credits equal the members' balances.",
                 "LSS01: bank 7,022,700.00 and member credits 7,022,700.00. No fee account, because LSS01 has no fees."]),
    dict(id="2.11", title="Audit screen shows who printed what", login="auditor@, then members@",
         steps=["As auditor@ open Audit. Choose the action Statement downloaded. Open one with View.",
                "As members@ paste the address of the Audit page."],
         expect=["The employer and member statements you downloaded earlier are listed with who, when, the IP address and which statement.",
                 "members@ has no Audit menu item and gets \"no access\"."]),
    dict(id="2.12", title="Access limits on statements", login="po@, then po2@",
         steps=["As po@, copy the address of the Chikwawa Tea Statements page. Sign in as po2@ and paste it."],
         expect=["po2@ gets \"not found\" or \"no access\", and no Chikwawa data is shown."]),
]

THOKO = "thoko.mwale@uat.pensionz.dev"
MERCY = "mercy.chirwa@uat.pensionz.dev"
PORTAL_MEMBERS = [
    ("Thoko Mwale", "UMB01000001", "Staff invite", THOKO),
    ("Mercy Chirwa", "UMB01000005", "Registers online: ID number MW830530004X, born 30 May 1983", MERCY),
]

SCENARIO_3 = [
    dict(id="3.1", title="Staff record the members' email addresses", login="members@, then members.checker@",
         steps=["As members@ open Enquiries → fund UMB01 → Thoko Mwale. Choose Invite to portal.",
                f"Open Members → fund UMB01 → Thoko Mwale → Correct details. Go to step 3, Address and contact, and enter the email {THOKO}. Go to Review and submit, then Submit for approval.",
                f"Do the same for Mercy Chirwa with {MERCY}.",
                "As members.checker@ open Approvals → To review and approve both requests."],
         expect=["Before the email is recorded, the invitation is refused with \"Record the member's email address first (Correct details)\".",
                 "After approval, both members' records show the new email."]),
    dict(id="3.2", title="Staff invite Thoko; Thoko signs in", login=f"members@, then {THOKO}",
         steps=["As members@ open Enquiries → fund UMB01 → Thoko Mwale → Invite to portal.",
                "In Mailpit open the invitation to Thoko and follow the link.",
                "Choose the password Blue-Kettle-Runs-42. Set password and sign in.",
                "Enter the 6-digit code from the newest Mailpit email. Sign in."],
         expect=["The screen says Invitation sent to Thoko's email, and the Invite to portal button disappears.",
                 "The password screen names Thoko's email and shows the password rule.",
                 "Thoko lands on My savings, signed in as a Member, with no staff menus."]),
    dict(id="3.3", title="Member sees their savings", login=THOKO,
         steps=["Look at My savings. Then narrow the browser window to phone width and look again."],
         expect=["Total savings MWK 6,885,000.00. Employee account MWK 2,295,000.00. Employer account MWK 4,590,000.00. Contributions credited up to Oct 2026.",
                 "These equal the staff enquiry in test 2.6.",
                 "At phone width everything still fits, with no sideways scrolling of the page."]),
    dict(id="3.4", title="Member's transactions and statements", login=THOKO,
         steps=["Open Transactions.",
                "Open Statements. Choose Open benefit statement (PDF).",
                "Set From to 01/01/2024 and leave To as today. Choose Account statement, Contributions trail and Voluntary contributions in turn."],
         expect=["Transactions: 68 lines, 25 to a page, newest first. The first month shows Contributions Oct 2026: +MWK 135,000.00 (Employer) and +MWK 67,500.00 (Employee).",
                 "Benefit statement: total MWK 6,885,000.00.",
                 "Account statement: 4 pages, balance brought forward 0.00, current balance 6,885,000.00, and 202,500.00 not yet due in the aged analysis.",
                 "Contributions trail: total 6,885,000.00, with 67,500.00 and 135,000.00 a month. Voluntary contributions: total 0.00."]),
    dict(id="3.5", title="Member sees only their own records", login=f"members@, then {THOKO}",
         steps=["As members@ open Enquiries → Mercy Chirwa and copy the long ID at the end of the page address.",
                "As Thoko, open http://localhost:5278/member/ followed by that ID.",
                "As Thoko, open http://localhost:5278/enquiries/ followed by that ID."],
         expect=["The first address shows Membership not found. The second shows You don't have access to this screen.",
                 "Nothing about Mercy appears on either."]),
    dict(id="3.6", title="Member changes contact details; staff check them", login=f"{THOKO}, then members.checker@",
         steps=["As Thoko open My details → Change contact details. Enter mobile +265 888 555 111 and postal address P.O. Box 77, Blantyre. Send for checking.",
                "Open Requests. Then go back to My details.",
                "As members.checker@ open Approvals → To review and approve the request.",
                "As Thoko open Requests and My details."],
         expect=["While waiting: the request shows Being checked, My details says a change is waiting, and the change buttons are hidden.",
                 "After approval: the request shows Done and the new mobile and postal address appear."]),
    dict(id="3.7", title="Member changes bank account: code and approval", login=f"{THOKO}, then members.checker@",
         steps=["As Thoko open My details → Change bank account. Bank National Bank of Malawi, branch Blantyre, account number 1234567890.",
                "Choose Email me a code. Enter 000000 and choose Send for checking.",
                "Enter the code from the newest Mailpit email. Send for checking.",
                "As members.checker@ open Approvals → To review and approve the request.",
                "As Thoko open My details. Open Mailpit."],
         expect=["The wrong code is refused with That code isn't right — 4 tries left, and nothing goes for approval.",
                 "Nothing changes until the checker approves.",
                 "After approval the account shows as Thoko Mwale •••• 7890; the full number isn't shown.",
                 "Mailpit has an email telling Thoko the bank account was changed, and to contact the administrator if Thoko didn't ask for it."]),
    dict(id="3.8", title="Member changes beneficiaries", login=f"{THOKO}, then members.checker@",
         steps=["As Thoko open Beneficiaries and check the current nomination.",
                "Change nomination. Set both shares to 50. Submit for approval.",
                "As members.checker@ open Approvals → To review and approve the request.",
                "As Thoko open Beneficiaries."],
         expect=["Before: John Mwale, spouse, 60.00%; Tamara Mwale, child, guardian Thoko Mwale, 40.00%.",
                 "While waiting, the page says the new nomination is waiting to be checked, and the old shares stay in place.",
                 "After approval: both at 50.00%, nomination signed today."]),
    dict(id="3.9", title="Member starts a KYC update", login=THOKO,
         steps=["Open My details → Update my KYC. Look through the steps, then leave.",
                "Go back to My details."],
         expect=["A KYC form with 8 steps opens, with a KYC reference, marked Not sent yet.",
                 "My details now offers Continue with that KYC reference instead of Update my KYC."]),
    dict(id="3.10", title="Member registers themselves", login="(not signed in)",
         steps=["Sign out. On the sign-in page choose Register with your member number.",
                "Enter member number UMB01000005, ID number MW830530004X and date of birth 31/05/1983 (one day out). Continue. Note the message and check Mailpit.",
                "Back to sign in, then register again with date of birth 30/05/1983. Continue.",
                "Enter code 000000 with the password Blue-Kettle-Runs-42. Create my login.",
                "Enter the code from the newest Mailpit email to Mercy. Create my login."],
         expect=["Both attempts show the same message, so the screen never reveals who is a member. Mailpit has a code only after the correct details.",
                 "The wrong code is refused with That code isn't right — 4 tries left.",
                 "Mercy lands on My savings: total MWK 2,793,952.50, employee MWK 931,317.50, employer MWK 1,862,635.00, contributions up to Aug 2026, Nkhata Bay Logistics."]),
]


def tests(D, items):
    for t in items:
        D.h(f"Test {t['id']}  {t['title']}", 3)
        D.rich([("Login: ", True), (t["login"], False)], after=3, keep=True)
        D.p("Steps", bold=True, after=1, keep=True)
        for i, text in enumerate(t["steps"], 1):
            D.step(i, text)
        if t.get("table"):
            header, rows, widths = t["table"]
            D.table(header, rows, widths, font_size=8.5)
        D.p("Pass if", bold=True, after=1, keep=True)
        for text in t["expect"]:
            D.bullet(text, keep=True)
        D.result_box(t["id"])


def build(path):
    D = B.Doc()
    footer = D.d.sections[0].footer.paragraphs[0]
    footer.runs[0].text = f"Pensionz — UAT main journey and reports · version {VERSION} · page "

    D.p("Pensionz", bold=True, size=14, color=B.TEAL, after=2)
    D.d.add_paragraph("UAT: main journey and reports", style="Title")
    D.table(None, [("Version", f"{VERSION}, {date.today():%d %B %Y}"),
                   ("Scenario 1", f"A new principal officer takes an employer from invitation to printed statements ({len(SCENARIO_1)} tests)"),
                   ("Scenario 2", f"Statements and reports on the sample data already in the system ({len(SCENARIO_2)} tests)"),
                   ("Scenario 3", f"Sample members use the member portal ({len(SCENARIO_3)} tests)"),
                   ("Results", "In the boxes in this guide, or in Pensionz-UAT-Main-Journey-Tracker.xlsx")], [3.5, 13.5])
    D.p("All people, employers, funds and documents here and in the test system are invented.", italic=True, size=9)

    D.h("Before you start", 1)
    D.table(["What", "Where"], [("Pensionz", "http://localhost:5278"), ("Mailpit (emails and codes)", "http://localhost:8026"),
                                ("Upload documents", "docs/uat/sample-files in the project folder")], [5.0, 12.0], shade_first_col=True)
    for text in ("Password for every sample login: Pensionz2026. Sample logins end in @pensionz.dev.",
                 "Use two windows, one normal and one private, because most changes need a second person to approve them.",
                 "Principal officers and members get a 6-digit code at every sign-in and before sending contributions, a payment notice or a bank change. Open the newest Mailpit email to that address. A code works once, for 10 minutes.",
                 "One login can ask for 5 codes in 15 minutes. If you see You have asked for too many codes, wait 15 minutes. That is the security limit working, not a defect.",
                 "A test passes only if every \"Pass if\" point is true. If something fails, note it in the Remarks box and carry on if you can.",
                 "The scenarios are independent and can be run in any order. Test 1.12 uses the ledger table in test 2.10. Scenario 3 runs once: it changes Thoko's contact details, bank account and nomination, but no figures in this guide."):
        D.bullet(text)
    D.p("Logins", bold=True, after=2, keep=True)
    D.table(["Login", "Used for"], LOGINS, [6.8, 10.2], font_size=8.5)
    D.p("Dates in the figures", bold=True, after=2, keep=True)
    D.p("The figures assume testing in November 2026, on data loaded on 7 November 2026, with October 2026 as last month. Overdue amounts move with the calendar:", keep=True)
    D.bullet("After 9 November, Nkhata Bay's September arrears move to the 31–60 days band.", keep=True)
    D.bullet("After 10 November, Nkhata Bay's October contributions also become overdue, taking its arrears to 520,500.00.", keep=True)
    D.bullet("After 14 November, Lakeshore Sugar's October contributions of 193,800.00 become overdue.")
    D.p("Dates on the sample statements", bold=True, after=2, keep=True)
    D.p("All sample contributions were posted on the day the data was loaded, so the client statement and transaction trail date every line 07/11/2026, "
        "whichever month it is for, and open with a balance of 0.00. This comes from how the sample was loaded. It isn't a defect.")

    D.h("Fixed before this version", 1)
    D.p("Found while preparing this guide and fixed on 7 November 2026. The tests below also serve as their re-test.", keep=True)
    D.table(["ID", "Tests", "What changed"], FIXED_DEFECTS, [1.6, 2.0, 13.4], font_size=8.5)

    D.page_break()
    D.h("Scenario 1: new principal officer to printed statements", 1)
    D.box("User story", "As a principal officer, I want to be invited, add my employer to a fund, complete our KYC and send our contributions, and as the pension "
                        "administrator I want to authorise and confirm each step, so that members are credited and both of us can print correct statements.")
    D.p("Test data", bold=True, after=2, keep=True)
    D.p("The employer joins the existing fund UMB01. At test 1.8 scheme setup gives Kapiri its own charges, each a % of monthly salary and paid by the "
        "employer on top of the contributions: GLA 1.2% (to the insurer), brokerage 0.3% (to the broker) and admin 1.5% (to the administrator). Kapiri's admin "
        "replaces the fund's 1.5% member-paid administration fee, so members are credited their full contributions. Funds themselves are set up by staff, so "
        "the officer chooses from the funds they were invited to. Members are added at test 1.7, because a schedule needs members.", keep=True)
    D.table(["Member", "Details", "National ID", "Emp. no.", "Salary", "Email"], MEMBERS, [2.7, 2.5, 2.2, 1.3, 1.6, 6.7], font_size=8)
    D.p("Known answers for October 2026", bold=True, after=2, keep=True)
    D.table(["Member", "EE / ER", "GLA / brokerage / admin", "Employer pays", "Credited: employee", "Credited: employer", "Credited: total"], ANSWERS,
            [2.6, 2.9, 3.6, 2.0, 2.0, 2.0, 1.9], font_size=8)
    tests(D, SCENARIO_1)

    D.page_break()
    D.h("Scenario 2: statements and reports on the existing data", 1)
    D.box("User story", "As an officer, administrator or auditor, I want to view and print statements and reports on what is already in the system, so that I can rely on them without having to enter anything.")
    D.p("Nothing in this scenario changes money or member records. No bonus has been declared on the sample data, so every bonus line is 0.00.")
    tests(D, SCENARIO_2)

    D.page_break()
    D.h("Scenario 3: the member portal", 1)
    D.box("User story", "As a member, I want to see my savings and statements online and ask for changes to my details, and as the pension administrator I want to check those changes, so that members are informed and their records stay correct.")
    D.p("Sample members have no email address, so staff add one first. Thoko has the longest history and is invited by staff. Mercy registers online.", keep=True)
    D.table(["Member", "Member no.", "How they get a login", "Email"], PORTAL_MEMBERS, [2.8, 2.5, 6.0, 5.7], font_size=8.5)
    D.p("Not built yet, so not part of this test: submitting and tracking claims (Phase 8), life certificates for pensioners, and benefit projections.", keep=True)
    tests(D, SCENARIO_3)

    D.h("Result", 1)
    D.table(None, [("Scenario 1", "Passed        of " + str(len(SCENARIO_1))), ("Scenario 2", "Passed        of " + str(len(SCENARIO_2))),
                   ("Scenario 3", "Passed        of " + str(len(SCENARIO_3))),
                   ("Problems to fix", "\n\n\n"), ("Decision", "☐ Accepted    ☐ Accepted with the conditions above    ☐ Not accepted")], [4.5, 12.5], shade_first_col=True)
    D.table(["Name", "Role", "Signature", "Date"], [("", "Tester", "", ""), ("", "Business owner", "", "")], [5.0, 4.0, 5.0, 3.0])
    D.d.save(path)


if __name__ == "__main__":
    out = B.UAT / "Pensionz-UAT-Main-Journey.docx"
    build(out)
    print("built", out)
