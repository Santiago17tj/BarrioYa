"""
BarrioYa — Ejecutor de migraciones SQL en Supabase.
Uso:
  set DATABASE_URL=postgresql://postgres:<PASSWORD>@db.<PROJECT>.supabase.co:5432/postgres
  python scripts/run_sql.py supabase/migrations/003_comercios_geo.sql
"""

import os
import sys
import psycopg2

DB_URL = os.environ.get("DATABASE_URL", "")
if not DB_URL:
    print("❌ Define la variable de entorno DATABASE_URL antes de ejecutar este script.")
    sys.exit(1)

sql_file = sys.argv[1] if len(sys.argv) > 1 else "database_setup_es.sql"

print(f"Conectando a Supabase para ejecutar {sql_file}...")
try:
    conn = psycopg2.connect(DB_URL)
    conn.autocommit = True
    cursor = conn.cursor()
    print("¡Conexión exitosa!")

    with open(sql_file, "r", encoding="utf-8") as f:
        sql = f.read()

    cursor.execute(sql)
    print(f"¡Migración {sql_file} ejecutada correctamente! 🎉")

    cursor.close()
    conn.close()
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
