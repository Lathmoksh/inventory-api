"""Commissions ERP connector."""
from typing import List, Dict, Any
from datetime import datetime
from app.connectors.base import BaseConnector
from app.models.schemas import CommissionRecord
from app.models.mock_data import MOCK_COMMISSIONS
from app.core.logging import logger

class CommissionsConnector(BaseConnector):
    """Connector for commission data."""

    def __init__(self):
        super().__init__("commissions")

    async def fetch(self, **filters) -> List[Dict[str, Any]]:
        """Fetch commission data from ERP (mock implementation)."""
        logger.info(f"Fetching commissions with filters: {filters}")

        data = []
        for comm in MOCK_COMMISSIONS:
            match = True
            if 'employee_id' in filters and comm.employee_id != filters['employee_id']:
                match = False
            if 'period' in filters and comm.period != filters['period']:
                match = False
            if 'sale_id' in filters and comm.sale_id != filters['sale_id']:
                match = False

            if match:
                data.append({
                    "commission_id": comm.commission_id,
                    "employee_id": comm.employee_id,
                    "sale_id": comm.sale_id,
                    "amount": comm.amount,
                    "period": comm.period,
                    "source_system": comm.source_system
                })

        return data

    def normalize(self, raw_data: List[Dict]) -> List[CommissionRecord]:
        """Normalize to canonical CommissionRecord."""
        records = []
        for item in raw_data:
            records.append(CommissionRecord(
                commission_id=item["commission_id"],
                employee_id=item["employee_id"],
                sale_id=item["sale_id"],
                amount=item["amount"],
                period=item["period"],
                source_system=item.get("source_system", "erp_v1")
            ))
        return records

    async def get_rep_performance(self, period: str = None) -> List[Dict]:
        """Get sales rep commission performance."""
        records = await self.get(period=period)

        rep_stats = {}
        for record in records:
            emp_id = record.employee_id
            if emp_id not in rep_stats:
                rep_stats[emp_id] = {"total_commission": 0.0, "sale_count": 0}
            rep_stats[emp_id]["total_commission"] += record.amount
            rep_stats[emp_id]["sale_count"] += 1

        return [
            {
                "employee_id": emp_id,
                "total_commission": round(stats["total_commission"], 2),
                "sale_count": stats["sale_count"],
                "avg_commission": round(stats["total_commission"] / stats["sale_count"], 2) if stats["sale_count"] > 0 else 0
            }
            for emp_id, stats in rep_stats.items()
        ]

    async def detect_anomalies(self, threshold: float = 0.4) -> List[Dict]:
        """Detect commission anomalies (spikes/drops)."""
        records = await self.get()

        # Group by period
        period_totals = {}
        for record in records:
            if record.period not in period_totals:
                period_totals[record.period] = 0
            period_totals[record.period] += record.amount

        if len(period_totals) < 2:
            return []

        periods = sorted(period_totals.keys())
        anomalies = []

        for i in range(1, len(periods)):
            prev_total = period_totals[periods[i-1]]
            curr_total = period_totals[periods[i]]

            if prev_total > 0:
                change = (curr_total - prev_total) / prev_total
                if abs(change) > threshold:
                    anomalies.append({
                        "period": periods[i],
                        "previous_period": periods[i-1],
                        "change_percent": round(change * 100, 1),
                        "current_total": round(curr_total, 2),
                        "previous_total": round(prev_total, 2),
                        "severity": "HIGH" if abs(change) > 0.6 else "MEDIUM"
                    })

        return anomalies
