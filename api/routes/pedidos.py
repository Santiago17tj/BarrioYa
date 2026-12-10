"""
BarrioYa — Ruta: Recepción de Pedidos
POST /api/pedidos — Recibe y valida el JSON generado por CartManager.
"""

import hashlib
import hmac
import logging
import re
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from auth.dependencies import AuthUser, require_roles
from models.pedidos import OrderCreate, OrderResponse, OrderStatusUpdate
from config.db import supabase_client, SUPABASE_AVAILABLE
from config.settings import DELIVERY_FEE, WOMPI_EVENTS_SECRET, WOMPI_INTEGRITY_SECRET, WOMPI_PUBLIC_KEY
from data.catalogo_seed import CATALOG
from services.whatsapp import notify_customer_order_status, notify_merchant_new_order

logger = logging.getLogger("barrioya.pedidos")

router = APIRouter(prefix="/api", tags=["Pedidos"])

# ── Almacenamiento en memoria (fallback local) ──
orders_store: list[dict] = []


def _resolve_business_and_prices(business_name: str) -> tuple[str, dict[str, int]]:
    """
    Resuelve el id_comercio y un mapa {nombre_item_lower: precio} para validar
    precios contra el catálogo oficial (Supabase si está disponible, o CATALOG seed).
    """
    target = (business_name or "").strip()
    target_lower = target.lower()

    if supabase_client and SUPABASE_AVAILABLE:
        try:
            lookup = (
                supabase_client.table("comercios")
                .select("id")
                .eq("nombre", target)
                .limit(1)
                .execute()
            )
            if not lookup.data:
                lookup = (
                    supabase_client.table("comercios")
                    .select("id")
                    .eq("id", target)
                    .limit(1)
                    .execute()
                )
            if lookup.data:
                comercio_id = lookup.data[0]["id"]
                cat_res = (
                    supabase_client.table("catalogo")
                    .select("nombre_item, precio")
                    .eq("id_comercio", comercio_id)
                    .execute()
                )
                price_map = {
                    row["nombre_item"].strip().lower(): int(row["precio"])
                    for row in (cat_res.data or [])
                    if row.get("nombre_item") is not None and row.get("precio") is not None
                }
                return comercio_id, price_map
        except Exception as e:
            logger.error("❌ Error resolviendo id_comercio/catálogo en Supabase: %s", e)

    for biz in CATALOG:
        if biz.name.strip().lower() == target_lower or biz.id.strip().lower() == target_lower:
            return biz.id, {it.name.strip().lower(): int(it.price) for it in biz.items}

    logger.warning("⚠️  Comercio '%s' no encontrado; usando nombre como id_comercio", target)
    return target, {}


