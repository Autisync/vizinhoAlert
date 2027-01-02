import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app import __version__
from app.api.routes import api_router
from app.core.config import settings
from app.core.database import async_session_maker, init_db
from app.core.rate_limiter import limiter
from app.services.cleanup_service import cleanup_loop
from app.web.admin import router as admin_router
from app.web.routes import render_home, router as web_router
from app.web.webapp import router as webapp_router


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("vizinhoalert")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.check_production_safety()
    await init_db()
    cleanup_task = None
    if settings.CLEANUP_INTERVAL_MINUTES > 0:
        cleanup_task = asyncio.create_task(cleanup_loop(async_session_maker, settings.CLEANUP_INTERVAL_MINUTES))
    log.info("VizinhoAlert API %s started (env=%s)", __version__, settings.APP_ENV)
    yield
    if cleanup_task:
        cleanup_task.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup_task


app = FastAPI(
    title="VizinhoAlert API",
    description="Privacy-first community car alert system for European communities",
    version=__version__,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=False,  # bearer tokens, no cookies
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "Origin", "X-Requested-With"],
    expose_headers=["Content-Length", "Content-Type", "Retry-After"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    log.exception("unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc) if settings.DEBUG else "Internal server error"},
    )


app.include_router(api_router, prefix="/api/v1")
# Web scan page: https://<host>/vehicle/<token>, opened from the sticker's QR code.
app.include_router(web_router)
app.include_router(admin_router)
# The owner app for browsers: https://<host>/app/
app.include_router(webapp_router)


@app.get("/")
async def root(request: Request, lang: str | None = None):
    # A browser gets the landing page; API clients and health checks keep the JSON.
    if "text/html" in request.headers.get("accept", ""):
        return render_home(request, lang)
    return {
        "service": "VizinhoAlert API",
        "version": __version__,
        "status": "operational",
        "privacy": "/privacy",
    }
