"""
FastAPI application entry point.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from piccolo.engine import engine_finder

from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks for Piccolo connection pool."""
    # Startup: open DB connection pool
    engine = engine_finder()
    if engine:
        await engine.start_connection_pool()
    yield
    # Shutdown: close DB connection pool
    if engine:
        await engine.close_connection_pool()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

# Register API routes
from app.routes import auth, knowledge, session, mcp, stats, wecom

app.include_router(auth.router)
app.include_router(knowledge.router)
app.include_router(session.router)
app.include_router(mcp.router)
app.include_router(stats.router)
app.include_router(wecom.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
