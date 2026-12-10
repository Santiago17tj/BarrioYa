"""
BarrioYa — Ruta: Catálogo Multi-Servicio
GET /api/catalogo — Devuelve el catálogo completo o filtrado por categoría.
Reemplaza los datos "mock" estáticos del frontend (menu-page.js).
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from auth.dependencies import AuthUser, require_roles
from models.catalogo import Business, CatalogItem, CatalogItemCreate, CatalogResponse
from config.db import supabase_client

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
            
            biz = Business(
                id=b_data["id"],
                name=b_data["nombre"],
                emoji=b_data.get("emoji") or "",
                category=b_data["categoria"],
                zone=b_data.get("zona"),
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
