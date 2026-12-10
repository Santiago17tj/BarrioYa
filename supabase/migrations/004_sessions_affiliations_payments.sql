-- ==========================================================
-- BarrioYa — Migración 004:
--   1. Sesiones persistentes del Bot WhatsApp (serverless-safe)
--   2. Solicitudes de afiliación de comercios
--   3. Estado y referencia de pago en pedidos (Wompi Webhook)
-- ==========================================================

CREATE TABLE IF NOT EXISTS bot_sesiones (
  session_id TEXT PRIMARY KEY,
  data JSONB NOT NULL DEFAULT '{}'::jsonb,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_bot_sesiones_updated_at
  ON bot_sesiones (updated_at);

CREATE TABLE IF NOT EXISTS solicitudes_afiliacion (
  id TEXT PRIMARY KEY,
  nombre_negocio TEXT NOT NULL,
  tipo_negocio TEXT NOT NULL,
  nombre_contacto TEXT NOT NULL,
  telefono TEXT NOT NULL,
  barrio TEXT NOT NULL,
  whatsapp_business BOOLEAN NOT NULL DEFAULT FALSE,
  mensaje TEXT,
  estado TEXT NOT NULL DEFAULT 'pendiente',
  fecha_creacion TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_solicitudes_afiliacion_estado
  ON solicitudes_afiliacion (estado, fecha_creacion DESC);

ALTER TABLE pedidos
  ADD COLUMN IF NOT EXISTS estado_pago TEXT NOT NULL DEFAULT 'pendiente';

ALTER TABLE pedidos
  ADD COLUMN IF NOT EXISTS referencia_pago TEXT;
