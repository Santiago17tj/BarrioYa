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
from routes import analytics as analytics_routes  # noqa: E402
from routes import auth as auth_routes  # noqa: E402
from routes import catalogo as catalogo_routes  # noqa: E402
from routes import pedidos as pedidos_routes  # noqa: E402
from routes import whatsapp as whatsapp_routes  # noqa: E402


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
            if self._limit is not None:
                matched = matched[: self._limit]
            return SimpleNamespace(data=matched, count=len(matched))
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

