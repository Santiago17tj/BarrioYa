"""
BarrioYa — Rutas: Solicitudes de Afiliación de Comercios
Permite recibir solicitudes reales desde afiliados.html y gestionarlas en /admin/.
"""

from datetime import datetime, timezone
import logging
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth.dependencies import AuthUser, require_roles
from config.db import SUPABASE_AVAILABLE, supabase_client
from services.whatsapp import notify_admin_new_affiliation

logger = logging.getLogger("barrioya.afiliaciones")

router = APIRouter(prefix="/api", tags=["Afiliaciones"])

affiliations_store: list[dict] = []


class AffiliationCreate(BaseModel):
    business_name: str = Field(min_length=2, max_length=120)
    business_type: str = Field(min_length=2, max_length=60)
    contact_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=30)
    neighborhood: str = Field(min_length=2, max_length=80)
    whatsapp_business: bool = False
    message: str | None = Field(default=None, max_length=500)


class AffiliationStatusUpdate(BaseModel):
    status: Literal["pendiente", "contactado", "aprobado", "rechazado"]


@router.post(
    "/afiliaciones",
    status_code=201,
    summary="Registrar una solicitud de afiliación de comercio",
)
async def create_affiliation(payload: AffiliationCreate):
    """Recibe el formulario público de afiliados.html, persiste en Supabase y notifica al admin."""
    lead_id = f"AF-{uuid4().hex[:8].upper()}"
    now_iso = datetime.now(timezone.utc).isoformat()
    record = {
        "id": lead_id,
        "nombre_negocio": payload.business_name.strip(),
        "tipo_negocio": payload.business_type.strip(),
        "nombre_contacto": payload.contact_name.strip(),
        "telefono": payload.phone.strip(),
        "barrio": payload.neighborhood.strip(),
        "whatsapp_business": bool(payload.whatsapp_business),
        "mensaje": payload.message.strip() if payload.message else None,
        "estado": "pendiente",
        "fecha_creacion": now_iso,
    }

    saved = False
    if supabase_client and SUPABASE_AVAILABLE:
        try:
            res = supabase_client.table("solicitudes_afiliacion").insert(record).execute()
            if res.data:
                record = dict(res.data[0])
            saved = True
        except Exception as e:
            logger.warning("No se pudo guardar afiliación en Supabase, usando fallback memoria: %s", e)

    if not saved:
        affiliations_store.insert(0, record)

    await notify_admin_new_affiliation(record)
    return {"ok": True, "solicitud": record}


@router.get(
    "/afiliaciones",
    summary="Listar solicitudes de afiliación (Admin)",
    tags=["Admin"],
)
async def list_affiliations(user: AuthUser = Depends(require_roles("admin"))):
    if supabase_client and SUPABASE_AVAILABLE:
        try:
            res = (
                supabase_client.table("solicitudes_afiliacion")
                .select("*")
                .order("fecha_creacion", desc=True)
                .limit(200)
                .execute()
            )
            return {"solicitudes": res.data or []}
        except Exception as e:
            logger.warning("Fallback memoria al listar afiliaciones: %s", e)

    return {"solicitudes": list(affiliations_store)}


@router.patch(
    "/afiliaciones/{solicitud_id}",
    summary="Actualizar estado de una solicitud de afiliación (Admin)",
    tags=["Admin"],
)
async def update_affiliation_status(
    solicitud_id: str,
    payload: AffiliationStatusUpdate,
    user: AuthUser = Depends(require_roles("admin")),
):
    new_status = payload.status
    updated = None

    if supabase_client and SUPABASE_AVAILABLE:
        try:
            res = (
                supabase_client.table("solicitudes_afiliacion")
                .update({"estado": new_status})
                .eq("id", solicitud_id)
                .execute()
            )
            if res.data:
                updated = dict(res.data[0])
        except Exception as e:
            logger.warning("Error actualizando afiliación en Supabase: %s", e)

    if not updated:
        for item in affiliations_store:
            if item.get("id") == solicitud_id:
                item["estado"] = new_status
                updated = dict(item)
                break

    if not updated:
        raise HTTPException(status_code=404, detail=f"Solicitud '{solicitud_id}' no encontrada")

    return {"ok": True, "solicitud": updated}
