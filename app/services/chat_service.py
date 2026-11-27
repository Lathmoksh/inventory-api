"""Chat service orchestrating RAG pipeline."""
from typing import Dict, Any
from app.rag.query_analyzer import QueryAnalyzer
from app.rag.retriever import Retriever
from app.rag.generator import ResponseGenerator
from app.rag.embeddings import EmbeddingManager

class ChatService:
    """Orchestrates the full RAG pipeline for chat queries."""

    def __init__(self):
        self.query_analyzer = QueryAnalyzer()
        self.retriever = Retriever()
        self.generator = ResponseGenerator()
        self.embeddings = EmbeddingManager()

    async def process_query(self, query: str, session_id: str) -> Dict[str, Any]:
        """Process a natural language query through the RAG pipeline."""
        # 1. Analyze query
        analysis = self.query_analyzer.analyze(query)

        # 2. Retrieve relevant context
        domain = self._map_intent_to_domain(analysis["intent"])
        chunks = await self.retriever.retrieve(query, domain=domain)

        # 3. Fetch live data from connectors
        try:
            from app.api.routes import fetch_live_data
            live_data = await fetch_live_data(
                intent=analysis["intent"],
                entities=analysis["entities"],
                original_query=query
            )
        except Exception:
            live_data = {}

        # 4. Generate response
        response = await self.generator.generate(
            query=query,
            retrieved_chunks=chunks,
            live_data=live_data,
            session_id=session_id
        )

        return response

    def _map_intent_to_domain(self, intent: str) -> str:
        """Map query intent to data domain."""
        mapping = {
            "sales_query": "sales",
            "inventory_query": "inventory",
            "task_query": "tasks",
            "commission_query": "commissions"
        }
        return mapping.get(intent, None)
