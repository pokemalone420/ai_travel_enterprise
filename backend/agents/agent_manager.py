import threading
from ai_travel_enterprise.backend.agents.flight_agent import flight_agent
from ai_travel_enterprise.backend.agents.support_agent import support_agent
from ai_travel_enterprise.backend.agents.revenue_agent import revenue_agent


def start_agents():
    """Start background agent threads."""
    agents = [flight_agent, support_agent, revenue_agent]

    for agent in agents:
        t = threading.Thread(target=agent, daemon=True)
        t.start()
