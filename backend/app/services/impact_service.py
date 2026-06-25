"""Schema change impact analysis."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.db_models import ColumnMetadata, DataAsset
from app.models.schemas import ImpactRequest, ImpactResponse, ImpactedAsset
from app.services.lineage_service import lineage_service


class ImpactService:
    async def analyze_impact(self, db: AsyncSession, request: ImpactRequest) -> ImpactResponse:
        result = await db.execute(
            select(DataAsset)
            .options(selectinload(DataAsset.columns))
            .where(DataAsset.asset_id == request.asset_id)
        )
        source_asset = result.scalar_one_or_none()
        if not source_asset:
            return ImpactResponse(
                risk_score="unknown",
                recommendation="Asset not found in catalog.",
                impacted_assets=[],
            )

        column_exists = any(c.column_name == request.column_name for c in source_asset.columns)
        if not column_exists:
            return ImpactResponse(
                risk_score="low",
                recommendation=f"Column '{request.column_name}' not found on asset.",
                impacted_assets=[],
            )

        impacted: list[ImpactedAsset] = []

        for consumer in source_asset.consumers or []:
            impacted.append(
                ImpactedAsset(
                    asset_id=f"consumer:{consumer}",
                    name=consumer,
                    asset_type="application",
                    impact_reason=f"Consumes {source_asset.name}.{request.column_name}",
                )
            )

        lineage = lineage_service.get_lineage(request.asset_id, direction="downstream")
        for node in lineage.nodes:
            if node.id != request.asset_id:
                impacted.append(
                    ImpactedAsset(
                        asset_id=node.id,
                        name=node.name,
                        asset_type=node.type,
                        impact_reason=f"Downstream dependency via lineage",
                    )
                )

        pii_col = next((c for c in source_asset.columns if c.column_name == request.column_name), None)
        if pii_col and pii_col.is_pii:
            impacted.append(
                ImpactedAsset(
                    asset_id="compliance",
                    name="Compliance Controls",
                    asset_type="policy",
                    impact_reason=f"Removing PII column ({pii_col.pii_type}) affects GDPR/HIPAA/PCI controls",
                )
            )

        risk_score = self._calculate_risk(len(impacted), request.change_type, pii_col.is_pii if pii_col else False)
        recommendation = self._recommendation(risk_score, request.change_type)

        return ImpactResponse(
            risk_score=risk_score,
            recommendation=recommendation,
            impacted_assets=impacted,
        )

    def _calculate_risk(self, impact_count: int, change_type: str, is_pii: bool) -> str:
        score = impact_count
        if change_type == "drop":
            score += 2
        if is_pii:
            score += 2
        if score >= 5:
            return "high"
        if score >= 2:
            return "medium"
        return "low"

    def _recommendation(self, risk_score: str, change_type: str) -> str:
        if risk_score == "high":
            return "Perform phased migration: add replacement column, backfill, update downstream, then deprecate."
        if risk_score == "medium":
            return "Notify downstream owners and schedule coordinated change window."
        return "Low impact change; standard change management process is sufficient."


impact_service = ImpactService()
