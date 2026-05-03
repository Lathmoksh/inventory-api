"""Unit tests for RAG components."""
import pytest
from app.rag.query_analyzer import QueryAnalyzer
from app.rag.retriever import Retriever
from app.rag.embeddings import EmbeddingManager

@pytest.mark.asyncio
async def test_query_analyzer_intent():
    analyzer = QueryAnalyzer()
    result = analyzer.analyze("What were top selling products last month?")
    assert result["intent"] == "sales_query"
    assert result["entities"]["time_range"]["description"] == "last month"

@pytest.mark.asyncio
async def test_query_analyzer_sku_extraction():
    analyzer = QueryAnalyzer()
    result = analyzer.analyze("How many SKU-4492 in Warehouse B?")
    assert "SKU-4492" in result["entities"]["skus"]

@pytest.mark.asyncio
async def test_retriever_schema_docs():
    retriever = Retriever()
    docs = retriever.get_schema_docs()
    assert len(docs) > 0
    assert all("metadata" in d for d in docs)

@pytest.mark.asyncio
async def test_embedding_manager():
    manager = EmbeddingManager()
    embedding = await manager.embed_text("test query")
    assert len(embedding) > 0
    assert isinstance(embedding, list)
