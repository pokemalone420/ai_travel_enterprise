import random

def optimize_flight(route: str):
    price = random.randint(400, 900)
    optimized = price * random.uniform(0.7, 0.9)

    return {
        "route": route,
        "price": round(optimized, 2),
        "recommendation": "BOOK" if optimized < 600 else "WAIT"
    }
