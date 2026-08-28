# Backwards-compat shim. Canonical location is app.core.config.
from app.core.config import Settings, get_settings, settings

__all__ = ["Settings", "get_settings", "settings"]
