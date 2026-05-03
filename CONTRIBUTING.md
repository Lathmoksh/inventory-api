# Contributing Guide

## Development Workflow

1. **Fork and clone:**
```bash
git clone https://github.com/Lathmoksh/inventory-api.git
cd erp-intelligence-layer
```

2. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

3. **Create branch:**
```bash
git checkout -b feature/your-feature-name
```

4. **Make changes and test:**
```bash
pytest tests/ -v
```

5. **Lint and format:**
```bash
make lint
make format
```

6. **Commit and push:**
```bash
git add .
git commit -m "feat: add your feature"
git push origin feature/your-feature-name
```

## Code Standards

- **Line length:** 120 characters max
- **Type hints:** Required for all function signatures
- **Docstrings:** Google style for all public functions
- **Tests:** Minimum 70% coverage, required for new features
- **Async:** Prefer async/await for I/O operations

## Architecture Decisions

When adding new features:

1. **Connectors:** Inherit from `BaseConnector`, implement `fetch()` and `normalize()`
2. **RAG Components:** Follow the query → retrieve → generate pipeline
3. **Models:** Use Pydantic v2, add to `app/models/schemas.py`
4. **API Endpoints:** Add to `app/api/routes.py`, include auth dependency

## Testing Guidelines

```python
# Unit test example
@pytest.mark.asyncio
async def test_new_feature():
    component = NewComponent()
    result = await component.process("input")
    assert result.expected_field == "expected_value"

# Integration test example
def test_api_endpoint(auth_token):
    response = client.post(
        "/api/v1/new-endpoint",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"field": "value"}
    )
    assert response.status_code == 200
```

## Commit Message Format

```
feat: add new forecasting model
fix: resolve inventory connector timeout
docs: update API documentation
test: add integration tests for chat endpoint
refactor: simplify RAG retriever logic
```
