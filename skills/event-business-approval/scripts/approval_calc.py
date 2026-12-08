#!/usr/bin/env python3
"""Derived numbers and consistency checks for an event business approval pack.

Pure standard library so it runs anywhere. All money is in whole rupiah (int).

Subcommands:
  venue      venue cost per discount scenario
  injection  working capital split by P&L sharing
  pnl        profit per revenue scenario and BEP
  check      validate a numbers.json file (see SCHEMA below)

numbers.json SCHEMA (keys used by `check`):
{
  "leased_space_total": 1500000000,
  "revenue_total": 2000000000,
  "agency_fee_rate": 0.05,                       # optional, default 0.05
  "expense": [
    {"category": "A", "name": "Venue", "amount": 591200000,
     "lines": [{"description": "Showdays", "qty": 1, "freq": 3,
                "price": 160000000, "subtotal": 480000000}]}
  ],
  "expense_total": 1500000000,
  "share": {"organizer": 0.6, "partner": 0.4},
  "pnl_sharing": {"organizer": 333600000, "partner": 222400000},
  "cashflow": {
    "months": ["2027-01", "2027-02"],
    "cash_in": [100, 200], "cash_out": [150, 100], "injection": [50, 0]
  }
}
"""

import argparse
import json
import sys

DEFAULT_DISCOUNTS = {"optimist": 0.60, "moderate": 0.65, "pesimist": 0.70}
DEFAULT_REVENUE_SCENARIOS = {"optimist": 1.00, "moderate": 0.75, "pesimist": 0.50}


def rupiah(value):
    """Format an int as Indonesian rupiah: Rp 2.000.000.000 (negatives in parentheses)."""
    text = f"{abs(int(round(value))):,}".replace(",", ".")
    return f"(Rp {text})" if value < 0 else f"Rp {text}"


def agency_fee(leased_space_total, rate=0.05):
    return int(round(leased_space_total * rate))


def venue_scenarios(publish_rate, show_days, loading_days=1, halls=1,
                    discounts=None, loading_rate=0.50):
    """Venue cost per scenario. Discount applies to the publish rate; loading
    is charged at loading_rate of the discounted daily rate; dismantle is free."""
    discounts = discounts or DEFAULT_DISCOUNTS
    result = {}
    for name, disc in discounts.items():
        daily = int(round(publish_rate * (1 - disc)))
        loading = int(round(daily * loading_rate)) * loading_days * halls
        show = daily * show_days * halls
        result[name] = {"discount": disc, "daily_rate": daily,
                        "loading": loading, "showdays": show,
                        "dismantle": 0, "total": loading + show}
    return result


def split_amount(amount, share):
    """Split amount by ratio; rounding residue goes to the first party so the
    parts always sum exactly to amount."""
    parties = list(share.items())
    parts = {name: int(round(amount * ratio)) for name, ratio in parties}
    parts[parties[0][0]] += amount - sum(parts.values())
    return parts


def injection_split(total_cost, share, rate=0.20):
    """Working capital = rate x total cost, split by the P&L sharing ratio."""
    total = int(round(total_cost * rate))
    return {"total": total, **split_amount(total, share)}


def pnl_scenarios(revenue_total, expense_total, share, scenarios=None):
    scenarios = scenarios or DEFAULT_REVENUE_SCENARIOS
    out = {}
    for name, pct in scenarios.items():
        revenue = int(round(revenue_total * pct))
        profit = revenue - expense_total
        split = split_amount(profit, share)
        out[name] = {"revenue_pct": pct, "revenue": revenue,
                     "profit": profit, "sharing": split}
    return out


def bep_revenue_pct(revenue_total, expense_total):
    """Share of full revenue needed to break even (1.0 = 100%)."""
    if revenue_total <= 0:
        return None
    return expense_total / revenue_total


def cashflow_percentages(amounts):
    """Monthly % of a line's total; the last month is 1 - sum(others) so the
    line always sums to exactly 100%."""
    total = sum(amounts)
    if total == 0:
        return [0.0 for _ in amounts]
    pcts = [round(a / total, 4) for a in amounts[:-1]]
    pcts.append(round(1 - sum(pcts), 4))
    return pcts


def cashflow_balances(cash_in, cash_out, injection):
    """Running CF balance + injection per month."""
    balance, rows = 0, []
    for cin, cout, inj in zip(cash_in, cash_out, injection):
        balance += cin - cout + inj
        rows.append(balance)
    return rows


def fit_line(total, qty, freq):
    """Unit price so that qty x freq x price equals the plan total, or None
    when it does not divide evenly (then adjust qty or freq instead)."""
    units = qty * freq
    if units <= 0 or total % units:
        return None
    return total // units


