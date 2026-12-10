"""
BarrioYa — Suite de tests unitarios y de integración offline (FastAPI TestClient).
No requiere servidor externo ni conexión a Supabase; usa el modo fallback
en memoria y doubles deterministas para las tablas de auth/Supabase.
"""

import hashlib
import hmac
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

API_DIR = Path(__file__).resolve().parent.parent
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

import main as api_main  # noqa: E402
from auth import dependencies as auth_deps  # noqa: E402
from auth import jwt_utils  # noqa: E402
from auth import rate_limit  # noqa: E402
from routes import afiliaciones as afiliaciones_routes  # noqa: E402
from routes import analytics as analytics_routes  # noqa: E402
from routes import auth as auth_routes  # noqa: E402
from routes import catalogo as catalogo_routes  # noqa: E402
from routes import pedidos as pedidos_routes  # noqa: E402
from routes import whatsapp as whatsapp_routes  # noqa: E402
from services import whatsapp as wa_service  # noqa: E402


class FakeQuery:
    """Query builder mínimo para simular supabase_client.table(...)."""

    def __init__(self, rows_provider, table_name: str):
        self._rows_provider = rows_provider
        self._table_name = table_name
        self._filters: list[tuple[str, str, object]] = []
        self._op = "select"
        self._payload = None
        self._limit: int | None = None
        self._raise_on_exec = False

    def select(self, *_args, **_kwargs):
        self._op = "select"
        return self

    def insert(self, payload):
        self._op = "insert"
        self._payload = payload
        return self

    def update(self, payload):
        self._op = "update"
        self._payload = payload
        return self

    def delete(self):
        self._op = "delete"
        return self

    def eq(self, col, val):
        self._filters.append(("eq", col, val))
        return self

    def neq(self, col, val):
        self._filters.append(("neq", col, val))
        return self

    def gte(self, col, val):
        self._filters.append(("gte", col, val))
        return self

    def in_(self, col, vals):
        self._filters.append(("in", col, set(vals)))
        return self

    def order(self, *_args, **_kwargs):
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def _matches(self, row: dict) -> bool:
        for op, col, val in self._filters:
            rv = row.get(col)
            if op == "eq" and rv != val:
                return False
            if op == "neq" and rv == val:
                return False
            if op == "gte" and str(rv) < str(val):
                return False
            if op == "in" and rv not in val:
                return False
        return True

    def execute(self):
        if self._raise_on_exec:
            raise RuntimeError("Simulated DB outage")
        rows = self._rows_provider(self._table_name)
        if self._op == "select":
            matched = [dict(r) for r in rows if self._matches(r)]
            total = len(matched)
            if self._limit is not None:
                matched = matched[: self._limit]
            return SimpleNamespace(data=matched, count=total)
        if self._op == "insert":
            items = self._payload if isinstance(self._payload, list) else [self._payload]
            inserted = []
            for item in items:
                row = dict(item)
                row.setdefault("id", f"row-{len(rows) + 1}")
                rows.append(row)
                inserted.append(dict(row))
            return SimpleNamespace(data=inserted, count=len(inserted))
        if self._op == "update":
            updated = []
            for r in rows:
                if self._matches(r):
                    r.update(self._payload)
                    updated.append(dict(r))
            return SimpleNamespace(data=updated, count=len(updated))
        if self._op == "delete":
            kept = [r for r in rows if not self._matches(r)]
            deleted_count = len(rows) - len(kept)
            rows[:] = kept
            return SimpleNamespace(data=[], count=deleted_count)
        return SimpleNamespace(data=[], count=0)


class FakeSupabase:
    """Fake Supabase client en memoria."""

    def __init__(self, tables: dict[str, list[dict]], fail_tables: set[str] | None = None):
        self.tables = tables
        self.fail_tables = fail_tables or set()

    def table(self, name: str) -> FakeQuery:
        q = FakeQuery(lambda t: self.tables.setdefault(t, []), name)
        if name in self.fail_tables:
            q._raise_on_exec = True
        return q


