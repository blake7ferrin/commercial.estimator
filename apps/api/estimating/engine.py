"""
Estimate rollup: template costs by layout × quantity, equipment, labor.

Bid rule (business): bid_price = total_cost / 0.75
→ Loaded cost is 75% of bid; the remainder covers margin/overhead at bid level.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    ApartmentLayout,
    DataSource,
    EquipmentCountLine,
    EstimateWorkup,
    ExceptionFlag,
    ExceptionSeverity,
    HardDuctTemplateLine,
    LaborRateType,
    LaborRule,
    MaterialTemplateLine,
    ProjectLayoutCount,
    VendorQuote,
)

BID_DIVISOR = Decimal("0.75")
CONFIDENCE_THRESHOLD = 0.6


def _dec(x: float | Decimal | None) -> Decimal:
    if x is None:
        return Decimal("0")
    return Decimal(str(x))


def round_money(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"))


def resolve_unit_cost_from_quotes(line_key: str, quotes: list[VendorQuote]) -> Decimal | None:
    for q in quotes:
        if q.line_key == line_key:
            return _dec(q.unit_cost)
    return None


async def build_estimate(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
) -> tuple[dict[str, Any], Decimal, Decimal, list[ExceptionFlag]]:
    """Returns (snapshot, total_cost, bid_price, new_exceptions)."""
    qres = await db.execute(select(VendorQuote))
    quotes = list(qres.scalars().all())

    lc_res = await db.execute(
        select(ProjectLayoutCount)
        .options(selectinload(ProjectLayoutCount.layout))
        .where(ProjectLayoutCount.project_id == project_id)
    )
    layout_counts = list(lc_res.scalars().all())

    materials_breakdown: list[dict[str, Any]] = []
    hard_duct_breakdown: list[dict[str, Any]] = []
    material_subtotal = Decimal("0")
    hard_duct_subtotal = Decimal("0")

    for plc in layout_counts:
        layout: ApartmentLayout = plc.layout
        qty = int(plc.quantity)
        if qty <= 0:
            continue

        m_res = await db.execute(
            select(MaterialTemplateLine).where(MaterialTemplateLine.layout_id == layout.id)
        )
        for line in m_res.scalars().all():
            unit_cost = line.unit_cost
            if unit_cost is None:
                unit_cost = resolve_unit_cost_from_quotes(line.line_key, quotes)
            uc = _dec(unit_cost)
            line_total = _dec(line.qty_per_unit) * uc * qty
            materials_breakdown.append(
                {
                    "layout_code": layout.code,
                    "layout_qty": qty,
                    "line_key": line.line_key,
                    "description": line.description,
                    "qty_per_apartment": float(line.qty_per_unit),
                    "unit": line.unit,
                    "unit_cost": float(uc) if unit_cost is not None else None,
                    "extension": float(line_total),
                }
            )
            if unit_cost is not None:
                material_subtotal += line_total

        h_res = await db.execute(
            select(HardDuctTemplateLine).where(HardDuctTemplateLine.layout_id == layout.id)
        )
        for line in h_res.scalars().all():
            unit_cost = line.unit_cost
            if unit_cost is None:
                unit_cost = resolve_unit_cost_from_quotes(line.line_key, quotes)
            uc = _dec(unit_cost)
            line_total = _dec(line.qty_per_unit) * uc * qty
            hard_duct_breakdown.append(
                {
                    "layout_code": layout.code,
                    "layout_qty": qty,
                    "line_key": line.line_key,
                    "description": line.description,
                    "qty_per_apartment": float(line.qty_per_unit),
                    "unit": line.unit,
                    "unit_cost": float(uc) if unit_cost is not None else None,
                    "extension": float(line_total),
                }
            )
            if unit_cost is not None:
                hard_duct_subtotal += line_total

    eq_res = await db.execute(
        select(EquipmentCountLine).where(EquipmentCountLine.project_id == project_id)
    )
    equipment_lines = list(eq_res.scalars().all())
    equipment_breakdown: list[dict[str, Any]] = []
    equipment_subtotal = Decimal("0")
    for eq in equipment_lines:
        uc = _dec(eq.unit_cost)
        ext = _dec(eq.qty) * uc
        equipment_breakdown.append(
            {
                "zone": eq.zone.value,
                "item_key": eq.item_key,
                "description": eq.description,
                "qty": float(eq.qty),
                "unit": eq.unit,
                "unit_cost": float(uc) if eq.unit_cost is not None else None,
                "extension": float(ext),
            }
        )
        if eq.unit_cost is not None:
            equipment_subtotal += ext

    labor_res = await db.execute(select(LaborRule))
    labor_rules = list(labor_res.scalars().all())
    labor_breakdown: list[dict[str, Any]] = []
    labor_subtotal = Decimal("0")
    total_apartments = sum(int(plc.quantity) for plc in layout_counts)
    for rule in labor_rules:
        params = rule.parameters or {}
        amount = Decimal("0")
        if rule.rate_type == LaborRateType.flat:
            amount = _dec(params.get("amount"))
        elif rule.rate_type == LaborRateType.per_unit:
            rate = _dec(params.get("rate_per_unit"))
            amount = rate * total_apartments
        elif rule.rate_type == LaborRateType.per_sqft:
            sqft = _dec(params.get("total_sqft"))
            rate = _dec(params.get("rate_per_sqft"))
            amount = sqft * rate
        labor_breakdown.append(
            {
                "rule_key": rule.rule_key,
                "rate_type": rule.rate_type.value,
                "parameters": params,
                "extension": float(amount),
            }
        )
        labor_subtotal += amount

    total_cost = material_subtotal + hard_duct_subtotal + equipment_subtotal + labor_subtotal
    total_cost = round_money(total_cost)
    if total_cost < 0:
        total_cost = Decimal("0")
    bid_price = round_money(total_cost / BID_DIVISOR) if BID_DIVISOR != 0 else Decimal("0")

    new_exceptions: list[ExceptionFlag] = []

    for plc in layout_counts:
        if plc.confidence is not None and plc.confidence < CONFIDENCE_THRESHOLD:
            new_exceptions.append(
                ExceptionFlag(
                    project_id=project_id,
                    entity_type="project_layout_count",
                    entity_id=plc.id,
                    severity=ExceptionSeverity.warning,
                    code="LOW_CONFIDENCE_LAYOUT_QTY",
                    message=f"Layout {plc.layout.code} quantity confidence {plc.confidence} below {CONFIDENCE_THRESHOLD}.",
                )
            )

    for eq in equipment_lines:
        if eq.source == DataSource.ai and eq.confidence is not None and eq.confidence < CONFIDENCE_THRESHOLD:
            new_exceptions.append(
                ExceptionFlag(
                    project_id=project_id,
                    entity_type="equipment_count_line",
                    entity_id=eq.id,
                    severity=ExceptionSeverity.warning,
                    code="LOW_CONFIDENCE_EQUIPMENT",
                    message=f"Equipment {eq.item_key} confidence {eq.confidence} below {CONFIDENCE_THRESHOLD}.",
                )
            )
        if eq.unit_cost is None:
            new_exceptions.append(
                ExceptionFlag(
                    project_id=project_id,
                    entity_type="equipment_count_line",
                    entity_id=eq.id,
                    severity=ExceptionSeverity.error,
                    code="MISSING_UNIT_COST_EQUIPMENT",
                    message=f"Equipment line {eq.item_key} has no unit_cost.",
                )
            )

    for bucket in (materials_breakdown, hard_duct_breakdown):
        for row in bucket:
            if row.get("unit_cost") is None:
                new_exceptions.append(
                    ExceptionFlag(
                        project_id=project_id,
                        entity_type="template_line",
                        entity_id=None,
                        severity=ExceptionSeverity.error,
                        code="MISSING_UNIT_COST_TEMPLATE",
                        message=f"Template line {row.get('line_key')} ({row.get('layout_code')}) missing unit cost and vendor quote.",
                    )
                )

    snapshot: dict[str, Any] = {
        "project_id": str(project_id),
        "materials": materials_breakdown,
        "hard_duct": hard_duct_breakdown,
        "equipment": equipment_breakdown,
        "labor": labor_breakdown,
        "subtotals": {
            "materials": float(material_subtotal),
            "hard_duct": float(hard_duct_subtotal),
            "equipment": float(equipment_subtotal),
            "labor": float(labor_subtotal),
        },
        "total_cost": float(total_cost),
        "bid_price": float(bid_price),
        "bid_divisor": float(BID_DIVISOR),
    }

    return snapshot, total_cost, bid_price, new_exceptions


async def next_workup_version(db: AsyncSession, project_id: uuid.UUID) -> int:
    res = await db.execute(
        select(EstimateWorkup.version)
        .where(EstimateWorkup.project_id == project_id)
        .order_by(EstimateWorkup.version.desc())
        .limit(1)
    )
    row = res.scalar_one_or_none()
    return (row or 0) + 1
