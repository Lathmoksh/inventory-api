#!/usr/bin/env python3
"""CLI demo for ERP Intelligence Layer."""
import asyncio
import sys
import json
from datetime import datetime

# Add parent to path
sys.path.insert(0, '.')

from app.connectors.sales import SalesConnector
from app.connectors.inventory import InventoryConnector
from app.connectors.tasks import TasksConnector
from app.connectors.commissions import CommissionsConnector
from app.rag.query_analyzer import QueryAnalyzer
from app.forecasting.engine import ForecastingEngine

async def demo_connectors():
    """Demo ERP connectors."""
    print("\n" + "="*60)
    print("📊 ERP CONNECTORS DEMO")
    print("="*60)

    # Sales
    sales = SalesConnector()
    print("\n🛒 SALES DATA")
    print("-" * 40)
    top_products = await sales.get_top_products(days=30, limit=5)
    print(f"Top 5 Products (Last 30 Days):")
    for i, prod in enumerate(top_products, 1):
        print(f"  {i}. {prod['sku']}: {prod['quantity']} units, ${prod['revenue']:.2f}")

    revenue = await sales.get_revenue_summary(days=30)
    print(f"\nRevenue Summary:")
    print(f"  Total Revenue: ${revenue['total_revenue']:,.2f}")
    print(f"  Total Quantity: {revenue['total_quantity']:,}")
    print(f"  Order Count: {revenue['order_count']:,}")

    # Inventory
    inv = InventoryConnector()
    print("\n📦 INVENTORY DATA")
    print("-" * 40)
    stock = await inv.get_stock_levels()
    print(f"Stock Levels (Sample):")
    for item in stock[:5]:
        print(f"  {item['sku']} @ {item['warehouse']}: {item['quantity']} units [{item['status']}]")

    low_stock = await inv.get_low_stock_items()
    if low_stock:
        print(f"\n⚠️  Low Stock Items: {len(low_stock)}")
        for item in low_stock[:3]:
            print(f"  {item['sku']}: {item['quantity']} (reorder: {item['reorder_point']})")

    # Tasks
    tasks = TasksConnector()
    print("\n✅ TASK DATA")
    print("-" * 40)
    stats = await tasks.get_completion_stats()
    print(f"Completion Stats:")
    print(f"  Total: {stats['total_tasks']}, Completed: {stats['completed']}")
    print(f"  Completion Rate: {stats['completion_rate']}%")
    print(f"  Avg Time: {stats['avg_completion_hours']:.1f} hours")

    reassignments = await tasks.get_reassignment_history()
    if reassignments:
        print(f"\n🔄 Reassigned Tasks: {len(reassignments)}")

    # Commissions
    comm = CommissionsConnector()
    print("\n💰 COMMISSION DATA")
    print("-" * 40)
    performance = await comm.get_rep_performance()
    print(f"Rep Performance:")
    for rep in performance[:3]:
        print(f"  {rep['employee_id']}: ${rep['total_commission']:,.2f} ({rep['sale_count']} sales)")

    anomalies = await comm.detect_anomalies()
    if anomalies:
        print(f"\n🚨 Anomalies Detected: {len(anomalies)}")
        for a in anomalies:
            print(f"  {a['period']}: {a['change_percent']:+.1f}% change")

async def demo_query_analyzer():
    """Demo query analysis."""
    print("\n" + "="*60)
    print("🔍 QUERY ANALYZER DEMO")
    print("="*60)

    analyzer = QueryAnalyzer()

    test_queries = [
        "What were the top 5 selling SKUs in the Northeast last month?",
        "How many units of SKU-4492 are in Warehouse B?",
        "What is the task completion rate?",
        "Detect commission anomalies",
        "Forecast demand for SKU-3381",
        "Show me the red widget inventory"
    ]

    for query in test_queries:
        print(f"\nQ: {query}")
        result = analyzer.analyze(query)
        print(f"  Intent: {result['intent']}")
        print(f"  Confidence: {result['confidence']}")
        print(f"  Entities: {json.dumps(result['entities'], indent=4, default=str)[:200]}...")

async def demo_forecasting():
    """Demo forecasting."""
    print("\n" + "="*60)
    print("📈 FORECASTING DEMO")
    print("="*60)

    engine = ForecastingEngine()

    # Generate realistic historical data
    import random
    from datetime import timedelta

    historical = []
    base_date = datetime.now() - timedelta(days=60)
    base_demand = 100

    for i in range(60):
        date = base_date + timedelta(days=i)
        # Add trend + seasonality + noise
        trend = i * 0.5
        seasonality = 20 * (1 if date.weekday() < 5 else -0.5)  # Weekdays higher
        noise = random.gauss(0, 10)
        demand = max(0, base_demand + trend + seasonality + noise)

        historical.append({
            "ds": date.isoformat(),
            "y": round(demand, 1)
        })

    print(f"\nForecasting SKU-4492 with {len(historical)} days of history...")
    result = await engine.forecast("SKU-4492", historical, horizon_days=7, include_intervals=True)

    print(f"Model Used: {result['model_used']}")
    print(f"7-Day Forecast:")
    for i, val in enumerate(result['forecast'], 1):
        print(f"  Day {i}: {val:.1f} units")

    if result.get('confidence_interval'):
        print(f"\nConfidence Intervals (95%):")
        for i in range(7):
            lower = result['confidence_interval']['lower'][i]
            upper = result['confidence_interval']['upper'][i]
            print(f"  Day {i+1}: [{lower:.1f}, {upper:.1f}]")

    if result['anomaly_flags']:
        print(f"\n⚠️  Anomaly Flags:")
        for flag in result['anomaly_flags']:
            print(f"  - {flag}")

async def main():
    """Run all demos."""
    print("\n" + "🚀" * 30)
    print("ERP INTELLIGENCE LAYER - DEMO")
    print("🚀" * 30)

    await demo_connectors()
    await demo_query_analyzer()
    await demo_forecasting()

    print("\n" + "="*60)
    print("✅ DEMO COMPLETE")
    print("="*60)
    print("\nAPI is ready at: http://localhost:8000")
    print("Swagger UI: http://localhost:8000/docs")

if __name__ == "__main__":
    asyncio.run(main())
