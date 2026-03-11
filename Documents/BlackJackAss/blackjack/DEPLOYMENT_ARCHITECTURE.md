# Phase 1 Deployment Architecture Guide

## Critical Decision: Worker Strategy

### The Problem
FastAPI with multiple workers creates **per-worker in-memory sessions**. If a user's request hits Worker A, then Worker B, they'll see a different session state (or "session not found").

```
User Request 1 → Load Balancer → Worker A (creates session in Worker A's memory)
User Request 2 → Load Balancer → Worker B (session not found in Worker B's memory)
                                    ↓
                            User loses session
```

### Three Options

#### Option 1: Single Worker (MVP Recommended ✅)
**Best for**: Early stage, < 100 concurrent users, simplicity

**Pros**:
- No session fragmentation
- No shared storage needed
- Easiest to debug
- Lowest latency
- Perfect for MVP

**Cons**:
- Single point of failure
- Can't scale horizontally
- One worker can handle ~100-500 concurrent users

**Setup**:
```bash
# Single worker (default)
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
```

**Recommendation**: Use this for Phase 1 MVP. Revisit when you hit 100+ concurrent users.

---

#### Option 2: Sticky Sessions (Fragile ⚠️)
**Best for**: Temporary scaling, not recommended for production

**Pros**:
- Minimal code changes
- Works with multiple workers
- Better than nothing

**Cons**:
- Fragile (if worker dies, user loses session)
- Load balancer must support sticky sessions
- Doesn't survive deployments
- Hard to debug

**Setup** (Nginx):
```nginx
upstream backend {
    least_conn;  # or ip_hash for sticky sessions
    server localhost:8001;
    server localhost:8002;
    server localhost:8003;
}

server {
    listen 80;
    location /api {
        proxy_pass http://backend;
        proxy_set_header X-Forwarded-For $remote_addr;
    }
}
```

**Not Recommended**: Only use if you need quick horizontal scaling and can tolerate session loss.

---

#### Option 3: Shared Storage (Production Ready ✅)
**Best for**: Production, > 100 concurrent users, high availability

**Pros**:
- Any worker can serve any user
- Survives worker crashes
- Survives deployments
- True horizontal scaling
- Production-grade

**Cons**:
- More complex setup
- Requires external storage (Redis, Postgres, SQLite file)
- Slightly higher latency
- More moving parts

**Three Sub-Options**:

##### 3a. SQLite File Per Session (Simplest Shared Storage)
```python
# backend/stores.py - Already implemented!
class TempSqliteEventStore(EventStore):
    """SQLite-backed event store (one file per session)"""
    def __init__(self, session_id: str, use_memory: bool = False):
        self.db_path = f".kiro/sessions/{session_id}.db"
        # Creates one .db file per session
```

**Pros**:
- No external dependencies
- Works on any filesystem
- Easy to backup
- Already implemented in your code

**Cons**:
- File I/O slower than memory
- Doesn't work across multiple machines
- Need shared filesystem for multi-server

**Setup**:
```python
# In SessionManager.create_session()
if storage == "tempdb":
    event_store = TempSqliteEventStore(session_id=session_id, use_memory=False)
```

**Recommendation**: Use this for MVP if you need persistence. Upgrade to Redis/Postgres later.

---

##### 3b. Redis (Fast, Distributed)
```python
# Pseudo-code (not yet implemented)
import redis

class RedisEventStore(EventStore):
    def __init__(self, session_id: str):
        self.redis = redis.Redis(host='localhost', port=6379)
        self.key = f"session:{session_id}:events"
    
    async def append(self, event: dict):
        self.redis.rpush(self.key, json.dumps(event))
    
    async def get_all(self):
        events = self.redis.lrange(self.key, 0, -1)
        return [json.loads(e) for e in events]
```

**Pros**:
- Very fast (in-memory)
- Works across multiple machines
- Built-in TTL for auto-cleanup
- Scales to thousands of concurrent users

