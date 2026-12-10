# Checklist de Lanzamiento a Producción — BarrioYa

Guía paso a paso para dejar BarrioYa 100% operativo en producción (Vercel + Supabase + WhatsApp Cloud API + Wompi + Analítica).

---

## 1. Base de Datos en Supabase

Ejecuta en el **SQL Editor** de Supabase (en orden, si aún no se aplicaron):
1. `supabase/migrations/001_initial_schema.sql` (tablas base `comercios`, `productos`, `pedidos`, `clientes`).
2. `supabase/migrations/002_auth_tables.sql` (tablas `usuarios_admin`, `tokens_revocados`).
3. `supabase/migrations/003_comercios_geo.sql` (columnas GPS `lat`, `lng`, `zona`, `direccion`, `horario`, `telefono` en `comercios`).
4. `supabase/migrations/004_sessions_affiliations_payments.sql` (tablas `bot_sesiones`, `solicitudes_afiliacion` y columnas `estado_pago`, `referencia_pago` en `pedidos`).

> **Importante de seguridad:** Rota las contraseñas por defecto de `usuarios_admin` inmediatamente después de migrar (`admin@barrioya.co` y cuentas de comercios demo) y asegúrate de tener habilitado **Row Level Security (RLS)** con políticas apropiadas.

---

## 2. Variables de Entorno en Vercel

Configura estas variables en **Vercel → Project Settings → Environment Variables** (`Production` y `Preview`):

### Obligatorias (Core + Seguridad)
- `SUPABASE_URL`: URL del proyecto Supabase.
- `SUPABASE_ANON_KEY`: Anon/Service key de Supabase (preferiblemente service role en servidor si usas RLS estricto).
- `JWT_SECRET`: Secreto aleatorio largo (`openssl rand -hex 32`).
- `JWT_COOKIE_SECURE`: `true`
- `DEBUG`: `false`
- `CORS_ORIGINS`: Orígenes permitidos separados por coma (ej. `https://barrioya.co,https://www.barrioya.co`).
- `PUBLIC_SITE_URL`: URL pública del frontend (ej. `https://barrioya.co`).

### Alertas y WhatsApp Cloud API
- `ADMIN_ALERT_PHONE`: Número WhatsApp del administrador central (formato E.164 sin `+`, ej. `573001234567`) para respaldo cuando un comercio no tenga teléfono registrado.
- `WHATSAPP_VERIFY_TOKEN`: Token de verificación que registrarás en Meta Developers.
- `WHATSAPP_APP_SECRET`: App Secret de Meta App (usado para validar firma HMAC `X-Hub-Signature-256`).
- `WHATSAPP_API_TOKEN`: Permanent System User Access Token de Meta WhatsApp Cloud API.
- `WHATSAPP_PHONE_NUMBER_ID`: ID del número emisor en WhatsApp Business Platform.

### IA Conversacional (Opcional pero recomendado)
- `GEMINI_API_KEY`: API key de Google Gemini para enriquecer respuestas del bot cuando no haya coincidencia exacta de intención.

### Pagos en Línea con Wompi (Opcional / cuando actives pasarela)
- `WOMPI_PUBLIC_KEY`: Llave pública de Wompi (`pub_prod_...`).
- `WOMPI_INTEGRITY_SECRET`: Secreto de integridad de Wompi (`prod_integrity_...`) usado por `POST /api/pagos/wompi-signature`.
- `WOMPI_EVENTS_SECRET`: Secreto de eventos de Wompi (`prod_events_...`) para validar webhooks en `POST /api/pagos/wompi-webhook`.
- En el panel de **Comercios Wompi → Desarrolladores → Eventos**, registra la URL `https://<tu-dominio>/api/pagos/wompi-webhook`.

---

## 3. Webhook de WhatsApp en Meta Developers

1. En **Meta for Developers → WhatsApp → Configuration → Webhook**:
   - **Callback URL**: `https://<tu-dominio>/api/webhook/whatsapp`
   - **Verify Token**: el mismo valor de `WHATSAPP_VERIFY_TOKEN`.
2. Suscríbete al campo **`messages`**.
3. Verifica en logs de Vercel que la verificación `GET /api/webhook/whatsapp` devuelva HTTP `200` y que al recibir pedidos tanto desde la web (`POST /api/pedidos`) como desde el bot (`_persist_bot_order`), el comercio reciba alerta por WhatsApp vía `notify_merchant_new_order`.

---

## 4. Keep-Alive de Supabase (Evitar pausa por inactividad)

Supabase pausa proyectos gratuitos tras 7 días sin actividad. El proyecto incluye doble cobertura:
- **Endpoint**: `GET /api/keepalive` (consulta ligera a `comercios`).
- **Vercel Cron** (`vercel.json`) y **GitHub Actions** (`.github/workflows/supabase-keepalive.yml`).
- Verifica en GitHub → Actions que el workflow `Supabase Keep-Alive` esté habilitado y ejecutándose sin errores.

---

## 5. Analítica y Píxeles de Conversión (`js/config.js`)

Edita `js/config.js` antes de lanzar campañas de pauta:
- `GA4_MEASUREMENT_ID`: Tu ID de Google Analytics 4 (`G-XXXXXXXXXX`).
- `META_PIXEL_ID`: Tu ID de Meta Pixel (`123456789012345`).

Cuando ambos o alguno estén definidos, `js/analytics.js` carga automáticamente los scripts y dispara `window.barrioyaTrack(...)` en:
- `add_to_cart` (`js/cart.js`)
- `purchase` (`js/checkout.js`)
- `bot_nearby_search` y `bot_order_confirmed` (`js/bot-demo.js`)

---

## 6. Dominio Propio, PWA y Revisión Final

1. Conecta el dominio en **Vercel → Domains** (`barrioya.co` y `www.barrioya.co`) y verifica certificado SSL activo.
2. Verifica `/admin/` (incluida creación/edición de comercios con selector GPS en mapa Leaflet y timbre de nuevos pedidos).
3. Ejecuta las pruebas automáticas antes de cada release:
   - `python -m pytest api/tests/ -v`
   - `node --check` sobre los módulos en `js/` y `admin/admin.js`.