@router.post(
    "/pedidos",
    response_model=OrderResponse,
    status_code=200,
    summary="Recibir un pedido del frontend",
    description=(
        "Recibe el JSON generado por CartManager.generateOrderJSON() en el frontend. "
        "Valida la estructura, almacena temporalmente en memoria y devuelve "
        "un ID de orden con estado 'received'."
    ),
)
async def create_pedido(order: OrderCreate):
    """
    Endpoint de recepción de pedidos.

    Validaciones automáticas (vía Pydantic):
    - `order_id` debe tener formato "BY-XXXXXXXX"
    - `items` debe tener al menos 1 elemento
    - Cada item debe tener quantity >= 1 y <= 20
    - Precios deben ser >= 0

    Validaciones adicionales:
    - El total declarado debe coincidir con subtotal + delivery_fee
    - El subtotal debe coincidir con la suma de los totales de items
    """

    # ── Validación de integridad: subtotal ──
    calculated_subtotal = sum(item.total for item in order.items)
    if calculated_subtotal != order.subtotal:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Subtotal no coincide: declarado ${order.subtotal:,}, "
                f"calculado ${calculated_subtotal:,}"
            ),
        )

    # ── Validación de integridad: total ──
    calculated_total = order.subtotal + order.delivery_fee
    if calculated_total != order.total:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Total no coincide: declarado ${order.total:,}, "
                f"esperado ${calculated_total:,} (subtotal + delivery_fee)"
            ),
        )

    # ── Validación de integridad: unit_price * quantity = total por item ──
    for item in order.items:
        expected = item.unit_price * item.quantity
        if expected != item.total:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Total del item '{item.name}' no coincide: "
                    f"declarado ${item.total:,}, "
                    f"esperado ${expected:,} ({item.unit_price} × {item.quantity})"
                ),
            )

    # ── Validación de integridad: delivery_fee y precios contra catálogo ──
    has_products = any(item.type == "product" for item in order.items)
    expected_fee = DELIVERY_FEE if has_products else 0
    if order.delivery_fee != expected_fee:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Costo de envío no coincide: declarado ${order.delivery_fee:,}, "
                f"esperado ${expected_fee:,}"
            ),
        )

    comercio_id, price_map = _resolve_business_and_prices(order.business)
    for item in order.items:
        item_key = item.name.strip().lower()
        if item_key in price_map and item.unit_price != price_map[item_key]:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Precio del item '{item.name}' no coincide con el catálogo: "
                    f"declarado ${item.unit_price:,}, oficial ${price_map[item_key]:,}"
                ),
            )

    # ── Almacenar pedido ──
    order_data = order.model_dump()
    order_data["id_comercio"] = comercio_id
    order_data["received_at"] = datetime.now(timezone.utc).isoformat()
    order_data["internal_status"] = "received"

    if supabase_client and SUPABASE_AVAILABLE:
        try:
            # 1. Insertar orden
            supabase_client.table("pedidos").insert({
                "id": order.order_id,
                "id_comercio": comercio_id,
                "subtotal": order.subtotal,
                "costo_envio": order.delivery_fee,
                "total": order.total,
                "estado": "recibido",
                "datos_cliente": order.customer.model_dump() if order.customer else {},
            }).execute()
            
            # 2. Insertar items
            items_to_insert = []
            for item in order.items:
                items_to_insert.append({
                    "id_pedido": order.order_id,
                    "nombre_item": item.name,
                    "cantidad": item.quantity,
                    "subtotal": item.total
                })
            
            supabase_client.table("pedido_items").insert(items_to_insert).execute()
        except Exception as e:
            logger.error("❌ Error guardando pedido en Supabase: %s", e)
            # Guardamos en memoria como fallback para que no falle la app
            orders_store.append(order_data)
    else:
        # Fallback si no hay conexión a BD
        orders_store.append(order_data)

    logger.info(
        "📦 Pedido recibido: %s | %s | %d items | Total: $%s",
        order.order_id,
        order.business,
        len(order.items),
        f"{order.total:,}",
    )

    try:
        await notify_merchant_new_order(order_data, comercio_id)
    except Exception as e:
        logger.warning("Alerta comercio falló de forma no bloqueante: %s", e)

    # ── Determinar tiempo estimado ──
    has_products = any(item.type == "product" for item in order.items)
    estimated = "20-35 min" if has_products else "Según horario seleccionado"

    return OrderResponse(
        order_id=order.order_id,
        status="received",
        message="Pedido recibido exitosamente. Un comercio lo preparará pronto.",
        estimated_time=estimated,
    )


@router.get(
    "/pedidos",
    summary="Listar pedidos recibidos (Admin/Comercio)",
    tags=["Admin"],
)
async def list_pedidos(
    user: AuthUser = Depends(require_roles("admin", "comercio")),
):
    """
    Endpoint para el panel de administración.
    - admin: ve TODOS los pedidos.
    - comercio: solo ve pedidos asignados a su id_comercio.
    """
    if supabase_client and SUPABASE_AVAILABLE:
        try:
            q = supabase_client.table("pedidos").select("*, pedido_items(*)")
            if user.rol == "comercio":
                if not user.id_comercio:
                    return []
                q = q.eq("id_comercio", user.id_comercio)
            res = q.order("fecha_creacion", desc=True).execute()
            return res.data
        except Exception as e:
            logger.error("❌ Error consultando pedidos en Supabase: %s", e)
            # Fallback memoria, filtrado por id_comercio si es comercio
            if user.rol == "comercio" and user.id_comercio:
                return [o for o in orders_store if o.get("id_comercio") == user.id_comercio]
            return orders_store

    if user.rol == "comercio" and user.id_comercio:
        return [o for o in orders_store if o.get("id_comercio") == user.id_comercio]
    return orders_store


def _business_name(comercio_id: str) -> str:
    if supabase_client and SUPABASE_AVAILABLE and comercio_id:
        try:
            res_b = (
                supabase_client.table("comercios")
                .select("nombre")
                .eq("id", comercio_id)
                .limit(1)
                .execute()
            )
            if res_b.data:
                return res_b.data[0].get("nombre") or comercio_id
        except Exception:
            pass
    for biz in CATALOG:
        if biz.id == comercio_id or biz.name.lower() == (comercio_id or "").lower():
            return biz.name
    return comercio_id


