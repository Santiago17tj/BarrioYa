"""
BarrioYa — Ruta: Catálogo Multi-Servicio
GET /api/catalogo — Devuelve el catálogo completo o filtrado por categoría.
Reemplaza los datos "mock" estáticos del frontend (menu-page.js).
"""

import math
from fastapi import APIRouter, Depends, HTTPException, Query
from auth.dependencies import AuthUser, require_roles
from auth.jwt_utils import hash_password
from models.catalogo import (
    Business,
    BusinessCreate,
    BusinessUpdate,
    CatalogItem,
    CatalogItemCreate,
    CatalogResponse,
)
from config.db import supabase_client
from data.catalogo_seed import DEFAULT_GEO_BY_ID

router = APIRouter(prefix="/api", tags=["Catálogo"])


def _normalize_item_type(raw: str | None) -> str:
    """Normaliza tipos de catálogo español/inglés a 'product' | 'service'."""
    val = (raw or "").strip().lower()
    if val in ("servicio", "service"):
        return "service"
    return "product"


@router.get(
    "/catalogo",
    response_model=CatalogResponse,
    summary="Obtener catálogo de comercios y servicios",
    description=(
        "Devuelve la lista completa de negocios y prestadores de servicios "
        "hiperlocales de BarrioYa. Opcionalmente filtra por categoría."
    ),
)
async def get_catalogo(
    categoria: str | None = Query(
        default=None,
        description="Filtrar por categoría: domicilios, mascotas, mandados, tecnicos",
        examples=["domicilios", "mascotas"],
    ),
):
    """
    Endpoint principal del catálogo.

    - Sin parámetros: devuelve TODO el catálogo.
    - Con `?categoria=domicilios`: filtra solo negocios de esa categoría.

    Las categorías válidas son:
    - `domicilios` — Panaderías, restaurantes, tiendas
    - `mascotas` — Paseos, baños, cuidado
    - `mandados` — Recados, pagos, compras
    - `tecnicos` — Plomeros, electricistas, tutores
    """
    # Si no hay cliente de base de datos (fallback temporal para dev local)
    if not supabase_client:
        from data.catalogo_seed import CATALOG as fallback_catalog
        if categoria:
            filtered = [biz for biz in fallback_catalog if biz.category == categoria.lower()]
        else:
            filtered = fallback_catalog
        total_items = sum(len(biz.items) for biz in filtered)
        return CatalogResponse(
            businesses=filtered,
            total_businesses=len(filtered),
            total_items=total_items,
        )

    try:
        # Consultar la base de datos Supabase
        if categoria:
            res_biz = supabase_client.table("comercios").select("*").eq("categoria", categoria.lower()).execute()
        else:
            res_biz = supabase_client.table("comercios").select("*").execute()
            
        businesses_data = res_biz.data
        if not businesses_data:
            return CatalogResponse(businesses=[], total_businesses=0, total_items=0)
            
        # Obtener IDs de negocios para traer los items
        biz_ids = [b["id"] for b in businesses_data]
        res_items = supabase_client.table("catalogo").select("*").in_("id_comercio", biz_ids).execute()
        items_data = res_items.data
        
        # Agrupar
        businesses = []
        for b_data in businesses_data:
            b_items_data = [item for item in items_data if item["id_comercio"] == b_data["id"]]
            
            # Map back to Pydantic model structure
            b_items = []
            for item in b_items_data:
                b_items.append(CatalogItem(
                    id=str(item.get("id")) if item.get("id") is not None else None,
                    name=item["nombre_item"],
                    price=item["precio"],
                    emoji=item.get("emoji") or "",
                    type=_normalize_item_type(item.get("tipo")),
                    provider=item.get("proveedor"),
                    zone=item.get("zona"),
                    duration=item.get("duracion")
                ))
            
            geo_fb = DEFAULT_GEO_BY_ID.get(b_data["id"], {})
            biz = Business(
                id=b_data["id"],
                name=b_data["nombre"],
                emoji=b_data.get("emoji") or "",
                category=b_data["categoria"],
                zone=b_data.get("zona") or "Bucaramanga",
                lat=b_data.get("lat") if b_data.get("lat") is not None else geo_fb.get("lat"),
                lng=b_data.get("lng") if b_data.get("lng") is not None else geo_fb.get("lng"),
                address=b_data.get("direccion") or geo_fb.get("address"),
                hours=b_data.get("horario") or geo_fb.get("hours"),
                phone=b_data.get("telefono"),
                items=b_items
            )
            businesses.append(biz)
            
        return CatalogResponse(
            businesses=businesses,
            total_businesses=len(businesses),
            total_items=len(items_data),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en base de datos: {str(e)}")


def _haversine_meters(lat1: float, lng1: float, lat2: float, lng2: float) -> int:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return int(round(2 * r * math.asin(math.sqrt(a))))


@router.get(
    "/catalogo/cerca",
    summary="Directorio hiperlocal (Páginas Amarillas): negocios cercanos por ubicación GPS",
    tags=["Catálogo"],
)
async def get_catalogo_cerca(
    lat: float = Query(..., ge=-90, le=90, description="Latitud del usuario"),
    lng: float = Query(..., ge=-180, le=180, description="Longitud del usuario"),
    radio_km: float = Query(default=2.0, gt=0.1, le=20.0, description="Radio de cobertura en km"),
    q: str | None = Query(default=None, description="Búsqueda opcional de producto, servicio o categoría"),
):
    """Devuelve negocios ordenados por cercanía real (Haversine) desde la ubicación del usuario."""
    catalog = await get_catalogo(categoria=None)
    query_norm = (q or "").strip().lower()
    radius_m = int(radio_km * 1000)

    ranked = []
    for biz in catalog.businesses:
        b_lat = biz.lat
        b_lng = biz.lng
        if b_lat is None or b_lng is None:
            fb = DEFAULT_GEO_BY_ID.get(biz.id, {})
            b_lat = fb.get("lat", 7.1180)
            b_lng = fb.get("lng", -73.1140)

        matching_items = []
        if query_norm:
            biz_match = query_norm in biz.name.lower() or query_norm in biz.category.lower()
            matching_items = [
                it for it in biz.items
                if query_norm in it.name.lower() or (it.provider and query_norm in it.provider.lower())
            ]
            if not biz_match and not matching_items:
                continue

        dist_m = _haversine_meters(lat, lng, b_lat, b_lng)
        dist_label = f"{dist_m} m" if dist_m < 1000 else f"{dist_m / 1000:.1f} km"
        eta_min = max(5, min(40, int(round(dist_m / 120)) + 5))

        ranked.append({
            "id": biz.id,
            "name": biz.name,
            "emoji": biz.emoji,
            "category": biz.category,
            "zone": biz.zone,
            "address": biz.address,
            "hours": biz.hours,
            "lat": b_lat,
            "lng": b_lng,
            "distance_m": dist_m,
            "distance_label": dist_label,
            "eta_min": eta_min,
            "within_radius": dist_m <= radius_m,
            "matching_items": [it.model_dump() for it in matching_items[:4]],
            "total_items": len(biz.items),
        })

    ranked.sort(key=lambda x: x["distance_m"])
    return {
        "origin": {"lat": lat, "lng": lng},
        "radio_km": radio_km,
        "query": q,
        "total": len(ranked),
        "within_radius_count": sum(1 for r in ranked if r["within_radius"]),
        "businesses": ranked,
    }


@router.post(
    "/catalogo/items",
    response_model=CatalogItem,
    status_code=201,
    summary="Agregar un producto o servicio al catálogo (Admin/Comercio)",
    tags=["Admin"],
)
async def create_catalog_item(
    payload: CatalogItemCreate,
    user: AuthUser = Depends(require_roles("admin", "comercio")),
):
    """Crea un ítem en el catálogo del comercio autorizado."""
    if user.rol == "comercio" and payload.id_comercio != user.id_comercio:
        raise HTTPException(status_code=403, detail="No autorizado para modificar otro comercio")

    if not supabase_client:
        from data.catalogo_seed import CATALOG as fallback_catalog
        target_biz = next((b for b in fallback_catalog if b.id == payload.id_comercio), None)
        if not target_biz:
            raise HTTPException(status_code=404, detail=f"Comercio '{payload.id_comercio}' no encontrado")
        new_item = CatalogItem(
            id=f"mem-{len(target_biz.items) + 1}",
            name=payload.name.strip(),
            price=payload.price,
            emoji=payload.emoji.strip() or "🛍️",
            type=payload.type,
            provider=payload.provider.strip() if payload.provider else None,
            zone=payload.zone.strip() if payload.zone else None,
            duration=payload.duration.strip() if payload.duration else None,
        )
        target_biz.items.append(new_item)
        return new_item

    try:
        biz_check = (
            supabase_client.table("comercios")
            .select("id")
            .eq("id", payload.id_comercio)
            .limit(1)
            .execute()
        )
        if not biz_check.data:
            raise HTTPException(status_code=404, detail=f"Comercio '{payload.id_comercio}' no encontrado")

        row = {
            "id_comercio": payload.id_comercio,
            "nombre_item": payload.name.strip(),
            "precio": payload.price,
            "emoji": payload.emoji.strip() or "🛍️",
            "tipo": "servicio" if payload.type == "service" else "producto",
            "proveedor": payload.provider.strip() if payload.provider else None,
            "zona": payload.zone.strip() if payload.zone else None,
            "duracion": payload.duration.strip() if payload.duration else None,
        }
        res = supabase_client.table("catalogo").insert(row).execute()
        created = res.data[0] if res.data else row
        return CatalogItem(
            id=str(created.get("id")) if created.get("id") is not None else None,
            name=created.get("nombre_item", payload.name),
            price=created.get("precio", payload.price),
            emoji=created.get("emoji") or "🛍️",
            type=_normalize_item_type(created.get("tipo")),
            provider=created.get("proveedor"),
            zone=created.get("zona"),
            duration=created.get("duracion"),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creando ítem: {str(e)}")


@router.delete(
    "/catalogo/items/{item_id}",
    summary="Eliminar un producto o servicio del catálogo (Admin/Comercio)",
    tags=["Admin"],
)
async def delete_catalog_item(
    item_id: str,
    user: AuthUser = Depends(require_roles("admin", "comercio")),
):
    """Elimina un ítem del catálogo verificando propiedad si el usuario es comercio."""
    if not supabase_client:
        raise HTTPException(
            status_code=503,
            detail="Eliminación de catálogo requiere Supabase conectado",
        )

    try:
        existing = (
            supabase_client.table("catalogo")
            .select("id, id_comercio")
            .eq("id", item_id)
            .limit(1)
            .execute()
        )
        if not existing.data:
            raise HTTPException(status_code=404, detail="Producto o servicio no encontrado")

        if user.rol == "comercio" and existing.data[0].get("id_comercio") != user.id_comercio:
            raise HTTPException(status_code=403, detail="No autorizado para eliminar este ítem")

        supabase_client.table("catalogo").delete().eq("id", item_id).execute()
        return {"ok": True, "deleted": item_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error eliminando ítem: {str(e)}")


@router.post(
    "/comercios",
    response_model=Business,
    status_code=201,
    summary="Crear un comercio afiliado con ubicación GPS (Admin)",
    tags=["Admin"],
)
async def create_comercio(
    payload: BusinessCreate,
    user: AuthUser = Depends(require_roles("admin")),
):
    """Registra un comercio en Supabase (o memoria) y opcionalmente crea su cuenta de acceso."""
    if not supabase_client:
        from data.catalogo_seed import CATALOG as fallback_catalog
        if any(b.id == payload.id for b in fallback_catalog):
            raise HTTPException(status_code=409, detail=f"El comercio '{payload.id}' ya existe")
        new_biz = Business(
            id=payload.id,
            name=payload.name.strip(),
            emoji=payload.emoji.strip() or "🏪",
            category=payload.category,
            zone=payload.zone.strip(),
            lat=payload.lat,
            lng=payload.lng,
            address=payload.address.strip() or payload.zone.strip(),
            hours=payload.hours.strip() or "7:00 AM - 9:00 PM",
            phone=payload.phone.strip() if payload.phone else None,
            items=[],
        )
        fallback_catalog.append(new_biz)
        return new_biz

    try:
        dup = (
            supabase_client.table("comercios")
            .select("id")
            .eq("id", payload.id)
            .limit(1)
            .execute()
        )
        if dup.data:
            raise HTTPException(status_code=409, detail=f"El comercio '{payload.id}' ya existe")

        row = {
            "id": payload.id,
            "nombre": payload.name.strip(),
            "emoji": payload.emoji.strip() or "🏪",
            "categoria": payload.category,
            "zona": payload.zone.strip(),
            "lat": payload.lat,
            "lng": payload.lng,
            "direccion": payload.address.strip() or payload.zone.strip(),
            "horario": payload.hours.strip() or "7:00 AM - 9:00 PM",
            "telefono": payload.phone.strip() if payload.phone else None,
            "estado_actividad": True,
        }
        supabase_client.table("comercios").insert(row).execute()

        if payload.owner_email and payload.owner_password:
            email_norm = payload.owner_email.lower().strip()
            existing_user = (
                supabase_client.table("usuarios_admin")
                .select("id")
                .eq("email", email_norm)
                .limit(1)
                .execute()
            )
            user_data = {
                "email": email_norm,
                "password_hash": hash_password(payload.owner_password),
                "nombre": (payload.owner_name or payload.name).strip(),
                "rol": "comercio",
                "id_comercio": payload.id,
                "activo": True,
            }
            if existing_user.data:
                supabase_client.table("usuarios_admin").update(user_data).eq("id", existing_user.data[0]["id"]).execute()
            else:
                supabase_client.table("usuarios_admin").insert(user_data).execute()

        return Business(
            id=row["id"],
            name=row["nombre"],
            emoji=row["emoji"],
            category=row["categoria"],
            zone=row["zona"],
            lat=row["lat"],
            lng=row["lng"],
            address=row["direccion"],
            hours=row["horario"],
            phone=row["telefono"],
            items=[],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creando comercio: {str(e)}")


@router.patch(
    "/comercios/{comercio_id}",
    response_model=Business,
    summary="Actualizar datos o ubicación de un comercio (Admin/Comercio dueño)",
    tags=["Admin"],
)
async def update_comercio(
    comercio_id: str,
    payload: BusinessUpdate,
    user: AuthUser = Depends(require_roles("admin", "comercio")),
):
    if user.rol == "comercio" and user.id_comercio != comercio_id:
        raise HTTPException(status_code=403, detail="No autorizado para modificar otro comercio")

    if not supabase_client:
        from data.catalogo_seed import CATALOG as fallback_catalog
        biz = next((b for b in fallback_catalog if b.id == comercio_id), None)
        if not biz:
            raise HTTPException(status_code=404, detail=f"Comercio '{comercio_id}' no encontrado")
        if payload.name is not None:
            biz.name = payload.name.strip()
        if payload.emoji is not None:
            biz.emoji = payload.emoji.strip() or "🏪"
        if payload.category is not None:
            biz.category = payload.category
        if payload.zone is not None:
            biz.zone = payload.zone.strip()
        if payload.lat is not None:
            biz.lat = payload.lat
        if payload.lng is not None:
            biz.lng = payload.lng
        if payload.address is not None:
            biz.address = payload.address.strip()
        if payload.hours is not None:
            biz.hours = payload.hours.strip()
        if payload.phone is not None:
            biz.phone = payload.phone.strip() or None
        return biz

    try:
        existing = (
            supabase_client.table("comercios")
            .select("*")
            .eq("id", comercio_id)
            .limit(1)
            .execute()
        )
        if not existing.data:
            raise HTTPException(status_code=404, detail=f"Comercio '{comercio_id}' no encontrado")

        updates = {}
        if payload.name is not None:
            updates["nombre"] = payload.name.strip()
        if payload.emoji is not None:
            updates["emoji"] = payload.emoji.strip() or "🏪"
        if payload.category is not None:
            updates["categoria"] = payload.category
        if payload.zone is not None:
            updates["zona"] = payload.zone.strip()
        if payload.lat is not None:
            updates["lat"] = payload.lat
        if payload.lng is not None:
            updates["lng"] = payload.lng
        if payload.address is not None:
            updates["direccion"] = payload.address.strip()
        if payload.hours is not None:
            updates["horario"] = payload.hours.strip()
        if payload.phone is not None:
            updates["telefono"] = payload.phone.strip() or None

        row = existing.data[0]
        if updates:
            res = supabase_client.table("comercios").update(updates).eq("id", comercio_id).execute()
            if res.data:
                row = res.data[0]
            else:
                row = {**row, **updates}

        return Business(
            id=row["id"],
            name=row["nombre"],
            emoji=row.get("emoji") or "🏪",
            category=row["categoria"],
            zone=row.get("zona") or "Bucaramanga",
            lat=row.get("lat"),
            lng=row.get("lng"),
            address=row.get("direccion"),
            hours=row.get("horario"),
            phone=row.get("telefono"),
            items=[],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error actualizando comercio: {str(e)}")


@router.delete(
    "/comercios/{comercio_id}",
    summary="Eliminar un comercio afiliado (Admin)",
    tags=["Admin"],
)
async def delete_comercio(
    comercio_id: str,
    user: AuthUser = Depends(require_roles("admin")),
):
    if not supabase_client:
        from data.catalogo_seed import CATALOG as fallback_catalog
        idx = next((i for i, b in enumerate(fallback_catalog) if b.id == comercio_id), None)
        if idx is None:
            raise HTTPException(status_code=404, detail=f"Comercio '{comercio_id}' no encontrado")
        fallback_catalog.pop(idx)
        return {"ok": True, "deleted": comercio_id}

    try:
        existing = (
            supabase_client.table("comercios")
            .select("id")
            .eq("id", comercio_id)
            .limit(1)
            .execute()
        )
        if not existing.data:
            raise HTTPException(status_code=404, detail=f"Comercio '{comercio_id}' no encontrado")
        supabase_client.table("comercios").delete().eq("id", comercio_id).execute()
        return {"ok": True, "deleted": comercio_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error eliminando comercio: {str(e)}")
