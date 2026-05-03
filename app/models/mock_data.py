"""Mock ERP data for demonstration purposes."""
from datetime import datetime, timedelta
import random
from app.models.schemas import SaleRecord, InventoryRecord, TaskRecord, CommissionRecord, TaskStatus

# Mock product catalog
PRODUCTS = {
    "SKU-4492": {"name": "Widget-A", "category": "widgets"},
    "SKU-1102": {"name": "Widget-B", "category": "widgets"},
    "SKU-3381": {"name": "Gadget-X", "category": "gadgets"},
    "SKU-5520": {"name": "Tool-Pro", "category": "tools"},
    "SKU-7712": {"name": "Component-Z", "category": "components"},
}

WAREHOUSES = ["WH-A", "WH-B", "WH-C"]
REGIONS = ["Northeast", "Southeast", "Midwest", "West", "Southwest"]
EMPLOYEES = ["EMP-001", "EMP-002", "EMP-003", "EMP-004", "EMP-005"]

def generate_mock_sales(days: int = 90) -> list:
    """Generate mock sales data."""
    sales = []
    base_date = datetime.now() - timedelta(days=days)

    for day in range(days):
        date = base_date + timedelta(days=day)
        for sku in PRODUCTS:
            # Add seasonality and trend
            base_qty = random.randint(10, 100)
            if date.weekday() < 5:  # Weekdays higher
                base_qty *= 1.5

            qty = int(base_qty * (1 + day * 0.002))  # Slight upward trend

            for _ in range(random.randint(1, 3)):
                sales.append(SaleRecord(
                    sale_id=f"SALE-{len(sales):06d}",
                    sku=sku,
                    quantity=qty,
                    revenue=qty * random.uniform(15.0, 150.0),
                    region=random.choice(REGIONS),
                    timestamp=date + timedelta(hours=random.randint(8, 18)),
                    source_system="erp_v1"
                ))
    return sales

def generate_mock_inventory() -> list:
    """Generate mock inventory data."""
    inventory = []
    for sku in PRODUCTS:
        for wh in WAREHOUSES:
            inventory.append(InventoryRecord(
                sku=sku,
                warehouse_id=wh,
                quantity_on_hand=random.randint(50, 2000),
                reorder_point=random.randint(20, 100),
                last_updated=datetime.now() - timedelta(hours=random.randint(1, 24)),
                source_system="erp_v1"
            ))
    return inventory

def generate_mock_tasks() -> list:
    """Generate mock task data."""
    tasks = []
    statuses = [TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.COMPLETED, TaskStatus.REASSIGNED]

    for i in range(50):
        assigned = datetime.now() - timedelta(days=random.randint(1, 30))
        status = random.choice(statuses)
        completed = assigned + timedelta(days=random.randint(1, 5)) if status == TaskStatus.COMPLETED else None
        prev = random.choice(EMPLOYEES) if status == TaskStatus.REASSIGNED and random.random() > 0.5 else None

        tasks.append(TaskRecord(
            task_id=f"TASK-{i:04d}",
            employee_id=random.choice(EMPLOYEES),
            description=f"Process order batch #{random.randint(1000, 9999)}",
            status=status,
            assigned_at=assigned,
            completed_at=completed,
            previous_assignee=prev,
            source_system="erp_v1"
        ))
    return tasks

def generate_mock_commissions() -> list:
    """Generate mock commission data."""
    commissions = []
    for i in range(100):
        commissions.append(CommissionRecord(
            commission_id=f"COMM-{i:04d}",
            employee_id=random.choice(EMPLOYEES),
            sale_id=f"SALE-{random.randint(0, 9999):06d}",
            amount=random.uniform(50.0, 2000.0),
            period=f"2026-Q{random.randint(1, 2)}",
            source_system="erp_v1"
        ))
    return commissions

# Global mock data stores
MOCK_SALES = generate_mock_sales()
MOCK_INVENTORY = generate_mock_inventory()
MOCK_TASKS = generate_mock_tasks()
MOCK_COMMISSIONS = generate_mock_commissions()
