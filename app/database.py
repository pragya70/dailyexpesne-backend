# Backwards-compat shim. Canonical location is app.core.database.
from app.core.database import Base, SessionLocal, get_db, get_engine

__all__ = ["Base", "SessionLocal", "get_db", "get_engine"]
