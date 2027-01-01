import logging

import redis
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.database import check_db_connection

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Health"])


def check_redis_connection() -> tuple[bool, str]:
    settings = get_settings()
    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        client.ping()
        return True, "ok"
    except Exception as exc:
        logger.warning("Redis readiness check failed: %s", exc)
        return False, "unavailable"


@router.get("/health", summary="Liveness check")
def health_check() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
    }


@router.get("/health/ready", summary="Readiness check (MySQL and Redis)")
def readiness_check() -> JSONResponse:
    db_ok, db_status = check_db_connection()
    redis_ok, redis_status = check_redis_connection()

    all_ok = db_ok and redis_ok
    payload = {
        "status": "ready" if all_ok else "degraded",
        "checks": {
            "database": db_status,
            "redis": redis_status,
        },
    }
    return JSONResponse(
        status_code=status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload,
    )
