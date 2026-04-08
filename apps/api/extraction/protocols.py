from typing import Protocol, runtime_checkable

from sqlalchemy.ext.asyncio import AsyncSession


@runtime_checkable
class SheetClassifier(Protocol):
    async def classify_sheet(
        self,
        db: AsyncSession,
        *,
        sheet_id: str,
        page_index: int,
    ) -> tuple[str | None, float, dict]:
        """Returns (sheet_type, confidence, payload)."""


@runtime_checkable
class LayoutDetector(Protocol):
    async def detect_layout_counts(
        self,
        db: AsyncSession,
        *,
        project_id: str,
    ) -> list[dict]:
        """Returns list of {layout_code, quantity, confidence, provenance}."""


@runtime_checkable
class EquipmentExtractor(Protocol):
    async def extract_equipment(
        self,
        db: AsyncSession,
        *,
        project_id: str,
    ) -> list[dict]:
        """Returns list of equipment line dicts."""
