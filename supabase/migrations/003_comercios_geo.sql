-- ═══════════════════════════════════════════════════════════
--  BarrioYa — Migration 003: Geolocalización de Comercios
--  Habilita "Páginas Amarillas del Barrio" por ubicación GPS
--  en WhatsApp y búsqueda hiperlocal (< 2 km).
--  Ejecutar en Supabase SQL Editor o vía:
--    DATABASE_URL=... python scripts/run_sql.py supabase/migrations/003_comercios_geo.sql
-- ═══════════════════════════════════════════════════════════

ALTER TABLE public.comercios
  ADD COLUMN IF NOT EXISTS lat DOUBLE PRECISION,
  ADD COLUMN IF NOT EXISTS lng DOUBLE PRECISION,
  ADD COLUMN IF NOT EXISTS direccion TEXT,
  ADD COLUMN IF NOT EXISTS horario TEXT,
  ADD COLUMN IF NOT EXISTS telefono TEXT;

CREATE INDEX IF NOT EXISTS idx_comercios_lat_lng ON public.comercios (lat, lng);

-- Coordenadas piloto en Bucaramanga para los comercios semilla
UPDATE public.comercios SET
  lat = 7.1180, lng = -73.1140,
  direccion = 'Cra 35 #46-18, Cabecera del Llano',
  horario = '6:00 AM - 9:00 PM'
WHERE id = 'panaderia' AND lat IS NULL;

UPDATE public.comercios SET
  lat = 7.1108, lng = -73.1246,
  direccion = 'Calle 56 #17-40, La Ciudadela',
  horario = '11:00 AM - 9:30 PM'
WHERE id = 'restaurante' AND lat IS NULL;

UPDATE public.comercios SET
  lat = 7.0928, lng = -73.1165,
  direccion = 'Calle 105 #23-12, Provenza',
  horario = '7:00 AM - 10:00 PM'
WHERE id = 'tienda' AND lat IS NULL;

UPDATE public.comercios SET
  lat = 7.1162, lng = -73.1155,
  direccion = 'Parque San Pío, Cabecera del Llano',
  horario = '7:00 AM - 7:00 PM'
WHERE id = 'mascotas' AND lat IS NULL;

UPDATE public.comercios SET
  lat = 7.1215, lng = -73.1178,
  direccion = 'Cra 27 #48-20, Sotomayor',
  horario = '7:00 AM - 8:00 PM'
WHERE id = 'mandados' AND lat IS NULL;

UPDATE public.comercios SET
  lat = 7.1254, lng = -73.1198,
  direccion = 'Calle 36 #24-15, Centro / Sotomayor',
  horario = '7:00 AM - 8:00 PM'
WHERE id = 'tecnicos' AND lat IS NULL;
