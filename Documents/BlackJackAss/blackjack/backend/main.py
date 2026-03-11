from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
try:
    from .models import (
        HandResolvedEvent, SessionCreate, SessionInfo, SnapshotResponse, IngestResponse
    )
    from .app_state import session_manager
    from .phase1_api import router as phase1_router
    from .phase2_api import router as phase2_router
    from .multi_hand_api import router as multi_hand_router
    from .phase3_api import router as phase3_router
except ImportError as e:
    print(f"DEBUG: Import error: {e}")
    from models import (
        HandResolvedEvent, SessionCreate, SessionInfo, SnapshotResponse, IngestResponse
    )
    from app_state import session_manager
    from phase1_api import router as phase1_router
    from phase2_api import router as phase2_router
    from multi_hand_api import router as multi_hand_router
    from phase3_api import router as phase3_router

app = FastAPI(
    title="BlackJack API",
    description="BlackJack strategy trainer and game API",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Phase 1 router
app.include_router(phase1_router)

# Include Phase 2 router
app.include_router(phase2_router)

# Include Multi-Hand router
app.include_router(multi_hand_router)

# Include Phase 3 router
app.include_router(phase3_router)


# Health checks
@app.get("/")
async def root():
    return {"message": "BlackJack API", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


# Session endpoints
@app.post("/api/sessions", response_model=SessionInfo)
async def create_session(req: SessionCreate):
    """Create a new session"""
    try:
        session = await session_manager.create_session(
            session_type=req.type.value,
            storage=req.storage.value,
            rolling_limit=req.rolling_limit
        )
        return SessionInfo(
            session_id=session.session_id,
            type=req.type,
            storage=req.storage,
            created_at=session.created_at,
            hands=0
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/sessions")
async def list_sessions():
    """List all active sessions"""
    return session_manager.list_sessions()


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    """Get session info"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "session_id": session.session_id,
        "type": session.meta.get("type"),
        "storage": session.meta.get("storage"),
        "created_at": session.created_at,
        "hands": session.agg.net.n
    }


# Hand event endpoints
@app.post("/api/sessions/{session_id}/events", response_model=IngestResponse)
async def ingest_hand(session_id: str, event: HandResolvedEvent):
    """Ingest a single hand event"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Convert Pydantic model to dict
        event_dict = event.dict()
        event_dict["userAction"] = event.userAction.value
        event_dict["recommendedAction"] = event.recommendedAction.value
        event_dict["outcome"] = event.outcome.value
        event_dict["source"] = event.source.value
        
        await session_manager.ingest_hand(session_id, event_dict)
        
        return IngestResponse(
            success=True,
            snapshot=SnapshotResponse(**session_manager.get_snapshot(session_id))
        )
    except Exception as e:
        return IngestResponse(success=False, error=str(e))


@app.post("/api/sessions/{session_id}/events/bulk")
async def ingest_bulk_hands(session_id: str, events: list):
    """Ingest multiple hand events at once"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        for event_data in events:
            await session_manager.ingest_hand(session_id, event_data)
        
        return {
            "success": True,
            "events_ingested": len(events),
            "snapshot": session_manager.get_snapshot(session_id)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/sessions/{session_id}/events")
async def get_events(session_id: str):
    """Get all events for a session"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    events = await session.store.get_all()
    return {"events": events, "count": len(events)}


# Stats endpoints
@app.get("/api/sessions/{session_id}/snapshot", response_model=SnapshotResponse)
async def get_snapshot(session_id: str):
    """Get stats snapshot for a session"""
    try:
        snapshot = session_manager.get_snapshot(session_id)
        return SnapshotResponse(**snapshot)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


# Session management
@app.post("/api/sessions/{session_id}/reset")
async def reset_session(session_id: str):
    """Reset a session"""
    try:
        await session_manager.reset_session(session_id)
        return {"success": True, "message": "Session reset"}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a session"""
    try:
        await session_manager.delete_session(session_id)
        return {"success": True, "message": "Session deleted"}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
