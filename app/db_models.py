
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    activities = relationship(
        "UserActivity",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class ObservationHistory(Base):
    __tablename__ = "observations"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(100), nullable=False)
    session_id = Column(String(100), nullable=False)
    sequence = Column(Integer, nullable=False)

    station = Column(String(100), nullable=False, index=True)
    source_datetime = Column(DateTime(timezone=True), nullable=False, index=True)

    pm25 = Column(Float)
    pm10 = Column(Float)
    so2 = Column(Float)
    no2 = Column(Float)
    co = Column(Float)
    o3 = Column(Float)
    temperature = Column(Float)
    pressure = Column(Float)
    dew_point = Column(Float)
    rain = Column(Float)
    wind_direction = Column(String(30))
    wind_speed = Column(Float)

    created_at = Column(DateTime(timezone=True), default=utc_now)

    __table_args__ = (
        UniqueConstraint(
            "event_id",
            "station",
            name="uq_observation_event_station",
        ),
        Index(
            "ix_observations_station_datetime",
            "station",
            "source_datetime",
        ),
    )


class ForecastHistory(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, index=True)
    station = Column(String(100), nullable=False, index=True)
    forecast_datetime = Column(DateTime(timezone=True), nullable=False)
    predicted_pm25 = Column(Float, nullable=False)
    forecast_horizon_hours = Column(Integer, default=1)
    model_name = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    __table_args__ = (
        Index(
            "ix_forecasts_station_datetime",
            "station",
            "forecast_datetime",
        ),
        UniqueConstraint(
            "station",
            "forecast_datetime",
            "model_name",
            name="uq_forecast_station_datetime_model",
        ),
    )


class UserActivity(Base):
    __tablename__ = "user_activity"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    action = Column(String(100), nullable=False)
    description = Column(String(500))
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="activities")
