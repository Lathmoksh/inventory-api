"""Sales ERP connector."""
from typing import List, Dict, Any
from datetime import datetime, timedelta
from app.connectors.base import BaseConnector
from app.models.schemas import SaleRecord
from app.models.mock_data import MOCK_SALES
from app.core.logging import logger

class SalesConnector(BaseConnector):
    """Connector for sales data."""

    def __init__(self):
        super().__init__("sales")

    async def fetch(self, **filters) -> List[Dict[str, Any]]:
        """Fetch sales data from ERP (mock implementation)."""
        # In production: async HTTP call to GET /api/sales
        logger.info(f"Fetching sales with filters: {filters}")

        data = []
        for sale in MOCK_SALES:
            match = True
            if 'sku' in filters and sale.sku != filters['sku']:
                match = False
            if 'region' in filters and sale.region != filters['region']:
                match = False
            if 'start_date' in filters and sale.timestamp < filters['start_date']:
                match = False
            if 'end_date' in filters and sale.timestamp > filters['end_date']:
                match = False

            if match:
                data.append({
                    "sale_id": sale.sale_id,
                    "sku": sale.sku,
                    "quantity": sale.quantity,
                    "revenue": sale.revenue,
                    "region": sale.region,
                    "timestamp": sale.timestamp.isoformat(),
                    "source_system": sale.source_system
                })

        return data

    def normalize(self, raw_data: List[Dict]) -> List[SaleRecord]:
        """Normalize to canonical SaleRecord."""
        records = []
        for item in raw_data:
            records.append(SaleRecord(
                sale_id=item["sale_id"],
                sku=item["sku"],
                quantity=item["quantity"],
                revenue=item["revenue"],
                region=item["region"],
                timestamp=datetime.fromisoformat(item["timestamp"]),
                source_system=item.get("source_system", "erp_v1")
            ))
        return records

    async def get_top_products(self, region: str = None, days: int = 30, limit: int = 5) -> List[Dict]:
        """Get top selling products."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        records = await self.get(start_date=start_date, end_date=end_date, region=region)

        # Aggregate by SKU
        sku_stats = {}
        for record in records:
            if record.sku not in sku_stats:
                sku_stats[record.sku] = {"quantity": 0, "revenue": 0.0}
            sku_stats[record.sku]["quantity"] += record.quantity
            sku_stats[record.sku]["revenue"] += record.revenue

        # Sort by quantity
        sorted_skus = sorted(sku_stats.items(), key=lambda x: x[1]["quantity"], reverse=True)

        return [
            {"sku": sku, **stats}
            for sku, stats in sorted_skus[:limit]
        ]

    async def get_revenue_summary(self, region: str = None, days: int = 30) -> Dict[str, float]:
        """Get revenue summary."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        records = await self.get(start_date=start_date, end_date=end_date, region=region)

        total_revenue = sum(r.revenue for r in records)
        total_quantity = sum(r.quantity for r in records)
        order_count = len(records)

        return {
            "total_revenue": round(total_revenue, 2),
            "total_quantity": total_quantity,
            "order_count": order_count,
            "avg_order_value": round(total_revenue / order_count, 2) if order_count > 0 else 0
        }
