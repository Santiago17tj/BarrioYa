"""
BarrioYa — Motor Conversacional Omnicanal de WhatsApp (Core Engine)
══════════════════════════════════════════════════════════════════════
Alimenta simultáneamente:
  1. WhatsApp Cloud API de Meta (POST /api/webhook/whatsapp)
     - Botones interactivos nativos (<=3 opciones) y Listas interactivas (>3)
     - Recibo de lectura (doble chulo azul) y soporte de ubicación GPS
  2. Asistente Web interactivo (POST /api/bot/chat)

Capacidades:
  - Catálogo vivo desde Supabase (fallback a CATALOG seed)
  - NLP en español colombiano: pedido directo en 1 frase sin elegir comercio
    previo, sinónimos/plurales, números en texto ("dos", "media docena"),
    modificar/quitar ítems, consultas de presupuesto ("barato", "menos de 10000")
  - Flujo completo con sesiones: carrito → dirección → método de pago →
    confirmación y creación REAL del pedido en Supabase / orders_store
  - Seguimiento en vivo por código BY-XXXXXXXX o "mi pedido"
  - IA opcional con Gemini (si GEMINI_API_KEY está configurado) para consultas
    abiertas y recomendaciones grounded en el catálogo real.
"""

from __future__ import annotations

import logging
import math
import re
import time
import unicodedata
from datetime import datetime, timezone
from typing import Any

import httpx

from config.db import SUPABASE_AVAILABLE, supabase_client
from config.settings import (
    ADMIN_ALERT_PHONE,
    DELIVERY_FEE,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    PUBLIC_SITE_URL,
    WHATSAPP_API_TOKEN,
    WHATSAPP_PHONE_NUMBER_ID,
)
from data.catalogo_seed import BUCARAMANGA_ZONES, CATALOG, DEFAULT_GEO_BY_ID

logger = logging.getLogger("barrioya.whatsapp")

META_GRAPH_VERSION = "v21.0"
SESSION_TTL_SECONDS = 60 * 60 * 4  # 4 horas

# Sesiones conversacionales por sender/session_id
_sessions: dict[str, dict[str, Any]] = {}

SPANISH_NUMS: dict[str, int] = {
    "un": 1, "una": 1, "uno": 1,
    "dos": 2, "par": 2,
    "tres": 3,
    "cuatro": 4,
    "cinco": 5,
    "seis": 6,
    "siete": 7,
    "ocho": 8,
    "nueve": 9,
    "diez": 10,
    "once": 11,
    "doce": 12,
    "docena": 12,
}

PAYMENT_LABELS: dict[str, str] = {
    "nequi": "📱 Nequi",
    "daviplata": "💚 Daviplata",
    "efectivo": "💵 Efectivo (contra entrega)",
    "bancolombia": "🏦 Bancolombia",
}

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "panaderia": ["panaderia", "pan", "pandebono", "pan de bono", "empanada", "bunuelo", "arepa", "almojabana", "jugo", "cafe", "desayuno"],
    "restaurante": ["restaurante", "sazon", "almuerzo", "bandeja", "paisa", "arroz con pollo", "sancocho", "hamburguesa", "limonada", "ceviche", "comida"],
    "tienda": ["tienda", "carmen", "leche", "pan tajado", "huevo", "arroz", "gaseosa", "aceite", "abarrotes", "mercado"],
    "mascotas": ["mascota", "perro", "paseo", "paseador", "bano canino", "cuidado diurno", "entrenamiento"],
    "mandados": ["mandado", "recibo", "paquete", "diligencia", "vuelta", "recogida", "mensajeria"],
    "tecnicos": ["tecnico", "plomer", "electric", "tutor", "reparacion", "arreglo", "clase"],
}

STOPWORDS = {
    "de", "del", "la", "el", "los", "las", "con", "sin", "para", "por", "en",
    "quiero", "dame", "mandame", "enviame", "necesito", "pedir", "porfa",
    "por favor", "hola", "buenas", "buenos", "dias", "tardes", "noches",
    "me", "regalas", "traeme", "agregar", "agrega", "mas", "otro", "otra",
}


