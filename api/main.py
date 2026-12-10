"""
═══════════════════════════════════════════════════════════
  BarrioYa — API REST Principal
  Superapp Hiperlocal — Backend FastAPI
═══════════════════════════════════════════════════════════

Punto de entrada del servidor.

Cómo ejecutar en local:
  1. cd backend
  2. pip install -r requirements.txt
  3. python main.py

El servidor arrancará en http://localhost:8000
Documentación Swagger UI: http://localhost:8000/docs
Documentación ReDoc:      http://localhost:8000/redoc
"""

import sys
import os
import logging
import uvicorn
from datetime import datetime, timezone
from fastapi import FastAPI

# Asegurar que el directorio actual esté en el path para Vercel
sys.path.append(os.path.dirname(__file__))

from fastapi.middleware.cors import CORSMiddleware

from config.settings import (
    APP_TITLE,
    APP_DESCRIPTION,
    APP_VERSION,
    CORS_ORIGINS,
    HOST,
    PORT,
    DEBUG,
)
from routes.catalogo import router as catalogo_router
from routes.pedidos import router as pedidos_router
from routes.whatsapp import router as whatsapp_router, bot_router
from routes.auth import router as auth_router
from routes.analytics import router as analytics_router
from routes.afiliaciones import router as afiliaciones_router
from config import db as db_config

# ── Logging ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("barrioya")


# ═══════════════════════════════════════════
#  App FastAPI
# ═══════════════════════════════════════════
app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)


# ═══════════════════════════════════════════
#  CORS Middleware
# ═══════════════════════════════════════════
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════════════════════════════
#  Registrar Routers
# ═══════════════════════════════════════════
app.include_router(catalogo_router)
app.include_router(pedidos_router)
app.include_router(whatsapp_router)
app.include_router(bot_router)
app.include_router(auth_router)
app.include_router(analytics_router)
app.include_router(afiliaciones_router)


# ═══════════════════════════════════════════
#  Health Check
# ═══════════════════════════════════════════
@app.get(
    "/",
    tags=["Health"],
    summary="Health check del servidor",
)
async def health_check():
    """Endpoint raíz para verificar que el servidor está activo."""
    return {
        "status": "🟢 online",
        "app": APP_TITLE,
        "version": APP_VERSION,
        "docs": "/docs",
        "endpoints": {
            "catalogo": "GET  /api/catalogo",
            "pedidos": "POST /api/pedidos",
            "pedidos_list": "GET  /api/pedidos",
            "whatsapp_verify": "GET  /api/webhook/whatsapp",
            "whatsapp_receive": "POST /api/webhook/whatsapp",
        },
    }


@app.get(
    "/api/health",
    tags=["Health"],
    summary="Health check expuesto vía ingress",
)
async def api_health_check():
    """Health check accesible desde la URL pública (el ingress enruta /api/* al backend)."""
    return {"status": "ok", "app": APP_TITLE, "version": APP_VERSION}


@app.get(
    "/api/keepalive",
    tags=["Health"],
    summary="Keep-alive de Supabase (evita pausa automática por inactividad de 7 días)",
)
async def supabase_keepalive():
    """
    Ejecuta una consulta mínima (SELECT id LIMIT 1) contra Supabase para mantener
    la base de datos activa y evitar que el plan gratuito la pause tras 7 días.
    Invocado automáticamente por GitHub Actions y Vercel Cron.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    client = db_config.supabase_client
    if not (client and db_config.SUPABASE_AVAILABLE):
        return {
            "status": "ok",
            "db_connected": False,
            "detail": "Supabase no configurado en este entorno",
            "timestamp": now_iso,
        }

    try:
        res = client.table("comercios").select("id", count="exact").limit(1).execute()
        logger.info("💚 Keep-alive Supabase OK (%s comercios)", res.count)
        return {
            "status": "alive",
            "db_connected": True,
            "comercios_count": res.count if res.count is not None else len(res.data or []),
            "timestamp": now_iso,
        }
    except Exception as e:
        logger.error("❌ Error en keep-alive de Supabase: %s", e)
        return {
            "status": "degraded",
            "db_connected": False,
            "error": str(e)[:200],
            "timestamp": now_iso,
        }


# ═══════════════════════════════════════════
#  Arranque del servidor
# ═══════════════════════════════════════════
if __name__ == "__main__":
    logger.info("🚀 Arrancando BarrioYa API en http://%s:%d", HOST, PORT)
    logger.info("📚 Swagger UI disponible en http://localhost:%d/docs", PORT)
    uvicorn.run(
        "main:app",
        host=HOST,
        port=PORT,
        reload=DEBUG,
        log_level="info",
    )