**Cons**:
- Requires Redis server
- Data lost if Redis crashes (unless persistence enabled)
- More infrastructure

**Setup**:
```bash
# Install Redis
brew install redis  # macOS
# or docker run -d -p 6379:6379 redis:latest

# Start Redis
redis-server
```

**Recommendation**: Use this for production at scale (> 1000 concurrent users).

---

##### 3c. Postgres (Durable, Queryable)
```python
# Pseudo-code (not yet implemented)
import asyncpg

class PostgresEventStore(EventStore):
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.pool = None  # Initialized at startup
    
    async def append(self, event: dict):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO events (session_id, event_data) VALUES ($1, $2)",
                self.session_id, json.dumps(event)
            )
```

**Pros**:
- Durable (survives crashes)
- Queryable (can analyze events)
- Works across multiple machines
- Scales to millions of events

**Cons**:
- Requires Postgres server
- Slower than Redis
- More infrastructure

**Setup**:
```bash
# Install Postgres
brew install postgresql  # macOS
# or docker run -d -p 5432:5432 postgres:latest

# Create events table
psql -c "CREATE TABLE events (
    id SERIAL PRIMARY KEY,
    session_id UUID,
    event_data JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);"
```

**Recommendation**: Use this for production if you need durability and queryability.

---

## Recommended Deployment Paths

### Path 1: MVP (Phase 1 - Now)
```
┌─────────────┐
│   Nginx     │ (reverse proxy)
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────┐
│  FastAPI (1 worker)             │
│  - In-memory sessions           │
│  - No shared storage needed     │
│  - Simple, fast, reliable       │
└──────┬──────────────────────────┘
       │
       ▼
   (No external storage)
```

**Setup**:
```bash
# Backend
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1

# Frontend
npm run build
# Serve from Nginx
```

**Capacity**: ~100 concurrent users, ~10k hands/session

---

### Path 2: Scaled MVP (Phase 1 - Later)
```
┌─────────────┐
│   Nginx     │ (load balancer)
└──────┬──────┘
       │
   ┌───┴───┐
   ▼       ▼
┌─────┐ ┌─────┐
│ W1  │ │ W2  │ (multiple workers)
│ W3  │ │ W4  │
└──┬──┘ └──┬──┘
   │       │
   └───┬───┘
       ▼
┌──────────────────────────────────┐
│  Shared Storage (SQLite files)   │
│  - One .db file per session      │
│  - Shared filesystem (NFS/EBS)   │
│  - Any worker can serve any user │
└──────────────────────────────────┘
```

**Setup**:
```bash
# Backend (multiple workers)
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4

# Sessions stored in shared filesystem
# .kiro/sessions/{session_id}.db
```

**Capacity**: ~500 concurrent users, ~100k hands/session

---

### Path 3: Production (Phase 2+)
```
┌─────────────┐
│   Nginx     │ (load balancer)
└──────┬──────┘
       │
   ┌───┴───┐
   ▼       ▼
┌─────┐ ┌─────┐
│ W1  │ │ W2  │ (multiple workers)
│ W3  │ │ W4  │
└──┬──┘ └──┬──┘
   │       │
   └───┬───┘
       ▼
┌──────────────────────────────────┐
│  Redis (fast, distributed)       │
│  - Session events in Redis       │
│  - Postgres for durability       │
│  - Any worker can serve any user │
└──────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│  Postgres (durable storage)      │
│  - Archive events                │
│  - Query analytics               │
│  - Backup/restore                │
└──────────────────────────────────┘
```

**Setup**:
```bash
# Backend (multiple workers)
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 8

# Sessions stored in Redis
# Archived to Postgres
```

**Capacity**: ~5000+ concurrent users, unlimited hands/session

---

## Implementation Guide

### Step 1: MVP Deployment (Now)

#### 1.1 Backend Setup
```bash
# Install dependencies
cd backend
pip install -r requirements.txt

# Run with 1 worker
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
```

