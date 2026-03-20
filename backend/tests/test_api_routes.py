from fastapi.testclient import TestClient
import pytest

from ai_travel_enterprise.backend.main import app

client = TestClient(app)


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert "status" in r.json()


def test_flight_endpoint():
    r = client.get("/flight")
    assert r.status_code == 200
    j = r.json()
    assert "route" in j and "price" in j


def test_user_endpoint():
    # Ensure user endpoint returns expected fields
    r = client.get("/user")
    assert r.status_code == 200
    j = r.json()
    assert "id" in j and "points" in j and "tier" in j


def test_flights_live_monkeypatched(monkeypatch):
    # Patch the amadeus live function to return predictable data
    def mock_search(origin, destination):
        return {"offers": [{"id": "o1", "price": 123.45, "airlines": ["AA"]}]}

    monkeypatch.setattr("ai_travel_enterprise.backend.integrations.amadeus_live.search_flights_live", mock_search)

    r = client.get("/flights-live?origin=NYC&destination=LAX")
    assert r.status_code == 200
    j = r.json()
    assert "offers" in j and isinstance(j["offers"], list)


def test_pay_monkeypatched(monkeypatch):
    # Patch create_payment to return a mock client_secret
    monkeypatch.setattr("ai_travel_enterprise.backend.integrations.stripe_payments.create_payment", lambda amount: {"client_secret": "cs_test", "status": "mock"})

    r = client.post("/pay", json={"amount": 10.5})
    assert r.status_code == 200
    j = r.json()
    assert j.get("client_secret") == "cs_test"


def test_stripe_webhook_when_unconfigured():
    # If STRIPE_WEBHOOK_SECRET isn't set, endpoint returns webhooks_disabled
    r = client.post("/stripe/webhook", json={})
    assert r.status_code == 200
    assert r.json().get("status") == "webhooks_disabled"