def _norm(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower().strip()


def _stem(word: str) -> str:
    """Stemming ligero para plurales en español (empanadas -> empanada, panes -> pan)."""
    w = _norm(word)
    if len(w) <= 3:
        return w
    if w.endswith("es") and len(w) > 4:
        return w[:-2]
    if w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _fmt_cop(amount: int) -> str:
    return f"${int(amount):,}".replace(",", ".")


def _is_service(item: dict) -> bool:
    t = _norm(str(item.get("type") or item.get("tipo") or "product"))
    return t in ("service", "servicio")


def _calc_delivery(cart: list[dict]) -> int:
    if not cart:
        return 0
    return DELIVERY_FEE if any(not _is_service(it) for it in cart) else 0


def _load_session_from_db(session_id: str) -> dict[str, Any] | None:
    if not supabase_client or not session_id:
        return None
    try:
        res = (
            supabase_client.table("bot_sesiones")
            .select("data")
            .eq("session_id", session_id)
            .limit(1)
            .execute()
        )
        if res.data and isinstance(res.data[0].get("data"), dict):
            return dict(res.data[0]["data"])
    except Exception as e:
        logger.debug("Sesión DB no disponible (%s): %s", session_id, e)
    return None


def _save_session_to_db(session_id: str, sess: dict[str, Any]) -> None:
    if not supabase_client or not session_id:
        return
    try:
        payload_data = dict(sess)
        now_iso = datetime.now(timezone.utc).isoformat()
        existing = (
            supabase_client.table("bot_sesiones")
            .select("session_id")
            .eq("session_id", session_id)
            .limit(1)
            .execute()
        )
        if existing.data:
            supabase_client.table("bot_sesiones").update(
                {"data": payload_data, "updated_at": now_iso}
            ).eq("session_id", session_id).execute()
        else:
            supabase_client.table("bot_sesiones").insert(
                {"session_id": session_id, "data": payload_data, "updated_at": now_iso}
            ).execute()
    except Exception as e:
        logger.debug("No se pudo persistir sesión DB (%s): %s", session_id, e)


def _get_session(session_id: str) -> dict[str, Any]:
    now = time.time()
    # Limpiar sesiones vencidas si hay muchas
    if len(_sessions) > 500:
        expired = [k for k, v in _sessions.items() if now - v.get("updated_at", 0) > SESSION_TTL_SECONDS]
        for k in expired:
            _sessions.pop(k, None)

    sess = _sessions.get(session_id)
    if not sess or (now - sess.get("updated_at", 0) > SESSION_TTL_SECONDS):
        db_sess = _load_session_from_db(session_id)
        if db_sess and (now - float(db_sess.get("updated_at", 0)) <= SESSION_TTL_SECONDS):
            sess = db_sess
        else:
            sess = {
                "state": "WELCOME",
                "business": None,
                "cart": [],
                "address": "",
                "payment_method": "",
                "pending_order_id": None,
                "last_order_id": None,
                "user_location": None,
                "pending_nearby_query": None,
                "updated_at": now,
            }
        _sessions[session_id] = sess
    sess["updated_at"] = now
    return sess


def reset_session(session_id: str) -> None:
    _sessions.pop(session_id, None)
    if supabase_client and session_id:
        try:
            supabase_client.table("bot_sesiones").delete().eq("session_id", session_id).execute()
        except Exception:
            pass


def extract_message_data(payload: dict) -> dict | None:
    """Extrae sender, sender_name, message_text, message_type y location del payload de Meta."""
    try:
        entry = payload.get("entry", [])
        if not entry:
            return None

        changes = entry[0].get("changes", [])
        if not changes:
            return None

        value = changes[0].get("value", {})
        messages = value.get("messages", [])
        if not messages:
            return None

        message = messages[0]
        contacts = value.get("contacts", [])
        sender_name = "Vecino"
        if contacts:
            sender_name = contacts[0].get("profile", {}).get("name", "Vecino")

        message_type = message.get("type", "unknown")
        message_text = ""
        location_info = None

        if message_type == "text":
            message_text = message.get("text", {}).get("body", "")
        elif message_type == "interactive":
            interactive = message.get("interactive", {})
            if "button_reply" in interactive:
                br = interactive["button_reply"]
                message_text = br.get("id") or br.get("title", "")
            elif "list_reply" in interactive:
                lr = interactive["list_reply"]
                message_text = lr.get("id") or lr.get("title", "")
        elif message_type == "location":
            loc = message.get("location", {})
            lat = loc.get("latitude")
            lng = loc.get("longitude")
            loc_name = loc.get("name") or loc.get("address") or ""
            location_info = {"lat": lat, "lng": lng, "label": loc_name}
            if loc_name:
                message_text = loc_name
            elif lat is not None and lng is not None:
                message_text = f"Ubicación GPS ({lat:.5f}, {lng:.5f}), Bucaramanga"
            else:
                message_text = "[Ubicación recibida]"
        elif message_type == "image":
            message_text = "[Imagen recibida]"
        elif message_type == "audio":
            message_text = "[Audio recibido]"

        return {
            "sender": message.get("from", ""),
            "sender_name": sender_name,
            "message_text": message_text,
            "message_type": message_type,
            "message_id": message.get("id", ""),
            "timestamp": message.get("timestamp", ""),
            "location": location_info,
        }

    except (IndexError, KeyError, TypeError) as e:
        logger.error("Error extrayendo datos del webhook: %s", e)
        return None


def _load_businesses() -> list[dict]:
    """Obtiene comercios (con geo/horario) y sus ítems desde Supabase o CATALOG seed."""
    if supabase_client and SUPABASE_AVAILABLE:
        try:
            biz_rows = supabase_client.table("comercios").select("*").execute().data or []
            if biz_rows:
                ids = [b["id"] for b in biz_rows]
                item_rows = (
                    supabase_client.table("catalogo")
                    .select("id, id_comercio, nombre_item, precio, emoji, tipo, proveedor, zona, duracion")
                    .in_("id_comercio", ids)
                    .execute()
                    .data
                    or []
                )
                result = []
                for b in biz_rows:
                    fb = DEFAULT_GEO_BY_ID.get(b["id"], {})
                    items = [
                        {
                            "id": str(it.get("id")) if it.get("id") is not None else None,
                            "name": it["nombre_item"],
                            "price": int(it["precio"]),
                            "emoji": it.get("emoji") or "🛍️",
                            "type": "service" if _norm(it.get("tipo") or "") in ("servicio", "service") else "product",
                            "provider": it.get("proveedor"),
                            "zone": it.get("zona"),
                            "duration": it.get("duracion"),
                        }
                        for it in item_rows
                        if it.get("id_comercio") == b["id"]
                    ]
                    result.append(
                        {
                            "id": b["id"],
                            "name": b["nombre"],
                            "emoji": b.get("emoji") or "🏪",
                            "category": b.get("categoria") or "",
                            "zone": b.get("zona") or "Bucaramanga",
                            "lat": b.get("lat") if b.get("lat") is not None else fb.get("lat"),
                            "lng": b.get("lng") if b.get("lng") is not None else fb.get("lng"),
                            "address": b.get("direccion") or fb.get("address") or b.get("zona") or "Bucaramanga",
                            "hours": b.get("horario") or fb.get("hours") or "7:00 AM - 9:00 PM",
                            "items": items,
                        }
                    )
                return result
        except Exception as e:
            logger.warning("Fallback CATALOG en WhatsApp service: %s", e)

    return [
        {
            "id": b.id,
            "name": b.name,
            "emoji": b.emoji,
            "category": b.category,
            "zone": b.zone,
            "lat": b.lat if b.lat is not None else DEFAULT_GEO_BY_ID.get(b.id, {}).get("lat"),
            "lng": b.lng if b.lng is not None else DEFAULT_GEO_BY_ID.get(b.id, {}).get("lng"),
            "address": b.address or DEFAULT_GEO_BY_ID.get(b.id, {}).get("address") or b.zone,
            "hours": b.hours or DEFAULT_GEO_BY_ID.get(b.id, {}).get("hours") or "7:00 AM - 9:00 PM",
            "items": [
                {
                    "id": it.id,
                    "name": it.name,
                    "price": int(it.price),
                    "emoji": it.emoji,
                    "type": "service" if _norm(it.type) in ("servicio", "service") else "product",
                    "provider": it.provider,
                    "zone": it.zone,
                    "duration": it.duration,
                }
                for it in b.items
            ],
        }
        for b in CATALOG
    ]


def _haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> int:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return int(round(2 * r * math.asin(math.sqrt(a))))


def _detect_zone_in_text(text: str) -> dict | None:
    """Detecta si el usuario mencionó un barrio de Bucaramanga o tocó zone:<key>."""
    clean = _norm(text)
    if clean.startswith("zone:"):
        key = clean.split(":", 1)[1].strip()
        return BUCARAMANGA_ZONES.get(key)
    for key, info in BUCARAMANGA_ZONES.items():
        if key in clean:
            return info
    return None


def _extract_nearby_need(text: str) -> str:
    """Extrae qué está buscando el usuario en una consulta tipo Páginas Amarillas."""
    clean = _norm(text)
    noise = [
        "que hay cerca de mi", "que hay cerca", "cerca de mi", "cerca mio",
        "paginas amarillas", "directorio", "negocios cerca", "tiendas cerca",
        "donde compro", "donde comprar", "donde consigo", "donde encuentro",
        "donde venden", "donde hay", "necesito un", "necesito una", "necesito",
        "busco un", "busco una", "busco", "quiero comprar", "estoy en",
        "por aqui", "alrededor", "en el sector", "en el barrio", "cerca de",
        "cerca", "abierto", "abiertos", "barrio", "sector", "bucaramanga",
    ]
    for phrase in noise:
        clean = clean.replace(phrase, " ")
    for zkey in BUCARAMANGA_ZONES:
        clean = clean.replace(zkey, " ")
    tokens = [t for t in re.findall(r"[a-z0-9]+", clean) if t not in STOPWORDS and len(t) > 2]
    return " ".join(tokens).strip()


def _is_nearby_intent(text: str) -> bool:
    clean = _norm(text)
    triggers = (
        "cerca", "ubicacion", "paginas amarillas", "directorio", "por aqui",
        "alrededor", "donde compro", "donde comprar", "donde consigo",
        "donde venden", "donde encuentro", "donde hay", "estoy en ",
        "que hay en ", "negocios en ", "zone:",
    )
    return any(t in clean for t in triggers)


def _rank_nearby_businesses(
    lat: float,
    lng: float,
    businesses: list[dict],
    need_query: str = "",
    radius_km: float = 2.0,
) -> list[dict]:
    """Ordena comercios por cercanía real y filtra si el usuario busca un producto/servicio."""
    need_clean = _norm(need_query)
    need_stems = [_stem(w) for w in re.findall(r"[a-z0-9]+", need_clean) if len(w) > 2]
    radius_m = int(radius_km * 1000)

    ranked = []
    for b in businesses:
        b_lat = b.get("lat")
        b_lng = b.get("lng")
        if b_lat is None or b_lng is None:
            fb = DEFAULT_GEO_BY_ID.get(b["id"], {})
            b_lat = fb.get("lat", 7.1180)
            b_lng = fb.get("lng", -73.1140)

        matching_items = []
        if need_stems:
            biz_blob = _norm(f"{b['id']} {b['name']} {b.get('category', '')}")
            cat_kws = CATEGORY_KEYWORDS.get(_norm(b["id"]), [])
            biz_hit = any(st in biz_blob or any(st in _stem(k) or _stem(k) in st for k in cat_kws) for st in need_stems)
            for it in b.get("items", []):
                if _score_item(need_clean, it) >= 4 or any(st in _norm(it["name"]) for st in need_stems):
                    matching_items.append(it)
            if not biz_hit and not matching_items:
                continue

        dist_m = _haversine_m(lat, lng, float(b_lat), float(b_lng))
        dist_label = f"{dist_m} m" if dist_m < 1000 else f"{dist_m / 1000:.1f} km"
        eta_min = max(5, min(40, int(round(dist_m / 120)) + 5))

        ranked.append({
            "id": b["id"],
            "name": b["name"],
            "emoji": b.get("emoji") or "🏪",
            "category": b.get("category") or "",
            "zone": b.get("zone") or "Bucaramanga",
            "address": b.get("address") or b.get("zone") or "",
            "hours": b.get("hours") or "7:00 AM - 9:00 PM",
            "distance_m": dist_m,
            "distance_label": dist_label,
            "eta_min": eta_min,
            "within_radius": dist_m <= radius_m,
            "matching_items": [
                {"name": it["name"], "price": int(it["price"]), "emoji": it.get("emoji") or "🛍️"}
                for it in (matching_items if matching_items else b.get("items", [])[:3])[:3]
            ],
        })

    ranked.sort(key=lambda x: x["distance_m"])
    return ranked


def _lookup_order_status(order_id: str) -> dict | None:
    """Consulta estado real del pedido en Supabase o fallback orders_store."""
    if supabase_client and SUPABASE_AVAILABLE:
        try:
            res = (
                supabase_client.table("pedidos")
                .select("id, id_comercio, total, estado")
                .eq("id", order_id)
                .limit(1)
                .execute()
            )
            if res.data:
                return res.data[0]
        except Exception as e:
            logger.error("Error consultando pedido %s desde WhatsApp: %s", order_id, e)

    try:
        from routes.pedidos import orders_store

        for o in orders_store:
            if o.get("order_id") == order_id or o.get("id") == order_id:
                raw_estado = o.get("estado") or o.get("internal_status") or "recibido"
                return {
                    "id": order_id,
                    "id_comercio": o.get("business") or o.get("id_comercio") or "",
                    "total": o.get("total") or 0,
                    "estado": "recibido" if raw_estado == "received" else raw_estado,
                }
    except Exception:
        pass
    return None


def _persist_bot_order(
    order_id: str,
    business: dict,
    cart: list[dict],
    address: str,
    payment_method: str,
    sender: str,
    sender_name: str,
) -> dict:
    """Guarda el pedido real en Supabase (o orders_store fallback) preservando integridad."""
    subtotal = sum(int(it["price"]) * int(it["qty"]) for it in cart)
    delivery_fee = _calc_delivery(cart)
    total = subtotal + delivery_fee
    now_iso = datetime.now(timezone.utc).isoformat()

    customer = {
        "name": sender_name or "Cliente WhatsApp",
        "phone": sender if sender and not sender.startswith("web-") else "",
        "email": "",
        "payment_method": payment_method or "efectivo",
        "address": address,
    }

    saved_db = False
    if supabase_client and SUPABASE_AVAILABLE:
        try:
            supabase_client.table("pedidos").insert({
                "id": order_id,
                "id_comercio": business["id"],
                "subtotal": subtotal,
                "costo_envio": delivery_fee,
                "total": total,
                "estado": "recibido",
                "datos_cliente": customer,
            }).execute()
            supabase_client.table("pedido_items").insert([
                {
                    "id_pedido": order_id,
                    "nombre_item": it["name"],
                    "cantidad": int(it["qty"]),
                    "subtotal": int(it["price"]) * int(it["qty"]),
                }
                for it in cart
            ]).execute()
            saved_db = True
        except Exception as e:
            logger.error("❌ Error guardando pedido bot en Supabase: %s", e)

    if not saved_db:
        from routes.pedidos import orders_store

        orders_store.append({
            "order_id": order_id,
            "id": order_id,
            "id_comercio": business["id"],
            "business": business["name"],
            "items": [
                {
                    "name": it["name"],
                    "emoji": it.get("emoji") or "🛍️",
                    "type": "service" if _is_service(it) else "product",
                    "quantity": int(it["qty"]),
                    "unit_price": int(it["price"]),
                    "total": int(it["price"]) * int(it["qty"]),
                }
                for it in cart
            ],
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "total": total,
            "estado": "recibido",
            "internal_status": "received",
            "received_at": now_iso,
            "created_at": now_iso,
            "customer": customer,
        })

    logger.info("🤖📦 Pedido creado por bot: %s | %s | Total %s", order_id, business["name"], _fmt_cop(total))
    return {
        "order_id": order_id,
        "business": business["name"],
        "id_comercio": business["id"],
        "items": [
            {"name": it["name"], "quantity": int(it["qty"]), "price": int(it["price"])}
            for it in cart
        ],
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": total,
        "address": address,
        "payment_method": payment_method or "efectivo",
        "created_at": now_iso,
    }


def _extract_qty(segment: str) -> int:
    clean = _norm(segment)
    if "media docena" in clean:
        return 6
    m = re.search(r"\b(\d{1,2})\b", clean)
    if m:
        return max(1, min(int(m.group(1)), 20))
    for word, num in SPANISH_NUMS.items():
        if re.search(rf"\b{word}\b", clean):
            return num
    return 1


def _score_item(segment_clean: str, item: dict) -> int:
    """Puntúa coincidencia entre un segmento de texto y un ítem del catálogo."""
    item_clean = _norm(item["name"])
    item_compact = item_clean.replace(" ", "")
    seg_compact = segment_clean.replace(" ", "")

    if item_clean in segment_clean or (len(item_compact) >= 6 and item_compact in seg_compact):
        return 20

    seg_tokens = [_stem(t) for t in re.findall(r"[a-z0-9]+", segment_clean) if t not in STOPWORDS]
    item_tokens = [_stem(t) for t in re.findall(r"[a-z0-9]+", item_clean) if t not in STOPWORDS and len(t) > 2]
    if not item_tokens or not seg_tokens:
        return 0

    hits = 0
    for it_tok in item_tokens:
        if it_tok in seg_tokens or any(len(it_tok) >= 4 and (it_tok in st or st in it_tok) for st in seg_tokens if len(st) >= 4):
            hits += 1

    if hits == 0:
        return 0
    # Bonus si coinciden todas las palabras clave del ítem
    return hits * 4 + (5 if hits == len(item_tokens) else 0)


def _extract_items_from_text(text: str, candidate_items: list[dict]) -> list[tuple[dict, int]]:
    """Extrae pares (item, qty) de una frase en español natural."""
    segments = [
        _norm(s)
        for s in re.split(r",|\by\b|\+|\btambien\b|\bademas\b", text, flags=re.IGNORECASE)
        if _norm(s)
    ]
    found: list[tuple[dict, int]] = []
    for seg in segments:
        best_item = None
        best_score = 0
        for item in candidate_items:
            sc = _score_item(seg, item)
            if sc > best_score:
                best_score = sc
                best_item = item
        if best_item and best_score >= 4:
            qty = 1 if _is_service(best_item) else _extract_qty(seg)
            found.append((best_item, qty))
    return found


def _extract_inline_address(raw_text: str) -> str:
    """Detecta una dirección colombiana incrustada (ej. 'para Calle 45 #28-30 Cabecera')."""
    m = re.search(
        r"\b((?:calle|cll|cl|carrera|cra|kr|k|avenida|av|diagonal|diag|transversal|tv)\s+\d+[a-z]?(?:\s*#?\s*\d+[a-z]?(?:-\d+)?)?[^,\n]*(?:,\s*[^,\n]+)?)",
        raw_text,
        flags=re.IGNORECASE,
    )
    return m.group(1).strip() if m else ""


def _match_business(text: str, businesses: list[dict]) -> dict | None:
    clean = _norm(text)
    if clean.startswith("biz:"):
        target_id = clean.split(":", 1)[1]
        return next((b for b in businesses if _norm(b["id"]) == target_id), None)

    for b in businesses:
        if _norm(b["id"]) == clean or _norm(b["name"]) == clean:
            return b
    for b in businesses:
        if _norm(b["id"]) in clean or _norm(b["name"]) in clean:
            return b
    for bid, kws in CATEGORY_KEYWORDS.items():
        if any(k in clean for k in kws):
            match = next((b for b in businesses if _norm(b["id"]) == bid), None)
            if match:
                return match
    return None


def _match_items_across_catalog(text: str, businesses: list[dict]) -> tuple[dict | None, list[tuple[dict, int]]]:
    """Si el usuario pide productos directo sin elegir negocio, detecta el negocio con más coincidencias."""
    best_biz = None
    best_matches: list[tuple[dict, int]] = []
    for b in businesses:
        matches = _extract_items_from_text(text, b["items"])
        if len(matches) > len(best_matches):
            best_biz = b
            best_matches = matches
    return best_biz, best_matches


def _cart_text(business: dict, cart: list[dict]) -> str:
    subtotal = sum(int(i["price"]) * int(i["qty"]) for i in cart)
    fee = _calc_delivery(cart)
    total = subtotal + fee
    lines = [f"🛒 *Tu carrito en {business['name']}:*"]
    for i in cart:
        lines.append(f"• {i['emoji']} {i['qty']}x {i['name']} — {_fmt_cop(int(i['price']) * int(i['qty']))}")
    lines.append(f"\nSubtotal: *{_fmt_cop(subtotal)}*")
    lines.append(f"Envío: *{_fmt_cop(fee) if fee > 0 else 'Sin costo'}*")
    lines.append(f"*Total: {_fmt_cop(total)}*")
    return "\n".join(lines)


def _session_cart_payload(sess: dict) -> dict:
    cart = sess.get("cart") or []
    subtotal = sum(int(i["price"]) * int(i["qty"]) for i in cart)
    fee = _calc_delivery(cart)
    return {
        "business": sess["business"]["name"] if sess.get("business") else "",
        "business_id": sess["business"]["id"] if sess.get("business") else "",
        "items": [
            {
                "name": i["name"],
                "emoji": i.get("emoji") or "🛍️",
                "qty": int(i["qty"]),
                "price": int(i["price"]),
                "type": i.get("type") or "product",
            }
            for i in cart
        ],
        "count": sum(int(i["qty"]) for i in cart),
        "subtotal": subtotal,
        "delivery_fee": fee,
        "total": subtotal + fee,
    }


def _merge_items_into_cart(cart: list[dict], new_items: list[tuple[dict, int]]) -> list[dict]:
    added: list[dict] = []
    for item, qty in new_items:
        safe_qty = 1 if _is_service(item) else max(1, min(qty, 20))
        existing = next((c for c in cart if c["name"] == item["name"]), None)
        if existing:
            existing["qty"] = 1 if _is_service(item) else min(existing["qty"] + safe_qty, 20)
        else:
            cart.append({**item, "qty": safe_qty})
        added.append({**item, "qty": safe_qty})
    return added


async def _try_gemini_recommendation(user_text: str, businesses: list[dict]) -> str | None:
    """Usa Gemini solo para preguntas abiertas/recomendaciones cuando GEMINI_API_KEY está configurado."""
    if not GEMINI_API_KEY:
        return None
    catalog_lines = []
    for b in businesses:
        items_str = ", ".join(f"{it['name']} ({_fmt_cop(it['price'])})" for it in b["items"][:8])
        catalog_lines.append(f"- {b['name']}: {items_str}")
    prompt = (
        "Eres el asistente virtual de BarrioYa en Bucaramanga, Colombia. "
        "Responde en máximo 4 líneas, tono amigable y cercano, usando SOLO productos reales de este catálogo:\n"
        + "\n".join(catalog_lines)
        + f"\n\nMensaje del usuario: {user_text}\n"
        "Recomienda 2 o 3 opciones concretas con su precio e invítalo a escribir qué desea pedir."
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
            )
            if r.status_code == 200:
                data = r.json()
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                if parts and parts[0].get("text"):
                    return parts[0]["text"].strip()
    except Exception as e:
        logger.warning("Gemini fallback omitido: %s", e)
    return None


def _reply(
    text: str,
    sess: dict,
    *,
    quick_replies: list[dict[str, str]] | None = None,
    menu_items: list[dict] | None = None,
    order_card: dict | None = None,
    confirmed_order: dict | None = None,
    nearby_businesses: list[dict] | None = None,
    list_title: str | None = None,
) -> dict[str, Any]:
    return {
        "reply": text,
        "state": sess["state"],
        "quick_replies": quick_replies or [],
        "menu_items": menu_items or [],
        "order_card": order_card,
        "confirmed_order": confirmed_order,
        "nearby_businesses": nearby_businesses or [],
        "user_location": sess.get("user_location"),
        "list_title": list_title,
        "cart": _session_cart_payload(sess),
    }


def _nearby_directory_response(
    sess: dict,
    businesses: list[dict],
    need_query: str = "",
) -> dict[str, Any]:
    """Construye la respuesta tipo 'Páginas Amarillas del Barrio' ordenada por cercanía."""
    loc = sess["user_location"]
    ranked = _rank_nearby_businesses(loc["lat"], loc["lng"], businesses, need_query=need_query, radius_km=2.0)

    if not ranked and need_query:
        ranked = _rank_nearby_businesses(loc["lat"], loc["lng"], businesses, need_query="", radius_km=2.0)
        header = (
            f"📍 Ubicación: *{loc['label']}*\n"
            f"No encontré exactamente *\"{need_query}\"*, pero esto es lo que tienes más cerca ahora mismo:"
        )
    elif need_query:
        header = f"📍 Cerca de *{loc['label']}* para *\"{need_query}\"* (ordenado por cercanía):"
    else:
        in_2km = sum(1 for r in ranked if r["within_radius"])
        header = (
            f"📍 *Páginas Amarillas cerca de {loc['label']}*\n"
            f"Encontré *{in_2km}* opciones a menos de 2 km (y {len(ranked)} en total):"
        )

    lines = [header, ""]
    for idx, b in enumerate(ranked[:5], 1):
        badge = "🟢" if b["within_radius"] else "🟡"
        preview = ", ".join(f"{it['name']} ({_fmt_cop(it['price'])})" for it in b["matching_items"][:2])
        lines.append(
            f"{idx}. {b['emoji']} *{b['name']}* — {badge} *{b['distance_label']}* (~{b['eta_min']} min)\n"
            f"   📍 {b['address']} · 🕒 {b['hours']}\n"
            f"   ✨ {preview}"
        )

    lines.append("\n👇 Toca un comercio para ver su menú o pregúntame qué necesitas (ej: *\"dónde compro pan cerca\"*).")
    sess["state"] = "SELECT_BUSINESS"
    qrs = [{"label": f"{b['emoji']} {b['name']} ({b['distance_label']})", "value": f"biz:{b['id']}"} for b in ranked[:4]]
    return _reply(
        "\n".join(lines),
        sess,
        quick_replies=qrs,
        nearby_businesses=ranked[:6],
        list_title="Cerca de ti",
    )


def _menu_response(business: dict, sess: dict, intro: str | None = None) -> dict[str, Any]:
    lines = [intro or f"¡Listo! {business['emoji']} Aquí tienes el menú de *{business['name']}*:"]
    for it in business["items"][:8]:
        lines.append(f"• {it['emoji']} *{it['name']}* — {_fmt_cop(it['price'])}")
    lines.append('\n✍️ Escribe lo que deseas pedir (ej: *"2 pan de bono y 1 jugo"*) o toca un producto:')
    qrs = [{"label": f"{it['emoji']} {it['name']}", "value": it["name"]} for it in business["items"][:4]]
    qrs.append({"label": "🏪 Otros negocios", "value": "ver negocios"})
    return _reply(
        "\n".join(lines),
        sess,
        quick_replies=qrs,
        menu_items=business["items"],
        list_title=business["name"][:24],
    )


async def handle_bot_turn(
    session_id: str,
    message_text: str,
    sender_name: str = "Vecino",
    location: dict | None = None,
) -> dict[str, Any]:
    """
    Procesa un turno conversacional completo (usado por /api/bot/chat y /api/webhook/whatsapp).
    Soporta ubicación GPS nativa, directorio cercano (Páginas Amarillas), NLP, pagos y pedidos reales,
    persistiendo la sesión en Supabase cuando está conectado.
    """
    result = await _handle_bot_turn_inner(
        session_id,
        message_text,
        sender_name=sender_name,
        location=location,
    )
    sess = _sessions.get(session_id)
    if sess is not None:
        _save_session_to_db(session_id, sess)
    return result


async def _handle_bot_turn_inner(
    session_id: str,
    message_text: str,
    sender_name: str = "Vecino",
    location: dict | None = None,
) -> dict[str, Any]:
    raw = (message_text or "").strip()
    clean = _norm(raw)
    sess = _get_session(session_id)
    businesses = _load_businesses()

    # ── 0A. Si el usuario compartió un pin GPS real ──
    if location and location.get("lat") is not None and location.get("lng") is not None:
        loc_obj = {
            "lat": float(location["lat"]),
            "lng": float(location["lng"]),
            "label": location.get("label") or f"{float(location['lat']):.4f}, {float(location['lng']):.4f}",
        }
        sess["user_location"] = loc_obj

        if sess["state"] == "ENTER_ADDRESS":
            sess["address"] = loc_obj["label"]
            sess["state"] = "SELECT_PAYMENT"
            return _reply(
                f"📍 ¡Recibí tu ubicación!: *{loc_obj['label']}*\n\n💳 ¿Cómo deseas pagar tu pedido?",
                sess,
                quick_replies=[
                    {"label": "📱 Nequi", "value": "pay:nequi"},
                    {"label": "💚 Daviplata", "value": "pay:daviplata"},
                    {"label": "💵 Efectivo", "value": "pay:efectivo"},
                    {"label": "🏦 Bancolombia", "value": "pay:bancolombia"},
                ],
                list_title="Método de pago",
            )

        pending_need = sess.pop("pending_nearby_query", None) or _extract_nearby_need(raw)
        return _nearby_directory_response(sess, businesses, need_query=pending_need)

    # ── 0B. Comandos globales en cualquier estado ──
    if clean in ("reiniciar", "reset", "nuevo pedido", "empezar de nuevo"):
        last_id = sess.get("last_order_id")
        reset_session(session_id)
        sess = _get_session(session_id)
        sess["last_order_id"] = last_id
        sess["state"] = "SELECT_BUSINESS"
        biz_lines = "\n".join(f"• {b['emoji']} *{b['name']}* ({len(b['items'])} opciones)" for b in businesses)
        return _reply(
            f"🔄 ¡Listo {sender_name}! Empecemos un pedido nuevo.\n\n{biz_lines}\n\n¿Qué te gustaría pedir hoy?",
            sess,
            quick_replies=[{"label": f"{b['emoji']} {b['name']}", "value": f"biz:{b['id']}"} for b in businesses],
            list_title="Ver comercios",
        )

    # Consulta directa de estado por código BY-XXXXXXXX
    order_match = re.search(r"\b(BY-\d{8})\b", raw.upper())
    if order_match or any(k in clean for k in ("mi pedido", "donde va mi pedido", "estado del pedido", "estado de mi pedido")):
        target_id = order_match.group(1) if order_match else sess.get("last_order_id")
        if not target_id:
            return _reply(
                "Aún no tengo un código de pedido guardado aquí. Escribe tu código (ej: *BY-12345678*) o inicia un pedido nuevo 😊",
                sess,
                quick_replies=[
                    {"label": "🛒 Pedir domicilio", "value": "ver negocios"},
                    {"label": "🐾 Mascotas", "value": "biz:mascotas"},
                ],
            )
        order = _lookup_order_status(target_id)
        if not order:
            return _reply(
                f"No encontré el pedido *#{target_id}* 🤔. Verifica el código o consulta en {PUBLIC_SITE_URL}/tracking.html",
                sess,
                quick_replies=[{"label": "🛒 Hacer pedido nuevo", "value": "nuevo pedido"}],
            )
        estado_map = {
            "recibido": "🆕 Recibido por el comercio",
            "preparando": "👨‍🍳 En preparación",
            "enviado": "🛵 En camino hacia tu dirección",
            "entregado": "✅ Entregado",
        }
        est = estado_map.get(str(order.get("estado", "")).lower(), str(order.get("estado", "recibido")))
        total = int(order.get("total") or 0)
        return _reply(
            f"📦 *Pedido #{target_id}*\n"
            f"Estado: *{est}*\n"
            f"Total: *{_fmt_cop(total)} COP*\n"
            f"Seguimiento en vivo: {PUBLIC_SITE_URL}/tracking.html?order={target_id}",
            sess,
            quick_replies=[
                {"label": "🔄 Nuevo pedido", "value": "nuevo pedido"},
                {"label": "📋 Ver negocios", "value": "ver negocios"},
            ],
        )

    # ── 0C. Páginas Amarillas del Barrio ("qué hay cerca", "dónde compro X", "zone:cabecera") ──
    has_inline_order_addr = bool(_extract_inline_address(raw))
    if sess["state"] != "ENTER_ADDRESS" and (
        _is_nearby_intent(raw) or (_detect_zone_in_text(raw) and not has_inline_order_addr)
    ):
        detected_zone = _detect_zone_in_text(raw)
        need = _extract_nearby_need(raw)

        if detected_zone:
            sess["user_location"] = {
                "lat": detected_zone["lat"],
                "lng": detected_zone["lng"],
                "label": detected_zone["label"],
            }
            if not need and sess.get("pending_nearby_query"):
                need = sess.pop("pending_nearby_query")
            return _nearby_directory_response(sess, businesses, need_query=need)

        if sess.get("user_location"):
            return _nearby_directory_response(sess, businesses, need_query=need)

        if need:
            sess["pending_nearby_query"] = need
        ask_intro = (
            f"📍 ¡Claro! Para mostrarte dónde conseguir *{need}* más cerca de ti, "
            if need
            else "📍 ¡Con gusto! Para mostrarte las *Páginas Amarillas de tu barrio* (lo que tienes a menos de 2 km), "
        )
        return _reply(
            ask_intro + "compárteme tu *ubicación 📍* o toca tu barrio en Bucaramanga:",
            sess,
            quick_replies=[
                {"label": "📍 Cabecera", "value": "zone:cabecera"},
                {"label": "📍 Sotomayor", "value": "zone:sotomayor"},
                {"label": "📍 Provenza", "value": "zone:provenza"},
                {"label": "📍 La Ciudadela", "value": "zone:ciudadela"},
                {"label": "📍 Centro", "value": "zone:centro"},
            ],
            list_title="Elegir mi barrio",
        )

    # Consulta por presupuesto ("barato", "menos de 10000", "economico")
    budget_match = re.search(r"(?:menos de|maximo|hasta|con)\s*\$?\s*(\d{4,6})", clean.replace(".", ""))
    if budget_match or any(k in clean for k in ("barato", "economico", "que me recomiendas", "que recomiendas", "promo")):
        max_price = int(budget_match.group(1)) if budget_match else 10000
        affordable = []
        for b in businesses:
            for it in b["items"]:
                if int(it["price"]) <= max_price:
                    affordable.append((b, it))
        affordable.sort(key=lambda x: x[1]["price"])
        ai_text = await _try_gemini_recommendation(raw, businesses)
        if ai_text:
            return _reply(
                ai_text,
                sess,
                quick_replies=[{"label": f"{b['emoji']} {b['name']}", "value": f"biz:{b['id']}"} for b in businesses[:4]],
            )
        top = affordable[:6]
        lines = [f"💡 Opciones económicas (hasta *{_fmt_cop(max_price)}*):"]
        for b, it in top:
            lines.append(f"• {it['emoji']} *{it['name']}* ({b['name']}) — {_fmt_cop(it['price'])}")
        lines.append("\n¿Cuál te provoco? Escríbelo directo y lo armo de una 😉")
        return _reply(
            "\n".join(lines),
            sess,
            quick_replies=[{"label": f"{it['emoji']} {it['name']}", "value": it["name"]} for _, it in top[:4]],
        )

    # Ver negocios / cambiar comercio
    if any(k in clean for k in ("ver negocios", "otros negocios", "cambiar negocio", "ver menu", "comercios", "catalogo")) and sess["state"] != "ENTER_ADDRESS":
        sess["state"] = "SELECT_BUSINESS"
        biz_lines = "\n".join(f"• {b['emoji']} *{b['name']}* — {b.get('zone', 'Tu barrio')}" for b in businesses)
        return _reply(
            f"🏪 *Comercios y servicios disponibles:*\n{biz_lines}\n\n¿De cuál quieres pedir?",
            sess,
            quick_replies=[{"label": f"{b['emoji']} {b['name']}", "value": f"biz:{b['id']}"} for b in businesses],
            list_title="Elegir comercio",
        )

    # Quitar un ítem del carrito ("quita las empanadas", "elimina el jugo")
    if sess["cart"] and any(clean.startswith(p) or f" {p} " in f" {clean} " for p in ("quita", "quitar", "elimina", "eliminar", "saca", "borra")):
        if "carrito" in clean or "todo" in clean:
            sess["cart"] = []
            sess["state"] = "VIEW_MENU" if sess["business"] else "SELECT_BUSINESS"
            return _reply(
                "🗑️ Carrito vaciado. ¿Qué deseas pedir ahora?",
                sess,
                quick_replies=(
                    [{"label": f"{it['emoji']} {it['name']}", "value": it["name"]} for it in sess["business"]["items"][:4]]
                    if sess["business"]
                    else [{"label": f"{b['emoji']} {b['name']}", "value": f"biz:{b['id']}"} for b in businesses]
                ),
            )
        to_remove = _extract_items_from_text(raw, sess["cart"])
        if to_remove:
            names = {it["name"] for it, _ in to_remove}
            sess["cart"] = [c for c in sess["cart"] if c["name"] not in names]
            removed_str = ", ".join(names)
            if not sess["cart"]:
                sess["state"] = "VIEW_MENU"
                return _reply(
                    f"🗑️ Quité *{removed_str}*. Tu carrito quedó vacío — dime qué quieres agregar.",
                    sess,
                    quick_replies=[{"label": f"{it['emoji']} {it['name']}", "value": it["name"]} for it in sess["business"]["items"][:4]],
                )
            return _reply(
                f"🗑️ Quité *{removed_str}*.\n\n{_cart_text(sess['business'], sess['cart'])}\n\n¿Confirmamos o agregas algo más?",
                sess,
                quick_replies=[
                    {"label": "✅ Confirmar pedido", "value": "confirmar"},
                    {"label": "➕ Agregar más", "value": "agregar mas"},
                    {"label": "🗑️ Vaciar carrito", "value": "vaciar"},
                ],
            )

    # ── 1. Estado ENTER_ADDRESS ──
    if sess["state"] == "ENTER_ADDRESS":
        if clean in ("cancelar", "volver"):
            sess["state"] = "ADD_MORE"
            return _reply(
                "Listo, volvimos a tu carrito. ¿Qué deseas hacer?",
                sess,
                quick_replies=[
                    {"label": "✅ Confirmar pedido", "value": "confirmar"},
                    {"label": "➕ Agregar más", "value": "agregar mas"},
                    {"label": "🗑️ Vaciar carrito", "value": "vaciar"},
                ],
            )
        if len(raw) < 5:
            return _reply(
                'La dirección parece muy corta 📍. Escribe dirección y barrio (ej: *"Calle 45 #28-30, Cabecera"*).',
                sess,
                quick_replies=[
                    {"label": "📍 Calle 45 #28-30, Cabecera", "value": "Calle 45 #28-30, Cabecera, Bucaramanga"},
                    {"label": "📍 Carrera 33 #52-10, Sotomayor", "value": "Carrera 33 #52-10, Sotomayor, Bucaramanga"},
                ],
            )
        sess["address"] = raw
        sess["state"] = "SELECT_PAYMENT"
        return _reply(
            f"📍 Dirección guardada: *{raw}*\n\n💳 ¿Cómo deseas pagar tu pedido?",
            sess,
            quick_replies=[
                {"label": "📱 Nequi", "value": "pay:nequi"},
                {"label": "💚 Daviplata", "value": "pay:daviplata"},
                {"label": "💵 Efectivo", "value": "pay:efectivo"},
                {"label": "🏦 Bancolombia", "value": "pay:bancolombia"},
            ],
            list_title="Método de pago",
        )

    # ── 2. Estado SELECT_PAYMENT ──
    if sess["state"] == "SELECT_PAYMENT":
        pay_key = None
        if clean.startswith("pay:"):
            pay_key = clean.split(":", 1)[1]
        elif "nequi" in clean:
            pay_key = "nequi"
        elif "daviplata" in clean or "davi" in clean:
            pay_key = "daviplata"
        elif "efectivo" in clean or "contra" in clean or "cash" in clean:
            pay_key = "efectivo"
        elif "bancolombia" in clean or "transferencia" in clean or "qr" in clean:
            pay_key = "bancolombia"

        if not pay_key or pay_key not in PAYMENT_LABELS:
            return _reply(
                "Elige uno de los métodos de pago disponibles 👇",
                sess,
                quick_replies=[
                    {"label": "📱 Nequi", "value": "pay:nequi"},
                    {"label": "💚 Daviplata", "value": "pay:daviplata"},
                    {"label": "💵 Efectivo", "value": "pay:efectivo"},
                    {"label": "🏦 Bancolombia", "value": "pay:bancolombia"},
                ],
            )

        sess["payment_method"] = pay_key
        sess["pending_order_id"] = f"BY-{int(time.time() * 1000) % 100000000:08d}"
        sess["state"] = "CONFIRM_ORDER"

        subtotal = sum(int(i["price"]) * int(i["qty"]) for i in sess["cart"])
        fee = _calc_delivery(sess["cart"])
        total = subtotal + fee
        order_card = {
            "pedido": sess["pending_order_id"],
            "negocio": sess["business"]["name"],
            "items": [
                {"producto": i["name"], "cantidad": int(i["qty"]), "precio": int(i["price"]) * int(i["qty"])}
                for i in sess["cart"]
            ],
            "subtotal": subtotal,
            "envio": fee,
            "total": total,
            "direccion": sess["address"],
            "metodo_pago": PAYMENT_LABELS[pay_key],
        }
        return _reply(
            f"📋 *Resumen de tu pedido #{sess['pending_order_id']}*\n\n"
            f"{_cart_text(sess['business'], sess['cart'])}\n"
            f"📍 Entrega: *{sess['address']}*\n"
            f"💳 Pago: *{PAYMENT_LABELS[pay_key]}*\n\n"
            "¿Confirmas el pedido? 🎯",
            sess,
            quick_replies=[
                {"label": "✅ Sí, confirmar", "value": "si confirmar"},
                {"label": "✏️ Cambiar dirección", "value": "cambiar direccion"},
                {"label": "❌ Cancelar", "value": "cancelar"},
            ],
            order_card=order_card,
        )

    # ── 3. Estado CONFIRM_ORDER ──
    if sess["state"] == "CONFIRM_ORDER":
        if any(k in clean for k in ("si", "confirmar", "dale", "listo", "ok")):
            order_id = sess.get("pending_order_id") or f"BY-{int(time.time() * 1000) % 100000000:08d}"
            created = _persist_bot_order(
                order_id=order_id,
                business=sess["business"],
                cart=sess["cart"],
                address=sess["address"],
                payment_method=sess["payment_method"] or "efectivo",
                sender=session_id,
                sender_name=sender_name,
            )
            sess["last_order_id"] = order_id
            sess["cart"] = []
            sess["pending_order_id"] = None
            sess["state"] = "COMPLETED"
            await notify_merchant_new_order(created, created.get("id_comercio", ""))
            tracking_url = f"{PUBLIC_SITE_URL}/tracking.html?order={order_id}"
            return _reply(
                f"🎉 *¡Pedido #{order_id} confirmado!*\n"
                f"Ya quedó registrado en *BarrioYa* y fue enviado a *{created['business']}*.\n\n"
                f"🗺️ Sigue el estado en vivo aquí:\n{tracking_url}\n\n"
                f"También puedes escribir *{order_id}* aquí en cualquier momento para ver el avance 💚",
                sess,
                quick_replies=[
                    {"label": "🗺️ Ver seguimiento", "value": f"estado {order_id}"},
                    {"label": "🔄 Nuevo pedido", "value": "nuevo pedido"},
                ],
                confirmed_order=created,
            )
        if any(k in clean for k in ("cambiar", "direccion")):
            sess["state"] = "ENTER_ADDRESS"
            return _reply("Escribe la nueva dirección de entrega 📍", sess)
        if any(k in clean for k in ("cancelar", "no")):
            sess["cart"] = []
            sess["business"] = None
            sess["pending_order_id"] = None
            sess["state"] = "WELCOME"
            return _reply(
                "Pedido cancelado. ¿En qué más puedo ayudarte hoy? 🤔",
                sess,
                quick_replies=[
                    {"label": "🛒 Pedir domicilio", "value": "ver negocios"},
                    {"label": "🐾 Mascotas", "value": "biz:mascotas"},
                ],
            )
        return _reply(
            "¿Confirmas el pedido? Responde *Sí* para enviarlo o *Cancelar* si quieres modificarlo.",
            sess,
            quick_replies=[
                {"label": "✅ Sí, confirmar", "value": "si confirmar"},
                {"label": "✏️ Cambiar dirección", "value": "cambiar direccion"},
                {"label": "❌ Cancelar", "value": "cancelar"},
            ],
        )

    # ── 4. Estado ADD_MORE ──
    if sess["state"] == "ADD_MORE":
        if any(k in clean for k in ("confirmar", "listo", "pedir ya", "finalizar", "pagar")):
            if sess.get("address"):
                sess["state"] = "SELECT_PAYMENT"
                return _reply(
                    f"📍 Usamos tu dirección *{sess['address']}*.\n\n💳 ¿Cómo deseas pagar?",
                    sess,
                    quick_replies=[
                        {"label": "📱 Nequi", "value": "pay:nequi"},
                        {"label": "💚 Daviplata", "value": "pay:daviplata"},
                        {"label": "💵 Efectivo", "value": "pay:efectivo"},
                        {"label": "🏦 Bancolombia", "value": "pay:bancolombia"},
                    ],
                )
            sess["state"] = "ENTER_ADDRESS"
            return _reply(
                '¡Genial! 🎉 Ahora dime tu *dirección y barrio* de entrega (ej: *"Calle 45 #28-30, Cabecera"*).',
                sess,
                quick_replies=[
                    {"label": "📍 Calle 45 #28-30, Cabecera", "value": "Calle 45 #28-30, Cabecera, Bucaramanga"},
                    {"label": "📍 Carrera 33 #52-10, Sotomayor", "value": "Carrera 33 #52-10, Sotomayor, Bucaramanga"},
                    {"label": "📍 Calle 56 #23-15, La Concordia", "value": "Calle 56 #23-15, La Concordia, Bucaramanga"},
                ],
            )
        if any(k in clean for k in ("agregar", "mas", "otro")):
            sess["state"] = "VIEW_MENU"
            return _menu_response(sess["business"], sess, intro="¡Dale! ¿Qué más te gustaría agregar? 🛒")
        if any(k in clean for k in ("vaciar", "borrar", "cancelar")):
            sess["cart"] = []
            sess["state"] = "VIEW_MENU"
            return _reply(
                "🗑️ Carrito vaciado. Dime qué quieres pedir.",
                sess,
                quick_replies=[{"label": f"{it['emoji']} {it['name']}", "value": it["name"]} for it in sess["business"]["items"][:4]],
            )
        # Si el usuario escribió más productos directamente, procesarlos
        sess["state"] = "VIEW_MENU"

    # ── 5. Estado VIEW_MENU (negocio ya seleccionado) ──
    if sess["state"] == "VIEW_MENU" and sess.get("business"):
        # ¿El usuario mencionó otro negocio explícitamente?
        explicit_biz = _match_business(raw, businesses) if clean.startswith("biz:") else None
        if explicit_biz and explicit_biz["id"] != sess["business"]["id"]:
            sess["business"] = explicit_biz
            sess["cart"] = []
            return _menu_response(explicit_biz, sess)

        matches = _extract_items_from_text(raw, sess["business"]["items"])
        inline_addr = _extract_inline_address(raw)
        if inline_addr:
            sess["address"] = inline_addr

        if matches:
            added = _merge_items_into_cart(sess["cart"], matches)
            sess["state"] = "ADD_MORE"
            added_lines = "\n".join(
                f"✅ Agregado: *{a['qty']}x {a['name']}* ({_fmt_cop(int(a['price']) * int(a['qty']))})"
                for a in added
            )
            addr_note = f"\n📍 Detecté tu dirección: *{inline_addr}*" if inline_addr else ""
            return _reply(
                f"{added_lines}\n\n{_cart_text(sess['business'], sess['cart'])}{addr_note}\n\n¿Confirmamos o quieres agregar algo más?",
                sess,
                quick_replies=[
                    {"label": "✅ Confirmar pedido", "value": "confirmar"},
                    {"label": "➕ Agregar más", "value": "agregar mas"},
                    {"label": "🗑️ Vaciar carrito", "value": "vaciar"},
                ],
            )

        return _reply(
            f"No encontré ese producto en *{sess['business']['name']}* 🤔. Elige uno de la lista o escribe su nombre:",
            sess,
            quick_replies=[{"label": f"{it['emoji']} {it['name']}", "value": it["name"]} for it in sess["business"]["items"][:4]]
            + [{"label": "🏪 Cambiar negocio", "value": "ver negocios"}],
            menu_items=sess["business"]["items"],
        )

    # ── 6. WELCOME / SELECT_BUSINESS / COMPLETED — Zero-friction direct NLP! ──
    # 6a. ¿El usuario ya escribió productos directos en el primer mensaje? (ej: "3 empanadas y 2 jugos")
    matched_biz_by_items, direct_matches = _match_items_across_catalog(raw, businesses)
    if matched_biz_by_items and direct_matches:
        sess["business"] = matched_biz_by_items
        sess["cart"] = []
        added = _merge_items_into_cart(sess["cart"], direct_matches)
        inline_addr = _extract_inline_address(raw)
        if inline_addr:
            sess["address"] = inline_addr
        sess["state"] = "ADD_MORE"

        added_lines = "\n".join(
            f"✅ *{a['qty']}x {a['name']}* ({_fmt_cop(int(a['price']) * int(a['qty']))})"
            for a in added
        )
        addr_note = f"\n📍 Dirección detectada: *{inline_addr}*" if inline_addr else ""
        return _reply(
            f"¡De una! {matched_biz_by_items['emoji']} Encontré esto en *{matched_biz_by_items['name']}*:\n"
            f"{added_lines}\n\n{_cart_text(matched_biz_by_items, sess['cart'])}{addr_note}\n\n"
            "¿Confirmamos el pedido o agregamos algo más?",
            sess,
            quick_replies=[
                {"label": "✅ Confirmar pedido", "value": "confirmar"},
                {"label": "➕ Agregar más", "value": "agregar mas"},
                {"label": "🗑️ Vaciar carrito", "value": "vaciar"},
            ],
        )

    # 6b. ¿El usuario eligió un comercio o vertical?
    matched_biz = _match_business(raw, businesses)
    if matched_biz:
        sess["business"] = matched_biz
        sess["cart"] = []
        sess["state"] = "VIEW_MENU"
        return _menu_response(matched_biz, sess)

    # 6c. Consulta abierta -> intentar Gemini si está activo, si no menú amigable
    if clean and not any(g in clean for g in ("hola", "buenas", "buenos", "menu", "pedir", "domicilio", "ayuda", "start")):
        ai_text = await _try_gemini_recommendation(raw, businesses)
        if ai_text:
            return _reply(
                ai_text,
                sess,
                quick_replies=[{"label": f"{b['emoji']} {b['name']}", "value": f"biz:{b['id']}"} for b in businesses[:4]],
            )

    sess["state"] = "SELECT_BUSINESS"
    biz_lines = "\n".join(f"• {b['emoji']} *{b['name']}* ({len(b['items'])} opciones)" for b in businesses)
    return _reply(
        f"¡Hola {sender_name}! 👋 Soy el asistente de *BarrioYa*.\n\n"
        f"Puedes pedirme directo en una frase (ej: *\"3 empanadas y 2 jugos\"*) o elegir un comercio/servicio:\n{biz_lines}",
        sess,
        quick_replies=[{"label": f"{b['emoji']} {b['name']}", "value": f"biz:{b['id']}"} for b in businesses],
        list_title="Ver comercios",
    )


def build_bot_reply(message_text: str, sender_name: str = "Vecino") -> str:
    """Wrapper síncrono conveniente (usado en tests y helpers rápidos)."""
    import asyncio

    sid = f"sync-{_norm(sender_name) or 'guest'}"
    reset_session(sid)
    coro = handle_bot_turn(sid, message_text, sender_name=sender_name)
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        raise RuntimeError("Use await handle_bot_turn() inside an active event loop")
    res = asyncio.run(coro)
    return res["reply"]


# ═══════════════════════════════════════════════════════════
#  META WHATSAPP CLOUD API SENDER (Text + Buttons + Lists)
# ═══════════════════════════════════════════════════════════

async def _post_meta(body: dict) -> bool:
    if not WHATSAPP_API_TOKEN or not WHATSAPP_PHONE_NUMBER_ID:
        return False
    url = f"https://graph.facebook.com/{META_GRAPH_VERSION}/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_API_TOKEN}",
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, headers=headers, json=body)
            if resp.status_code >= 400:
                logger.error("❌ Error Meta API (%s): %s", resp.status_code, resp.text[:300])
                return False
            return True
    except Exception as e:
        logger.error("❌ Excepción Meta API: %s", e)
        return False


