# Architecture Documentation

## System Components

### 1. API Gateway (FastAPI)
- Stateless design for horizontal scaling
- Auto-generated OpenAPI/Swagger docs
- JWT authentication middleware
- Request validation and sanitization

### 2. RAG Engine
```mermaid
graph LR
    A[User Query] --> B[Query Analyzer]
    B --> C{Intent Detection}
    C -->|Sales| D[Sales Retriever]
    C -->|Inventory| E[Inventory Retriever]
    C -->|Tasks| F[Tasks Retriever]
    C -->|Commissions| G[Commissions Retriever]
    D --> H[Hybrid Search]
    E --> H
    F --> H
    G --> H
    H --> I[Re-ranking]
    I --> J[LLM Prompt]
    J --> K[GPT-4o/Claude]
    K --> L[Grounded Response]
```

### 3. Data Integration Layer
- **Canonical Models**: All ERP data normalized to internal schema
- **Deduplication**: Hash-based + fuzzy matching
- **Conflict Resolution**: Source-priority rules
- **Caching**: Redis with TTL invalidation

### 4. Forecasting Service
```mermaid
graph TD
    A[Historical Sales Data] --> B{Data Volume}
    B -->|>= 14 days| C[Prophet Model]
    B -->|< 14 days| D[Exponential Smoothing]
    B -->|No data| E[Simple Average]
    C --> F[7-Day Forecast]
    D --> F
    E --> F
    F --> G[Anomaly Detection]
    G --> H[Confidence Intervals]
```

## Data Flow

### Chat Query Flow
1. **Preprocessing**: Intent detection, entity extraction, time resolution
2. **Retrieval**: Hybrid search (dense + BM25) over vector DB
3. **Augmentation**: Build prompt with context + live data + history
4. **Generation**: LLM generates grounded response with citations
5. **Post-processing**: Confidence scoring, follow-up suggestions

### Forecast Flow
1. **Data Fetch**: Retrieve 90 days of sales history per SKU
2. **Preprocessing**: Aggregate daily, fill missing dates
3. **Model Selection**: Prophet (default) → Exponential Smoothing (fallback)
4. **Prediction**: Generate 7-day forecast with confidence intervals
5. **Anomaly Check**: Flag significant demand changes

## Edge Case Handling

| Edge Case | Detection | Handling |
|-----------|-----------|----------|
| Duplicate Records | Hash on PK | Merge by timestamp, notify user |
| Conflicting Inventory | Cross-source comparison | Return both values with source labels |
| Demand Spike/Drop | Z-score > 3 | Append warning to forecast |
| Reassigned Tasks | previous_assignee != null | Include full assignment history |
| Vague Product Names | Fuzzy score < 0.8 | Ask clarifying question |
| Missing Time Range | No temporal entity | Default to last 30 days + warning |
| API Timeout | > 5s response | Return cached data or error message |
