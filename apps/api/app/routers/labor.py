import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.deps import ApiKeyDep, DbSession
from app.models import LaborRule
from app.schemas import LaborRuleCreate, LaborRuleOut

router = APIRouter(prefix="/labor-rules", tags=["labor"])


@router.get("", response_model=list[LaborRuleOut])
async def list_labor_rules(db: DbSession, _: ApiKeyDep) -> list[LaborRule]:
    res = await db.execute(select(LaborRule).order_by(LaborRule.rule_key))
    return list(res.scalars().all())


@router.post("", response_model=LaborRuleOut, status_code=status.HTTP_201_CREATED)
async def create_labor_rule(body: LaborRuleCreate, db: DbSession, _: ApiKeyDep) -> LaborRule:
    row = LaborRule(
        rule_key=body.rule_key,
        rate_type=body.rate_type,
        parameters=body.parameters,
        effective_from=body.effective_from,
        effective_to=body.effective_to,
    )
    db.add(row)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="rule_key may already exist") from None
    await db.refresh(row)
    return row


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_labor_rule(rule_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> None:
    row = await db.get(LaborRule, rule_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    await db.delete(row)
    await db.commit()