async def mark_message_read(message_id: str) -> None:
    if not message_id or not WHATSAPP_API_TOKEN or not WHATSAPP_PHONE_NUMBER_ID:
        return
    await _post_meta({
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": message_id,
    })


async def send_whatsapp_message(
    to: str,
    text: str,
    quick_replies: list[dict[str, str]] | None = None,
    list_title: str | None = None,
) -> bool:
    """
    Envía mensaje por Meta WhatsApp Cloud API:
    - 1 a 3 quick_replies → Interactive Reply Buttons nativos de WhatsApp
    - 4 a 10 quick_replies → Interactive List Message nativo de WhatsApp
    - 0 quick_replies → Texto plano
    En ausencia de credenciales Meta opera en dry-run con log detallado.
    """
    if not to:
        return False
    if not WHATSAPP_API_TOKEN or not WHATSAPP_PHONE_NUMBER_ID:
        logger.info("💬 [DRY-RUN WhatsApp -> %s] %s", to, text[:200].replace("\n", " | "))
        return False

    qrs = quick_replies or []
    # Meta limits: body <= 1024 chars for interactive messages
    if 1 <= len(qrs) <= 3 and len(text) <= 1024:
        buttons = []
        for idx, qr in enumerate(qrs):
            title = (qr.get("label") or qr.get("value") or f"Opción {idx + 1}")[:20]
            btn_id = (qr.get("value") or title)[:256]
            buttons.append({"type": "reply", "reply": {"id": btn_id, "title": title}})
        return await _post_meta({
            "messaging_product": "whatsapp",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": text},
                "action": {"buttons": buttons},
            },
        })

    if 4 <= len(qrs) <= 10 and len(text) <= 1024:
        rows = []
        for idx, qr in enumerate(qrs[:10]):
            title = (qr.get("label") or qr.get("value") or f"Opción {idx + 1}")[:24]
            row_id = (qr.get("value") or title)[:200]
            rows.append({"id": row_id, "title": title})
        return await _post_meta({
            "messaging_product": "whatsapp",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "list",
                "body": {"text": text},
                "action": {
                    "button": (list_title or "Ver opciones")[:20],
                    "sections": [{"title": "BarrioYa", "rows": rows}],
                },
            },
        })

    return await _post_meta({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": text[:4096]},
    })


