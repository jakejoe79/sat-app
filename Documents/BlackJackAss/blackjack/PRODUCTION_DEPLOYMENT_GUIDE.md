# Production Deployment Guide - Phase 1 Blackjack Engine

## A. Critical Architecture Decision: Workers & Session Storage

### Problem: In-Memory Sessions with Multiple Workers
When deploying FastAPI with multiple workers (e.g., 4 workers), each worker has its own Python process with separate in-memory state. This causes **session fragmentation**:

```
Request 1 (Create session) → Worker A → session stored in Worker A's memory
Request 2 (Ingest hand)    → Worker B → session NOT found (it's in Worker A)
Result: User loses session or gets 404 errors
```

### Solution Options

#### Option 1: Single Worker (MVP - Recommended)
**Best for**: Early stage, < 100 concurrent users, simple deployment

```bash
# Start with 1 worker
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
```

**Pros**:
- No session fragmentation
- Simple deployment
- Easy debugging
- Sufficient for MVP

**Cons**:
- Single point of failure
- Limited concurrency
- No horizontal scaling

**When to use**: MVP, early testing, < 50 concurrent users

---

#### Option 2: Sticky Sessions (Load Balancer)
**Best for**: Multiple workers with session affinity

```nginx
# Nginx upstream with sticky sessions
upstream backend {
    server localhost:8001;
    server localhost:8002;
    server localhost:8003;
    server localhost:8004;
    
    # Sticky sessions: route by session_id
    hash $cookie_session_id consistent;
}
```

**Pros**:
- Horizontal scaling possible
- No shared storage needed
- Relatively simple

**Cons**:
- Fragile (worker restart = session loss)
- Uneven load distribution
- Requires load balancer support

**When to use**: Multiple workers, but can tolerate occasional session loss

---

#### Option 3: Shared Session Storage (Recommended for Production)
**Best for**: Production, high availability, multiple workers

**Implementation**: Move sessions to persistent storage

```python
# Option 3a: SQLite per session (file-based)
# - Each session gets its own .db file
# - Any worker can read/write
# - No external dependencies

# Option 3b: Redis (in-memory, distributed)
# - Fast, distributed
# - Requires Redis server
# - Good for high concurrency

# Option 3c: PostgreSQL (persistent, scalable)
# - Persistent storage
# - Requires DB server
# - Best for long-term data
```

**Pros**:
- True horizontal scaling
- Session survives worker restart
- Multiple workers can serve same session
- High availability

**Cons**:
- More complex deployment
- External dependencies (Redis/Postgres)
- Slightly higher latency

**When to use**: Production, > 100 concurrent users, high availability required

---

### MVP Recommendation: Single Worker + Optional TempDB

**Deployment Strategy**:
1. **Start with 1 worker** for MVP
2. **Use memory storage** for manual ingestion (fast, simple)
3. **Use tempdb storage** for large simulations (disk-backed, doesn't bloat memory)
4. **Monitor memory usage** - if it grows unbounded, switch to shared storage

**Configuration**:
```python
# In sessions.py - user can choose storage at session creation
session = await session_manager.create_session(
    session_type="manual",
    storage="memory",      # For manual ingestion
    rolling_limit=5000     # Keep last 5000 events
)

# Or for large sims:
session = await session_manager.create_session(
    session_type="sim",
    storage="tempdb",      # SQLite file, disk-backed
    rolling_limit=None     # No limit
)
```

**Scaling Path**:
```
MVP (1 worker, memory)
  ↓
Growth (1 worker, tempdb for large sims)
  ↓
Scale (multiple workers, Redis/Postgres)
```

---

## B. Frontend/Backend Wiring for Production

### Relative API Paths (Recommended)

**Development** (separate domains):
```typescript
// frontend/.env.development
VITE_API_BASE=http://localhost:8000
```

**Production** (behind reverse proxy):
```typescript
// frontend/.env.production
VITE_API_BASE=/api
```

**Implementation**:
```typescript
// frontend/src/api/http.ts
const API_BASE = import.meta.env.VITE_API_BASE || "/api";

export async function http<T>(url: string, options?: RequestInit): Promise<T> {
  const fullUrl = url.startsWith("http") ? url : `${API_BASE}${url}`;
  const response = await fetch(fullUrl, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }
  
  return response.json();
}
```

**Nginx Reverse Proxy**:
```nginx
server {
    listen 80;
    server_name blackjack.example.com;

    # Serve frontend static files
    location / {
        root /var/www/blackjack/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # Proxy API requests to backend
    location /api/ {
        proxy_pass http://localhost:8000/api/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        
        # Timeouts for long-running requests
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Health check endpoint
    location /health {
        proxy_pass http://localhost:8000/health;
    }
}
```

### CORS Configuration (If Separate Domains)

**Backend** (main.py):
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Development
        "https://blackjack.example.com",  # Production
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    max_age=3600,
)
```

**Frontend** (.env):
```
# Development (separate domains)
VITE_API_BASE=http://localhost:8000

