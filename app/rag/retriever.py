"""Document retrieval with hybrid search (vector + BM25)."""
from typing import List, Dict, Any, Optional
import numpy as np
from rank_bm25 import BM25Okapi
from app.core.config import get_settings
from app.core.logging import logger
from app.rag.embeddings import EmbeddingManager

class Retriever:
    """Hybrid retriever combining dense and sparse search."""

    def __init__(self):
        self.settings = get_settings()
        self.embedding_manager = EmbeddingManager()
        self.documents: List[Dict[str, Any]] = []
        self.bm25: Optional[BM25Okapi] = None
        self._index_built = False

    def add_documents(self, documents: List[Dict[str, Any]]):
        """Add documents to the retrieval index."""
        self.documents.extend(documents)
        self._build_bm25()
        self._index_built = True
        logger.info(f"Added {len(documents)} documents to retriever. Total: {len(self.documents)}")

    def _build_bm25(self):
        """Build BM25 index for lexical search."""
        tokenized = [doc["text"].lower().split() for doc in self.documents]
        self.bm25 = BM25Okapi(tokenized)

    async def retrieve(self, query: str, domain: Optional[str] = None, top_k: int = 5) -> List[Dict[str, Any]]:
        """Perform hybrid retrieval."""
        if not self._index_built:
            logger.warning("Retriever index not built, returning empty")
            return []

        # Filter by domain if specified
        candidates = self.documents
        if domain:
            candidates = [d for d in self.documents if d.get("metadata", {}).get("domain") == domain]

        if not candidates:
            return []

        # Dense retrieval
        query_embedding = await self.embedding_manager.embed_text(query)

        dense_scores = []
        for doc in candidates:
            doc_embedding = doc.get("embedding")
            if doc_embedding:
                score = self.embedding_manager.cosine_similarity(query_embedding, doc_embedding)
            else:
                score = 0.0
            dense_scores.append(score)

        # Sparse retrieval (BM25)
        if self.bm25:
            tokenized_query = query.lower().split()
            # Rebuild BM25 for filtered candidates
            filtered_tokenized = [doc["text"].lower().split() for doc in candidates]
            filtered_bm25 = BM25Okapi(filtered_tokenized)
            sparse_scores = filtered_bm25.get_scores(tokenized_query)
        else:
            sparse_scores = [0.0] * len(candidates)

        # Normalize scores
        dense_scores = np.array(dense_scores)
        sparse_scores = np.array(sparse_scores)

        if len(dense_scores) > 0:
            dense_scores = (dense_scores - dense_scores.min()) / (dense_scores.max() - dense_scores.min() + 1e-8)
        if len(sparse_scores) > 0:
            sparse_scores = (sparse_scores - sparse_scores.min()) / (sparse_scores.max() - sparse_scores.min() + 1e-8)

        # Combine scores (alpha weighting)
        alpha = 0.7  # Weight for dense retrieval
        combined_scores = alpha * dense_scores + (1 - alpha) * sparse_scores

        # Get top-k
        top_indices = np.argsort(combined_scores)[::-1][:top_k]

        results = []
        for idx in top_indices:
            if combined_scores[idx] > 0.1:  # Minimum threshold
                doc = candidates[idx].copy()
                doc["retrieval_score"] = float(combined_scores[idx])
                results.append(doc)

        return results

    def get_schema_docs(self) -> List[Dict[str, Any]]:
        """Get ERP schema documentation chunks."""
        schema_docs = [
            {
                "id": "schema_sales_1",
                "text": "Sales table (sales): Contains order data with fields: sale_id (string, PK), sku (string, FK to products), quantity (integer), revenue (decimal), region (string), timestamp (datetime), source_system (string). Indexes on sku and timestamp for fast lookups.",
                "metadata": {"domain": "sales", "doc_type": "schema", "source_url": "internal/wiki/sales"},
                "embedding": None
            },
            {
                "id": "schema_inventory_1",
                "text": "Inventory table (inventory): Tracks stock levels per SKU per warehouse. Fields: sku (string), warehouse_id (string), quantity_on_hand (integer), reorder_point (integer), last_updated (datetime). Critical for stockout prevention.",
                "metadata": {"domain": "inventory", "doc_type": "schema", "source_url": "internal/wiki/inventory"},
                "embedding": None
            },
            {
                "id": "schema_tasks_1",
                "text": "Tasks table (tasks): Employee task assignments. Fields: task_id (string, PK), employee_id (string), description (text), status (enum: pending, in_progress, completed, reassigned), assigned_at (datetime), completed_at (datetime), previous_assignee (string, nullable).",
                "metadata": {"domain": "tasks", "doc_type": "schema", "source_url": "internal/wiki/tasks"},
                "embedding": None
            },
            {
                "id": "schema_commissions_1",
                "text": "Commissions table (commissions): Sales rep payouts. Fields: commission_id (string, PK), employee_id (string), sale_id (string, FK), amount (decimal), period (string, e.g., '2026-Q1'). Used for rep performance analysis.",
                "metadata": {"domain": "commissions", "doc_type": "schema", "source_url": "internal/wiki/commissions"},
                "embedding": None
            },
            {
                "id": "api_sales_1",
                "text": "GET /api/sales - Retrieve sales orders. Query params: sku (filter by product), region (filter by region), start_date/end_date (date range). Returns: list of SaleRecord objects. Rate limit: 1000 req/min.",
                "metadata": {"domain": "sales", "doc_type": "api_doc", "source_url": "internal/api/docs"},
                "embedding": None
            },
            {
                "id": "api_inventory_1",
                "text": "GET /api/inventory - Retrieve stock levels. Query params: sku, warehouse_id. Returns: list of InventoryRecord with quantity_on_hand and reorder_point. Use for real-time stock checks.",
                "metadata": {"domain": "inventory", "doc_type": "api_doc", "source_url": "internal/api/docs"},
                "embedding": None
            },
            {
                "id": "faq_1",
                "text": "Q: How do I check low stock items? A: Query inventory where quantity_on_hand <= reorder_point. The system will flag these as LOW_STOCK status. Consider setting up automated reorder alerts.",
                "metadata": {"domain": "inventory", "doc_type": "faq", "source_url": "internal/faq"},
                "embedding": None
            },
            {
                "id": "faq_2",
                "text": "Q: What does 'reassigned' task status mean? A: A task was transferred from one employee to another. The previous_assignee field tracks the original assignee. This is common during shift changes or workload rebalancing.",
                "metadata": {"domain": "tasks", "doc_type": "faq", "source_url": "internal/faq"},
                "embedding": None
            },
        ]
        return schema_docs
