"""Global application state (single instance pattern)"""
try:
    from .sessions import SessionManager
except ImportError:
    from sessions import SessionManager

# Single global instance of SessionManager
# Imported by both main.py and phase1_api.py to ensure one source of truth
session_manager = SessionManager()