# Production (same domain, behind proxy)
VITE_API_BASE=/api
```

---

## C. Build & Deploy Shape (Typical)

### 1. Build Frontend (Static)

```bash
# Build Vite static bundle
cd frontend
npm install
npm run build

# Output: frontend/dist/
# - index.html
# - assets/
#   - main.*.js
#   - main.*.css
```

### 2. Serve Frontend via Nginx

```bash
# Copy built files to Nginx
sudo cp -r frontend/dist/* /var/www/blackjack/frontend/

# Nginx config (see section B above)
sudo cp nginx.conf /etc/nginx/sites-available/blackjack
sudo ln -s /etc/nginx/sites-available/blackjack /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 3. Run Backend (Uvicorn)

**Option A: Single Worker (MVP)**
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
```

**Option B: Multiple Workers (with Gunicorn)**
```bash
pip install gunicorn
gunicorn main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --access-logfile - \
  --error-logfile -
```

**Option C: Systemd Service (Production)**

Create `/etc/systemd/system/blackjack-backend.service`:
```ini
[Unit]
Description=Blackjack Backend API
After=network.target

[Service]
Type=notify
User=blackjack
WorkingDirectory=/opt/blackjack/backend
Environment="PATH=/opt/blackjack/venv/bin"
ExecStart=/opt/blackjack/venv/bin/python -m uvicorn main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 1 \
  --log-level info

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable blackjack-backend
sudo systemctl start blackjack-backend
sudo systemctl status blackjack-backend
```

### 4. Typical Deployment Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Internet                              │
└────────────────────────┬────────────────────────────────┘
                         │
                    ┌────▼────┐
                    │  Nginx   │ (Reverse Proxy)
                    │ Port 80  │
                    └────┬────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
   ┌────▼────┐      ┌────▼────┐     ┌────▼────┐
   │ Frontend │      │ Backend  │     │ Health  │
   │ (Static) │      │ (API)    │     │ Check   │
   │ /        │      │ /api/    │     │ /health │
   └──────────┘      └──────────┘     └─────────┘
                          │
                     ┌────▼────┐
                     │ Sessions │
                     │ (Memory) │
                     └──────────┘
```

---

## D. Production Sanity Checks

### 1. API Versioning & Schema Stability

**Minimal Versioning Strategy**:
```python
# main.py
app = FastAPI(
    title="BlackJack API",
    version="1.0.0",  # Bump on breaking changes
    description="BlackJack strategy trainer"
)

# Include version in responses (optional)
@app.get("/api/version")
async def get_version():
    return {"version": "1.0.0", "api_version": "v1"}
```

**Keep Snapshot Schema Stable**:
```typescript
// frontend/src/stats/AccumulatorSnapshot.ts
// This is the contract between backend and frontend
// Changes here require coordination with backend

export type AccumulatorSnapshot = {
  kpis: { ... };
  distributions: { ... };
  tables: { ... };
  series: { ... };
};
```

**Backward Compatibility**:
```python
# When adding new fields, make them optional
class SnapshotResponse(BaseModel):
    kpis: KPIsOut
    distributions: DistributionsOut
    tables: TablesOut
    series: SeriesOut
    
    # New field (optional for backward compatibility)
    metadata: Optional[MetadataOut] = None
```

---

### 2. Request Time Logging

**Add Logging Middleware**:
```python
# backend/main.py
import logging
import time
from fastapi import Request

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.middleware("http")
async def log_request_time(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    
    # Log slow requests
    if process_time > 1.0:  # > 1 second
        logger.warning(
            f"SLOW_REQUEST: {request.method} {request.url.path} "
            f"took {process_time:.2f}s"
        )
    
    # Log all requests
    logger.info(
        f"{request.method} {request.url.path} "
        f"{response.status_code} {process_time*1000:.1f}ms"
    )
    
    response.headers["X-Process-Time"] = str(process_time)
    return response
```

**Log Critical Endpoints**:
```python
# backend/phase1_api.py
@router.post("/sessions/{session_id}/simulate")
async def simulate_session(session_id: str, req: SimulateRequest):
    start = time.time()
    try:
        # ... simulation logic ...
        elapsed = time.time() - start
        logger.info(
            f"SIMULATE: session={session_id} "
            f"hands={req.num_hands} "
            f"time={elapsed:.2f}s"
        )
        return response
    except Exception as e:
        logger.error(f"SIMULATE_ERROR: {e}")
        raise

@router.get("/api/sessions/{session_id}/snapshot")
async def get_snapshot(session_id: str):
    start = time.time()
    snapshot = session_manager.get_snapshot(session_id)
    elapsed = time.time() - start
    
    if elapsed > 0.5:  # > 500ms
        logger.warning(
            f"SLOW_SNAPSHOT: session={session_id} "
            f"time={elapsed:.2f}s"
        )
    
    return snapshot
```

---

### 3. Sensible Limits

**Request Limits**:
```python
# backend/main.py
from fastapi import HTTPException

# Max hands per simulate request
MAX_HANDS_PER_REQUEST = 100_000

# Max events per session
MAX_EVENTS_PER_SESSION = 1_000_000

@router.post("/sessions/{session_id}/simulate")
async def simulate_session(session_id: str, req: SimulateRequest):
    if req.num_hands > MAX_HANDS_PER_REQUEST:
        raise HTTPException(
            status_code=400,
            detail=f"num_hands must be <= {MAX_HANDS_PER_REQUEST}"
        )
    
    session = get_stats_session(session_id)
    if session.agg.net.n + req.num_hands > MAX_EVENTS_PER_SESSION:
        raise HTTPException(
            status_code=400,
            detail=f"Session would exceed {MAX_EVENTS_PER_SESSION} events"
        )
    
    # ... proceed with simulation ...
```

**Timeout Configuration**:
```python
# backend/main.py
import asyncio

# Request timeout (30 seconds)
REQUEST_TIMEOUT = 30

@app.middleware("http")
async def timeout_middleware(request: Request, call_next):
    try:
        response = await asyncio.wait_for(
            call_next(request),
            timeout=REQUEST_TIMEOUT
        )
        return response
    except asyncio.TimeoutError:
        logger.error(f"REQUEST_TIMEOUT: {request.url.path}")
        raise HTTPException(
            status_code=504,
            detail="Request timeout"
        )
```

**Nginx Timeout**:
```nginx
# nginx.conf
location /api/ {
    proxy_pass http://localhost:8000/api/;
    
    # Timeouts
    proxy_connect_timeout 10s;
    proxy_send_timeout 30s;
    proxy_read_timeout 30s;
    
    # Buffer settings
    proxy_buffering on;
    proxy_buffer_size 4k;
    proxy_buffers 8 4k;
}
```

---

### 4. Health Check Endpoint

**Backend Health Check**:
```python
# backend/main.py
@app.get("/health")
async def health_check():
    """Health check endpoint for load balancers"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0.0",
        "sessions": len(session_manager.sessions)
    }

@app.get("/health/ready")
async def readiness_check():
    """Readiness check (dependencies available)"""
    try:
        # Check if we can create a session
        session = await session_manager.create_session()
        await session_manager.delete_session(session.session_id)
        return {"status": "ready"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))
```

**Nginx Health Check**:
```nginx
# nginx.conf
upstream backend {
    server localhost:8000;
    
    # Health check
    check interval=3000 rise=2 fall=5 timeout=1000 type=http;
    check_http_send "GET /health HTTP/1.0\r\n\r\n";
    check_http_expect_alive http_2xx;
}
```

---

### 5. Error Handling & Monitoring

**Structured Logging**:
```python
# backend/main.py
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "path": getattr(record, "pathname", ""),
            "line": getattr(record, "lineno", ""),
        }
        return json.dumps(log_data)

handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logger.addHandler(handler)
```

**Error Boundaries (Frontend)**:
```typescript
// frontend/src/components/ErrorBoundary.tsx
import React from "react";

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean; error: Error | null }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error("Error caught:", error, errorInfo);
    // Send to error tracking service (Sentry, etc.)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="bg-red-900 text-white p-4 rounded">
          <h2>Something went wrong</h2>
          <p>{this.state.error?.message}</p>
        </div>
      );
    }

    return this.props.children;
  }
}
```

---

## E. Deployment Checklist

### Pre-Deployment
- [ ] All imports use relative paths (`.models`, `.rules`, etc.)
- [ ] Environment variables configured (.env files)
- [ ] Database migrations run (if using Postgres)
- [ ] Frontend built: `npm run build`
- [ ] Backend tested: `python test_e2e.py`
- [ ] CORS configured for production domain
- [ ] API versioning strategy decided

### Deployment
- [ ] Backend running on port 8000 (1 worker for MVP)
- [ ] Frontend static files in Nginx root
- [ ] Nginx reverse proxy configured
- [ ] SSL/TLS certificate installed
- [ ] Health check endpoint responding
- [ ] Logging configured and tested
- [ ] Monitoring/alerting set up

### Post-Deployment
- [ ] Test all core flows in production
- [ ] Monitor error logs for 24 hours
- [ ] Check memory usage (should be stable)
- [ ] Verify snapshot response times (< 500ms)
- [ ] Test with real users (beta)
- [ ] Set up automated backups (if using persistent storage)

---

## F. Scaling Path (Future)

### Phase 1 (MVP - Current)
```
1 Worker + Memory Storage
├─ Suitable for: < 100 concurrent users
├─ Memory: ~100 MB
└─ Cost: Minimal
```

### Phase 2 (Growth)
```
1 Worker + TempDB Storage
├─ Suitable for: 100-500 concurrent users
├─ Memory: ~50 MB (rolling limit)
├─ Disk: ~1 GB per 100k hands
└─ Cost: Low
```

### Phase 3 (Scale)
```
Multiple Workers + Redis
├─ Suitable for: 500-5000 concurrent users
├─ Memory: ~500 MB (Redis)
├─ Latency: ~10ms per request
└─ Cost: Medium
```

### Phase 4 (Enterprise)
```
Multiple Workers + PostgreSQL
├─ Suitable for: 5000+ concurrent users
├─ Storage: Persistent, queryable
├─ Replication: High availability
└─ Cost: High
```

---

## G. Quick Reference: Production Commands

```bash
# Build frontend
cd frontend && npm run build

# Start backend (MVP)
cd backend && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1

# Start backend (with Gunicorn)
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Check health
curl http://localhost:8000/health

# View logs
tail -f /var/log/blackjack/backend.log

# Restart service
sudo systemctl restart blackjack-backend

# Monitor memory
watch -n 1 'ps aux | grep uvicorn'
```

---

## Summary

| Aspect | MVP | Production |
|--------|-----|-----------|
| Workers | 1 | 1-4 (or more) |
| Storage | Memory | TempDB or Redis |
| Frontend | Dev server | Nginx static |
| Reverse Proxy | None | Nginx |
| CORS | Localhost | Production domain |
| Logging | Console | Structured JSON |
| Monitoring | Manual | Automated alerts |
| Scaling | N/A | Horizontal (Redis) |

**Start with MVP (1 worker, memory storage), monitor, and scale as needed.**

