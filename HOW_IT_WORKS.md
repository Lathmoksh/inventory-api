# How It Works

A plain-English walkthrough of the ERP Intelligence Layer — what it does, how the pieces fit together, and how to run it.

---

## What This Project Is

It's a chat assistant that sits in front of a manufacturing ERP system. Instead of writing SQL queries or clicking through dashboards, you just ask questions in plain English:

> *"Which products sold the most last month?"*  
> *"Is SKU-4492 running low on stock?"*  
> *"Forecast demand for Widget A over the next 7 days."*

The system figures out what you're asking, pulls the relevant data, and sends it through an LLM (Groq / LLaMA 3) to generate a grounded, readable answer.

---

## The Tech Stack at a Glance

| Layer | Technology | Why |
|---|---|---|
| Web framework | FastAPI (Python) | Fast, async, auto-generates API docs |
| LLM | Groq API — LLaMA 3 8B | Free, fast, good enough for ERP queries |
| Vector database | ChromaDB (local) | Stores embedded docs for semantic search |
| Embeddings | SentenceTransformers | Turns text into numbers for similarity search |
| Forecasting | Statsmodels (Exponential Smoothing) | Predicts next 7 days of demand per SKU |
| Auth | JWT (auto-issued, no login needed) | Secures endpoints; UI handles it automatically |
| Cache | Redis (optional) | Speeds up repeated queries; app works without it |
| Frontend | Vanilla HTML/CSS/JS | Single file, no build step |

---

## Project Structure

```
erp-intelligence-layer/
│
├── app/
│   ├── main.py              ← FastAPI app entry point
│   ├── api/
│   │   └── routes.py        ← All API endpoints (/chat, /forecast, /health)
│   ├── rag/
│   │   ├── query_analyzer.py  ← Understands what the user is asking
│   │   ├── retriever.py       ← Finds relevant docs using vector + keyword search
│   │   ├── generator.py       ← Calls the LLM and formats the response
│   │   └── embeddings.py      ← Converts text to vectors
│   ├── connectors/
│   │   ├── sales.py           ← Pulls sales data
│   │   ├── inventory.py       ← Pulls stock levels
│   │   ├── tasks.py           ← Pulls employee task data
│   │   └── commissions.py     ← Pulls commission records
│   ├── forecasting/
│   │   ├── engine.py          ← Runs the demand forecast model
│   │   └── anomaly.py         ← Flags unusual spikes or drops
│   ├── core/
│   │   ├── config.py          ← Loads settings from .env
│   │   ├── security.py        ← JWT token creation and verification
│   │   ├── cache.py           ← Redis caching layer
│   │   └── logging.py         ← Structured logging
│   ├── models/
│   │   ├── schemas.py         ← Pydantic data models (type-safe request/response)
│   │   └── mock_data.py       ← Fake ERP data for demo purposes
│   └── static/
│       └── index.html         ← The entire frontend (one file)
│
├── .env                     ← Your API keys and config (never commit this)
├── .env.example             ← Template showing what goes in .env
├── requirements.txt         ← Python dependencies
├── docker-compose.yml       ← Spins up Redis + the app together
└── docs/
    └── ARCHITECTURE.md      ← Deeper technical architecture diagrams
```

---

## How a Chat Request Works (Step by Step)

When you type a question and hit send, here's exactly what happens:

```
You type: "Which items are below reorder point?"
          │
          ▼
1. FRONTEND (index.html)
   - Attaches your JWT token to the request header
   - POSTs to /api/v1/chat

          │
          ▼
2. QUERY ANALYZER (rag/query_analyzer.py)
   - Detects intent → "inventory_query"
   - Extracts entities → no specific SKU, no region
   - Resolves time range → default: last 30 days

          │
          ▼
3. RETRIEVER (rag/retriever.py)
   - Embeds your query as a vector
   - Searches ChromaDB for the most relevant ERP schema docs
   - Also runs a keyword (BM25) search in parallel
   - Returns top 5 most relevant document chunks

          │
          ▼
4. DATA CONNECTOR (connectors/inventory.py)
   - Fetches live inventory data from the mock ERP API
   - Flags items where quantity_on_hand < reorder_point

          │
          ▼
5. RESPONSE GENERATOR (rag/generator.py)
   - Builds a prompt combining:
       • The retrieved schema docs (context)
       • The live inventory data
       • Last 3 turns of conversation history
   - Sends to Groq API → LLaMA 3 model
   - Gets back a readable, grounded answer

          │
          ▼
6. RESPONSE returns to the frontend with:
   - answer         → the text response
   - confidence     → "high", "partial", "inferred", or "insufficient"
   - sources        → which ERP tables were queried
   - followups      → suggested next questions
   - latency_ms     → how long it took
```