async def process_incoming_message(message_data: dict) -> str:
    """Procesa un mensaje entrante real de Meta Cloud API y envía la respuesta interactiva."""
    sender = message_data.get("sender", "")
    sender_name = message_data.get("sender_name", "Vecino")
    message_text = message_data.get("message_text", "")
    message_id = message_data.get("message_id", "")

    logger.info(
        "💬 WhatsApp entrante | De: %s (%s) | Tipo: %s | Mensaje: '%s'",
        sender,
        sender_name,
        message_data.get("message_type"),
        message_text[:100],
    )

    await mark_message_read(message_id)
    turn = await handle_bot_turn(
        sender,
        message_text,
        sender_name=sender_name,
        location=message_data.get("location"),
    )
    await send_whatsapp_message(
        sender,
        turn["reply"],
        quick_replies=turn.get("quick_replies"),
        list_title=turn.get("list_title"),
    )
    return turn["reply"]


async def notify_merchant_new_order(order_summary: dict, comercio_id: str) -> bool:
    """
    Envía alerta automática por WhatsApp al teléfono del comercio afiliado (o ADMIN_ALERT_PHONE)
    cuando entra un nuevo pedido desde web o bot. Nunca propaga excepciones.
    """
    try:
        target_phone = ""
        if supabase_client and SUPABASE_AVAILABLE and comercio_id:
            try:
                res = (
                    supabase_client.table("comercios")
                    .select("telefono")
                    .eq("id", comercio_id)
                    .limit(1)
                    .execute()
                )
                if res.data:
                    target_phone = (res.data[0].get("telefono") or "").strip()
            except Exception as e:
                logger.warning("No se pudo leer telefono de comercio %s: %s", comercio_id, e)

        if not target_phone:
            target_phone = (ADMIN_ALERT_PHONE or "").strip()
        if not target_phone:
            logger.info("🔔 [Alerta comercio omitida: sin telefono/ADMIN_ALERT_PHONE] Pedido %s", order_summary.get("order_id"))
            return False

        order_id = order_summary.get("order_id", "")
        biz_name = order_summary.get("business") or comercio_id
        total = int(order_summary.get("total") or 0)
        items = order_summary.get("items") or []
        items_lines = "\n".join(
            f"• {it.get('quantity', 1)}x {it.get('name', '')}" for it in items[:10]
        )
        cust = order_summary.get("customer") or {}
        cust_name = cust.get("name") or "Cliente BarrioYa"
        cust_phone = cust.get("phone") or "—"
        cust_addr = order_summary.get("address") or cust.get("address") or "Por confirmar"
        pay_method = order_summary.get("payment_method") or cust.get("payment_method") or "Contra entrega"

        msg = (
            f"🔔 *¡Nuevo pedido #{order_id}!*\n"
            f"🏪 *Comercio:* {biz_name}\n"
            f"{items_lines}\n\n"
            f"💰 *Total:* {_fmt_cop(total)} ({pay_method})\n"
            f"👤 *Cliente:* {cust_name} ({cust_phone})\n"
            f"📍 *Dirección:* {cust_addr}\n\n"
            f"Gestiona el estado aquí 👉 {PUBLIC_SITE_URL}/admin/"
        )
        return await send_whatsapp_message(target_phone, msg)
    except Exception as e:
        logger.warning("Error enviando alerta al comercio: %s", e)
        return False


