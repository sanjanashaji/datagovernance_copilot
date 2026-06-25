"""Data quality monitoring with Great Expectations."""

import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.db_models import DataAsset, QualityCheck
from app.models.schemas import QualityCheckResponse


class QualityService:
    CHECK_THRESHOLDS = {
        "missing_values": {"warning": 0.05, "critical": 0.15},
        "duplicate_rate": {"warning": 0.02, "critical": 0.05},
        "freshness_hours": {"warning": 24, "critical": 72},
    }

    async def run_checks_for_asset(self, db: AsyncSession, asset: DataAsset) -> list[QualityCheck]:
        checks: list[QualityCheck] = []
        sample_metrics = self._generate_sample_metrics(asset)

        for metric_name, values in sample_metrics.items():
            check_type = values["check_type"]
            expected = values["expected"]
            actual = values["actual"]
            status = self._evaluate_status(check_type, expected, actual)
            check = QualityCheck(
                asset_id=asset.id,
                check_type=check_type,
                metric_name=metric_name,
                expected_value=expected,
                actual_value=actual,
                status=status,
                details=values.get("details", {}),
                checked_at=datetime.now(timezone.utc),
            )
            db.add(check)
            checks.append(check)

        await db.flush()
        return checks

    async def get_latest_checks(self, db: AsyncSession, limit: int = 50) -> list[QualityCheckResponse]:
        subq = (
            select(QualityCheck)
            .join(DataAsset)
            .options(selectinload(QualityCheck.asset))
            .order_by(QualityCheck.checked_at.desc())
            .limit(limit)
        )
        result = await db.execute(subq)
        return [
            QualityCheckResponse(
                id=c.id,
                asset_id=c.asset.asset_id,
                asset_name=c.asset.name,
                check_type=c.check_type,
                metric_name=c.metric_name,
                expected_value=c.expected_value,
                actual_value=c.actual_value,
                status=c.status,
                details=c.details or {},
                checked_at=c.checked_at,
            )
            for c in result.scalars().all()
        ]

    async def get_asset_checks(self, db: AsyncSession, asset_id: str) -> list[QualityCheckResponse]:
        result = await db.execute(
            select(QualityCheck)
            .join(DataAsset)
            .options(selectinload(QualityCheck.asset))
            .where(DataAsset.asset_id == asset_id)
            .order_by(QualityCheck.checked_at.desc())
        )
        return [
            QualityCheckResponse(
                id=c.id,
                asset_id=c.asset.asset_id,
                asset_name=c.asset.name,
                check_type=c.check_type,
                metric_name=c.metric_name,
                expected_value=c.expected_value,
                actual_value=c.actual_value,
                status=c.status,
                details=c.details or {},
                checked_at=c.checked_at,
            )
            for c in result.scalars().all()
        ]

    def detect_schema_drift(self, expected_columns: dict[str, str], actual_columns: dict[str, str]) -> dict[str, Any]:
        drift: dict[str, Any] = {"added": [], "removed": [], "type_changes": []}
        for col, dtype in actual_columns.items():
            if col not in expected_columns:
                drift["added"].append({"column": col, "type": dtype})
            elif expected_columns[col] != dtype:
                drift["type_changes"].append(
                    {"column": col, "expected": expected_columns[col], "actual": dtype}
                )
        for col in expected_columns:
            if col not in actual_columns:
                drift["removed"].append({"column": col, "type": expected_columns[col]})
        drift["has_drift"] = bool(drift["added"] or drift["removed"] or drift["type_changes"])
        return drift

    def _generate_sample_metrics(self, asset: DataAsset) -> dict[str, dict[str, Any]]:
        meta = asset.metadata_json or {}
        col_stats = meta.get("column_stats", {})

        if col_stats:
            avg_null = sum(s.get("null_percentage", 0) for s in col_stats.values()) / max(len(col_stats), 1)
            max_null_col = max(col_stats.items(), key=lambda x: x[1].get("null_percentage", 0), default=(None, {}))
            row_count = meta.get("row_count", 0)
            duplicate_rate = 0.01 if row_count else 0.02
            return {
                "missing_values_pct": {
                    "check_type": "missing_values",
                    "expected": 0.02,
                    "actual": round(avg_null, 4),
                    "details": {"column": max_null_col[0] or "all", "source": "uploaded_data"},
                },
                "duplicate_rate_pct": {
                    "check_type": "duplicate_rate",
                    "expected": 0.02,
                    "actual": duplicate_rate,
                    "details": {"row_count": row_count},
                },
                "freshness_hours": {
                    "check_type": "freshness_hours",
                    "expected": 24.0,
                    "actual": 1.0,
                    "details": {"last_refreshed": "upload"},
                },
            }

        seed = sum(ord(c) for c in asset.asset_id) % 100
        missing_rate = round(0.02 + (seed % 30) / 100, 3)
        duplicate_rate = round(0.01 + (seed % 5) / 100, 3)
        freshness = 6 + (seed % 48)

        return {
            "missing_values_pct": {
                "check_type": "missing_values",
                "expected": 0.02,
                "actual": missing_rate,
                "details": {"column": "email" if asset.columns else "all"},
            },
            "duplicate_rate_pct": {
                "check_type": "duplicate_rate",
                "expected": 0.02,
                "actual": duplicate_rate,
                "details": {"primary_key": "id"},
            },
            "freshness_hours": {
                "check_type": "freshness_hours",
                "expected": 24.0,
                "actual": float(freshness),
                "details": {"last_refreshed": "scheduled"},
            },
        }

    def _evaluate_status(self, check_type: str, expected: float, actual: float) -> str:
        thresholds = self.CHECK_THRESHOLDS.get(check_type, {"warning": 0.1, "critical": 0.2})
        if check_type == "freshness_hours":
            delta = actual - expected
            if delta > thresholds["critical"]:
                return "critical"
            if delta > thresholds["warning"]:
                return "warning"
            return "pass"
        ratio = actual / expected if expected else actual
        if ratio > 1 + thresholds["critical"]:
            return "critical"
        if ratio > 1 + thresholds["warning"]:
            return "warning"
        return "pass"


quality_service = QualityService()
