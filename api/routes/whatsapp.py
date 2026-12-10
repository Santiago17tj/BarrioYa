"""
BarrioYa — Ruta: Webhook de WhatsApp (Omnicanalidad)
GET  /api/webhook/whatsapp — Verificación del token de Meta
POST /api/webhook/whatsapp — Recepción de mensajes entrantes (con validación HMAC)
"""

import hmac
import hashlib
import logging
from fastapi import APIRouter, Query, Request, HTTPException
from pydantic import BaseModel, Field
from config.settings import DEBUG, WHATSAPP_VERIFY_TOKEN, WHATSAPP_APP_SECRET
from services.whatsapp import (
    extract_message_data,
    handle_bot_turn,
    process_incoming_message,
    reset_session,
)

logger = logging.getLogger("barrioya.webhook")

router = APIRouter(prefix="/api/webhook", tags=["WhatsApp Webhook"])
bot_router = APIRouter(prefix="/api/bot", tags=["Bot Conversacional"])


class BotChatRequest(BaseModel):
    session_id: str = Field(min_length=3, max_length=80)
    message: str = Field(default="", max_length=500)
    sender_name: str = Field(default="Vecino", max_length=80)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    location_label: str | None = Field(default=None, max_length=140)


class BotResetRequest(BaseModel):
    session_id: str = Field(min_length=3, max_length=80)


@bot_router.post(
    "/chat",
    summary="Chat conversacional con el motor real del bot BarrioYa",
)
async def bot_chat(payload: BotChatRequest):
    location = None
    if payload.lat is not None and payload.lng is not None:
        location = {
            "lat": payload.lat,
            "lng": payload.lng,
            "label": payload.location_label or f"{payload.lat:.4f}, {payload.lng:.4f}",
        }
    return await handle_bot_turn(
        session_id=payload.session_id,
        message_text=payload.message,
        sender_name=payload.sender_name,
        location=location,
    )


@bot_router.post(
    "/reset",
    summary="Reinicia la sesión conversacional del bot",
)
async def bot_reset(payload: BotResetRequest):
    reset_session(payload.session_id)
    return {"ok": True}


def _verify_signature(raw_body: bytes, signature_header: str) -> bool:
    """
    Verifica la firma X-Hub-Signature-256 de Meta usando el App Secret.
    Si WHATSAPP_APP_SECRET no está configurado, se omite la validación
    (modo desarrollo). En producción SIEMPRE debe estar configurado.
    """
    if not WHATSAPP_APP_SECRET:
        if DEBUG:
            logger.warning("⚠️  WHATSAPP_APP_SECRET no configurado — firma NO validada (solo dev)")
            return True
        logger.error("❌ WHATSAPP_APP_SECRET no configurado en producción — rechazando webhook")
        return False
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(
        WHATSAPP_APP_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    received = signature_header.split("=", 1)[1]
    return hmac.compare_digest(expected, received)


@router.get(
    "/whatsapp",
    summary="Verificación del webhook (Meta)",
    description=(
        "Endpoint de verificación requerido por la WhatsApp Cloud API de Meta. "
        "Al configurar el webhook en el panel de Meta Developers, este endpoint "
        "responde al challenge para confirmar la propiedad del servidor."
    ),
)
async def verify_webhook(
    hub_mode: str = Query(alias="hub.mode", default=""),
    hub_verify_token: str = Query(alias="hub.verify_token", default=""),
    hub_challenge: str = Query(alias="hub.challenge", default=""),
):
    """
    Meta envía una solicitud GET con tres parámetros:
    - `hub.mode`: debe ser "subscribe"
    - `hub.verify_token`: debe coincidir con nuestro token secreto
    - `hub.challenge`: el valor que debemos devolver para confirmar

    Si la verificación es exitosa, respondemos con el challenge.
    Si falla, respondemos 403.
    """
    if hub_mode == "subscribe" and hub_verify_token == WHATSAPP_VERIFY_TOKEN:
        logger.info("✅ Webhook de WhatsApp verificado exitosamente")
        # Meta espera recibir el challenge como texto plano
        return int(hub_challenge) if hub_challenge.isdigit() else hub_challenge

    logger.warning(
        "❌ Verificación de webhook fallida | mode=%s | token_match=%s",
        hub_mode,
        hub_verify_token == WHATSAPP_VERIFY_TOKEN,
    )
    raise HTTPException(
        status_code=403,
        detail="Verificación fallida. Token inválido.",
    )


@router.post(
    "/whatsapp",
    summary="Recibir mensajes entrantes de WhatsApp",
    description=(
        "Puerta de entrada para todos los mensajes entrantes de la "
        "WhatsApp Cloud API. Extrae el contenido del mensaje, lo procesa "
        "y siempre responde 200 OK (requisito de Meta)."
    ),
)
async def receive_message(request: Request):
    """
    Meta envía un POST con el payload del mensaje.
    SIEMPRE debemos responder 200, incluso si hay un error interno.
    De lo contrario, Meta reintentará la entrega y eventualmente
    desactivará el webhook.

    Seguridad: validamos la firma HMAC X-Hub-Signature-256 de Meta
    antes de procesar el payload (evita webhooks falsificados).
    """
    # Leemos el cuerpo crudo PRIMERO para poder validar la firma HMAC
    raw_body = await request.body()
    signature = request.headers.get("x-hub-signature-256", "")

    if not _verify_signature(raw_body, signature):
        logger.warning("❌ Firma X-Hub-Signature-256 inválida en webhook de WhatsApp")
        # Devolvemos 200 igual (Meta espera 200) pero NO procesamos el payload
        return {"status": "ok"}

    try:
        import json
        payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
    except Exception:
        logger.error("❌ Payload inválido recibido en webhook de WhatsApp")
        return {"status": "ok"}

    # Verificar que es un evento de WhatsApp Business
    if payload.get("object") != "whatsapp_business_account":
        logger.debug("Evento ignorado (no es whatsapp_business_account)")
        return {"status": "ok"}

    # Extraer datos del mensaje
    message_data = extract_message_data(payload)

    if message_data:
        # Procesar el mensaje (por ahora solo logging)
        await process_incoming_message(message_data)
    else:
        # Podría ser una notificación de estado (entregado, leído, etc.)
        logger.debug("Evento de WhatsApp sin mensaje procesable (posible status update)")

    # SIEMPRE responder 200 OK
    return {"status": "ok"}
