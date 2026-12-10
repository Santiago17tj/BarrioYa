# BarrioYa — Test Credentials (Plantilla)

> ⚠️ **Seguridad:** Las credenciales reales **no deben guardarse en Git**. Configúralas únicamente en `.env` (ignorado por `.gitignore`) y rótalas en Supabase antes de desplegar a producción.

## Usuarios JWT (panel admin)
| Rol | Email | Password | id_comercio |
|---|---|---|---|
| admin | `<ADMIN_EMAIL>` | `<ADMIN_PASSWORD>` | `null` (ve TODO) |
| comercio | `<COMERCIO_EMAIL>` | `<COMERCIO_PASSWORD>` | `panaderia` |

> El admin se crea/actualiza al correr `python scripts/seed_admin.py` (lee variables desde `.env`).

## Backend
- **WhatsApp Verify Token** (Meta Webhook): configurar `WHATSAPP_VERIFY_TOKEN=<WHATSAPP_VERIFY_TOKEN>` en `.env`.
- **WhatsApp App Secret** (HMAC): vacío en dev (`DEBUG=true`). Obligatorio en producción (`WHATSAPP_APP_SECRET`).
- **JWT_SECRET**: configurar un secreto aleatorio de 64+ chars en `.env`.

## Base de datos
- **Supabase**: `<SUPABASE_URL>`
- Clave en `.env` como `SUPABASE_ANON_KEY` (o service role key en entorno seguro de servidor).
- Tablas: `comercios`, `catalogo`, `pedidos`, `pedido_items`, `usuarios_admin`, `refresh_tokens`, `login_attempts`

## Endpoints útiles para test manual

```bash
API="http://localhost:8000"

# Health
curl $API/api/health

# Catálogo (público)
curl $API/api/catalogo

# Crear pedido (público — checkout)
curl -X POST $API/api/pedidos \
  -H "Content-Type: application/json" \
  -d '{"order_id":"BY-12345678","business":"Panadería Don José","items":[{"name":"Pan de bono","emoji":"🧀","type":"product","quantity":1,"unit_price":1000,"total":1000}],"subtotal":1000,"delivery_fee":2500,"total":3500,"created_at":"2026-01-15T10:00:00Z"}'

# Login (admin — guarda cookie httpOnly barrioya_refresh en cookies.txt)
TOKEN=$(curl -s -c cookies.txt -X POST $API/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"<ADMIN_EMAIL>","password":"<ADMIN_PASSWORD>"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Listar pedidos (admin → todos)
curl $API/api/pedidos -H "Authorization: Bearer $TOKEN"

# /me
curl $API/api/auth/me -H "Authorization: Bearer $TOKEN"

# Refresh usando cookie httpOnly
curl -b cookies.txt -X POST $API/api/auth/refresh

# Actualizar estado de un pedido (admin o comercio dueño)
curl -X PATCH $API/api/pedidos/BY-12345678 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"preparando"}'
```
