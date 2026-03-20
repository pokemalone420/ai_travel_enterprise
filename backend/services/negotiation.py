import random

def negotiate():
    base = random.randint(5, 10)
    improved = base + random.randint(2, 5)

    return {
        "base_commission": base,
        "new_commission": improved
    }