#### 1.2 Frontend Setup
```bash
# Build frontend
cd frontend
npm install
npm run build

# Output: frontend/dist/
```

#### 1.3 Nginx Configuration
```nginx
# /etc/nginx/sites-available/blackjack

upstream backend {
    server localhost:8000;  # Single worker
}

server {
    listen 80;
    server_name blackjack.example.com;

    # Frontend (static files)
    location / {
        root /var/www/blackjack/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # Backend API
    location /api {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts for long-running simulations
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Health check
    location /health {
        proxy_pass http://backend;
    }
}
```

#### 1.4 Systemd Service
```ini
# /etc/systemd/system/blackjack-backend.service

[Unit]
Description=BlackJack Backend
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/blackjack/backend
ExecStart=/usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start
sudo systemctl enable blackjack-backend
sudo systemctl start blackjack-backend
sudo systemctl status blackjack-backend
```

---

### Step 2: Scaled MVP (When Needed)

#### 2.1 Enable SQLite Storage
```python
# In frontend DataInput or SimulatePanel
# When creating session, use storage="tempdb"

response = await fetch("/api/sessions", {
    method: "POST",
    body: JSON.stringify({
        type: "manual",
        storage: "tempdb",  # Use SQLite instead of memory
        rolling_limit: 50000
    })
})
```

#### 2.2 Shared Filesystem Setup
```bash
# Mount NFS on all servers
sudo mount -t nfs server:/var/www/blackjack/sessions /var/www/blackjack/sessions

# Or use EBS (AWS)
# Or use S3 (AWS) with s3fs
```

#### 2.3 Multiple Workers
```bash
# Run with 4 workers
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

#### 2.4 Nginx Load Balancing
```nginx
upstream backend {
    least_conn;  # Load balance by least connections
    server localhost:8001;
    server localhost:8002;
    server localhost:8003;
    server localhost:8004;
}

server {
    listen 80;
    location /api {
        proxy_pass http://backend;
        # ... rest of config
    }
}
```

---

### Step 3: Production (Phase 2+)

#### 3.1 Redis Setup
```bash
# Install Redis
brew install redis
# or
docker run -d -p 6379:6379 redis:latest

# Start Redis
redis-server
```

#### 3.2 Implement RedisEventStore
```python
# backend/stores.py - Add this class

import redis
import json

class RedisEventStore(EventStore):
    def __init__(self, session_id: str):
        self.redis = redis.Redis(host='localhost', port=6379, decode_responses=True)
        self.key = f"session:{session_id}:events"
        self.ttl = 86400 * 7  # 7 days
    
    async def append(self, event: dict) -> None:
        self.redis.rpush(self.key, json.dumps(event))
        self.redis.expire(self.key, self.ttl)
    
    async def get_all(self) -> list:
        events = self.redis.lrange(self.key, 0, -1)
        return [json.loads(e) for e in events]
    
    async def clear(self) -> None:
        self.redis.delete(self.key)
```

#### 3.3 Update SessionManager
```python
# backend/sessions.py

async def create_session(
    self,
    session_type: str = "manual",
    storage: str = "memory",
    rolling_limit: int = 5000
) -> StatsSession:
    session_id = str(uuid.uuid4())
    
    if storage == "memory":
        event_store = MemoryEventStore(limit=rolling_limit)
    elif storage == "tempdb":
        event_store = TempSqliteEventStore(session_id=session_id, use_memory=False)
    elif storage == "redis":
        event_store = RedisEventStore(session_id=session_id)
    else:
        raise ValueError(f"Unknown storage type: {storage}")
    
    # ... rest of method
```

#### 3.4 Postgres Setup
```bash
# Install Postgres
brew install postgresql
# or
docker run -d -p 5432:5432 postgres:latest

