import time


def revenue_agent():
    revenue = 0

    while True:
        revenue += 50
        print("💰 Revenue Agent: ", revenue)
        time.sleep(12)
