"""Regressions for the event approval calculator and PDF builder."""

import importlib.util
import re
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/event-business-approval/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


calc = load("approval_calc")


def test_venue_optimist_matches_reference_layout():
    # Publish rate 400 jt, disc 60% -> 160 jt/day; loading 50% -> 80 jt.
    out = calc.venue_scenarios(400_000_000, show_days=3, loading_days=1)
    assert out["optimist"]["daily_rate"] == 160_000_000
    assert out["optimist"]["loading"] == 80_000_000
    assert out["optimist"]["showdays"] == 480_000_000
    assert out["optimist"]["dismantle"] == 0
    assert out["pesimist"]["daily_rate"] < out["moderate"]["daily_rate"] < out["optimist"]["daily_rate"]


def test_agency_fee_is_five_percent_of_leased_space():
    assert calc.agency_fee(1_500_000_000) == 75_000_000


def test_injection_split_sums_exactly():
    out = calc.injection_split(1_000_000_001, {"organizer": 0.6, "partner": 0.4})
    assert out["total"] == 200_000_000
    assert out["organizer"] + out["partner"] == out["total"]


def test_pnl_scenarios_and_bep():
    out = calc.pnl_scenarios(2_000, 1_200, {"organizer": 0.5, "partner": 0.5})
    assert out["optimist"]["profit"] == 800
    assert out["pesimist"]["profit"] == -200
    assert calc.bep_revenue_pct(2_000, 1_200) == pytest.approx(0.6)


def test_pnl_sharing_distributes_all_profit():
    share = {"organizer": 1 / 3, "partner": 1 / 3, "party_3": 1 / 3}
    for name, row in calc.pnl_scenarios(1_000, 0, share).items():
        assert sum(row["sharing"].values()) == row["profit"], name


def test_cashflow_percentages_last_month_is_remainder():
    pcts = calc.cashflow_percentages([1, 1, 1])
    assert sum(pcts) == pytest.approx(1.0)
    assert pcts[-1] == pytest.approx(1 - pcts[0] - pcts[1])


def test_fit_line():
    assert calc.fit_line(480_000_000, 1, 3) == 160_000_000
    assert calc.fit_line(100, 1, 3) is None


def test_rupiah_format():
    assert calc.rupiah(2_000_000_000) == "Rp 2.000.000.000"
    assert calc.rupiah(-5_000) == "(Rp 5.000)"


def valid_numbers():
    return {
        "leased_space_total": 200_000_000,
        "revenue_total": 300_000_000,
        "expense": [
            {"category": "A", "name": "Venue", "amount": 150_000_000,
             "lines": [{"description": "Showdays", "qty": 1, "freq": 3,
                        "price": 50_000_000, "subtotal": 150_000_000}]},
            {"category": "B", "name": "Sales", "amount": 10_000_000,
             "lines": [{"description": "Agency Fee Exhibitor & Sponsor", "qty": 1,
                        "freq": 1, "price": 10_000_000, "subtotal": 10_000_000}]},
        ],
        "expense_total": 160_000_000,
        "share": {"organizer": 0.6, "partner": 0.4},
        "pnl_sharing": {"organizer": 84_000_000, "partner": 56_000_000},
        "cashflow": {"months": ["Jan", "Feb"], "cash_in": [0, 300],
                     "cash_out": [100, 60], "injection": [100, 0]},
    }


def test_check_passes_on_consistent_pack():
    assert calc.check(valid_numbers()) == []


def test_check_reports_each_inconsistency():
    numbers = valid_numbers()
    numbers["expense"][0]["lines"][0]["subtotal"] = 140_000_000
    numbers["expense"][1]["lines"][0]["subtotal"] = 9_000_000
    numbers["pnl_sharing"]["partner"] = 1
    numbers["cashflow"]["injection"] = [0, 0]
    errors = "\n".join(calc.check(numbers))
    assert "qty x freq x price" in errors
    assert "Agency fee" in errors
    assert "P&L sharing" in errors
    assert "Cashflow negative in Jan" in errors


def test_check_rejects_expense_total_without_categories():
    numbers = valid_numbers()
    numbers["expense"] = []
    numbers.pop("leased_space_total")
    assert any("Expense categories sum" in e for e in calc.check(numbers))


def test_check_rejects_missing_agency_fee_line():
    numbers = valid_numbers()
    numbers["expense"].pop()
    numbers["expense_total"] = 150_000_000
    numbers["pnl_sharing"] = {"organizer": 90_000_000, "partner": 60_000_000}
    assert any("Agency fee line missing" in e for e in calc.check(numbers))


def test_cli_check_exit_codes(tmp_path):
    import json
    good = tmp_path / "good.json"
    good.write_text(json.dumps(valid_numbers()))
    assert calc.main(["check", str(good)]) == 0
    bad_numbers = valid_numbers()
    bad_numbers["expense_total"] = 1
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(bad_numbers))
    assert calc.main(["check", str(bad)]) == 1