@pytest.fixture(autouse=True)
def reset_state(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-for-barrioya-unit-tests-2026")
    monkeypatch.setenv("JWT_COOKIE_SECURE", "false")
    pedidos_routes.orders_store.clear()
    afiliaciones_routes.affiliations_store.clear()
    wa_service._sessions.clear()
    rate_limit._memory_attempts.clear()
    monkeypatch.setattr(catalogo_routes, "supabase_client", None)
    monkeypatch.setattr(pedidos_routes, "supabase_client", None)
    monkeypatch.setattr(pedidos_routes, "SUPABASE_AVAILABLE", False)
    monkeypatch.setattr(auth_deps, "supabase_client", None)
    monkeypatch.setattr(auth_deps, "SUPABASE_AVAILABLE", False)
    monkeypatch.setattr(auth_routes, "supabase_client", None)
    monkeypatch.setattr(auth_routes, "SUPABASE_AVAILABLE", False)
    monkeypatch.setattr(rate_limit, "supabase_client", None)
    monkeypatch.setattr(rate_limit, "SUPABASE_AVAILABLE", False)
    monkeypatch.setattr(analytics_routes, "supabase_client", None)
    monkeypatch.setattr(analytics_routes, "SUPABASE_AVAILABLE", False)
    monkeypatch.setattr(afiliaciones_routes, "supabase_client", None)
    monkeypatch.setattr(afiliaciones_routes, "SUPABASE_AVAILABLE", False)
    monkeypatch.setattr(wa_service, "supabase_client", None)
    monkeypatch.setattr(wa_service, "SUPABASE_AVAILABLE", False)


@pytest.fixture()
def client():
    return TestClient(api_main.app)


def _valid_product_order(order_id: str = "BY-10000001") -> dict:
    return {
        "order_id": order_id,
        "business": "Panadería Don José",
        "items": [
            {
                "name": "Pan de bono",
                "emoji": "🧀",
                "type": "product",
                "quantity": 2,
                "unit_price": 1000,
                "total": 2000,
            }
        ],
        "subtotal": 2000,
        "delivery_fee": 2500,
        "total": 4500,
        "created_at": "2026-01-15T10:00:00.000Z",
        "customer": {
            "name": "María García",
            "phone": "3046279171",
            "email": "maria@example.com",
            "payment_method": "nequi",
        },
    }


def _make_token(rol: str = "admin", id_comercio: str | None = None, user_id: str = "u-1") -> str:
    return jwt_utils.create_access_token(
        user_id=user_id,
        email=f"{rol}@barrioya.co",
        rol=rol,
        id_comercio=id_comercio,
    )


# ── Health & Catalogo ──────────────────────────────────────
def test_health_endpoints(client):
    r1 = client.get("/")
    assert r1.status_code == 200
    assert "online" in r1.json()["status"]

    r2 = client.get("/api/health")
    assert r2.status_code == 200
    assert r2.json()["status"] == "ok"


def test_catalogo_seed_and_filter(client):
    r = client.get("/api/catalogo")
    assert r.status_code == 200
    data = r.json()
    assert data["total_businesses"] == 6
    assert data["total_items"] > 0

    r_pets = client.get("/api/catalogo", params={"categoria": "mascotas"})
    assert r_pets.status_code == 200
    businesses = r_pets.json()["businesses"]
    assert len(businesses) == 1
    assert businesses[0]["category"] == "mascotas"
    assert all(it["type"] == "service" for it in businesses[0]["items"])


def test_catalogo_normalizes_spanish_tipo_from_supabase(client, monkeypatch):
    fake_db = FakeSupabase(
        {
            "comercios": [
                {"id": "mascotas", "nombre": "Mascotas", "emoji": "🐾", "categoria": "mascotas", "zona": "Cabecera"}
            ],
            "catalogo": [
                {"id_comercio": "mascotas", "nombre_item": "Paseo de perro", "precio": 8000, "emoji": "🐕", "tipo": "servicio"},
                {"id_comercio": "mascotas", "nombre_item": "Galletas", "precio": 4000, "emoji": "🦴", "tipo": "producto"},
            ],
        }
    )
    monkeypatch.setattr(catalogo_routes, "supabase_client", fake_db)
    r = client.get("/api/catalogo")
    assert r.status_code == 200
    items = r.json()["businesses"][0]["items"]
    assert items[0]["type"] == "service"
    assert items[1]["type"] == "product"


# ── Pedidos: validación de integridad & RBAC ───────────────
def test_create_pedido_valid_product_and_service_orders(client):
    r = client.post("/api/pedidos", json=_valid_product_order("BY-10000010"))
    assert r.status_code == 200
    assert r.json()["order_id"] == "BY-10000010"
    assert pedidos_routes.orders_store[0]["id_comercio"] == "panaderia"

    service_order = {
        "order_id": "BY-10000011",
        "business": "Mascotas",
        "items": [
            {
                "name": "Paseo de perro",
                "emoji": "🐕",
                "type": "servicio",
                "quantity": 1,
                "unit_price": 8000,
                "total": 8000,
            }
        ],
        "subtotal": 8000,
        "delivery_fee": 0,
        "total": 8000,
        "created_at": "2026-01-15T10:00:00.000Z",
    }
    r_srv = client.post("/api/pedidos", json=service_order)
    assert r_srv.status_code == 200


def test_create_pedido_rejects_tampered_price_and_delivery(client):
    tampered_price = _valid_product_order("BY-10000012")
    tampered_price["items"][0]["unit_price"] = 1
    tampered_price["items"][0]["total"] = 2
    tampered_price["subtotal"] = 2
    tampered_price["total"] = 2502
    r1 = client.post("/api/pedidos", json=tampered_price)
    assert r1.status_code == 422

    tampered_fee = _valid_product_order("BY-10000013")
    tampered_fee["delivery_fee"] = 0
    tampered_fee["total"] = 2000
    r2 = client.post("/api/pedidos", json=tampered_fee)
    assert r2.status_code == 422


def test_pedidos_rbac_and_status_validation(client):
    assert client.get("/api/pedidos").status_code == 401

    client.post("/api/pedidos", json=_valid_product_order("BY-20000001"))
    client.post(
        "/api/pedidos",
        json={
            "order_id": "BY-20000002",
            "business": "Mascotas",
            "items": [
                {"name": "Paseo de perro", "emoji": "🐕", "type": "service", "quantity": 1, "unit_price": 8000, "total": 8000}
            ],
            "subtotal": 8000,
            "delivery_fee": 0,
            "total": 8000,
            "created_at": "2026-01-15T10:00:00.000Z",
        },
    )

    admin_hdr = {"Authorization": f"Bearer {_make_token('admin')}"}
    com_hdr = {"Authorization": f"Bearer {_make_token('comercio', id_comercio='panaderia', user_id='u-2')}"}

    assert len(client.get("/api/pedidos", headers=admin_hdr).json()) == 2
    com_orders = client.get("/api/pedidos", headers=com_hdr).json()
    assert len(com_orders) == 1
    assert com_orders[0]["id_comercio"] == "panaderia"

    # Invalid status rejected
    assert (
        client.patch("/api/pedidos/BY-20000001", headers=admin_hdr, json={"status": "hacked"}).status_code
        == 422
    )
    # Non-owner comercio gets 403
    assert (
        client.patch("/api/pedidos/BY-20000002", headers=com_hdr, json={"status": "preparando"}).status_code
        == 403
    )
    # Owner comercio gets 200
    assert (
        client.patch("/api/pedidos/BY-20000001", headers=com_hdr, json={"status": "preparando"}).status_code
        == 200
    )
    # Non-existent order gets 404
    assert (
        client.patch("/api/pedidos/BY-99999999", headers=admin_hdr, json={"status": "preparando"}).status_code
        == 404
    )


# ── Auth cookie flow, rate limit & fail-closed DB ──────────
def test_auth_login_cookie_refresh_logout_and_rate_limit(client, monkeypatch):
    pw_hash = jwt_utils.hash_password("Secret123!")
    fake_db = FakeSupabase(
        {
            "usuarios_admin": [
                {
                    "id": "user-admin-1",
                    "email": "admin@barrioya.co",
                    "password_hash": pw_hash,
                    "nombre": "Admin",
                    "rol": "admin",
                    "id_comercio": None,
                    "activo": True,
                }
            ],
            "refresh_tokens": [],
            "login_attempts": [],
        }
    )
    for mod in (auth_routes, auth_deps, rate_limit):
        monkeypatch.setattr(mod, "supabase_client", fake_db)
        monkeypatch.setattr(mod, "SUPABASE_AVAILABLE", True)

    # Login sets httpOnly cookie and omits refresh_token from JSON body
    r = client.post("/api/auth/login", json={"email": "admin@barrioya.co", "password": "Secret123!"})
    assert r.status_code == 200
    body = r.json()
    assert body["access_token"]
    assert body["refresh_token"] is None
    assert "barrioya_refresh" in r.cookies

    # Refresh uses cookie automatically
    r_ref = client.post("/api/auth/refresh")
    assert r_ref.status_code == 200
    assert r_ref.json()["access_token"]

    # Logout revokes token in DB
    r_out = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert r_out.status_code == 200
    assert fake_db.tables["refresh_tokens"][0]["revoked"] is True

    # Rate limit triggers 429 after 5 failed attempts
    statuses = [
        client.post("/api/auth/login", json={"email": "admin@barrioya.co", "password": "wrong"}).status_code
        for _ in range(6)
    ]
    assert 429 in statuses


def test_auth_dependency_fails_closed_when_db_errors(client, monkeypatch):
    failing_db = FakeSupabase({}, fail_tables={"usuarios_admin"})
    monkeypatch.setattr(auth_deps, "supabase_client", failing_db)
    monkeypatch.setattr(auth_deps, "SUPABASE_AVAILABLE", True)

    token = _make_token("admin")
    r = client.get("/api/pedidos", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 503


# ── Analytics reset-demo guard & WhatsApp HMAC ─────────────
def test_reset_demo_blocked_when_not_debug_or_allowed(client, monkeypatch):
    monkeypatch.setattr(analytics_routes, "DEBUG", False)
    monkeypatch.setattr(analytics_routes, "ALLOW_DEMO_RESET", False)
    admin_hdr = {"Authorization": f"Bearer {_make_token('admin')}"}
    r = client.post("/api/analytics/reset-demo", headers=admin_hdr)
    assert r.status_code == 403


def test_whatsapp_webhook_hmac_in_production(client, monkeypatch):
    monkeypatch.setattr(whatsapp_routes, "DEBUG", False)
    monkeypatch.setattr(whatsapp_routes, "WHATSAPP_APP_SECRET", "wa-secret-123")

    payload = {
        "object": "whatsapp_business_account",
        "entry": [{"changes": [{"value": {"messages": [{"from": "573001112233", "type": "text", "text": {"body": "Hola"}}]}}]}],
    }
    raw = json.dumps(payload).encode("utf-8")

    called = []
    async def fake_process(msg):
        called.append(msg)
    monkeypatch.setattr(whatsapp_routes, "process_incoming_message", fake_process)

    # Missing signature -> ignored
    r_bad = client.post("/api/webhook/whatsapp", content=raw, headers={"Content-Type": "application/json"})
    assert r_bad.status_code == 200
    assert called == []

    # Valid signature -> processed
    sig = "sha256=" + hmac.new(b"wa-secret-123", raw, hashlib.sha256).hexdigest()
    r_ok = client.post(
        "/api/webhook/whatsapp",
        content=raw,
        headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig},
    )
    assert r_ok.status_code == 200
    assert len(called) == 1


# ── Public tracking & Catalog CRUD ─────────────────────────
def test_public_pedido_estado_endpoint(client):
    client.post("/api/pedidos", json=_valid_product_order("BY-30000001"))

    r_ok = client.get("/api/pedidos/BY-30000001/estado")
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["order_id"] == "BY-30000001"
    assert body["estado"] == "recibido"
    assert body["business"] == "Panadería Don José"
    assert len(body["items"]) == 1
    assert "customer" not in body
    assert "datos_cliente" not in body

    # Bad format -> 422; unknown -> 404
    assert client.get("/api/pedidos/INVALID/estado").status_code == 422
    assert client.get("/api/pedidos/BY-99999999/estado").status_code == 404


def test_catalogo_items_crud_rbac(client, monkeypatch):
    fake_db = FakeSupabase(
        {
            "comercios": [
                {"id": "panaderia", "nombre": "Panadería Don José", "emoji": "🧀", "categoria": "domicilios", "zona": "Cabecera"},
                {"id": "tienda", "nombre": "Tienda Doña Carmen", "emoji": "🛒", "categoria": "domicilios", "zona": "Provenza"},
            ],
            "catalogo": [],
        }
    )
    monkeypatch.setattr(catalogo_routes, "supabase_client", fake_db)

    payload = {
        "id_comercio": "panaderia",
        "name": "Croissant de queso",
        "price": 3500,
        "emoji": "🥐",
        "type": "product",
    }

    # Unauthenticated -> 401
    assert client.post("/api/catalogo/items", json=payload).status_code == 401

    com_hdr = {"Authorization": f"Bearer {_make_token('comercio', id_comercio='panaderia', user_id='u-2')}"}
    admin_hdr = {"Authorization": f"Bearer {_make_token('admin')}"}

    # Comercio targeting another business -> 403
    other_payload = {**payload, "id_comercio": "tienda"}
    assert client.post("/api/catalogo/items", json=other_payload, headers=com_hdr).status_code == 403

    # Comercio own business -> 201
    r_create = client.post("/api/catalogo/items", json=payload, headers=com_hdr)
    assert r_create.status_code == 201
    created_id = r_create.json()["id"]
    assert created_id

    # Admin can create for tienda -> 201
    r_tienda = client.post("/api/catalogo/items", json=other_payload, headers=admin_hdr)
    assert r_tienda.status_code == 201
    tienda_id = r_tienda.json()["id"]

    # Comercio cannot delete tienda's item -> 403; can delete own -> 200
    assert client.delete(f"/api/catalogo/items/{tienda_id}", headers=com_hdr).status_code == 403
    assert client.delete(f"/api/catalogo/items/{created_id}", headers=com_hdr).status_code == 200


def test_whatsapp_bot_reply_engine(client, monkeypatch):
    from services import whatsapp as wa_service

    monkeypatch.setattr(wa_service, "supabase_client", None)
    monkeypatch.setattr(wa_service, "SUPABASE_AVAILABLE", False)
    wa_service._sessions.clear()

    # 1. Greeting shows available businesses
    r_hello = wa_service.build_bot_reply("Hola", sender_name="Isabel")
    assert "Panadería Don José" in r_hello
    assert "Mascotas" in r_hello

    # 2. Direct single-sentence NLP order (no business selection needed!) + inline address
    sid = "test-user-573001112233"
    t1 = client.post(
        "/api/bot/chat",
        json={
            "session_id": sid,
            "message": "Quiero 3 empanadas de carne y 2 jugos de lulo para Calle 45 #28-30 Cabecera",
            "sender_name": "Isabel",
        },
    )
    assert t1.status_code == 200
    d1 = t1.json()
    assert d1["cart"]["business_id"] == "panaderia"
    assert d1["cart"]["count"] == 5
    assert d1["cart"]["subtotal"] == 11000
    assert d1["cart"]["delivery_fee"] == 2500
    assert d1["cart"]["total"] == 13500
    assert "Calle 45 #28-30" in d1["reply"]

    # 3. Remove one item naturally mid-conversation
    t2 = client.post("/api/bot/chat", json={"session_id": sid, "message": "quita el jugo"})
    assert t2.status_code == 200
    d2 = t2.json()
    assert d2["cart"]["count"] == 3
    assert d2["cart"]["subtotal"] == 6000

    # 4. Confirm -> jumps straight to payment since inline address was detected!
    t3 = client.post("/api/bot/chat", json={"session_id": sid, "message": "confirmar"})
    assert t3.status_code == 200
    assert t3.json()["state"] == "SELECT_PAYMENT"

    # 5. Select payment -> returns order_card
    t4 = client.post("/api/bot/chat", json={"session_id": sid, "message": "pay:nequi"})
    assert t4.status_code == 200
    d4 = t4.json()
    assert d4["state"] == "CONFIRM_ORDER"
    assert d4["order_card"]["total"] == 8500
    expected_id = d4["order_card"]["pedido"]

    # 6. Final confirmation -> persists real order in backend + queryable via tracking endpoint and chat
    t5 = client.post("/api/bot/chat", json={"session_id": sid, "message": "si confirmar"})
    assert t5.status_code == 200
    d5 = t5.json()
    assert d5["state"] == "COMPLETED"
    assert d5["confirmed_order"]["order_id"] == expected_id

    r_track = client.get(f"/api/pedidos/{expected_id}/estado")
    assert r_track.status_code == 200
    assert r_track.json()["total"] == 8500

    # 7. Ask "mi pedido" -> looks up last order automatically
    t6 = client.post("/api/bot/chat", json={"session_id": sid, "message": "donde va mi pedido"})
    assert t6.status_code == 200
    assert expected_id in t6.json()["reply"]

    # 8. Budget query
    t7 = client.post("/api/bot/chat", json={"session_id": "budget-user", "message": "que tienen barato menos de 5000"})
    assert t7.status_code == 200
    assert "Pan de bono" in t7.json()["reply"]

    # 9. Meta location pin extraction
    loc_payload = {
        "entry": [{
            "changes": [{
                "value": {
                    "messages": [{
                        "from": "573001112233",
                        "type": "location",
                        "location": {"latitude": 7.119, "longitude": -73.112, "name": "Parque San Pío"},
                    }],
                    "contacts": [{"profile": {"name": "Isabel"}}],
                }
            }]
        }]
    }
    extracted = wa_service.extract_message_data(loc_payload)
    assert extracted["message_text"] == "Parque San Pío"
    assert extracted["location"]["lat"] == 7.119


def test_yellow_pages_nearby_api_and_bot_location(client, monkeypatch):
    from services import whatsapp as wa_service

    monkeypatch.setattr(wa_service, "supabase_client", None)
    monkeypatch.setattr(wa_service, "SUPABASE_AVAILABLE", False)
    wa_service._sessions.clear()

    # 1. GET /api/catalogo/cerca from Provenza -> Tienda Doña Carmen is #1 closest
    r_prov = client.get("/api/catalogo/cerca", params={"lat": 7.0929, "lng": -73.1164, "radio_km": 2.0})
    assert r_prov.status_code == 200
    b_prov = r_prov.json()["businesses"]
    assert b_prov[0]["id"] == "tienda"
    assert b_prov[0]["within_radius"] is True
    assert b_prov[0]["distance_m"] < 200

    # 2. Filtered search q=plomeria -> returns tecnicos
    r_q = client.get("/api/catalogo/cerca", params={"lat": 7.1254, "lng": -73.1198, "q": "plomer"})
    assert r_q.status_code == 200
    assert r_q.json()["businesses"][0]["id"] == "tecnicos"

    # 3. Bot remembers pending need ("leche") -> user shares GPS pin -> answers immediately!
    sid = "yellow-pages-user"
    q1 = client.post("/api/bot/chat", json={"session_id": sid, "message": "¿Dónde compro leche cerca?"})
    assert q1.status_code == 200
    assert "ubicación" in q1.json()["reply"].lower()

    q2 = client.post(
        "/api/bot/chat",
        json={"session_id": sid, "message": "", "lat": 7.0930, "lng": -73.1165, "location_label": "Provenza"},
    )
    assert q2.status_code == 200
    d2 = q2.json()
    assert len(d2["nearby_businesses"]) >= 1
    assert d2["nearby_businesses"][0]["id"] == "tienda"
    assert "Tienda Doña Carmen" in d2["reply"]

    # 4. Direct neighborhood query ("qué hay cerca en Cabecera") -> Panadería & Mascotas first
    q3 = client.post("/api/bot/chat", json={"session_id": "cabecera-user", "message": "¿Qué hay cerca en Cabecera?"})
    assert q3.status_code == 200
    top_ids = [b["id"] for b in q3.json()["nearby_businesses"][:2]]
    assert set(top_ids) == {"panaderia", "mascotas"}


def test_supabase_keepalive_endpoint(client, monkeypatch):
    from config import db as db_config

    # 1. Without Supabase configured -> returns ok with db_connected=False
    monkeypatch.setattr(db_config, "supabase_client", None)
    monkeypatch.setattr(db_config, "SUPABASE_AVAILABLE", False)
    r_off = client.get("/api/keepalive")
    assert r_off.status_code == 200
    assert r_off.json()["db_connected"] is False

    # 2. With Supabase connected -> queries comercios and returns status=alive
    fake_db = FakeSupabase({"comercios": [{"id": "panaderia"}, {"id": "tienda"}]})
    monkeypatch.setattr(db_config, "supabase_client", fake_db)
    monkeypatch.setattr(db_config, "SUPABASE_AVAILABLE", True)
    r_on = client.get("/api/keepalive")
    assert r_on.status_code == 200
    body = r_on.json()
    assert body["status"] == "alive"
    assert body["db_connected"] is True
    assert body["comercios_count"] == 2


def test_comercios_crud_and_merchant_account_creation(client, monkeypatch):
    fake_db = FakeSupabase({"comercios": [], "usuarios_admin": []})
    monkeypatch.setattr(catalogo_routes, "supabase_client", fake_db)

    admin_headers = {"Authorization": f"Bearer {_make_token(rol='admin')}"}
    comercio_headers = {"Authorization": f"Bearer {_make_token(rol='comercio', id_comercio='cafecentral')}"}
    other_headers = {"Authorization": f"Bearer {_make_token(rol='comercio', id_comercio='otro')}"}

    payload = {
        "id": "cafecentral",
        "name": "Café Central",
        "emoji": "☕",
        "category": "domicilios",
        "zone": "Cabecera",
        "address": "Cra 35 # 48-10",
        "hours": "7:00 AM - 8:00 PM",
        "phone": "573001112233",
        "lat": 7.119,
        "lng": -73.112,
        "owner_email": "cafe@barrioya.co",
        "owner_password": "clave-segura-2026",
    }

    # 1. Comercio cannot create a new business (403)
    r_forbidden = client.post("/api/comercios", json=payload, headers=comercio_headers)
    assert r_forbidden.status_code == 403

    # 2. Admin creates business + owner account (201)
    r_create = client.post("/api/comercios", json=payload, headers=admin_headers)
    assert r_create.status_code == 201
    created = r_create.json()
    assert created["id"] == "cafecentral"
    assert created["phone"] == "573001112233"
    assert created["lat"] == pytest.approx(7.119)
    assert len(fake_db.tables["comercios"]) == 1
    assert len(fake_db.tables["usuarios_admin"]) == 1
    assert fake_db.tables["usuarios_admin"][0]["email"] == "cafe@barrioya.co"
    assert fake_db.tables["usuarios_admin"][0]["id_comercio"] == "cafecentral"

    # 3. Owner can update own business; unrelated comercio gets 403
    r_other = client.patch("/api/comercios/cafecentral", json={"phone": "573009998877"}, headers=other_headers)
    assert r_other.status_code == 403

    r_owner = client.patch(
        "/api/comercios/cafecentral",
        json={"phone": "573009998877", "zone": "Sotomayor"},
        headers=comercio_headers,
    )
    assert r_owner.status_code == 200
    assert r_owner.json()["phone"] == "573009998877"
    assert r_owner.json()["zone"] == "Sotomayor"

    # 4. Admin deletes business (200)
    r_del = client.delete("/api/comercios/cafecentral", headers=admin_headers)
    assert r_del.status_code == 200
    assert r_del.json()["deleted"] == "cafecentral"
    assert len(fake_db.tables["comercios"]) == 0


def test_merchant_order_alert_and_wompi_signature(client, monkeypatch):
    from services import whatsapp as wa_service

    sent_alerts = []

    async def fake_send_wa(to: str, body: str) -> bool:
        sent_alerts.append((to, body))
        return True

    fake_db = FakeSupabase(
        {
            "comercios": [{"id": "panaderia", "nombre": "Panadería Don José", "telefono": "573005556677"}],
            "pedidos": [],
        }
    )
    monkeypatch.setattr(pedidos_routes, "supabase_client", fake_db)
    monkeypatch.setattr(pedidos_routes, "SUPABASE_AVAILABLE", True)
    monkeypatch.setattr(wa_service, "supabase_client", fake_db)
    monkeypatch.setattr(wa_service, "SUPABASE_AVAILABLE", True)
    monkeypatch.setattr(wa_service, "send_whatsapp_message", fake_send_wa)
    monkeypatch.setattr(wa_service, "ADMIN_ALERT_PHONE", "")

    # 1. Creating an order notifies the merchant's WhatsApp phone
    r_order = client.post("/api/pedidos", json=_valid_product_order("BY-20000001"))
    assert r_order.status_code == 200
    assert len(sent_alerts) == 1
    assert sent_alerts[0][0] == "573005556677"
    assert "BY-20000001" in sent_alerts[0][1]

    # 2. Wompi signature unconfigured
    monkeypatch.setattr(pedidos_routes, "WOMPI_PUBLIC_KEY", "")
    monkeypatch.setattr(pedidos_routes, "WOMPI_INTEGRITY_SECRET", "")
    r_wompi_off = client.post("/api/pagos/wompi-signature", json={"reference": "BY-20000001", "amount_cop": 4500})
    assert r_wompi_off.status_code == 200
    assert r_wompi_off.json()["configured"] is False

    # 3. Wompi signature configured -> exact SHA-256
    monkeypatch.setattr(pedidos_routes, "WOMPI_PUBLIC_KEY", "pub_test_123")
    monkeypatch.setattr(pedidos_routes, "WOMPI_INTEGRITY_SECRET", "sec_test_xyz")
    r_wompi_on = client.post("/api/pagos/wompi-signature", json={"reference": "BY-20000001", "amount_cop": 4500})
    assert r_wompi_on.status_code == 200
    w = r_wompi_on.json()
    assert w["configured"] is True
    assert w["public_key"] == "pub_test_123"
    assert w["amount_in_cents"] == 450000
    assert w["currency"] == "COP"
    expected_sig = hashlib.sha256("BY-20000001450000COPsec_test_xyz".encode("utf-8")).hexdigest()
    assert w["signature"] == expected_sig


def test_bot_session_persists_in_supabase(client, monkeypatch):
    fake_db = FakeSupabase({"bot_sesiones": []})
    monkeypatch.setattr(wa_service, "supabase_client", fake_db)
    monkeypatch.setattr(wa_service, "SUPABASE_AVAILABLE", True)

    sid = "persist-user-1"
    r1 = client.post(
        "/api/bot/chat",
        json={"session_id": sid, "message": "", "lat": 7.1174, "lng": -73.1135, "location_label": "Cabecera"},
    )
    assert r1.status_code == 200
    assert len(fake_db.tables["bot_sesiones"]) == 1

    r2 = client.post("/api/bot/chat", json={"session_id": sid, "message": "quiero 2 pan de bono"})
    assert r2.status_code == 200
    assert len(r2.json()["cart"]["items"]) == 1

    # Simulate serverless cold start: clear RAM cache and verify session restores from DB
    wa_service._sessions.clear()
    r3 = client.post("/api/bot/chat", json={"session_id": sid, "message": "mi carrito"})
    assert r3.status_code == 200
    body3 = r3.json()
    assert body3["user_location"]["label"] == "Cabecera"
    assert len(body3["cart"]["items"]) == 1


def test_customer_whatsapp_alert_on_status_update(client, monkeypatch):
    sent_messages = []

    async def fake_send_wa(to: str, body: str) -> bool:
        sent_messages.append((to, body))
        return True

    fake_db = FakeSupabase(
        {
            "comercios": [{"id": "panaderia", "nombre": "Panadería Don José", "telefono": "573005556677"}],
            "pedidos": [],
        }
    )
    monkeypatch.setattr(pedidos_routes, "supabase_client", fake_db)
    monkeypatch.setattr(pedidos_routes, "SUPABASE_AVAILABLE", True)
    monkeypatch.setattr(wa_service, "supabase_client", fake_db)
    monkeypatch.setattr(wa_service, "SUPABASE_AVAILABLE", True)
    monkeypatch.setattr(wa_service, "send_whatsapp_message", fake_send_wa)

    # 1. Create order (notifies merchant -> 1 msg)
    r_create = client.post("/api/pedidos", json=_valid_product_order("BY-30000001"))
    assert r_create.status_code == 200
    assert len(sent_messages) == 1

    # 2. Update status to enviado -> notifies customer phone normalized to 573046279171
    admin_headers = {"Authorization": f"Bearer {_make_token(rol='admin')}"}
    r_patch = client.patch(
        "/api/pedidos/BY-30000001",
        json={"status": "enviado"},
        headers=admin_headers,
    )
    assert r_patch.status_code == 200
    assert len(sent_messages) == 2
    cust_phone, cust_body = sent_messages[1]
    assert cust_phone == "573046279171"
    assert "BY-30000001" in cust_body
    assert "tracking.html?order=BY-30000001" in cust_body


def test_wompi_webhook_checksum_and_payment_update(client, monkeypatch):
    fake_db = FakeSupabase(
        {
            "pedidos": [
                {"id": "BY-40000001", "id_comercio": "panaderia", "estado": "recibido", "estado_pago": "pendiente"}
            ]
        }
    )
    monkeypatch.setattr(pedidos_routes, "supabase_client", fake_db)
    monkeypatch.setattr(pedidos_routes, "SUPABASE_AVAILABLE", True)
    monkeypatch.setattr(pedidos_routes, "WOMPI_EVENTS_SECRET", "evt_secret_2026")

    tx = {"id": "tx-wompi-99", "status": "APPROVED", "reference": "BY-40000001", "amount_in_cents": 450000}
    ts = 1765380000
    props = ["transaction.id", "transaction.status", "transaction.amount_in_cents"]
    raw_sig = f"{tx['id']}{tx['status']}{tx['amount_in_cents']}{ts}evt_secret_2026"
    valid_checksum = hashlib.sha256(raw_sig.encode("utf-8")).hexdigest()

    # 1. Invalid checksum -> 401
    r_bad = client.post(
        "/api/pagos/wompi-webhook",
        json={
            "event": "transaction.updated",
            "data": {"transaction": tx},
            "signature": {"properties": props, "checksum": "bad-checksum"},
            "timestamp": ts,
        },
    )
    assert r_bad.status_code == 401

    # 2. Valid checksum -> 200 and updates estado_pago='pagado'
    r_ok = client.post(
        "/api/pagos/wompi-webhook",
        json={
            "event": "transaction.updated",
            "data": {"transaction": tx},
            "signature": {"properties": props, "checksum": valid_checksum},
            "timestamp": ts,
        },
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["payment_status"] == "pagado"
    assert fake_db.tables["pedidos"][0]["estado_pago"] == "pagado"
    assert fake_db.tables["pedidos"][0]["referencia_pago"] == "tx-wompi-99"


def test_affiliations_public_submit_and_admin_management(client, monkeypatch):
    sent_alerts = []

    async def fake_send_wa(to: str, body: str) -> bool:
        sent_alerts.append((to, body))
        return True

    fake_db = FakeSupabase({"solicitudes_afiliacion": []})
    monkeypatch.setattr(afiliaciones_routes, "supabase_client", fake_db)
    monkeypatch.setattr(afiliaciones_routes, "SUPABASE_AVAILABLE", True)
    monkeypatch.setattr(wa_service, "send_whatsapp_message", fake_send_wa)
    monkeypatch.setattr(wa_service, "ADMIN_ALERT_PHONE", "573001119999")

    # 1. Public submission -> 201 + admin WA alert
    r_post = client.post(
        "/api/afiliaciones",
        json={
            "business_name": "Asadero El Barrio",
            "business_type": "restaurante",
            "contact_name": "Carlos Ruiz",
            "phone": "3045554433",
            "neighborhood": "Cabecera",
            "whatsapp_business": True,
            "message": "Queremos vender por WhatsApp",
        },
    )
    assert r_post.status_code == 201
    solicitud = r_post.json()["solicitud"]
    assert solicitud["estado"] == "pendiente"
    assert len(fake_db.tables["solicitudes_afiliacion"]) == 1
    assert len(sent_alerts) == 1
    assert sent_alerts[0][0] == "573001119999"
    assert "Asadero El Barrio" in sent_alerts[0][1]

    # 2. Comercio role gets 403, admin gets 200
    comercio_headers = {"Authorization": f"Bearer {_make_token(rol='comercio', id_comercio='panaderia')}"}
    admin_headers = {"Authorization": f"Bearer {_make_token(rol='admin')}"}
    assert client.get("/api/afiliaciones", headers=comercio_headers).status_code == 403

    r_list = client.get("/api/afiliaciones", headers=admin_headers)
    assert r_list.status_code == 200
    assert len(r_list.json()["solicitudes"]) == 1

    # 3. Admin updates status -> 200
    r_patch = client.patch(
        f"/api/afiliaciones/{solicitud['id']}",
        json={"status": "contactado"},
        headers=admin_headers,
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["solicitud"]["estado"] == "contactado"







