#!/usr/bin/env python3
"""Build the print-ready approval PDF from an .xlsx export of the event workbook.

Usage:
  make_approval_pdf.py EXPORT.xlsx OUT.pdf --config event-os.config.yaml [--logo logo.png]

The config must list exactly 7 signatories; the builder stops otherwise.

Reads sheets "Approval - Revenue", "Approval - Expense", "Approval - Venue
Calculation", "Approval - PNL", "Approval - Cashflow" (missing sheets are
skipped with a warning) with openpyxl data_only=True, so formulas must have
been calculated by Google Sheets before export. Category, header, and total
rows are detected from the cell contents, not fixed row numbers, because the
sheets are edited by hand.

Requires: openpyxl, reportlab, pyyaml (only when --config is given).
"""

import argparse
import os
import re
import sys
from xml.sax.saxutils import escape

from openpyxl import load_workbook
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (BaseDocTemplate, Frame, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Table, TableStyle)

SECTIONS = [
    ("Approval - Revenue", "REVENUE"),
    ("Approval - Expense", "EXPENSE"),
    ("Approval - Venue Calculation", "VENUE CALCULATION"),
    ("Approval - PNL", "PROFIT & LOSS"),
    ("Approval - Cashflow", "CASH FLOW"),
]
INFO_LABELS = ("Event", "Tanggal Event", "Lokasi Hall")
NAVY = colors.HexColor("#1F3864")
GREY = colors.HexColor("#D9D9D9")
PAGE = landscape(A4)
MARGIN = 10 * mm
SIGN_BLOCK_H = 34 * mm  # role row + 16 mm signing space + name + title
HEADER_H = 24 * mm
HEADER_WORDS = {"NO", "DESCRIPTION", "ZONATION", "CATEGORY", "REVENUE", "QTY",
                "AMOUNT", "PLAN", "%", "TOTAL", "CONTROL", "PRICE UNIT", "SUB TOTAL"}

CELL = ParagraphStyle("cell", fontName="Helvetica", fontSize=6.5, leading=7.5)
FONT_SIZES = (6.5, 6, 5.5, 5)  # largest first; build_table picks what fits
CELL_PAD = 2  # left/right padding in points
FLOWING = {"Approval - Expense"}  # may span pages; other sheets shrink to one page
NUMERIC = re.compile(r"-|\(?[\d.,]+%?\)?|-[\d.,]+%")
ERROR_VALUE = re.compile(r"#(REF!|N/A|VALUE!|DIV/0!|NAME\?|NUM!|NULL!|ERROR!)")
SIGN_ROLE = re.compile(r"(prepared|verified|acknowledged?|approved) by,?", re.IGNORECASE)


class SheetError(Exception):
    """The export contains formula errors that must not reach a signed PDF."""


def is_percent(cell):
    return "%" in (cell.number_format or "")


def fmt(value, percent=False):
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        if percent:
            return f"{value:.1%}" if value else "-"
        # keep decimals of small quantities (0.5 day), round money to whole rupiah;
        # rounding first drops floating-point noise such as 100.001
        value = round(value, 2) if abs(value) < 1000 else round(value)
        if value == 0:
            return "-"
        small = value != int(value)
        text = f"{abs(value):,.2f}".rstrip("0") if small else f"{abs(value):,.0f}"
        return f"({text})" if value < 0 else text
    if hasattr(value, "strftime"):
        return value.strftime("%b %Y")
    return str(value).strip()


def read_sheet(ws):
    """Return (info dict, table rows) with empty rows and columns trimmed.

    Reading stops at the signature block typed in the sheet, because the PDF
    draws its own on every page. Formula errors raise SheetError, except a lone
    error above the table: that is the =IMAGE() logo, which never exports."""
    info, body, pct_cols = {}, [], set()
    for row in ws.iter_rows():
        values = ["" if c.value is None else c.value for c in row]
        marks = {i for i, v in enumerate(values) if isinstance(v, str) and v.strip() == "%"}
        if marks:
            pct_cols = marks
        texts = [fmt(v, is_percent(c) or (i in pct_cols and isinstance(v, (int, float))
                                          and abs(v) <= 1))
                 for i, (c, v) in enumerate(zip(row, values))]
        filled = [t for t in texts if t]
        if not filled:
            continue
        label = filled[0]
        if any(ERROR_VALUE.match(t) for t in filled):
            if len(filled) == 1 and not info and not body:
                continue
            raise SheetError(f"{ws.title} row {row[0].row}: formula error {filled}")
        if all(SIGN_ROLE.fullmatch(t) for t in filled):
            break
        if label in INFO_LABELS:
            value = next((t for t in texts[texts.index(label) + 1:] if t), "")
            info[label] = value.lstrip(": ").strip()
            continue
        if len(filled) == 1 and re.search(r"[A-Z]{3,}.* - ", label):
            continue  # sheet title like "EXPENSE - EVENT NAME"; title is redrawn
        body.append(texts)
    if not body:
        return info, []
    width = max(len(r) for r in body)
    body = [r + [""] * (width - len(r)) for r in body]
    keep = [i for i in range(width) if any(r[i] for r in body)]
    return info, [[r[i] for i in keep] for r in body]


