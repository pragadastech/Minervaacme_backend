"""Minerva Acme FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.db.init_db import init_db
from app.db.session import AsyncSessionLocal, engine
from app.db.base import Base
import app.models  # noqa: F401 — register models


async def _ensure_columns(conn):
    """Add/relax columns introduced after initial create_all (dev convenience)."""
    from sqlalchemy import text

    await conn.execute(
        text(
            "ALTER TABLE products ADD COLUMN IF NOT EXISTS product_url VARCHAR(2048)"
        )
    )
    await conn.execute(
        text(
            "ALTER TABLE team_members ADD COLUMN IF NOT EXISTS relationship VARCHAR(150)"
        )
    )
    await conn.execute(
        text(
            "ALTER TABLE website_settings ADD COLUMN IF NOT EXISTS landing_config JSONB NOT NULL DEFAULT '{}'::jsonb"
        )
    )
    # Legacy pricing column — only touch it if an older DB still has it
    await conn.execute(
        text(
            """
            DO $$
            BEGIN
              IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'products' AND column_name = 'currency'
              ) THEN
                ALTER TABLE products ALTER COLUMN currency SET DEFAULT 'USD';
                ALTER TABLE products ALTER COLUMN currency DROP NOT NULL;
                UPDATE products SET currency = 'USD' WHERE currency IS NULL;
              END IF;
            END $$;
            """
        )
    )
    # Drop legacy FK to removed pages table (pages CMS was deleted)
    await conn.execute(
        text(
            "ALTER TABLE navigation_items DROP CONSTRAINT IF EXISTS navigation_items_page_id_fkey"
        )
    )


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Create tables in development; production should use Alembic migrations
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await _ensure_columns(conn)

    async with AsyncSessionLocal() as session:
        await init_db(session)

    media_path = Path(settings.media_root)
    media_path.mkdir(parents=True, exist_ok=True)
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    openapi_url=f"{settings.api_v1_prefix}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)

# Serve local media in development
media_dir = Path(settings.media_root)
media_dir.mkdir(parents=True, exist_ok=True)
app.mount(settings.media_url, StaticFiles(directory=str(media_dir)), name="media")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "env": settings.app_env,
    }
