"""Unit tests for ERP connectors."""
import pytest
from datetime import datetime, timedelta
from app.connectors.sales import SalesConnector
from app.connectors.inventory import InventoryConnector
from app.connectors.tasks import TasksConnector
from app.connectors.commissions import CommissionsConnector

@pytest.mark.asyncio
async def test_sales_connector_fetch():
    connector = SalesConnector()
    records = await connector.fetch(sku="SKU-4492")
    assert len(records) > 0
    assert all(r["sku"] == "SKU-4492" for r in records)

@pytest.mark.asyncio
async def test_inventory_connector_stock_levels():
    connector = InventoryConnector()
    levels = await connector.get_stock_levels(sku="SKU-4492")
    assert len(levels) > 0
    assert all(l["sku"] == "SKU-4492" for l in levels)
    assert all("status" in l for l in levels)

@pytest.mark.asyncio
async def test_tasks_connector_completion_stats():
    connector = TasksConnector()
    stats = await connector.get_completion_stats()
    assert "total_tasks" in stats
    assert "completion_rate" in stats
    assert 0 <= stats["completion_rate"] <= 100

@pytest.mark.asyncio
async def test_commissions_connector_anomalies():
    connector = CommissionsConnector()
    anomalies = await connector.detect_anomalies()
    assert isinstance(anomalies, list)
