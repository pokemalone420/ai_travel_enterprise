import time
from ai_travel_enterprise.backend.services.support import handle_support


def support_agent():
    while True:
        event = handle_support()
        if event and event.get("issue"):
            print("🧑‍💻 Support Agent:", event)
        time.sleep(8)
