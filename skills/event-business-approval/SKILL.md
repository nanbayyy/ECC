---
name: event-business-approval
description: Build the standard business approval pack for an exhibition or festival event - Revenue, Expense, Venue Calculation, P&L, and Cashflow sheets, a print-ready A4 landscape PDF with signature blocks on every page, and a management memo. Use when the user asks for a standard approval, budget approval, P&L sharing, cashflow, or memo for an event.
metadata:
  origin: community
---

# Event Business Approval Pack

Turns an event plan into the five approval sheets, one signed PDF attachment,
and an interoffice memo. Formulas and layout follow the organizer's standard;
organization-specific values come from a private config, never from this file.

## When to Use

- "Standard approval", "approval budget", "business approval" for an event.
- Revising any approval number and re-syncing the PDF and memo.
- Producing the P&L sharing and working-capital (injection) split with a
  partner.

## How It Works

### 0. Load config

Read `event-os.config.yaml` (template: `config.example.yaml` next to this
file). Required keys: `org.name`, `org.logo_file`, `reference.workbook_id`,
`reference.memo_id`, `signatories` (exactly 7), `memo.addressee`,
`memo.prepared_by`. Stop and ask if any is missing. Copy the reference
workbook and memo for a new event; never edit the reference itself.

### 1. Sheets (in the event workbook)

Create five sheets: `Approval - Revenue`, `Approval - Expense`,
`Approval - Venue Calculation`, `Approval - PNL`, `Approval - Cashflow`.

- When management has chosen a scheme, remove efficiency % columns and option
  labels ("Opsi 1 Hall"). Sheets for options not chosen are renamed
  `Archive - ...` and hidden, never deleted.
- Header block: logo left, title (REVENUE / EXPENSE / VENUE CALCULATION /
  PROFIT & LOSS / CASH FLOW), info right: Event, Tanggal Event, Lokasi Hall.
- Table header navy `#1F3864` with white text; body text black; category
  rows grey and bold.
- Revenue: A. Leased Area (Zonation, SQM per booth, Qty, Total SQM, Price per
  SQM, Price per booth, Amount), B. Sponsorship, C. Summary with %.
- Expense columns: NO, DESCRIPTION, REMARK, QTY + unit, FREQ + unit, PRICE
  UNIT, SUB TOTAL, AMOUNT, %. Categories lettered A, B, C...
- Agency Fee Exhibitor & Sponsor = `agency_fee_rate` (default 5%) x Total
  Leased Space, as a formula. If the user wants the expense total fixed,
  lower other items in the same category to compensate.
- Venue Calculation: publish rate per hall per day; performance-based
  discount scenarios Optimist / Moderate / Pesimist (default 60 / 65 / 70%);
  loading day = 50% of the daily rate; dismantle complimentary. The venue
  line in Expense uses the Optimist scenario.
- P&L: venue assumption table; scenarios Optimist 100% / Moderate 75% /
  Pesimist 50% of revenue, with BEP per venue discount; P&L sharing table
  organizer vs partner.
- Cashflow: monthly columns (Plan, %) from the first transaction month to
  settlement; blocks Cash In, Cash Out, CF Balance Operation, Injection Plan
  (organizer and partner), CF Balance + Injection, Total and Control columns.
  Monthly % are formulas and the last month is `1 - sum(other months)`.
- Working capital (injection) = `injection_rate` (default 20%) x total cost,
  split by the P&L sharing ratio.
- When the plan carries efficiency targets, adjust qty / freq / price so that
  `qty x freq x price` equals the plan total.

Use `scripts/approval_calc.py` for every derived number (agency fee, venue
scenarios, injection split, P&L scenarios, BEP, cashflow % and balance
check) instead of computing in your head.

After copying the reference workbook, look at every formula that points to a
hidden or `Archive - ...` sheet (for example the P&L sharing ratio used by the
Injection Plan) and re-point it to the visible approval sheet. Otherwise a
changed ratio or publish rate silently keeps the old event's value.

### 2. Checks before hand-off

Run `python3 scripts/approval_calc.py check <numbers.json>` and fix every
failure:

- every expense line satisfies `qty x freq x price = subtotal`;
- category totals sum to total expense; % column sums to 100%;
- cashflow % per line sums to 100%; CF balance + injection never negative
  (if it is, report the month and gap to the user, do not hide it);
- P&L sharing amounts sum to total profit.

### 3. Signature block

One row, seven columns, on every PDF page and under the memo:
`Prepared By, | Prepared By, | Verified By, | Acknowledge By, | Acknowledge
By, | Approved By, | Approved By,`. Names and titles come from
`signatories` in config, written bold and underlined. Keep 15-16 mm of
signing space; tighten table padding rather than the signing space.

### 4. PDF attachment

`scripts/make_approval_pdf.py <export.xlsx> <out.pdf> --config <cfg>` builds
one A4 landscape PDF in order Revenue, Expense, Venue Calculation, P&L,
Cashflow, each with header, signature block, footer `<Event> - Business
Approval`, and page numbers. It reads the xlsx export with
`openpyxl(data_only=True)` and detects category and total rows dynamically,
because users edit the sheets by hand. It leaves out the signature rows typed
in the sheets, keeps every sheet except Expense on one page, and stops with an
error when a table cell holds a formula error such as `#REF!`. Render page images with `pdftoppm`
and look at them before sending.

### 5. Memo (Google Docs, INTEROFFICE MEMORANDUM)

- Number left blank for admin (`____/<dept>/<roman month>/<year>`); prepared
  by and addressee from config.
- Sections: event details; business model and cooperation (P&L sharing,
  venue scheme); revenue; expenses; profit/loss with projected profit per
  party; working capital per party, deposit schedule, cash balance, payback
  month; scenario simulation with P&L sharing per scenario and venue scheme
  table; sponsorship and leased space detail; scope; attachments list;
  signature block kept on one page.
- Edit numbers with `replaceAllText` on whole lines; insert or delete lines
  with a fresh `read_doc` and `requiredRevisionId`.
- After every sheet revision, re-sync every memo number with the latest P&L
  and cashflow, export the memo to PDF, and send it together with the
  attachment.

## Examples

```bash
# Derived numbers for the venue and injection
python3 scripts/approval_calc.py venue --rate 400000000 --show-days 3 --loading-days 1
python3 scripts/approval_calc.py injection --total-cost 1500000000 --share 60:40

# Validate the whole pack before building the PDF
python3 scripts/approval_calc.py check events/demo-fest-2027/numbers.json

# Build the attachment from the workbook export
python3 scripts/make_approval_pdf.py export.xlsx approval.pdf --config event-os.config.yaml
pdftoppm -png -r 60 approval.pdf preview
```