def row_kind(texts):
    filled = [t for t in texts if t]
    first = filled[0] if filled else ""
    if sum(1 for t in filled if t.upper() in HEADER_WORDS) >= 2:
        return "header"
    if first.lower().startswith(("total", "grand total", "cf balance", "cf /",
                                 "profit", "potential profit")):
        return "total"
    if re.fullmatch(r"[A-Z]\.?", first) or re.fullmatch(r"[A-Z]\. .+", first):
        return "category"
    return "body"


def column_widths(rows, kinds, size, avail_width):
    """Widths where numbers and single words never break. Returns None when
    they do not fit at this font size. Spare width goes to the text columns."""
    need, wish = [], []
    for col in range(len(rows[0])):
        lo = hi = 0
        for row, kind in zip(rows, kinds):
            text = row[col]
            if not text:
                continue
            font = "Helvetica" if kind == "body" else "Helvetica-Bold"
            full = stringWidth(text, font, size)
            hi = max(hi, full)
            lo = max(lo, full if NUMERIC.fullmatch(text) else
                     max(stringWidth(w, font, size) for w in text.split()))
        need.append(lo + 2 * CELL_PAD + 1)
        wish.append(hi + 2 * CELL_PAD + 1)
    spare = avail_width - sum(need)
    if spare < 0:
        return None
    gaps = [w - n for w, n in zip(wish, need)]
    if sum(gaps) > spare:
        return [n + g * spare / sum(gaps) for n, g in zip(need, gaps)]
    extra = (spare - sum(gaps)) / len(need)
    return [w + extra for w in wish]


def table_at(rows, kinds, size, widths):
    base = ParagraphStyle("c", parent=CELL, fontSize=size, leading=size + 0.9)
    bold = ParagraphStyle("cb", parent=base, fontName="Helvetica-Bold")
    head = ParagraphStyle("ch", parent=bold, textColor=colors.white)
    styles = {"header": head, "total": bold, "category": bold, "body": base}
    right = {k: ParagraphStyle(f"{k}r", parent=v, alignment=TA_RIGHT)
             for k, v in styles.items()}
    data = [[Paragraph(escape(t), (right if NUMERIC.fullmatch(t) else styles)[k]) for t in r]
            for r, k in zip(rows, kinds)]
    style = [("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("LEFTPADDING", (0, 0), (-1, -1), CELL_PAD),
             ("RIGHTPADDING", (0, 0), (-1, -1), CELL_PAD),
             ("TOPPADDING", (0, 0), (-1, -1), 1),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2)]
    for i, kind in enumerate(kinds):
        if kind == "header":
            style.append(("BACKGROUND", (0, i), (-1, i), NAVY))
        elif kind in ("category", "total"):
            style.append(("BACKGROUND", (0, i), (-1, i), GREY))
    table = Table(data, colWidths=widths, repeatRows=1 if kinds[0] == "header" else 0)
    table.setStyle(TableStyle(style))
    return table


def build_table(rows, avail_width, max_height=None):
    """Largest font at which numbers stay on one line and, when max_height is
    given, the table fits one page. Falls back to the smallest font."""
    kinds = [row_kind(r) for r in rows]
    table = None
    for size in FONT_SIZES:
        widths = column_widths(rows, kinds, size, avail_width)
        if widths is None:
            continue
        table = table_at(rows, kinds, size, widths)
        if max_height is None or table.wrap(avail_width, max_height)[1] <= max_height:
            return table
    if table is None:  # too many columns even at the smallest size
        ncol = len(rows[0])
        table = table_at(rows, kinds, FONT_SIZES[-1], [avail_width / ncol] * ncol)
    return table