---

## How the Forecast Endpoint Works

When you ask for a demand forecast (or hit `/api/v1/forecast` directly):

1. The system pulls the last 90 days of sales data for each SKU from the mock connector
2. It aggregates daily totals and fills in any missing dates with zeros
3. It fits an **Exponential Smoothing** model (from Statsmodels) to that time series
4. It forecasts the next 7 days and returns predicted demand per day
5. If there isn't enough data (fewer than 5 data points), it falls back to a flat 10-unit estimate

---

## The RAG System Explained Simply

**RAG** stands for Retrieval-Augmented Generation. Instead of asking the LLM to answer from memory (which leads to hallucinations), we:

1. **Store knowledge** — ERP schema documentation, field descriptions, and example queries are split into chunks and stored in ChromaDB as vectors.
2. **Retrieve relevant chunks** — When you ask a question, we find the top 5 most relevant chunks using similarity search.
3. **Inject into the prompt** — Those chunks get pasted into the LLM's context window along with your question.
4. **Generate a grounded answer** — The LLM is instructed: *"Only answer from the context provided. If you don't know, say so."*

This means every answer is traceable back to actual ERP data — no guessing.

---

## Authentication (You Don't Need to Do Anything)

The app uses JWT tokens for API security, but you never have to think about it:

- When the frontend loads, it automatically calls `POST /api/v1/auth/token`
- The server issues a 24-hour demo token (no login required)
- The token is stored in `localStorage` and attached to every request
- If it expires, the UI refreshes it automatically

For a real production deployment you'd replace this with proper OAuth2, but for demo purposes it's all handled invisibly.

---

## Redis Cache (Optional)

Redis is used to cache frequently accessed data so repeated queries don't re-hit the ERP connectors. If Redis isn't running:

- The app starts fine
- The health check shows `"cache: degraded"` instead of `"healthy"`
- Every query goes directly to the data connectors (slightly slower, but functionally identical)

You do **not** need Redis to run the demo.

---

## Configuration (`.env` file)

All secrets and settings live in `.env` at the project root:

```
GROQ_API_KEY=your-key-here     ← LLM provider key
LLM_PROVIDER=groq              ← Switch to "openai" to use GPT-4o instead
GROQ_MODEL=llama3-8b-8192      ← Or use llama3-70b-8192 for better quality
JWT_SECRET=some-secret-string  ← Signs the auth tokens
REDIS_URL=redis://localhost:6379
ENVIRONMENT=development
```

The settings are loaded by `app/core/config.py` via Pydantic — if a variable is missing, it uses the default defined in that file.

---

## Running It Locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the server
uvicorn app.main:app --reload

# 3. Open in browser
# http://localhost:8000      ← Chat UI
# http://localhost:8000/docs ← Interactive API explorer (Swagger)
```

That's it. The UI auto-authenticates, connects to Groq, and you can start asking questions.

---

## What the Mock Data Covers

Since this is a demo, there's no real ERP backend. The connectors return realistic fake data generated by `app/models/mock_data.py`:

- **Sales** — 90 days of order history across multiple SKUs, regions, and amounts
- **Inventory** — Stock levels for ~20 SKUs across Warehouse A and B, with reorder points
- **Tasks** — Employee task assignments, statuses, and reassignment history
- **Commissions** — Rep payout records with occasional anomalies baked in

All data is deterministic (same seed every time) so results are consistent during demos.

---

## Edge Cases the System Handles

| Situation | What happens |
|---|---|
| Vague product name (e.g. "the red widget") | Fuzzy matches against SKU catalog and asks for clarification |
| No time range specified | Defaults to last 30 days and tells you |
| Multiple conflicting data sources | Returns both values with a flag |
| ERP connector throws an error | Returns cached data with a staleness warning |
| Demand spike detected | Appends an anomaly warning to the forecast response |
| LLM call fails | Falls back to a structured text response built from raw data |
