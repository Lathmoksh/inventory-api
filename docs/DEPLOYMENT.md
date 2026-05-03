# Deployment Guide

## Local Development

### Option 1: Python Virtual Environment

```bash
# Clone repository
git clone <repo-url>
cd erp-intelligence-layer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
export OPENAI_API_KEY="your-key-here"
export JWT_SECRET="your-secret-here"
export REDIS_URL="redis://localhost:6379"

# Start Redis (if not using Docker)
redis-server

# Run application
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Option 2: Docker Compose (Recommended)

```bash
# Set environment variables
export OPENAI_API_KEY="your-key-here"
export JWT_SECRET="your-secret-here"

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f api

# Stop services
docker-compose down
```

Services started:
- API: http://localhost:8000
- Chroma DB: http://localhost:8001
- Redis: localhost:6379

## Production Deployment

### AWS ECS/Fargate

1. **Build and push image:**
```bash
aws ecr get-login-password | docker login --username AWS --password-stdin <account>.dkr.ecr.<region>.amazonaws.com
docker build -t erp-intelligence .
docker tag erp-intelligence:latest <account>.dkr.ecr.<region>.amazonaws.com/erp-intelligence:latest
docker push <account>.dkr.ecr.<region>.amazonaws.com/erp-intelligence:latest
```

2. **Infrastructure requirements:**
   - ECS Cluster with Fargate
   - Application Load Balancer
   - ElastiCache Redis (cluster mode)
   - Pinecone or AWS OpenSearch for vector DB
   - Secrets Manager for API keys

3. **Environment variables:**
```bash
OPENAI_API_KEY=arn:aws:secretsmanager:...  # Use Secrets Manager
JWT_SECRET=<strong-random-secret>
REDIS_URL=redis://<elasticache-endpoint>:6379
CHROMA_HOST=<pinecone-or-opensearch-endpoint>
ENVIRONMENT=production
LOG_LEVEL=WARNING
```

### Kubernetes

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: erp-intelligence
spec:
  replicas: 3
  selector:
    matchLabels:
      app: erp-intelligence
  template:
    metadata:
      labels:
        app: erp-intelligence
    spec:
      containers:
      - name: api
        image: erp-intelligence:latest
        ports:
        - containerPort: 8000
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: api-secrets
              key: openai-key
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: erp-intelligence
spec:
  selector:
    app: erp-intelligence
  ports:
  - port: 80
    targetPort: 8000
  type: ClusterIP
```

### Scaling Considerations

| Component | Scaling Strategy |
|-----------|-----------------|
| FastAPI API | Horizontal pod autoscaling (CPU > 70%) |
| Redis | Redis Cluster or ElastiCache |
| Vector DB | Pinecone serverless or dedicated Chroma cluster |
| Celery Workers | Horizontal scaling based on queue depth |
| LLM Calls | Rate limiting + request batching |

### Monitoring

```python
# Add to app/core/logging.py for production
from prometheus_client import Counter, Histogram

REQUEST_COUNT = Counter('erp_requests_total', 'Total requests', ['method', 'endpoint'])
REQUEST_LATENCY = Histogram('erp_request_duration_seconds', 'Request latency')
CHAT_LATENCY = Histogram('erp_chat_latency_seconds', 'Chat endpoint latency')
FORECAST_LATENCY = Histogram('erp_forecast_latency_seconds', 'Forecast endpoint latency')
```

### Security Checklist

- [ ] JWT secret rotated regularly
- [ ] API keys stored in Secrets Manager/Vault
- [ ] HTTPS enforced (TLS 1.3)
- [ ] Rate limiting configured
- [ ] Input validation active
- [ ] PII masking in logs
- [ ] Audit logging enabled
- [ ] RBAC implemented
- [ ] Network policies (K8s) / Security groups (AWS)
- [ ] Container scanning (Trivy/Snyk)