def load_config(path):
    if not path:
        return {}
    import yaml  # noqa: PLC0415 - optional dependency
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def make_page_drawer(state, config, logo):
    signatories = config.get("signatories", [])
    org = config.get("org", {}).get("name", "")

    def draw(canvas, doc):
        width, height = PAGE
        canvas.saveState()
        top = height - MARGIN
        if logo and os.path.exists(logo):
            canvas.drawImage(logo, MARGIN, top - 16 * mm, height=16 * mm, width=32 * mm,
                             preserveAspectRatio=True, mask="auto")
        elif org:
            canvas.setFont("Helvetica-Bold", 9)
            canvas.drawString(MARGIN, top - 8 * mm, org)
        canvas.setFont("Helvetica-Bold", 16)
        canvas.drawCentredString(width / 2, top - 10 * mm, state["title"])
        canvas.setFont("Helvetica", 8)
        y = top - 4 * mm
        for label in INFO_LABELS:
            canvas.drawString(width - MARGIN - 70 * mm, y, label)
            canvas.drawString(width - MARGIN - 45 * mm, y, ": " + state["info"].get(label, ""))
            y -= 4.5 * mm

        if signatories:
            col_w = (width - 2 * MARGIN) / len(signatories)
            base = MARGIN + 6 * mm
            canvas.setLineWidth(0.25)
            for i, sig in enumerate(signatories):
                x = MARGIN + i * col_w
                canvas.rect(x, base, col_w, SIGN_BLOCK_H - 6 * mm)
                cx = x + col_w / 2
                canvas.setFont("Helvetica", 7)
                canvas.drawCentredString(cx, base + SIGN_BLOCK_H - 10 * mm, sig.get("role", ""))
                name = sig.get("name", "")
                canvas.setFont("Helvetica-Bold", 7)
                canvas.drawCentredString(cx, base + 6 * mm, name)
                half = canvas.stringWidth(name, "Helvetica-Bold", 7) / 2
                canvas.line(cx - half, base + 5.3 * mm, cx + half, base + 5.3 * mm)
                canvas.setFont("Helvetica", 6.5)
                canvas.drawCentredString(cx, base + 2 * mm, sig.get("title", ""))

        canvas.setFont("Helvetica", 7)
        event = state["info"].get("Event", "")
        canvas.drawString(MARGIN, MARGIN - 4 * mm, f"{event} - Business Approval")
        canvas.drawRightString(width - MARGIN, MARGIN - 4 * mm, f"Page {doc.page}")
        canvas.restoreState()

    return draw


def build(xlsx, out, config, logo=None):
    wb = load_workbook(xlsx, data_only=True)
    width, height = PAGE
    frame = Frame(MARGIN, MARGIN + SIGN_BLOCK_H + 2 * mm, width - 2 * MARGIN,
                  height - 2 * MARGIN - HEADER_H - SIGN_BLOCK_H, id="body")
    doc = BaseDocTemplate(out, pagesize=PAGE, leftMargin=MARGIN, rightMargin=MARGIN,
                          topMargin=MARGIN, bottomMargin=MARGIN)
    templates, story, missing = [], [], []
    sheets = {name: read_sheet(wb[name]) for name, _ in SECTIONS if name in wb.sheetnames}
    # some sheets (Venue Calculation) carry no event block: use the first that does
    shared = next((info for info, _ in sheets.values() if info), {})
    for sheet, title in SECTIONS:
        if sheet not in wb.sheetnames:
            missing.append(sheet)
            continue
        info, rows = sheets[sheet]
        state = {"title": title, "info": {**shared, **info}}
        templates.append(PageTemplate(id=sheet, frames=[frame],
                                      onPage=make_page_drawer(state, config, logo)))
        if story:
            story += [NextPageTemplate(sheet), PageBreak()]
        if rows:
            height = None if sheet in FLOWING else frame._height - 12  # frame padding
            story.append(build_table(rows, frame._width - 12, height))
        else:
            story.append(Paragraph("(sheet kosong)", CELL))
    if not templates:
        raise SystemExit("No 'Approval - ...' sheets found in " + xlsx)
    doc.addPageTemplates(templates)  # first template is used for page 1
    doc.build(story)
    return missing


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("xlsx")
    ap.add_argument("out")
    ap.add_argument("--config", required=True,
                    help="event-os.config.yaml with exactly 7 signatories")
    ap.add_argument("--logo", help="logo image path; overrides org.logo_file")
    args = ap.parse_args(argv)
    config = load_config(args.config)
    logo = args.logo or config.get("org", {}).get("logo_file")
    if logo and not args.logo and not os.path.isabs(logo):
        # org.logo_file is relative to the config file, not to the current folder
        logo = os.path.join(os.path.dirname(os.path.abspath(args.config)), logo)
    if logo and not os.path.exists(logo):
        print(f"WARNING: logo not found: {logo}", file=sys.stderr)
    count = len(config.get("signatories") or [])
    if count != 7:
        print(f"ERROR: config must list exactly 7 signatories, found {count}", file=sys.stderr)
        return 2
    try:
        missing = build(args.xlsx, args.out, config, logo)
    except SheetError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 2
    for sheet in missing:
        print(f"WARNING: sheet '{sheet}' not found, skipped", file=sys.stderr)
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