# Create events table
psql -c "CREATE TABLE events (
    id SERIAL PRIMARY KEY,
    session_id UUID,
    event_data JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_session_id (session_id)
);"
```

---

## Monitoring & Observability

### Health Checks
```python
# backend/main.py - Already implemented

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/health/ready")
async def ready():
    # Check dependencies (Redis, Postgres, etc.)
    return {"ready": True}
```

### Logging
```python
# backend/main.py - Add logging

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.post("/api/sessions/{session_id}/simulate")
async def simulate_session(session_id: str, req: SimulateRequest):
    logger.info(f"Simulating {req.num_hands} hands for session {session_id}")
    # ... rest of endpoint
```

### Metrics
```python
# backend/main.py - Add Prometheus metrics

from prometheus_client import Counter, Histogram, generate_latest

simulate_counter = Counter('simulate_total', 'Total simulations')
simulate_duration = Histogram('simulate_duration_seconds', 'Simulation duration')

@app.post("/api/phase1/sessions/{session_id}/simulate")
async def simulate_session(session_id: str, req: SimulateRequest):
    with simulate_duration.time():
        # ... simulation code
        simulate_counter.inc()

@app.get("/metrics")
async def metrics():
    return generate_latest()
```

---

## Capacity Planning

### Single Worker (MVP)
- **Concurrent Users**: ~100
- **Hands/Session**: ~10k
- **Memory**: ~500 MB
- **CPU**: 1 core
- **Throughput**: ~1000 hands/sec

### 4 Workers + SQLite
- **Concurrent Users**: ~500
- **Hands/Session**: ~100k
- **Memory**: ~2 GB
- **CPU**: 4 cores
- **Throughput**: ~4000 hands/sec

### 8 Workers + Redis + Postgres
- **Concurrent Users**: ~5000
- **Hands/Session**: ~1M
- **Memory**: ~8 GB (Redis) + 4 GB (Workers)
- **CPU**: 8 cores
- **Throughput**: ~8000 hands/sec

---

## Deployment Checklist

### Pre-Deployment
- [ ] All imports use relative paths (`.models`, `.rules`, etc.)
- [ ] Backend runs without errors: `uvicorn main:app --reload`
- [ ] Frontend builds: `npm run build`
- [ ] E2E tests pass: `python test_e2e.py`
- [ ] No hardcoded localhost URLs (use relative paths)

### Deployment
- [ ] Backend running on production server
- [ ] Frontend built and served by Nginx
- [ ] CORS configured correctly
- [ ] Health checks passing
- [ ] Logs being collected
- [ ] Monitoring/alerts set up

### Post-Deployment
- [ ] Test core flows in production
- [ ] Monitor error rates
- [ ] Monitor response times
- [ ] Monitor memory usage
- [ ] Set up auto-scaling (if needed)

---

## Troubleshooting

### Sessions Lost After Deployment
**Cause**: Multiple workers, in-memory storage
**Solution**: Use SQLite or Redis storage

### High Memory Usage
**Cause**: Rolling limit too high, or memory store with many sessions
**Solution**: Lower rolling_limit, use tempdb/redis, or add more workers

### Slow Simulations
**Cause**: CPU-bound, not enough cores
**Solution**: Add more workers, or optimize simulator

### CORS Errors
**Cause**: Frontend and backend on different domains
**Solution**: Configure CORS in backend, or use reverse proxy

---

## Recommendation Summary

| Phase | Workers | Storage | Capacity | Complexity |
|-------|---------|---------|----------|-----------|
| MVP (Now) | 1 | Memory | 100 users | Low |
| Scaled MVP | 4 | SQLite | 500 users | Medium |
| Production | 8+ | Redis + Postgres | 5000+ users | High |

**For Phase 1**: Use **1 worker + memory storage**. It's simple, fast, and sufficient for MVP.

When you hit 100+ concurrent users, switch to **4 workers + SQLite storage** (minimal code changes).

When you hit 1000+ concurrent users, upgrade to **Redis + Postgres** (more infrastructure, but production-grade).