def check(numbers, tolerance=1):
    """Return a list of human-readable failures; empty list means pass."""
    errors = []
    expense = numbers.get("expense", [])
    for cat in expense:
        lines_sum = 0
        for line in cat.get("lines", []):
            expected = line["qty"] * line["freq"] * line["price"]
            if abs(expected - line["subtotal"]) > tolerance:
                errors.append(
                    f"{cat['category']} '{line['description']}': qty x freq x price = "
                    f"{rupiah(expected)} but subtotal = {rupiah(line['subtotal'])}")
            lines_sum += line["subtotal"]
        if cat.get("lines") and abs(lines_sum - cat["amount"]) > tolerance:
            errors.append(f"Category {cat['category']}: lines sum {rupiah(lines_sum)} "
                          f"!= amount {rupiah(cat['amount'])}")
    if "expense_total" in numbers:
        cat_sum = sum(c["amount"] for c in expense)
        if abs(cat_sum - numbers["expense_total"]) > tolerance:
            errors.append(f"Expense categories sum {rupiah(cat_sum)} != expense_total "
                          f"{rupiah(numbers['expense_total'])}")

    if "leased_space_total" in numbers:
        rate = numbers.get("agency_fee_rate", 0.05)
        want = agency_fee(numbers["leased_space_total"], rate)
        fee_lines = [line for cat in expense for line in cat.get("lines", [])
                     if "agency fee" in line["description"].lower()]
        if want > 0 and not fee_lines:
            errors.append(f"Agency fee line missing: expected {rate:.0%} x leased space "
                          f"= {rupiah(want)}")
        for line in fee_lines:
            if abs(line["subtotal"] - want) > tolerance:
                errors.append(f"Agency fee {rupiah(line['subtotal'])} != {rate:.0%} x "
                              f"leased space = {rupiah(want)}")

    if {"revenue_total", "expense_total", "pnl_sharing"} <= numbers.keys():
        profit = numbers["revenue_total"] - numbers["expense_total"]
        shared = sum(numbers["pnl_sharing"].values())
        if abs(shared - profit) > tolerance * len(numbers["pnl_sharing"]):
            errors.append(f"P&L sharing sums to {rupiah(shared)} but profit is {rupiah(profit)}")

    share = numbers.get("share")
    if share and abs(sum(share.values()) - 1) > 1e-9:
        errors.append(f"P&L sharing ratios sum to {sum(share.values())}, expected 1")

    cf = numbers.get("cashflow")
    if cf:
        months = cf["months"]
        lengths_ok = True
        for key in ("cash_in", "cash_out", "injection"):
            if len(cf.get(key, [])) != len(months):
                lengths_ok = False
                errors.append(f"Cashflow '{key}' has {len(cf.get(key, []))} months, "
                              f"expected {len(months)}")
        if lengths_ok:
            balances = cashflow_balances(cf["cash_in"], cf["cash_out"], cf["injection"])
            for month, bal in zip(months, balances):
                if bal < 0:
                    errors.append(f"Cashflow negative in {month}: CF balance + injection "
                                  f"= {rupiah(bal)}")
    return errors


def _parse_share(text):
    parts = [float(p) for p in text.split(":")]
    total = sum(parts)
    names = ["organizer", "partner"] + [f"party_{i}" for i in range(3, len(parts) + 1)]
    return {names[i]: parts[i] / total for i in range(len(parts))}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("venue")
    v.add_argument("--rate", type=int, required=True, help="publish rate per hall per day")
    v.add_argument("--show-days", type=int, required=True)
    v.add_argument("--loading-days", type=int, default=1)
    v.add_argument("--halls", type=int, default=1)

    i = sub.add_parser("injection")
    i.add_argument("--total-cost", type=int, required=True)
    i.add_argument("--share", default="50:50", help="organizer:partner, e.g. 60:40")
    i.add_argument("--rate", type=float, default=0.20)

    p = sub.add_parser("pnl")
    p.add_argument("--revenue", type=int, required=True)
    p.add_argument("--expense", type=int, required=True)
    p.add_argument("--share", default="50:50")

    c = sub.add_parser("check")
    c.add_argument("numbers_json")

    args = parser.parse_args(argv)
    if args.cmd == "venue":
        out = venue_scenarios(args.rate, args.show_days, args.loading_days, args.halls)
    elif args.cmd == "injection":
        out = injection_split(args.total_cost, _parse_share(args.share), args.rate)
    elif args.cmd == "pnl":
        out = {"scenarios": pnl_scenarios(args.revenue, args.expense, _parse_share(args.share)),
               "bep_revenue_pct": bep_revenue_pct(args.revenue, args.expense)}
    else:
        with open(args.numbers_json, encoding="utf-8") as fh:
            errors = check(json.load(fh))
        if errors:
            print("FAIL")
            for err in errors:
                print(f"- {err}")
            return 1
        print("PASS")
        return 0
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
