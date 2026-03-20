import os
import pytest
import vcr
from fastapi.testclient import TestClient

from ai_travel_enterprise.backend.main import app

client = TestClient(app)


CASSETTE_PATH = os.path.join(os.path.dirname(__file__), 'cassettes', 'amadeus_offers.yaml')


def _should_record():
    # Record only if AMADEUS_CLIENT_ID is present and user opted in via env
    return os.environ.get('RECORD_AMADEUS') == '1' and os.environ.get('AMADEUS_CLIENT_ID')


@pytest.mark.skipif(not (os.path.exists(CASSETTE_PATH) or _should_record()), reason="no cassette and RECORD_AMADEUS not set")
def test_flights_live_vcr():
    with vcr.use_cassette(CASSETTE_PATH, record_mode='once'):
        r = client.get('/flights-live?origin=NYC&destination=LAX')
        assert r.status_code == 200
        j = r.json()
        assert 'offers' in j
