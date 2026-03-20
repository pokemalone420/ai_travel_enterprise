from fastapi import APIRouter, HTTPException, Body
from ai_travel_enterprise.backend.services.flight_optimizer import optimize_flight
from ai_travel_enterprise.backend.services.rewards import get_user_data
from ai_travel_enterprise.backend.integrations import amadeus_live, stripe_payments
from fastapi import Request
import stripe
from ai_travel_enterprise.backend.config import STRIPE_WEBHOOK_SECRET

router = APIRouter()


@router.get("/")
def root():
    return {"status": "AI Travel Enterprise Running"}


@router.get("/flight")
def get_flight():
    return optimize_flight("NYC → Tokyo")


@router.get("/flights-live")
def flights_live(origin: str = "NYC", destination: str = "LAX"):
    return amadeus_live.search_flights_live(origin, destination)


@router.get("/user")
def get_user():
    return get_user_data("user1")


@router.post("/pay")
def pay(payload: dict = Body(...)):
    amount = payload.get("amount")
    if amount is None:
        raise HTTPException(status_code=400, detail="Missing 'amount' in request body")

    try:
        return stripe_payments.create_payment(float(amount))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stripe/webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    secret = STRIPE_WEBHOOK_SECRET

    if not secret:
        # Webhooks not configured — accept but note mock behaviour
        return {"status": "webhooks_disabled"}

    try:
        event = stripe.Webhook.construct_event(payload=payload, sig_header=sig_header, secret=secret)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Webhook error: {e}")

    # Basic handling for a few event types
    if event["type"] == "payment_intent.succeeded":
        intent = event["data"]["object"]
        # TODO: fulfill order / mark booking
        print("Payment succeeded:", intent.get("id"))

    return {"status": "received"}
