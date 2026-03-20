from ai_travel_enterprise.backend.database.db import SessionLocal, init_db
from ai_travel_enterprise.backend.models.models import User


# ensure tables exist when module is imported
init_db()


def _get_or_create_user(session, user_id: str) -> User:
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        # default starting points/tier
        user = User(id=user_id, points=500, tier="Silver")
        session.add(user)
        session.commit()
        session.refresh(user)
    return user


def update_rewards(user_id: str, booking_value: float):
    session = SessionLocal()
    try:
        user = _get_or_create_user(session, user_id)
        points = int(booking_value * 0.1)
        user.points = (user.points or 0) + points

        if user.points > 1000:
            user.tier = "Gold"

        session.commit()
        return points
    finally:
        session.close()


def get_user_data(user_id: str):
    session = SessionLocal()
    try:
        user = _get_or_create_user(session, user_id)
        return {"id": user.id, "points": user.points, "tier": user.tier}
    finally:
        session.close()
