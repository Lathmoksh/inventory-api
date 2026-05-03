"""Tasks ERP connector."""
from typing import List, Dict, Any
from datetime import datetime, timedelta
from app.connectors.base import BaseConnector
from app.models.schemas import TaskRecord, TaskStatus
from app.models.mock_data import MOCK_TASKS
from app.core.logging import logger

class TasksConnector(BaseConnector):
    """Connector for employee task data."""

    def __init__(self):
        super().__init__("tasks")

    async def fetch(self, **filters) -> List[Dict[str, Any]]:
        """Fetch task data from ERP (mock implementation)."""
        logger.info(f"Fetching tasks with filters: {filters}")

        data = []
        for task in MOCK_TASKS:
            match = True
            if 'employee_id' in filters and task.employee_id != filters['employee_id']:
                match = False
            if 'status' in filters and task.status != filters['status']:
                match = False
            if 'start_date' in filters and task.assigned_at < filters['start_date']:
                match = False

            if match:
                data.append({
                    "task_id": task.task_id,
                    "employee_id": task.employee_id,
                    "description": task.description,
                    "status": task.status.value,
                    "assigned_at": task.assigned_at.isoformat(),
                    "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                    "previous_assignee": task.previous_assignee,
                    "source_system": task.source_system
                })

        return data

    def normalize(self, raw_data: List[Dict]) -> List[TaskRecord]:
        """Normalize to canonical TaskRecord."""
        records = []
        for item in raw_data:
            records.append(TaskRecord(
                task_id=item["task_id"],
                employee_id=item["employee_id"],
                description=item["description"],
                status=TaskStatus(item["status"]),
                assigned_at=datetime.fromisoformat(item["assigned_at"]),
                completed_at=datetime.fromisoformat(item["completed_at"]) if item["completed_at"] else None,
                previous_assignee=item.get("previous_assignee"),
                source_system=item.get("source_system", "erp_v1")
            ))
        return records

    async def get_completion_stats(self, days: int = 30) -> Dict[str, Any]:
        """Get task completion statistics."""
        start_date = datetime.now() - timedelta(days=days)
        records = await self.get(start_date=start_date)

        total = len(records)
        completed = sum(1 for r in records if r.status == TaskStatus.COMPLETED)
        pending = sum(1 for r in records if r.status == TaskStatus.PENDING)
        in_progress = sum(1 for r in records if r.status == TaskStatus.IN_PROGRESS)
        reassigned = sum(1 for r in records if r.status == TaskStatus.REASSIGNED)

        # Calculate completion rate
        completion_rate = (completed / total * 100) if total > 0 else 0

        # Average completion time
        completion_times = []
        for r in records:
            if r.completed_at and r.assigned_at:
                duration = (r.completed_at - r.assigned_at).total_seconds() / 3600
                completion_times.append(duration)

        avg_completion_time = sum(completion_times) / len(completion_times) if completion_times else 0

        return {
            "total_tasks": total,
            "completed": completed,
            "pending": pending,
            "in_progress": in_progress,
            "reassigned": reassigned,
            "completion_rate": round(completion_rate, 1),
            "avg_completion_hours": round(avg_completion_time, 1)
        }

    async def get_reassignment_history(self) -> List[Dict]:
        """Get tasks that were reassigned."""
        records = await self.get()
        reassigned = [r for r in records if r.previous_assignee]

        return [
            {
                "task_id": r.task_id,
                "current_assignee": r.employee_id,
                "previous_assignee": r.previous_assignee,
                "description": r.description,
                "assigned_at": r.assigned_at.isoformat()
            }
            for r in reassigned
        ]
