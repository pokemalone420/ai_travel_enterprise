import time
from ai_travel_enterprise.backend.integrations.amadeus_api import search_flights


def flight_agent():
    while True:
        flights = search_flights("NYC", "LAX")
        print("✈️ Flight Agent:", flights)
        time.sleep(10)
