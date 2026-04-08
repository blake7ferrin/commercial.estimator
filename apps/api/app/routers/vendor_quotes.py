import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.deps import ApiKeyDep, DbSession
from app.models import VendorQuote
from app.schemas import VendorQuoteCreate, VendorQuoteOut

router = APIRouter(prefix="/vendor-quotes", tags=["vendor_quotes"])


@router.get("", response_model=list[VendorQuoteOut])
async def list_quotes(db: DbSession, _: ApiKeyDep) -> list[VendorQuote]:
    res = await db.execute(select(VendorQuote).order_by(VendorQuote.line_key))
    return list(res.scalars().all())


@router.post("", response_model=VendorQuoteOut, status_code=status.HTTP_201_CREATED)
async def create_quote(body: VendorQuoteCreate, db: DbSession, _: ApiKeyDep) -> VendorQuote:
    row = VendorQuote(
        vendor=body.vendor,
        line_key=body.line_key,
        unit_cost=body.unit_cost,
        currency=body.currency,
        valid_from=body.valid_from,
        valid_to=body.valid_to,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


@router.delete("/{quote_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_quote(quote_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> None:
    row = await db.get(VendorQuote, quote_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    await db.delete(row)
    await db.commit()
