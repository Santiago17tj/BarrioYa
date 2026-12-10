"""
BarrioYa — Datos Semilla del Catálogo
Migración exacta del objeto CATALOG definido en js/menu-page.js.
Estos datos alimentan el endpoint GET /api/catalogo.

En una fase futura, estos datos vivirán en una base de datos
y serán editables desde el panel de administración.
"""

from models.catalogo import Business, CatalogItem


# ═══════════════════════════════════════════════════════════
#  CATÁLOGO COMPLETO — SUPERAPP HIPERLOCAL
# ═══════════════════════════════════════════════════════════

# Coordenadas reales de referencia en Bucaramanga (Páginas Amarillas hiperlocales)
DEFAULT_GEO_BY_ID: dict[str, dict] = {
    "panaderia": {
        "lat": 7.1180, "lng": -73.1140,
        "address": "Cra 35 #46-18, Cabecera del Llano",
        "hours": "6:00 AM - 9:00 PM",
    },
    "restaurante": {
        "lat": 7.1108, "lng": -73.1246,
        "address": "Calle 56 #17-40, La Ciudadela",
        "hours": "11:00 AM - 9:30 PM",
    },
    "tienda": {
        "lat": 7.0928, "lng": -73.1165,
        "address": "Calle 105 #23-12, Provenza",
        "hours": "7:00 AM - 10:00 PM",
    },
    "mascotas": {
        "lat": 7.1162, "lng": -73.1155,
        "address": "Parque San Pío, Cabecera del Llano",
        "hours": "7:00 AM - 7:00 PM",
    },
    "mandados": {
        "lat": 7.1215, "lng": -73.1178,
        "address": "Cra 27 #48-20, Sotomayor",
        "hours": "7:00 AM - 8:00 PM",
    },
    "tecnicos": {
        "lat": 7.1254, "lng": -73.1198,
        "address": "Calle 36 #24-15, Centro / Sotomayor",
        "hours": "7:00 AM - 8:00 PM",
    },
}

BUCARAMANGA_ZONES: dict[str, dict] = {
    "cabecera": {"label": "Cabecera del Llano", "lat": 7.1174, "lng": -73.1135},
    "sotomayor": {"label": "Sotomayor", "lat": 7.1215, "lng": -73.1178},
    "provenza": {"label": "Provenza", "lat": 7.0928, "lng": -73.1165},
    "ciudadela": {"label": "La Ciudadela", "lat": 7.1108, "lng": -73.1246},
    "centro": {"label": "Centro (Comuna 15)", "lat": 7.1254, "lng": -73.1198},
    "san francisco": {"label": "San Francisco", "lat": 7.1300, "lng": -73.1150},
    "concordia": {"label": "La Concordia", "lat": 7.1135, "lng": -73.1215},
    "garcia rovira": {"label": "García Rovira (Comuna 5)", "lat": 7.1190, "lng": -73.1295},
}

