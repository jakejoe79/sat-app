"""Session management for BlackJack"""
import time
import uuid
from typing import Dict, Optional, Union, Any
try:
    from .stores import EventStore, MemoryEventStore, TempSqliteEventStore
    from .stats import BlackjackStatsAggregator, normalize_hand_event
except ImportError:
    from stores import EventStore, MemoryEventStore, TempSqliteEventStore
    from stats import BlackjackStatsAggregator, normalize_hand_event


class StatsSession:
    """Represents a single session with store + aggregator"""
    
    def __init__(self, session_id: str, store: EventStore, agg: BlackjackStatsAggregator, meta: dict = None):
        self.session_id = session_id
        self.store = store
        self.agg = agg
        self.meta = meta or {}
        self.created_at = time.time()
    
    async def ingest(self, event: Union[dict, Any]) -> None:
        """
        Ingest a hand event (Pydantic model or dict).
        
        Normalizes the event at the boundary to ensure consistent handling
        across all ingestion paths (Phase 0 manual, Phase 1 simulate, etc.).
        
        Args:
            event: HandResolvedEvent (Pydantic) or dict (camelCase or snake_case)
        
        Raises:
            KeyError: If required fields are missing
        """
        # Normalize at boundary: handles Pydantic models, camelCase/snake_case dicts
        normalized = normalize_hand_event(event)
        
        # Convert NormalizedHandEvent (frozen dataclass) to dict for storage
        if hasattr(normalized, "model_dump"):
            # Pydantic model
            event_dict = normalized.model_dump()
        elif hasattr(normalized, "__dataclass_fields__"):
            # Frozen dataclass (NormalizedHandEvent)
            from dataclasses import asdict
            event_dict = asdict(normalized)
        else:
            # Fallback to __dict__
            event_dict = normalized.__dict__
        
        # Store and aggregate
        await self.store.append(event_dict)
        self.agg.ingest(event_dict)
    
    async def ingest_bulk(self, events: list[Union[dict, Any]]) -> None:
        """
        Ingest multiple hand events in bulk (optimized for simulator).
        
        Normalizes all events at the boundary, then batches store writes
        for better performance (single transaction for SQLite).
        
        Args:
            events: List of HandResolvedEvent (Pydantic) or dict objects
        
        Raises:
            KeyError: If required fields are missing
        """
        # Normalize all events first
        normalized_events = []
        for event in events:
            normalized = normalize_hand_event(event)
            
            # Convert to dict
            if hasattr(normalized, "model_dump"):
                event_dict = normalized.model_dump()
            elif hasattr(normalized, "__dataclass_fields__"):
                from dataclasses import asdict
                event_dict = asdict(normalized)
            else:
                event_dict = normalized.__dict__
            
            normalized_events.append(event_dict)
        
        # Batch store writes (if store supports it)
        if hasattr(self.store, 'append_many'):
            await self.store.append_many(normalized_events)
        else:
            # Fallback: append individually (still faster than per-hand await in caller)
            for event_dict in normalized_events:
                await self.store.append(event_dict)
        
        # Aggregate all events
        for event_dict in normalized_events:
            self.agg.ingest(event_dict)
    
    def snapshot(self) -> dict:
        """Get instant stats snapshot"""
        return self.agg.snapshot()
    
    async def reset(self) -> None:
        """Reset session (clear store + aggregator)"""
        await self.store.clear()
        self.agg = BlackjackStatsAggregator()
    
    async def close(self) -> None:
        """Close session (cleanup resources)"""
        if hasattr(self.store, 'close'):
            await self.store.close()


class SessionManager:
    """Creates and manages sessions with appropriate event stores"""
    
    def __init__(self):
        self.sessions: Dict[str, StatsSession] = {}
    
    async def create_session(
        self,
        session_type: str = "manual",
        storage: str = "memory",
        rolling_limit: int = 5000
    ) -> StatsSession:
        """
        Create a new session.
        
        session_type: "manual" (real-time) or "sim" (simulator)
        storage: "memory" (rolling buffer) or "tempdb" (temp SQLite)
        rolling_limit: max events to keep in memory (for memory store)
        """
        session_id = str(uuid.uuid4())
        
        if storage == "memory":
            event_store = MemoryEventStore(limit=rolling_limit)
        elif storage == "tempdb":
            event_store = TempSqliteEventStore(session_id=session_id, use_memory=False)
        else:
            raise ValueError(f"Unknown storage type: {storage}")
        
        session = StatsSession(
            session_id=session_id,
            store=event_store,
            agg=BlackjackStatsAggregator(),
            meta={
                "type": session_type,
                "storage": storage,
                "created_at": time.time()
            }
        )
        self.sessions[session_id] = session
        return session
    
    def get_session(self, session_id: str) -> Optional[StatsSession]:
        """Get an existing session"""
        return self.sessions.get(session_id)
    
    async def ingest_hand(self, session_id: str, hand_event: dict) -> None:
        """Ingest a hand event into a session"""
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")
        await session.ingest(hand_event)
    
    def get_snapshot(self, session_id: str) -> dict:
        """Get stats snapshot for a session"""
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")
        return session.snapshot()
    
    async def reset_session(self, session_id: str) -> None:
        """Reset a session"""
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")
        await session.reset()
    
    async def delete_session(self, session_id: str) -> None:
        """Delete a session and cleanup resources"""
        session = self.sessions.pop(session_id, None)
        if session:
            await session.close()
    
    def list_sessions(self) -> list:
        """List all active sessions"""
        return [
            {
                "session_id": sid,
                "type": s.meta.get("type"),
                "storage": s.meta.get("storage"),
                "created_at": s.created_at,
                "hands": s.agg.net.n
            }
            for sid, s in self.sessions.items()
        ]
