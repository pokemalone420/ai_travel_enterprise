import threading
import time
from ai_travel_enterprise.backend.services.flight_optimizer import optimize_flight
from ai_travel_enterprise.backend.services.rewards import update_rewards
from ai_travel_enterprise.backend.services.support import handle_support
from ai_travel_enterprise.backend.services.negotiation import negotiate
from ai_travel_enterprise.backend.services.self_improve import improve_model
from ai_travel_enterprise.backend.core.ai_ceo import ai_decision
from ai_travel_enterprise.backend.agents.agent_manager import start_agents


def ai_loop():
    while True:
        print("\n🧠 AI SYSTEM RUNNING...")

        flight = optimize_flight("NYC → Tokyo")
        print("✈️", flight)

        if flight.get("recommendation") == "BOOK":
            update_rewards("user1", flight.get("price", 0))

        support = handle_support()
        print("🧑‍💻", support)

        deal = negotiate()
        print("🤝", deal)

        improve_model()
        print("📈 Model improving...")

        decision = ai_decision()
        print("👑 CEO:", decision)

        time.sleep(5)


def start_ai_loop():
    # start background agents (flight/support/revenue)
    try:
        start_agents()
    except Exception:
        # agents are optional; fail-safe if agent startup fails
        pass

    thread = threading.Thread(target=ai_loop, daemon=True)
    thread.start()