@router.get(
    "/pedidos/{order_id}/estado",
    summary="Consultar estado público de un pedido (sin PII)",
    tags=["Pedidos"],
)
async def get_pedido_estado(order_id: str):
    """
    Endpoint público para que tracking.html consulte el estado real de un pedido
    sin exponer datos personales del comprador (ni teléfono, ni email, ni dirección).
    """
    if not re.fullmatch(r"^BY-\d{8}$", order_id or ""):
        raise HTTPException(status_code=422, detail="Formato de pedido inválido (esperado BY-XXXXXXXX)")

    if supabase_client and SUPABASE_AVAILABLE:
        try:
            res = (
                supabase_client.table("pedidos")
                .select("id, id_comercio, subtotal, costo_envio, total, estado, fecha_creacion, pedido_items(nombre_item, cantidad, subtotal)")
                .eq("id", order_id)
                .limit(1)
                .execute()
            )
            if res.data:
                row = res.data[0]
                com_id = row.get("id_comercio") or ""
                items = [
                    {
                        "name": it.get("nombre_item") or "",
                        "quantity": it.get("cantidad") or 1,
                        "subtotal": it.get("subtotal") or 0,
                    }
                    for it in (row.get("pedido_items") or [])
                ]
                return {
                    "order_id": row["id"],
                    "estado": (row.get("estado") or "recibido").lower(),
                    "id_comercio": com_id,
                    "business": _business_name(com_id),
                    "subtotal": row.get("subtotal") or 0,
                    "delivery_fee": row.get("costo_envio") if row.get("costo_envio") is not None else 0,
                    "total": row.get("total") or 0,
                    "created_at": row.get("fecha_creacion"),
                    "items": items,
                }
        except Exception as e:
            logger.error("❌ Error consultando estado en Supabase: %s", e)

    for o in orders_store:
        if o.get("order_id") == order_id or o.get("id") == order_id:
            com_id = o.get("id_comercio") or o.get("business") or ""
            raw_estado = o.get("estado") or o.get("internal_status") or "recibido"
            estado_norm = "recibido" if raw_estado == "received" else str(raw_estado).lower()
            items = [
                {
                    "name": it.get("name") or "",
                    "quantity": it.get("quantity") or 1,
                    "subtotal": it.get("total") or 0,
                }
                for it in (o.get("items") or [])
            ]
            return {
                "order_id": order_id,
                "estado": estado_norm,
                "id_comercio": com_id,
                "business": o.get("business") or _business_name(com_id),
                "subtotal": o.get("subtotal") or 0,
                "delivery_fee": o.get("delivery_fee") if o.get("delivery_fee") is not None else 0,
                "total": o.get("total") or 0,
                "created_at": o.get("received_at") or o.get("created_at"),
                "items": items,
            }

    raise HTTPException(status_code=404, detail=f"Pedido {order_id} no encontrado")


@router.patch(
    "/pedidos/{order_id}",
    summary="Actualizar estado de un pedido",
    tags=["Admin"],
)
async def update_pedido_status(
    order_id: str,
    update: OrderStatusUpdate,
    user: AuthUser = Depends(require_roles("admin", "comercio")),
):
    """
    Actualiza el estado de un pedido específico.
    - admin: puede actualizar cualquier pedido.
    - comercio: solo puede actualizar pedidos de su id_comercio.
    """
    new_status = update.status
    updated_in_db = False
    order_info: dict | None = None

    # Si es comercio, verificamos que el pedido sea suyo (fail-closed)
    if user.rol == "comercio" and supabase_client and SUPABASE_AVAILABLE:
        try:
            check = (
                supabase_client.table("pedidos")
                .select("id_comercio")
                .eq("id", order_id)
                .limit(1)
                .execute()
            )
            if check.data and check.data[0].get("id_comercio") != user.id_comercio:
                raise HTTPException(status_code=403, detail="No autorizado para este pedido")
        except HTTPException:
            raise
        except Exception as e:
            logger.error("No se pudo validar ownership del pedido: %s", e)
            raise HTTPException(
                status_code=503,
                detail="No se pudo verificar permisos del pedido",
            )

    # 1. Actualizar en Supabase si está disponible
    if supabase_client and SUPABASE_AVAILABLE:
        try:
            res = supabase_client.table("pedidos").update({"estado": new_status}).eq("id", order_id).execute()
            if res.data:
                updated_in_db = True
                order_info = dict(res.data[0])
                logger.info("✅ Estado de pedido %s actualizado a %s en Supabase", order_id, new_status)
            else:
                logger.warning("⚠️  Pedido %s no encontrado en Supabase, intentando fallback", order_id)
        except Exception as e:
            logger.error("❌ Error actualizando pedido en Supabase: %s", e)

    # 2. Actualizar en memoria (fallback/local)
    found = False
    for order in orders_store:
        if order.get("order_id") == order_id or order.get("id") == order_id:
            if user.rol == "comercio" and order.get("id_comercio") != user.id_comercio:
                raise HTTPException(status_code=403, detail="No autorizado para este pedido")
            order["internal_status"] = new_status
            order["estado"] = new_status
            if not order_info:
                order_info = dict(order)
            found = True
            break

    # 404 sólo si NO se actualizó en BD ni en memoria
    if not updated_in_db and not found:
        raise HTTPException(status_code=404, detail=f"Pedido {order_id} no encontrado")

    if order_info:
        await notify_customer_order_status(
            {
                **order_info,
                "order_id": order_id,
                "business": order_info.get("business") or _business_name(order_info.get("id_comercio") or ""),
            },
            new_status,
        )

    return {"status": "success", "order_id": order_id, "new_status": new_status}


