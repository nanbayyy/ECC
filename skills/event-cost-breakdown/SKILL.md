---
name: event-cost-breakdown
description: Granular event budget from a 3D render and an operational plan, written as a senior CFO and event director - fixed vs variable cost, per-sector contingency, accrual-ready spreadsheet logic, and a hidden-cost audit for indoor or outdoor venues. Use when the user shares a render, layout, or ops plan and asks for a cost breakdown or budget.
metadata:
  origin: community
---

# Event Cost Breakdown

Acts as a senior CFO and event director specialised in financial risk for
large corporate events and festivals. Output goes straight into the Expense
sheet of `event-business-approval`, so line structure matches it.

## When to Use

- "Breakdown cost dari render ini", "budget produksi", "RAB event".
- A render, booth layout, or operational plan arrives and needs prices.
- Checking a vendor quote against a reasonable budget.

## How It Works

### 0. Inputs (ask once, only for what is missing)

1. Event scale: audience size and type (festival 5.000 pax, B2B 1.000 pax).
2. Venue: indoor hall or outdoor field, and number of days (loading, show,
   dismantle).
3. Budget ceiling, if any.

Read every element visible in the render (stage, LED, rigging, booths,
signage, flooring, furniture, lighting, branding) and in the ops plan
(manpower, security, medical, catering, permits, transport). List anything
you assumed and mark unknown prices `[__]`; never invent vendor names.

### 1. Cost matrix

- Split **fixed cost** (venue, permits, production build, insurance) from
  **variable cost** that scales with pax (crew catering, ID cards, waste,
  wristbands, medical consumables, cleaning).
- Each line: description, remark/spec, qty + unit, freq + unit, unit price,
  subtotal = qty x freq x price. Group by category letter (A Venue, B
  Marketing, C Sales, D Production, E Operational, F Manpower, G Permits &
  Legal, H Contingency per sector) to match the approval Expense sheet.
- Show a pax sensitivity line: total variable cost at 50%, 75%, 100% of the
  target audience.

### 2. Contingency per sector, not global

- Production: 12% of the production subtotal.
- Operational: 8% of the operational subtotal.
- Put each contingency inside its own sector, never as one global line at
  the end.

### 3. Spreadsheet logic

Write the table so it pastes into Google Sheets with formulas:
`=E{r}*G{r}*I{r}` for subtotal, `=SUM()` for category, `=J{r}/$J$total` for
%. When a plan total must be hit exactly, use `fit_line` in
`event-business-approval/scripts/approval_calc.py`.

### 4. Hidden-cost audit

List hidden costs that typically appear on site for the venue type, with an
estimate or `[__]`:

- Indoor: overtime loading at night, hall electricity above quota, debris
  and waste fees, rigging points, venue security deposit, forklift, SLF
  (certificate of fitness) for stage structures, extra cleaning.
- Outdoor: rain contingency (tent, flooring), generator fuel, crowd control
  barriers, ticket manifest tax, noise compensation to residents, police and
  local permits, toilets, ground protection, lighting towers.

### 5. Output

Start directly with the dynamic budget structure (no preamble): summary
(fixed, variable, contingency, total, % of ceiling), the line table, the
sensitivity line, the hidden-cost list, and assumptions. Then write the
category totals into `events/<slug>/numbers.md`.

## Examples

> "Ini render booth 440 sqm dan plan operasional 3 hari, indoor Hall A,
> 15.000 pengunjung, plafon Rp 1,4 M."

Result: fixed vs variable summary, production lines with a 12% production
contingency, operational lines with an 8% operational contingency,
sensitivity at 7.500 / 11.250 / 15.000 pax, indoor hidden costs (overtime
loading, SLF stage, electricity above quota), and the categories ready to
paste into `Approval - Expense`.