CATALOG: list[Business] = [

    # ── Domicilios: Panadería Don José ──
    Business(
        id="panaderia",
        name="Panadería Don José",
        emoji="🧀",
        category="domicilios",
        zone="Cabecera del Llano",
        **DEFAULT_GEO_BY_ID["panaderia"],
        items=[
            CatalogItem(name="Pan de bono", price=1000, emoji="🧀"),
            CatalogItem(name="Empanada de carne", price=2000, emoji="🥟"),
            CatalogItem(name="Buñuelo", price=1500, emoji="🍩"),
            CatalogItem(name="Arepa de huevo", price=3000, emoji="🌮"),
            CatalogItem(name="Jugo de lulo", price=2500, emoji="🧃"),
            CatalogItem(name="Almojábana", price=1800, emoji="🥐"),
            CatalogItem(name="Pandebono especial", price=2000, emoji="🧀"),
            CatalogItem(name="Café con leche", price=2000, emoji="☕"),
        ],
    ),

    # ── Domicilios: Restaurante La Sazón ──
    Business(
        id="restaurante",
        name="Restaurante La Sazón",
        emoji="🍛",
        category="domicilios",
        zone="La Ciudadela",
        **DEFAULT_GEO_BY_ID["restaurante"],
        items=[
            CatalogItem(name="Bandeja paisa", price=15000, emoji="🍛"),
            CatalogItem(name="Arroz con pollo", price=12000, emoji="🍗"),
            CatalogItem(name="Sancocho", price=10000, emoji="🍲"),
            CatalogItem(name="Hamburguesa artesanal", price=14000, emoji="🍔"),
            CatalogItem(name="Limonada de coco", price=4000, emoji="🥥"),
            CatalogItem(name="Ceviche de camarón", price=16000, emoji="🦐"),
        ],
    ),

    # ── Domicilios: Tienda Doña Carmen ──
    Business(
        id="tienda",
        name="Tienda Doña Carmen",
        emoji="🛒",
        category="domicilios",
        zone="Provenza",
        **DEFAULT_GEO_BY_ID["tienda"],
        items=[
            CatalogItem(name="Leche entera 1L", price=4500, emoji="🥛"),
            CatalogItem(name="Pan tajado", price=6000, emoji="🍞"),
            CatalogItem(name="Huevos x12", price=8000, emoji="🥚"),
            CatalogItem(name="Arroz 1kg", price=4000, emoji="🍚"),
            CatalogItem(name="Gaseosa 1.5L", price=5000, emoji="🥤"),
            CatalogItem(name="Aceite 500ml", price=7000, emoji="🫒"),
        ],
    ),

    # ── Mascotas (Servicios) ──
    Business(
        id="mascotas",
        name="Mascotas",
        emoji="🐾",
        category="mascotas",
        zone="Cabecera del Llano",
        **DEFAULT_GEO_BY_ID["mascotas"],
        items=[
            CatalogItem(
                name="Paseo de perro", price=8000, emoji="🐕",
                type="service", provider="Andrea G.",
                zone="Cabecera del Llano", duration="1 hora",
            ),
            CatalogItem(
                name="Cuidado diurno", price=25000, emoji="🏠",
                type="service", provider="Valentina S.",
                zone="Provenza", duration="2 horas",
            ),
            CatalogItem(
                name="Baño canino", price=20000, emoji="🛁",
                type="service", provider="Carlos R.",
                zone="La Ciudadela",
            ),
            CatalogItem(
                name="Entrenamiento básico", price=35000, emoji="🎓",
                type="service", provider="Luis P.",
                zone="Cabecera del Llano", duration="1.5 horas",
            ),
        ],
    ),

    # ── Mandados (Servicios) ──
    Business(
        id="mandados",
        name="Mandados",
        emoji="🏃",
        category="mandados",
        zone="Sotomayor",
        **DEFAULT_GEO_BY_ID["mandados"],
        items=[
            CatalogItem(
                name="Pago de recibos", price=3000, emoji="📄",
                type="service", provider="Josué L.",
                zone="Cabecera del Llano",
            ),
            CatalogItem(
                name="Recogida de paquete", price=5000, emoji="📦",
                type="service", provider="Daniela R.",
                zone="La Ciudadela",
            ),
            CatalogItem(
                name="Compra de mercado", price=8000, emoji="🛍️",
                type="service", provider="Santiago M.",
                zone="Provenza",
            ),
            CatalogItem(
                name="Fila en banco/EPS", price=10000, emoji="🏦",
                type="service", provider="Camila O.",
                zone="Cabecera del Llano",
            ),
            CatalogItem(
                name="Envío de documentos", price=4000, emoji="✉️",
                type="service", provider="Pedro M.",
                zone="La Ciudadela",
            ),
        ],
    ),

    # ── Técnicos & Tutores (Servicios) ──
    Business(
        id="tecnicos",
        name="Técnicos & Tutores",
        emoji="🔧",
        category="tecnicos",
        zone="Centro / Sotomayor",
        **DEFAULT_GEO_BY_ID["tecnicos"],
        items=[
            CatalogItem(
                name="Plomería general", price=25000, emoji="🔧",
                type="service", provider="Miguel T.",
                zone="Cabecera del Llano", duration="1 hora",
            ),
            CatalogItem(
                name="Electricista", price=30000, emoji="⚡",
                type="service", provider="Andrés V.",
                zone="La Ciudadela", duration="1 hora",
            ),
            CatalogItem(
                name="Cerrajería", price=20000, emoji="🔑",
                type="service", provider="Paula C.",
                zone="Provenza",
            ),
            CatalogItem(
                name="Reparación electrodomésticos", price=35000, emoji="🔌",
                type="service", provider="Sofía H.",
                zone="Cabecera del Llano", duration="1.5 horas",
            ),
            CatalogItem(
                name="Tutor de matemáticas", price=20000, emoji="📐",
                type="service", provider="Laura D.",
                zone="La Ciudadela", duration="1 hora",
            ),
            CatalogItem(
                name="Tutor de inglés", price=22000, emoji="📚",
                type="service", provider="Ana R.",
                zone="Provenza", duration="1 hora",
            ),
        ],
    ),
]