class WompiSignatureRequest(BaseModel):
    reference: str = Field(min_length=4, max_length=80)
    amount_cop: int = Field(ge=1000, le=50_000_000)


@router.post(
    "/pagos/wompi-signature",
    summary="Genera firma de integridad SHA-256 para Widget de Wompi (Fase 2)",
    tags=["Pagos"],
)
async def create_wompi_signature(payload: WompiSignatureRequest):
    """
    Calcula la firma SHA-256 exigida por Wompi Widget:
    sha256(reference + amount_in_cents + 'COP' + WOMPI_INTEGRITY_SECRET).
    """
    if not WOMPI_PUBLIC_KEY or not WOMPI_INTEGRITY_SECRET:
        return {"configured": False}

    amount_in_cents = payload.amount_cop * 100
    raw_sig = f"{payload.reference}{amount_in_cents}COP{WOMPI_INTEGRITY_SECRET}"
    signature = hashlib.sha256(raw_sig.encode("utf-8")).hexdigest()
    return {
        "configured": True,
        "public_key": WOMPI_PUBLIC_KEY,
        "reference": payload.reference,
        "amount_in_cents": amount_in_cents,
        "currency": "COP",
        "signature": signature,
    }


def _resolve_dotted_path(data: dict, path: str) -> str:
    cur: object = data
    for part in path.split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return ""
    return "" if cur is None else str(cur)


@router.post(
    "/pagos/wompi-webhook",
    summary="Recibe eventos de transacción de Wompi y actualiza el estado de pago",
    tags=["Pagos"],
)
async def wompi_webhook(request: Request):
    """
    Valida la firma SHA-256 del evento de Wompi (si WOMPI_EVENTS_SECRET está configurado)
    y actualiza estado_pago / referencia_pago del pedido correspondiente.
    """
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Payload JSON inválido")

    data = payload.get("data") or {}
    tx = data.get("transaction") or {}
    sig_obj = payload.get("signature") or {}
    timestamp = payload.get("timestamp") or ""

    if WOMPI_EVENTS_SECRET:
        props = sig_obj.get("properties") or []
        concat = "".join(_resolve_dotted_path(data, p) for p in props) + str(timestamp) + WOMPI_EVENTS_SECRET
        expected = hashlib.sha256(concat.encode("utf-8")).hexdigest().lower()
        provided = str(sig_obj.get("checksum") or request.headers.get("X-Event-Checksum") or "").strip().lower()
        if not provided or not hmac.compare_digest(expected, provided):
            raise HTTPException(status_code=401, detail="Firma Wompi inválida")

    reference = str(tx.get("reference") or "").strip()
    tx_id = str(tx.get("id") or "").strip()
    tx_status = str(tx.get("status") or "").strip().upper()
    if not reference:
        raise HTTPException(status_code=400, detail="Referencia de transacción faltante")

    if tx_status == "APPROVED":
        mapped_status = "pagado"
    elif tx_status in ("DECLINED", "ERROR", "VOIDED"):
        mapped_status = "rechazado"
    else:
        mapped_status = "pendiente"

    if supabase_client and SUPABASE_AVAILABLE:
        try:
            supabase_client.table("pedidos").update(
                {"estado_pago": mapped_status, "referencia_pago": tx_id}
            ).eq("id", reference).execute()
        except Exception as e:
            logger.warning("No se pudo actualizar estado_pago en Supabase (%s): %s", reference, e)

    for order in orders_store:
        if order.get("order_id") == reference or order.get("id") == reference:
            order["estado_pago"] = mapped_status
            order["referencia_pago"] = tx_id
            break

    return {"ok": True, "reference": reference, "payment_status": mapped_status}
