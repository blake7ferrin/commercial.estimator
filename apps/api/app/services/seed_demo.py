"""Optional demo costs so a work-up can generate without manual entry."""

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    ApartmentLayout,
    EquipmentCountLine,
    HardDuctTemplateLine,
    LaborRateType,
    LaborRule,
    MaterialTemplateLine,
    VendorQuote,
)


async def seed_demo_for_project(db: AsyncSession, project_id: uuid.UUID) -> dict[str, str]:
    res = await db.execute(select(ApartmentLayout).order_by(ApartmentLayout.code))
    layouts = list(res.scalars().all())
    if not layouts:
        a1 = ApartmentLayout(code="A1", label="1BR Typical", metadata_json={})
        b2 = ApartmentLayout(code="B2", label="2BR Typical", metadata_json={})
        db.add_all([a1, b2])
        await db.flush()
        layouts = [a1, b2]

    for layout in layouts:
        m_existing = await db.execute(
            select(MaterialTemplateLine).where(MaterialTemplateLine.layout_id == layout.id).limit(1)
        )
        if m_existing.scalar_one_or_none() is None:
            db.add_all(
                [
                    MaterialTemplateLine(
                        layout_id=layout.id,
                        line_key=f"MAT-{layout.code}-SUPPLY",
                        description="Supply register package",
                        unit="ea",
                        qty_per_unit=Decimal("4"),
                        unit_cost=Decimal("85"),
                    ),
                    MaterialTemplateLine(
                        layout_id=layout.id,
                        line_key=f"MAT-{layout.code}-STAT",
                        description="Thermostat",
                        unit="ea",
                        qty_per_unit=Decimal("1"),
                        unit_cost=Decimal("120"),
                    ),
                ]
            )
        h_existing = await db.execute(
            select(HardDuctTemplateLine).where(HardDuctTemplateLine.layout_id == layout.id).limit(1)
        )
        if h_existing.scalar_one_or_none() is None:
            db.add(
                HardDuctTemplateLine(
                    layout_id=layout.id,
                    line_key=f"DUCT-{layout.code}-MAIN",
                    description="Main trunk (LF per apt)",
                    unit="lf",
                    qty_per_unit=Decimal("35"),
                    unit_cost=Decimal("18"),
                )
            )

    quotes = [
        ("ACME HVAC", "MAT-A1-SUPPLY", Decimal("85")),
        ("ACME HVAC", "MAT-B2-SUPPLY", Decimal("85")),
        ("ACME HVAC", "MAT-A1-STAT", Decimal("120")),
        ("ACME HVAC", "MAT-B2-STAT", Decimal("120")),
        ("ACME HVAC", "DUCT-A1-MAIN", Decimal("18")),
        ("ACME HVAC", "DUCT-B2-MAIN", Decimal("18")),
    ]
    for vendor, lk, cost in quotes:
        q = await db.execute(select(VendorQuote).where(VendorQuote.line_key == lk).limit(1))
        if q.scalar_one_or_none() is None:
            db.add(VendorQuote(vendor=vendor, line_key=lk, unit_cost=cost))

    lr = await db.execute(select(LaborRule).where(LaborRule.rule_key == "demo-mep-labor").limit(1))
    if lr.scalar_one_or_none() is None:
        db.add(
            LaborRule(
                rule_key="demo-mep-labor",
                rate_type=LaborRateType.flat,
                parameters={"amount": 25000},
            )
        )

    eq_costs = {
        "vav-box": Decimal("2200"),
        "rtu-01": Decimal("18500"),
        "elev-fan": Decimal("450"),
        "ms-18k": Decimal("3200"),
        "ptac": Decimal("980"),
    }
    er = await db.execute(select(EquipmentCountLine).where(EquipmentCountLine.project_id == project_id))
    for line in er.scalars().all():
        if line.item_key in eq_costs and line.unit_cost is None:
            line.unit_cost = eq_costs[line.item_key]

    await db.flush()
    return {"layouts": str(len(layouts)), "project_id": str(project_id)}