def _normalize_co_phone(raw_phone: str) -> str:
    digits = re.sub(r"\D", "", str(raw_phone or ""))
    if len(digits) == 10 and digits.startswith("3"):
        return f"57{digits}"
    return digits


async def notify_customer_order_status(order_summary: dict, new_status: str) -> bool:
    """
    Envía actualización por WhatsApp al cliente cuando cambia el estado de su pedido
    (preparando, en_camino, entregado, cancelado). Nunca propaga excepciones.
    """
    status_copy = {
        "preparando": "👨‍🍳 *¡Tu pedido se está preparando!*",
        "enviado": "🛵 *¡Tu domiciliario va en camino!*",
        "en_camino": "🛵 *¡Tu domiciliario va en camino!*",
        "entregado": "✅ *¡Pedido entregado!* Gracias por apoyar al comercio de tu barrio.",
        "cancelado": "❌ *Tu pedido fue cancelado.* Escríbenos si necesitas ayuda o quieres volver a pedir.",
    }
    norm_status = str(new_status or "").strip().lower()
    headline = status_copy.get(norm_status)
    if not headline:
        return False

    try:
        raw_phone = (
            order_summary.get("telefono_cliente")
            or (order_summary.get("datos_cliente") or {}).get("phone")
            or (order_summary.get("customer") or {}).get("phone")
            or ""
        )
        target_phone = _normalize_co_phone(raw_phone)
        if len(target_phone) < 10:
            return False

        order_id = order_summary.get("order_id") or order_summary.get("id") or ""
        biz_name = order_summary.get("business") or order_summary.get("id_comercio") or "BarrioYa"
        msg = (
            f"{headline}\n\n"
            f"📦 *Pedido:* #{order_id}\n"
            f"🏪 *Comercio:* {biz_name}\n"
            f"🗺️ Sigue tu pedido en vivo:\n{PUBLIC_SITE_URL}/tracking.html?order={order_id}"
        )
        return await send_whatsapp_message(target_phone, msg)
    except Exception as e:
        logger.warning("Error enviando notificación de estado al cliente: %s", e)
        return False


async def notify_admin_new_affiliation(lead: dict) -> bool:
    """Notifica por WhatsApp al administrador cuando un comercio solicita afiliarse."""
    try:
        target_phone = _normalize_co_phone(ADMIN_ALERT_PHONE or "")
        if len(target_phone) < 10:
            return False
        msg = (
            f"🏪 *Nueva solicitud de afiliación*\n"
            f"• *Negocio:* {lead.get('nombre_negocio', '')} ({lead.get('tipo_negocio', '')})\n"
            f"• *Contacto:* {lead.get('nombre_contacto', '')}\n"
            f"• *Tel:* {lead.get('telefono', '')}\n"
            f"• *Sector:* {lead.get('barrio', '')}\n\n"
            f"Revísala en el panel 👉 {PUBLIC_SITE_URL}/admin/"
        )
        return await send_whatsapp_message(target_phone, msg)
    except Exception as e:
        logger.warning("Error enviando alerta de afiliación: %s", e)
        return False