def test_pdf_builder_one_page_per_section(tmp_path):
    pytest.importorskip("reportlab")
    openpyxl = pytest.importorskip("openpyxl")
    pdf = load("make_approval_pdf")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Approval - Expense"
    ws.append(["", "", "", "EXPENSE - DEMO"])
    ws.append(["", "Event", ": Demo Fest"])
    ws.append(["", "NO", "DESCRIPTION", "AMOUNT", "%"])
    ws.append(["", "A", "Venue", 100, 1])
    ws.append(["", "Total Expense", "", 100, 1])
    rev = wb.create_sheet("Approval - Revenue")
    rev.append(["", "Event", ": Demo Fest"])
    rev.append(["", "ZONATION", "QTY", "AMOUNT"])
    rev.append(["", "Booth <b>VIP & Co", 1, 200])
    src = tmp_path / "demo.xlsx"
    wb.save(src)

    info, rows = pdf.read_sheet(wb["Approval - Expense"])
    assert info["Event"] == "Demo Fest"
    assert [pdf.row_kind(r) for r in rows] == ["header", "category", "total"]
    assert rows[1][-1] == "100.0%"

    out = tmp_path / "out.pdf"
    config = {"signatories": [{"role": "Approved By,", "name": f"P{i}", "title": "T"}
                              for i in range(7)]}
    missing = pdf.build(str(src), str(out), config)
    assert "Approval - PNL" in missing
    data = out.read_bytes()
    assert data.startswith(b"%PDF")
    assert len(re.findall(rb"/Type\s*/Page(?!s)", data)) == 2


def test_pdf_builder_requires_seven_signatories(tmp_path):
    pytest.importorskip("reportlab")
    pytest.importorskip("yaml")
    openpyxl = pytest.importorskip("openpyxl")
    pdf = load("make_approval_pdf")
    wb = openpyxl.Workbook()
    wb.active.title = "Approval - Revenue"
    wb.active.append(["", "ZONATION", "AMOUNT"])
    src = tmp_path / "demo.xlsx"
    wb.save(src)
    out = tmp_path / "out.pdf"
    with pytest.raises(SystemExit):
        pdf.main([str(src), str(out)])  # --config is required
    cfg = tmp_path / "cfg.yaml"
    cfg.write_text("signatories:\n" + "".join(
        f"  - {{role: R, name: N{i}, title: T}}\n" for i in range(6)))
    assert pdf.main([str(src), str(out), "--config", str(cfg)]) == 2
    assert not out.exists()


def approval_sheet(openpyxl, extra_rows=()):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Approval - Expense"
    ws.append(["#REF!"])  # =IMAGE() logo as Google exports it
    ws.append(["Event", ": Demo Fest"])
    ws.append(["NO", "DESCRIPTION", "QTY", "AMOUNT", "%"])
    ws.append(["A", "Venue", None, 5000, 1])
    ws.append([1, "Loading", 1, 5000, None])
    ws.append([2, "Half day", 0.5, 0, None])
    for row in extra_rows:
        ws.append(row)
    ws.append(["Prepared By,", "Approved By,"])
    ws.append(["Name One", "Name Two"])
    return wb, ws


def test_read_sheet_keeps_quantity_one_and_drops_logo_and_signatures():
    pytest.importorskip("reportlab")
    openpyxl = pytest.importorskip("openpyxl")
    pdf = load("make_approval_pdf")
    _, ws = approval_sheet(openpyxl)
    info, rows = pdf.read_sheet(ws)
    assert info == {"Event": "Demo Fest"}
    assert rows == [["NO", "DESCRIPTION", "QTY", "AMOUNT", "%"],
                    ["A", "Venue", "", "5,000", "100.0%"],
                    ["1", "Loading", "1", "5,000", ""],
                    ["2", "Half day", "0.5", "-", ""]]


def test_percent_comes_from_number_format():
    pytest.importorskip("reportlab")
    openpyxl = pytest.importorskip("openpyxl")
    pdf = load("make_approval_pdf")
    ws = openpyxl.Workbook().active
    ws.append(["Venue Discount", 0.6, 1])
    ws["B1"].number_format = "0.0%"
    assert pdf.read_sheet(ws)[1] == [["Venue Discount", "60.0%", "1"]]


def test_formula_error_in_table_stops_the_pdf(tmp_path):
    pytest.importorskip("reportlab")
    pytest.importorskip("yaml")
    openpyxl = pytest.importorskip("openpyxl")
    pdf = load("make_approval_pdf")
    wb, _ = approval_sheet(openpyxl, [[3, "Broken", 1, "#REF!", None]])
    src, out, cfg = tmp_path / "in.xlsx", tmp_path / "out.pdf", tmp_path / "cfg.yaml"
    wb.save(src)
    cfg.write_text("signatories:\n" + "".join(
        f"  - {{role: R, name: N{i}, title: T}}\n" for i in range(7)))
    assert pdf.main([str(src), str(out), "--config", str(cfg)]) == 2
    assert not out.exists()


def test_numbers_never_wrap_in_wide_tables():
    pytest.importorskip("reportlab")
    pdf = load("make_approval_pdf")
    rows = [["Cash In Plan"] + ["Plan", "%"] * 9,
            ["Leased Space Exhibitor"] + ["1,150,000,000", "100.0%"] * 9]
    kinds = [pdf.row_kind(r) for r in rows]
    size = next(s for s in pdf.FONT_SIZES if pdf.column_widths(rows, kinds, s, 770))
    widths = pdf.column_widths(rows, kinds, size, 770)
    assert sum(widths) <= 770.01
    assert widths[1] >= pdf.stringWidth("1,150,000,000", "Helvetica", size) + 2 * pdf.CELL_PAD


def test_fmt_ignores_floating_point_noise():
    pytest.importorskip("reportlab")
    pdf = load("make_approval_pdf")
    assert [pdf.fmt(v) for v in (100.001, 99.999, 0.001, 0.5, 2.25, -0.5)] == [
        "100", "100", "-", "0.5", "2.25", "(0.5)"]
