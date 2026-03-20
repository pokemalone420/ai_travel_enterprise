import json
import os
from fastapi.testclient import TestClient
import requests

from ai_travel_enterprise.backend.main import app

client = TestClient(app)


def _load_fixture(name):
    here = os.path.dirname(__file__)
    path = os.path.join(here, 'fixtures', name)
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def test_flights_live_with_mocked_amadeus(monkeypatch):
    # Mock token fetch and flight-offers endpoints via monkeypatching requests.post/get
    fixture = _load_fixture('amadeus_offers.json')

    class MockResp:
        def __init__(self, json_data, status=200):
            self._json = json_data
            self.status_code = status

        def json(self):
            return self._json

        def raise_for_status(self):
            if not (200 <= self.status_code < 300):
                raise requests.HTTPError(f'Status {self.status_code}')

    def mock_post(url, data=None, timeout=10):
        # token endpoint
        return MockResp({"access_token": "tok_test", "expires_in": 3600})

    def mock_get(url, params=None, headers=None, timeout=10):
        return MockResp(fixture)

    monkeypatch.setattr('requests.post', mock_post)
    monkeypatch.setattr('requests.get', mock_get)

    r = client.get('/flights-live?origin=NYC&destination=LAX')
    assert r.status_code == 200
    j = r.json()
    assert 'offers' in j and isinstance(j['offers'], list)
    assert j['offers'][0]['price'] == 399.5


def test_create_payment_with_mocked_stripe(monkeypatch):
    # Mock stripe.PaymentIntent.create
    class FakeIntent:
        def __init__(self):
            self.status = 'succeeded'
            self.client_secret = 'cs_test_123'

    monkeypatch.setattr('ai_travel_enterprise.backend.integrations.stripe_payments.stripe.PaymentIntent',
                        type('X', (), {'create': staticmethod(lambda *args, **kwargs: FakeIntent())}))

    r = client.post('/pay', json={'amount': 15.0})
    assert r.status_code == 200
    j = r.json()
    assert j.get('client_secret') == 'cs_test_123' or j.get('status') in ('mock', 'succeeded')
