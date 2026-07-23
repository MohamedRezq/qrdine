from contextlib import asynccontextmanager

import sentry_sdk
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    if settings.SENTRY_DSN:
        sentry_sdk.init(dsn=settings.SENTRY_DSN, traces_sample_rate=0.1)
    yield
    # Shutdown: close DB connections, Redis pool, etc.


app = FastAPI(
    title='QRDine API',
    description='QR Ordering + Loyalty + CRM for Egypt F&B',
    version='1.0.0',
    docs_url='/docs' if not settings.is_production else None,
    redoc_url='/redoc' if not settings.is_production else None,
    lifespan=lifespan,
)

# ── Middleware ─────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ── Global error handler ──────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    if settings.is_production:
        sentry_sdk.capture_exception(exc)
    return JSONResponse(
        status_code=500,
        content={
            'type': 'about:blank',
            'title': 'Internal Server Error',
            'status': 500,
            'detail': str(exc) if not settings.is_production else 'An error occurred',
        },
    )


# ── Routes ─────────────────────────────────────────────────────
app.include_router(api_router)

# ── WebSocket routes (no /api/v1 prefix) ────────────────────────
from app.api.v1.routers.ws import router as ws_router
app.include_router(ws_router)


@app.get('/health')
async def health():
    return {'status': 'ok', 'version': '1.0.0'}
