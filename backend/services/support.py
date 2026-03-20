import random

def handle_support():
    event = random.choice(["none", "delay"]) 

    if event == "delay":
        return {
            "issue": "Flight Delay",
            "action": "Rebooked + Compensation"
        }

    return {"status": "No issues"}
