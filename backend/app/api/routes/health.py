from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app import __version__
from app.core.config import settings
from app.core.database import get_db


router = APIRouter()


@router.get("")
async def health_check():
    """Basic health check"""
    return {"status": "healthy", "service": "vizinhoalert-api", "version": __version__}


@router.get("/db")
async def database_health(db: AsyncSession = Depends(get_db)):
    """Database connectivity check"""
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        body = {"status": "unhealthy", "database": "disconnected"}
        if settings.DEBUG:
            body["error"] = str(e)
        return JSONResponse(status_code=503, content=body)
