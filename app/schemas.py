
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class Observation(BaseModel):
    station: str
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    so2: Optional[float] = None
    no2: Optional[float] = None
    co: Optional[float] = None
    o3: Optional[float] = None
    temperature: Optional[float] = None
    pressure: Optional[float] = None
    dew_point: Optional[float] = None
    rain: Optional[float] = None
    wind_direction: Optional[str] = None
    wind_speed: Optional[float] = None


class ObservationEvent(BaseModel):
    event_type: str
    schema_version: str
    event_id: str
    session_id: str
    sequence: int
    source_datetime: datetime
    emitted_at: datetime
    speed_seconds: Optional[float] = None
    cycle: Optional[int] = None
    observations: list[Observation]


class ForecastResult(BaseModel):
    station: str
    forecast_datetime: datetime
    predicted_pm25: float
    forecast_horizon_hours: int = 1
    model_name: str


class ConsumerStatus(BaseModel):
    connected: bool = False
    session_id: Optional[str] = None
    last_sequence: Optional[int] = None
    buffered_hours: int = 0
    ready_for_forecast: bool = False
    last_received_at: Optional[datetime] = None
    error: Optional[str] = None
