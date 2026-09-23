from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.auth import router as auth_router
from app.api.machines import router as machines_router
from app.api.maintenance import router as maintenance_router
from app.api.analytics import router as analytics_router
from app.api.documents import router as documents_router
from app.api.assistant import router as assistant_router
from app.core.config import get_settings

__package__ = "app"

app = FastAPI(title="FactoryAI API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in get_settings().cors_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_error(_request: Request, _exception: Exception) -> JSONResponse:
    _ = (_request, _exception)
    return JSONResponse(status_code=500, content={"detail": "Internal server error", "code": "internal_error"})

app.include_router(auth_router, prefix="/api/v1")
app.include_router(machines_router, prefix="/api/v1")
app.include_router(maintenance_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(assistant_router, prefix="/api/v1")


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "factoryai-api"}
