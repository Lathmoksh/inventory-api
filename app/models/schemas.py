"""Canonical internal data models for ERP data."""
from datetime import datetime
from typing import Optional, List, Dict, Any, Literal
from enum import Enum
from pydantic import BaseModel, Field

class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REASSIGNED = "reassigned"

class ConfidenceLevel(str, Enum):
    HIGH = "high"
    PARTIAL = "partial"
    INFERRED = "inferred"
    INSUFFICIENT = "insufficient"

class SaleRecord(BaseModel):
    """Canonical sales record."""
    sale_id: str
    sku: str
    quantity: int
    revenue: float
    region: str
    timestamp: datetime
    source_system: str = "erp_v1"

class InventoryRecord(BaseModel):
    """Canonical inventory record."""
    sku: str
    warehouse_id: str
    quantity_on_hand: int
    reorder_point: int
    last_updated: datetime
    source_system: str = "erp_v1"

class TaskRecord(BaseModel):
    """Canonical task record."""
    task_id: str
    employee_id: str
    description: str
    status: TaskStatus
    assigned_at: datetime
    completed_at: Optional[datetime] = None
    previous_assignee: Optional[str] = None
    source_system: str = "erp_v1"

class CommissionRecord(BaseModel):
    """Canonical commission record."""
    commission_id: str
    employee_id: str
    sale_id: str
    amount: float
    period: str  # e.g., "2026-Q1"
    source_system: str = "erp_v1"

class DocumentChunk(BaseModel):
    """Vector store document chunk."""
    id: str
    text: str
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class ChatRequest(BaseModel):
    """Chat endpoint request."""
    session_id: str
    message: str
    context: Optional[Dict[str, Any]] = Field(default_factory=dict)

class ChatResponse(BaseModel):
    """Chat endpoint response."""
    response_id: str
    answer: str
    confidence: ConfidenceLevel
    sources: List[Dict[str, Any]]
    suggested_followups: List[str]
    latency_ms: int
    data_quality_flags: List[str] = Field(default_factory=list)

class ForecastRequest(BaseModel):
    """Forecast endpoint request."""
    skus: List[str]
    horizon_days: Optional[int] = 7
    include_intervals: bool = True

class ForecastResult(BaseModel):
    """Individual SKU forecast result."""
    sku: str
    forecast: List[float]
    confidence_interval: Optional[Dict[str, List[float]]] = None
    model_used: str
    last_trained: datetime
    anomaly_flags: List[str] = Field(default_factory=list)

class ForecastResponse(BaseModel):
    """Forecast endpoint response."""
    results: List[ForecastResult]
    generated_at: datetime
    latency_ms: int

class HealthStatus(BaseModel):
    """Health check response."""
    status: str
    version: str
    components: Dict[str, str]
    timestamp: datetime

class FeedbackRequest(BaseModel):
    """Feedback submission request."""
    response_id: str
    rating: Literal["up", "down"]
    comment: Optional[str] = None
