from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font


def build_workup_workbook(snapshot: dict[str, Any], version: int) -> bytes:
    wb = Workbook()
    bold = Font(bold=True)

    ws0 = wb.active
    ws0.title = "Summary"
    ws0["A1"] = "Estimate work-up"
    ws0["A1"].font = bold
    ws0["A2"] = f"Version {version}"
    ws0["A4"] = "Total cost"
    ws0["B4"] = snapshot.get("total_cost", 0)
    ws0["A5"] = "Bid price (cost / 0.75)"
    ws0["B5"] = snapshot.get("bid_price", 0)
    sub = snapshot.get("subtotals") or {}
    ws0["A7"] = "Materials"
    ws0["B7"] = sub.get("materials", 0)
    ws0["A8"] = "Hard duct"
    ws0["B8"] = sub.get("hard_duct", 0)
    ws0["A9"] = "Equipment"
    ws0["B9"] = sub.get("equipment", 0)
    ws0["A10"] = "Labor"
    ws0["B10"] = sub.get("labor", 0)

    def sheet_from_rows(name: str, headers: list[str], rows: list[list[Any]]) -> None:
        ws = wb.create_sheet(name)
        for c, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=c, value=h)
            cell.font = bold
        for r, row in enumerate(rows, 2):
            for c, val in enumerate(row, 1):
                ws.cell(row=r, column=c, value=val)

    mats = snapshot.get("materials") or []
    sheet_from_rows(
        "Materials",
        ["Layout", "Qty", "Line", "Description", "Qty/apt", "Unit", "Unit cost", "Extension"],
        [
            [
                m.get("layout_code"),
                m.get("layout_qty"),
                m.get("line_key"),
                m.get("description"),
                m.get("qty_per_apartment"),
                m.get("unit"),
                m.get("unit_cost"),
                m.get("extension"),
            ]
            for m in mats
        ],
    )

    hd = snapshot.get("hard_duct") or []
    sheet_from_rows(
        "Hard duct",
        ["Layout", "Qty", "Line", "Description", "Qty/apt", "Unit", "Unit cost", "Extension"],
        [
            [
                m.get("layout_code"),
                m.get("layout_qty"),
                m.get("line_key"),
                m.get("description"),
                m.get("qty_per_apartment"),
                m.get("unit"),
                m.get("unit_cost"),
                m.get("extension"),
            ]
            for m in hd
        ],
    )

    eq = snapshot.get("equipment") or []
    sheet_from_rows(
        "Equipment",
        ["Zone", "Item", "Description", "Qty", "Unit", "Unit cost", "Extension"],
        [
            [
                e.get("zone"),
                e.get("item_key"),
                e.get("description"),
                e.get("qty"),
                e.get("unit"),
                e.get("unit_cost"),
                e.get("extension"),
            ]
            for e in eq
        ],
    )

    lab = snapshot.get("labor") or []
    sheet_from_rows(
        "Labor",
        ["Rule", "Rate type", "Extension"],
        [[l.get("rule_key"), l.get("rate_type"), l.get("extension")] for l in lab],
    )

    exc_rows = snapshot.get("exceptions_export") or []
    sheet_from_rows(
        "Exceptions",
        ["Severity", "Code", "Message", "Resolved"],
        [[e.get("severity"), e.get("code"), e.get("message"), e.get("resolved")] for e in exc_rows],
    )

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
