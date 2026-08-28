"""Entry point for cPanel's Python App (Phusion Passenger, WSGI-only).

FastAPI is ASGI, so wrap it. Passenger imports the `application` callable.
If you instead run uvicorn directly (proxied port), this file is unused.
"""
from a2wsgi import ASGIMiddleware

from app.main import app

application = ASGIMiddleware(app)
