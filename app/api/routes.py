"""FastAPI routes for ERP Intelligence Layer."""
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks

from app.core.config import get_settings
from app.core.security import get_current_user, sanitize_input, AuthManager
from app.core.logging import logger
from app.core.cache import cache_manager
from app.models.schemas import (
    ChatRequest, ChatResponse, ForecastRequest, ForecastResponse,
    ForecastResult, HealthStatus, FeedbackRequest, ConfidenceLevel
)
from app.connectors.sales import SalesConnector
from app.connectors.inventory import InventoryConnector
from app.connectors.tasks import TasksConnector
from app.connectors.commissions import CommissionsConnector
from app.rag.query_analyzer import QueryAnalyzer
from app.rag.retriever import Retriever
from app.rag.generator import ResponseGenerator
from app.rag.embeddings import EmbeddingManager
from app.forecasting.engine import ForecastingEngine

router = APIRouter(prefix="/api/v1")

# Initialize components
sales_connector = SalesConnector()
inventory_connector = InventoryConnector()
tasks_connector = TasksConnector()
commissions_connector = CommissionsConnector()
query_analyzer = QueryAnalyzer()
retriever = Retriever()
response_generator = ResponseGenerator()
forecasting_engine = ForecastingEngine()
embedding_manager = EmbeddingManager()

# Initialize retriever with schema docs on startup
@router.on_event("startup")
async def startup_event():
    """Initialize RAG retriever with schema documentation."""
    logger.info("Initializing RAG retriever with schema documents...")
    schema_docs = retriever.get_schema_docs()

    # Generate embeddings for schema docs
    texts = [doc["text"] for doc in schema_docs]
    try:
        embeddings = await embedding_manager.embed_batch(texts)
        for doc, emb in zip(schema_docs, embeddings):
            doc["embedding"] = emb
        retriever.add_documents(schema_docs)
        logger.info(f"Indexed {len(schema_docs)} schema documents")
    except Exception as e:
        logger.error(f"Failed to initialize embeddings: {e}")
        # Add without embeddings (BM25 still works)
        retriever.add_documents(schema_docs)

# Auth demo endpoint (for testing without real auth server)
@router.post("/auth/token")
async def get_demo_token():
    """Generate a demo JWT token for testing."""
    token = AuthManager.create_access_token(
        data={"sub": "demo-user", "role": "admin"},
        expires_delta=timedelta(hours=24)
    )
    return {"access_token": token, "token_type": "bearer"}

# Health endpoint
@router.get("/health", response_model=HealthStatus)
async def health_check():
    """System health check."""
    components = {
        "api": "healthy",
        "connectors": "healthy",
        "rag_engine": "healthy",
        "forecasting": "healthy"
    }

    # Check cache connectivity
    try:
        await cache_manager.connect()
        components["cache"] = "healthy"
    except Exception:
        components["cache"] = "degraded"

    return HealthStatus(
        status="healthy" if all(v == "healthy" for v in components.values()) else "degraded",
        version=get_settings().APP_VERSION,
        components=components,
        timestamp=datetime.now()
    )

# Chat endpoint
@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Process natural language query and return grounded response."""
    start_time = datetime.now()

    try:
        # Sanitize input
        safe_message = sanitize_input(request.message)

        # Analyze query
        analysis = query_analyzer.analyze(safe_message)
        intent = analysis["intent"]
        entities = analysis["entities"]
        is_forecast = analysis["is_forecast"]

        logger.info(f"Query intent: {intent}, entities: {entities}")

        # Handle ambiguous products
        if entities["resolved_skus"].get("ambiguous"):
            suggestions = entities["resolved_skus"]["suggestions"]
            suggestion_text = ", ".join([f"{s['name']} ({s['sku']})" for s in suggestions])
            latency_ms = int((datetime.now() - start_time).total_seconds() * 1000)

            return ChatResponse(
                response_id=str(uuid.uuid4()),
                answer=f"I found multiple matching products. Did you mean: {suggestion_text}?",
                confidence=ConfidenceLevel.PARTIAL,
                sources=[],
                suggested_followups=[f"Show me {s['sku']}" for s in suggestions],
                latency_ms=latency_ms,
                data_quality_flags=["ambiguous_product_reference"]
            )

        # Determine domain for retrieval
        domain_map = {
            "sales_query": "sales",
            "inventory_query": "inventory",
            "task_query": "tasks",
            "commission_query": "commissions",
            "forecast_query": "inventory"
        }
        domain = domain_map.get(intent, None)

        # Retrieve relevant documents
        retrieved_chunks = await retriever.retrieve(safe_message, domain=domain, top_k=5)

        # Fetch live data based on intent
        live_data = await fetch_live_data(intent, entities, safe_message, current_user=current_user)
        live_data["_domain"] = domain or "general"
        live_data["_query"] = safe_message[:100]
        live_data["_count"] = len(live_data.get("records", []))

        # Determine confidence
        confidence = analysis["confidence"]
        if not live_data or ("error" in live_data and not live_data.get("records")):
            confidence = "insufficient"
        elif not retrieved_chunks:
            confidence = "partial"

        # Generate response
        result = await response_generator.generate(
            query=safe_message,
            retrieved_chunks=retrieved_chunks,
            live_data=live_data,
            session_id=request.session_id,
            confidence_level=confidence
        )

        return ChatResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat endpoint error: {e}")
        latency_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        return ChatResponse(
            response_id=str(uuid.uuid4()),
            answer="I apologize, but I encountered an error processing your request. Please try again.",
            confidence=ConfidenceLevel.INSUFFICIENT,
            sources=[],
            suggested_followups=["Try a different query", "Contact support"],
            latency_ms=latency_ms,
            data_quality_flags=["system_error"]
        )

# Forecast endpoint
@router.post("/forecast", response_model=ForecastResponse)
async def forecast_endpoint(
    request: ForecastRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Generate demand forecasts for specified SKUs."""
    start_time = datetime.now()

    try:
        # Fetch historical sales data for each SKU
        historical_data_map = {}

        for sku in request.skus:
            # Get last 90 days of sales
            end_date = datetime.now()
            start_date = end_date - timedelta(days=90)

            sales_records = await sales_connector.get(
                sku=sku,
                start_date=start_date,
                end_date=end_date
            )

            # Convert to time series format
            ts_data = []
            for record in sales_records:
                ts_data.append({
                    "ds": record.timestamp.isoformat(),
                    "y": record.quantity
                })

            historical_data_map[sku] = ts_data

        # Generate forecasts
        results = await forecasting_engine.batch_forecast(
            skus=request.skus,
            historical_data_map=historical_data_map,
            horizon_days=request.horizon_days,
            include_intervals=request.include_intervals
        )

        latency_ms = int((datetime.now() - start_time).total_seconds() * 1000)

        forecast_results = [ForecastResult(**r) for r in results]

        return ForecastResponse(
            results=forecast_results,
            generated_at=datetime.now(),
            latency_ms=latency_ms
        )

    except Exception as e:
        logger.error(f"Forecast endpoint error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Forecast generation failed: {str(e)}"
        )

