"""
Punto de entrada de la aplicación — security-apigateway.
Equivalente a Program.cs en .NET (configuración de pipeline, DI, CORS, JWT, Swagger).
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.middleware.cors_logging import CorsLoggingMiddleware, SecurityHeadersMiddleware
from app.routers import security_router

# ── Configuración ────────────────────────────────────────────────────────────

settings = get_settings()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
)

# ── Aplicación FastAPI ───────────────────────────────────────────────────────

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=settings.app_description,
    docs_url="/swagger" if settings.environment == "development" else None,
    redoc_url="/redoc" if settings.environment == "development" else None,
    openapi_url="/openapi.json",
)

# ── Middleware ───────────────────────────────────────────────────────────────
# IMPORTANTE: Los middlewares se ejecutan en orden inverso al que se agregan.
# El último middleware agregado es el primero en ejecutarse.

# 3. Cabeceras de seguridad — equivalente al middleware inline de Program.cs
app.add_middleware(
    SecurityHeadersMiddleware,
    dominio_tech_app=settings.dominio_tech_app,
)

# 2. Logging de origen CORS — equivalente a CorsOriginMiddleware.cs
app.add_middleware(CorsLoggingMiddleware)

# 1. CORS — equivalente a builder.Services.AddCors() + app.UseCors() en .NET
# Este debe ser el ÚLTIMO middleware agregado para que sea el PRIMERO en ejecutarse
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# ── Routers ──────────────────────────────────────────────────────────────────

app.include_router(security_router.router)

# ── Health check ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["Infra"], summary="Health check del gateway")
async def health() -> dict:
    return {"status": "ok", "service": settings.app_name, "version": settings.app_version}
