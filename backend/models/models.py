from sqlalchemy import Column, Integer, String
from ai_travel_enterprise.backend.database.db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    points = Column(Integer, default=0)
    tier = Column(String, default="Bronze")