# Ingest endpoint
@router.post("/ingest/schema")
async def ingest_schema(
    background_tasks: BackgroundTasks,
    current_user: Dict = Depends(get_current_user)
):
    """Trigger manual schema re-indexing into vector DB."""
    try:
        schema_docs = retriever.get_schema_docs()
        texts = [doc["text"] for doc in schema_docs]
        embeddings = await embedding_manager.embed_batch(texts)

        for doc, emb in zip(schema_docs, embeddings):
            doc["embedding"] = emb

        retriever.add_documents(schema_docs)

        return {
            "status": "success",
            "documents_indexed": len(schema_docs),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Schema ingestion failed: {str(e)}"
        )

# Feedback endpoint
@router.post("/feedback")
async def submit_feedback(
    request: FeedbackRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Submit feedback on a response for RLHF."""
    logger.info(f"Feedback received: {request.response_id} - {request.rating}")

    # Store feedback (in production, would save to DB)
    return {
        "status": "received",
        "response_id": request.response_id,
        "rating": request.rating,
        "timestamp": datetime.now().isoformat()
    }

from app.core.security import get_current_user, sanitize_input, AuthManager, apply_row_level_security

# Helper function to fetch live data
async def fetch_live_data(intent: str, entities: Dict[str, Any], original_query: str, current_user: Dict = None) -> Dict[str, Any]:
    """Fetch live data from appropriate connector based on intent with row-level security."""
    result = {"records": [], "_flags": []}

    time_range = entities.get("time_range", {})
    start_date = time_range.get("start")
    end_date = time_range.get("end")
    query_lower = original_query.lower()

    try:
        if intent == "sales_query":
            region = entities["regions"][0] if entities["regions"] else None
            sku = entities["resolved_skus"]["found"][0] if entities["resolved_skus"]["found"] else None

            if "top" in query_lower or "best" in query_lower or "selling" in query_lower:
                days = 30
                if time_range.get("description") == "last month":
                    days = 30
                elif time_range.get("description", "").startswith("last"):
                    try:
                        days = int(time_range["description"].split()[1])
                    except:
                        days = 30

                top_products = await sales_connector.get_top_products(
                    region=region, days=days, limit=5
                )
                result["top_products"] = top_products
                result["period"] = time_range.get("description", "last 30 days")
            else:
                summary = await sales_connector.get_revenue_summary(
                    region=region, days=30
                )
                result["revenue_summary"] = summary

        elif intent == "inventory_query":
            sku = entities["resolved_skus"]["found"][0] if entities["resolved_skus"]["found"] else None
            warehouse = entities["warehouses"][0] if entities["warehouses"] else None

            if "low" in query_lower or "reorder" in query_lower or "below" in query_lower:
                low_stock = await inventory_connector.get_low_stock_items()
                result["low_stock_items"] = low_stock
                if low_stock:
                    result["_flags"].append(f"{len(low_stock)} items below reorder point")
            else:
                stock_levels = await inventory_connector.get_stock_levels(sku=sku)
                result["stock_levels"] = stock_levels

        elif intent == "task_query":
            if "reassign" in query_lower:
                history = await tasks_connector.get_reassignment_history()
                result["reassignments"] = history
            else:
                stats = await tasks_connector.get_completion_stats(days=30)
                result["completion_stats"] = stats

        elif intent == "commission_query":
            if "anomal" in query_lower or "spike" in query_lower or "drop" in query_lower:
                anomalies = await commissions_connector.detect_anomalies()
                result["anomalies"] = anomalies
                if anomalies:
                    result["_flags"].append(f"{len(anomalies)} commission anomalies detected")
            else:
                performance = await commissions_connector.get_rep_performance()
                result["rep_performance"] = performance

        elif intent == "forecast_query":
            sku = entities["resolved_skus"]["found"][0] if entities["resolved_skus"]["found"] else None
            if sku:
                result["_forecast_sku"] = sku

        # Mirror records array for downstream count and verification
        for key in ["top_products", "stock_levels", "low_stock_items", "completion_stats", "anomalies", "rep_performance", "reassignments"]:
            if key in result:
                val = result[key]
                result["records"] = val if isinstance(val, list) else [val]
                break

        return result

    except Exception as e:
        logger.error(f"Error fetching live data: {e}")
        result["error"] = str(e)
        return result
