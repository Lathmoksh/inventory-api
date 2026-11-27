# AI-Powered ERP Intelligence Layer

A natural language query and forecasting system that sits on top of existing manufacturing ERP systems. Built with FastAPI, RAG (Retrieval-Augmented Generation), and time-series forecasting.

## 🎯 Features

- **Natural Language Queries**: Ask questions about sales, inventory, tasks, and commissions in plain English
- **RAG-Based Responses**: All answers are grounded in actual ERP data with source citations
- **Demand Forecasting**: 7-day SKU-level demand predictions using Prophet/Exponential Smoothing
- **Anomaly Detection**: Automatic flagging of demand spikes/drops and commission anomalies
- **Conversation Memory**: Multi-turn conversations with context awareness
- **Edge Case Handling**: Duplicate detection, conflict resolution, ambiguous query clarification

## 🏗️ Architecture

```
┌─────────────────┐
│  Admin User     │
│  (Chat UI/CLI)  │
└────────┬────────┘
         │ HTTP/JSON
         ▼
┌─────────────────────────┐
│  API Gateway (FastAPI)  │
│  /chat  /forecast       │
│  /health /ingest        │
└────────┬────────────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌──────────────┐
│ RAG    │ │ Forecasting  │
│ Engine │ │ Service      │
│        │ │              │
│ Query  │ │ Prophet/     │
│Analyzer│ │ ARIMA        │
│        │ │              │
│Vector  │ │ Anomaly      │
│Store   │ │ Detection    │
│        │ │              │
│ LLM    │ │              │
└────────┘ └──────────────┘
         │
         ▼
┌─────────────────────────┐
│  Data Integration Layer │
│  Sales | Inventory |    │
│  Tasks | Commissions    │
│         + Redis Cache   │
└─────────────────────────┘
         │
         ▼
┌─────────────────────────┐
│  Existing ERP Backend   │
│  APIs                   │
└─────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Docker & Docker Compose (optional)
- OpenAI API key

### Installation

```bash
# Clone and navigate
cd erp-intelligence-layer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your OPENAI_API_KEY

# Run with Docker Compose (recommended)
docker-compose up -d

# Or run locally
uvicorn app.main:app --reload
```

### API Documentation
Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/api/v1/health

## 📡 API Endpoints

### Chat Endpoint
```bash
curl -X POST "http://localhost:8000/api/v1/chat"   -H "Authorization: Bearer <token>"   -H "Content-Type: application/json"   -d '{
    "session_id": "uuid-v4",
    "message": "What were the top 5 selling SKUs in the Northeast last month?"
  }'
```

### Forecast Endpoint
```bash
curl -X POST "http://localhost:8000/api/v1/forecast"   -H "Authorization: Bearer <token>"   -H "Content-Type: application/json"   -d '{
    "skus": ["SKU-4492", "SKU-1102"],
    "horizon_days": 7,
    "include_intervals": true
  }'
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_rag.py -v
```

## 📊 Supported Queries

### Sales
- "What were top selling products last month?"
- "Show revenue for Q1 2026"
- "How many units of SKU-4492 were sold in the Northeast?"

### Inventory
- "What is the stock level for SKU-4492 in Warehouse B?"
- "Which items are below reorder point?"
- "Show all low stock items"

### Tasks
- "What is the task completion rate?"
- "Show me reassigned tasks"
- "How many pending tasks does EMP-001 have?"

### Commissions
- "What is the total commission for Q1?"
- "Detect any commission anomalies"
- "Show rep performance rankings"

### Forecasting
- "Forecast demand for SKU-4492 next week"
- "Will SKU-1102 stock run out soon?"
- "Predict sales for next 7 days"

## 🔒 Security

- JWT Bearer token authentication on all endpoints
- Input sanitization to prevent prompt injection
- PII masking in logs (employee_id only, no names)
- Rate limiting ready (configure in middleware)

## 🏛️ Project Structure

```
erp-intelligence-layer/
├── app/
│   ├── api/              # FastAPI routes
│   ├── connectors/       # ERP API connectors
│   ├── core/             # Config, security, cache, logging
│   ├── forecasting/      # Prophet/ARIMA models
│   ├── models/           # Pydantic schemas & mock data
│   ├── rag/              # RAG pipeline components
│   ├── services/         # Business logic orchestration
│   └── main.py           # Application entry point
├── tests/                # Unit & integration tests
├── docs/                 # Additional documentation
├── scripts/              # Utility scripts
├── data/                 # Local data storage
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

## 📈 Performance Targets

| Metric | Target |
|--------|--------|
| Chat Response Latency (P95) | < 2 seconds |
| Forecast Generation (single SKU) | < 500 ms |
| API Uptime | ≥ 99.5% |
| Concurrent Users | ≥ 10 sessions |

## 🛠️ Technology Stack

| Layer | Technology |
|-------|-----------|
| API Framework | Python + FastAPI |
| LLM | OpenAI GPT-4o / Claude 3.5 |
| Embeddings | text-embedding-3-large |
| Vector DB | Chroma (local) / Pinecone (cloud) |
| Forecasting | Prophet + Statsmodels |
| Cache | Redis |
| Task Queue | Celery + Redis |
| Deployment | Docker + Docker Compose |

## 📝 License

MIT License - Open Source Enterprise Reference Architecture

## 🤝 Contributing

This is a demonstration project. For production use:
1. Replace mock data with real ERP API connectors
2. Add comprehensive RBAC
3. Implement proper database persistence
4. Add monitoring (Prometheus/Grafana)
5. Set up CI/CD pipelines
