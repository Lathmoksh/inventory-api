"""Inventory ERP connector."""
from typing import List, Dict, Any
from datetime import datetime
from app.connectors.base import BaseConnector
from app.models.schemas import InventoryRecord
from app.models.mock_data import MOCK_INVENTORY, PRODUCTS
from app.core.logging import logger

class InventoryConnector(BaseConnector):
    """Connector for inventory data."""

    def __init__(self):
        super().__init__("inventory")

    async def fetch(self, **filters) -> List[Dict[str, Any]]:
        """Fetch inventory data from ERP (mock implementation)."""
        logger.info(f"Fetching inventory with filters: {filters}")

        data = []
        for inv in MOCK_INVENTORY:
            match = True
            if 'sku' in filters and inv.sku != filters['sku']:
                match = False
            if 'warehouse_id' in filters and inv.warehouse_id != filters['warehouse_id']:
                match = False

            if match:
                data.append({
                    "sku": inv.sku,
                    "warehouse_id": inv.warehouse_id,
                    "quantity_on_hand": inv.quantity_on_hand,
                    "reorder_point": inv.reorder_point,
                    "last_updated": inv.last_updated.isoformat(),
                    "source_system": inv.source_system
                })

        return data

    def normalize(self, raw_data: List[Dict]) -> List[InventoryRecord]:
        """Normalize to canonical InventoryRecord."""
        records = []
        for item in raw_data:
            records.append(InventoryRecord(
                sku=item["sku"],
                warehouse_id=item["warehouse_id"],
                quantity_on_hand=item["quantity_on_hand"],
                reorder_point=item["reorder_point"],
                last_updated=datetime.fromisoformat(item["last_updated"]),
                source_system=item.get("source_system", "erp_v1")
            ))
        return records

    async def get_stock_levels(self, sku: str = None) -> List[Dict]:
        """Get current stock levels."""
        records = await self.get(sku=sku)

        results = []
        for record in records:
            product_info = PRODUCTS.get(record.sku, {})
            status = "OK"
            if record.quantity_on_hand <= record.reorder_point:
                status = "LOW_STOCK"
            elif record.quantity_on_hand <= record.reorder_point * 1.5:
                status = "WARNING"

            results.append({
                "sku": record.sku,
                "name": product_info.get("name", "Unknown"),
                "warehouse": record.warehouse_id,
                "quantity": record.quantity_on_hand,
                "reorder_point": record.reorder_point,
                "status": status,
                "last_updated": record.last_updated.isoformat()
            })

        return results

    async def get_low_stock_items(self) -> List[Dict]:
        """Get items below reorder point."""
        records = await self.get()
        low_stock = []

        for record in records:
            if record.quantity_on_hand <= record.reorder_point:
                product_info = PRODUCTS.get(record.sku, {})
                low_stock.append({
                    "sku": record.sku,
                    "name": product_info.get("name", "Unknown"),
                    "warehouse": record.warehouse_id,
                    "quantity": record.quantity_on_hand,
                    "reorder_point": record.reorder_point,
                    "shortage": record.reorder_point - record.quantity_on_hand
                })

        return low_stock
