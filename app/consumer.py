
import asyncio
import json
import logging
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database import SessionLocal
from app.db_models import ObservationHistory, ForecastHistory
from collections import deque
from datetime import datetime, timedelta, timezone

import httpx
import websockets

from app.config import (
    BASE_DIR,
    SIMULATOR_HTTP_URL,
    SIMULATOR_WS_URL,
    LIVE_HISTORY_URL,
    STATIONS,
    LOOKBACK_HOURS,
    BUFFER_HOURS,
    RECONNECT_INITIAL_SECONDS,
    RECONNECT_MAX_SECONDS,
    HTTP_TIMEOUT_SECONDS
)

from app.feature_builder import FeatureBuilder
from app.model_service import model_service


logger = logging.getLogger(__name__)

# Luu 7 ngay lich su de co them du lieu forward-fill
HISTORY_BUFFER_HOURS = max(
    BUFFER_HOURS,
    LOOKBACK_HOURS * 7
)


class AirQualityConsumer:

    def __init__(self):

        feature_path = (
            BASE_DIR / "artifacts" / "feature_columns.json"
        )

        with open(feature_path, "r", encoding="utf-8") as file:
            feature_columns = json.load(file)

        self.feature_builder = FeatureBuilder(feature_columns)

        self.buffers = {
            station: deque(maxlen=HISTORY_BUFFER_HOURS)
            for station in STATIONS
        }

        self.session_id = None
        self.last_sequence = -1
        self.last_event_id = None

        self.connected = False
        self.last_received_at = None
        self.last_error = None
        self.database_error = None

        self.latest_observations = {}
        self.latest_forecasts = {}
        self.station_errors = {}

        self.lock = asyncio.Lock()

    def _parse_datetime(self, value):

        if isinstance(value, datetime):
            dt = value
        else:
            dt = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        return dt

    def _reset_session(self, session_id):

        logger.info(
            "Simulator session changed: %s",
            session_id
        )

        for station in STATIONS:
            self.buffers[station].clear()

        self.latest_observations.clear()
        self.latest_forecasts.clear()
        self.station_errors.clear()

        self.session_id = session_id
        self.last_sequence = -1
        self.last_event_id = None
    def _save_to_database(self, observation_rows, forecast_rows):
        """
        Lưu observations và forecasts vào PostgreSQL.
        Bỏ qua các bản ghi đã tồn tại.
        """

        if not observation_rows and not forecast_rows:
            return

        db = SessionLocal()

        try:
            if observation_rows:
                observation_statement = (
                    pg_insert(ObservationHistory)
                    .values(observation_rows)
                    .on_conflict_do_nothing(
                        index_elements=[
                            ObservationHistory.event_id,
                            ObservationHistory.station,
                        ]
                    )
                )

                db.execute(observation_statement)

            if forecast_rows:
                forecast_statement = (
                    pg_insert(ForecastHistory)
                    .values(forecast_rows)
                    .on_conflict_do_nothing(
                        index_elements=[
                            ForecastHistory.station,
                            ForecastHistory.forecast_datetime,
                            ForecastHistory.model_name,
                        ]
                    )
                )

                db.execute(forecast_statement)

            db.commit()

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

    async def _persist_records(
        self,
        observation_rows,
        forecast_rows,
    ):
        """
        Chạy thao tác database trong worker thread,
        không chặn event loop của WebSocket.
        """

        try:
            await asyncio.to_thread(
                self._save_to_database,
                observation_rows,
                forecast_rows,
            )

            self.database_error = None

        except Exception as error:
            self.database_error = str(error)

            logger.exception(
                "Database persistence failed: %s",
                error,
            )

    async def process_event(self, event):

        if not isinstance(event, dict):
            logger.warning("Bo qua event khong hop le")
            return

        async with self.lock:

            session_id = event.get("session_id")
            sequence = event.get("sequence")
            event_id = event.get("event_id")

            if not session_id or sequence is None:
                logger.debug(
                    "Bo qua event khong co session_id hoac sequence"
                )
                return

            try:
                sequence = int(sequence)
            except (TypeError, ValueError):
                logger.warning("Sequence khong hop le: %s", sequence)
                return

            if self.session_id != session_id:
                self._reset_session(session_id)

            if sequence <= self.last_sequence:
                return

            source_datetime_value = event.get("source_datetime")

            if not source_datetime_value:
                logger.warning(
                    "Event %s thieu source_datetime",
                    sequence
                )
                return

            try:
                source_datetime = self._parse_datetime(
                    source_datetime_value
                )
            except (TypeError, ValueError):
                logger.exception(
                    "Khong the doc source_datetime cua event %s",
                    sequence
                )
                return

            observations = event.get("observations", [])

            if not isinstance(observations, list):
                logger.warning(
                    "Observations khong hop le tai event %s",
                    sequence
                )
                return

            observation_rows = []
            forecast_rows = []

            # Dùng event_id thật; nếu thiếu thì tạo khóa dự phòng ổn định.
            database_event_id = str(
                event_id or f"{session_id}:{sequence}"
            )

            for observation in observations:

                if not isinstance(observation, dict):
                    continue

                station = observation.get("station")

                if station not in self.buffers:
                    continue

                record = dict(observation)
                record["datetime"] = source_datetime

                # Lưu lịch sử quan trắc, kể cả khi PM2.5 bị thiếu.
                observation_rows.append({
                    "event_id": database_event_id,
                    "session_id": str(session_id),
                    "sequence": sequence,
                    "station": station,
                    "source_datetime": source_datetime,
                    "pm25": record.get("pm25"),
                    "pm10": record.get("pm10"),
                    "so2": record.get("so2"),
                    "no2": record.get("no2"),
                    "co": record.get("co"),
                    "o3": record.get("o3"),
                    "temperature": record.get("temperature"),
                    "pressure": record.get("pressure"),
                    "dew_point": record.get("dew_point"),
                    "rain": record.get("rain"),
                    "wind_direction": record.get("wind_direction"),
                    "wind_speed": record.get("wind_speed"),
                })

                # Không đưa bản ghi thiếu PM2.5 vào buffer dự báo.
                if record.get("pm25") is None:
                    continue

                buffer = self.buffers[station]

                # Bỏ qua bản ghi trùng hoặc cũ hơn trong buffer.
                if (
                        buffer
                        and source_datetime <= buffer[-1]["datetime"]
                ):
                    continue

                buffer.append(record)

                self.latest_observations[station] = record

                # Tạo dự báo khi trạm đủ điều kiện.
                if self.is_ready(station):
                    try:
                        forecast = self.predict_station(station)

                        self.latest_forecasts[station] = forecast
                        self.station_errors.pop(station, None)

                        logger.info(
                            "Forecast generated for %s: %.2f µg/m³",
                            station,
                            forecast["predicted_pm25"]
                        )

                        forecast_rows.append({
                            "station": forecast["station"],
                            "forecast_datetime": self._parse_datetime(
                                forecast["forecast_datetime"]
                            ),
                            "predicted_pm25": forecast["predicted_pm25"],
                            "forecast_horizon_hours": (
                                forecast["forecast_horizon_hours"]
                            ),
                            "model_name": forecast["model_name"],
                        })

                    except Exception as error:
                        self.latest_forecasts.pop(station, None)
                        self.station_errors[station] = str(error)

                        logger.exception(
                            "Forecast error for %s: %s",
                            station,
                            error
                        )

                else:
                    self.latest_forecasts.pop(station, None)

            # Lưu dữ liệu sau khi xử lý event.
            await self._persist_records(
                observation_rows,
                forecast_rows,
            )

            self.last_sequence = sequence
            self.last_event_id = event_id
            self.last_received_at = datetime.now(timezone.utc)
            self.last_error = None

    def is_ready(self, station):

        buffer = list(self.buffers[station])

        if len(buffer) < LOOKBACK_HOURS:
            return False

        recent = buffer[-LOOKBACK_HOURS:]

        times = [
            item["datetime"]
            for item in recent
        ]

        for index in range(1, len(times)):

            difference = times[index] - times[index - 1]

            if difference != timedelta(hours=1):
                logger.debug(
                    "%s: Du lieu khong lien tuc: %s -> %s, difference = %s",
                    station,
                    times[index - 1],
                    times[index],
                    difference
                )

                return False

        return True

    def predict_station(self, station):

        observations = list(self.buffers[station])

        features = self.feature_builder.build_features(
            observations,
            station
        )

        result = model_service.predict(
            features.iloc[0].to_dict()
        )

        latest_time = observations[-1]["datetime"]

        return {
            "station": station,
            "forecast_datetime": (
                latest_time + timedelta(hours=1)
            ).isoformat(),
            "predicted_pm25": result["predicted_pm25"],
            "forecast_horizon_hours": (
                result["forecast_horizon_hours"]
            ),
            "model_name": result["model_name"]
        }

    async def backfill_history(self):

        try:

            async with httpx.AsyncClient(
                timeout=HTTP_TIMEOUT_SECONDS
            ) as client:

                status_response = await client.get(
                    f"{SIMULATOR_HTTP_URL}/api/v1/live"
                )

                status_response.raise_for_status()

                status = status_response.json()

                current_session = status.get("session_id")
                current_sequence = status.get("current_sequence")

                if (
                    not current_session
                    or current_sequence is None
                ):
                    raise ValueError(
                        "Simulator khong tra ve session_id/current_sequence"
                    )

                session_changed = (
                    self.session_id != current_session
                )

                if session_changed:

                    async with self.lock:
                        self._reset_session(current_session)

                # Nap lai lich su neu moi ket noi,
                # doi session hoac mat qua nhieu su kien
                if (
                    session_changed
                    or self.last_sequence < 0
                    or current_sequence - self.last_sequence
                    > HISTORY_BUFFER_HOURS
                ):

                    after_sequence = max(
                        -1,
                        current_sequence - HISTORY_BUFFER_HOURS
                    )

                else:

                    after_sequence = self.last_sequence

                response = await client.get(
                    LIVE_HISTORY_URL,
                    params={
                        "after_sequence": after_sequence,
                        "limit": HISTORY_BUFFER_HOURS
                    }
                )

                response.raise_for_status()

                data = response.json()

                if data.get("session_id") != current_session:
                    raise ValueError(
                        "Session cua lich su khong khop voi Simulator"
                    )

                events = data.get("events", [])

                events.sort(
                    key=lambda item: item.get("sequence", 0)
                )

                for event in events:
                    await self.process_event(event)

                logger.info(
                    "History backfill completed: %s events, sequence %s -> %s",
                    len(events),
                    after_sequence,
                    self.last_sequence
                )

        except Exception as error:

            self.last_error = str(error)

            logger.exception(
                "History backfill failed: %s",
                error
            )

    async def run(self):

        reconnect_delay = RECONNECT_INITIAL_SECONDS

        await self.backfill_history()

        while True:

            try:

                logger.info(
                    "Connecting to simulator WebSocket..."
                )

                async with websockets.connect(
                        SIMULATOR_WS_URL,
                        ping_interval=20,
                        ping_timeout=20,
                        close_timeout=10
                ) as websocket:

                    self.connected = True
                    self.last_error = None

                    logger.info("WebSocket connected")

                    reconnect_delay = RECONNECT_INITIAL_SECONDS

                    # Bu lai du lieu truoc khi nhan tiep WebSocket
                    await self.backfill_history()

                    message_count = 0

                    async for message in websocket:

                        if isinstance(message, bytes):
                            message = message.decode("utf-8")

                        try:
                            event = json.loads(message)
                        except json.JSONDecodeError:
                            logger.warning(
                                "WebSocket received invalid JSON: %s",
                                message[:200]
                            )
                            continue

                        await self.process_event(event)

                        message_count += 1

                    # Neu luong WebSocket ket thuc binh thuong
                    # thi chu dong ket noi lai
                    raise ConnectionError(
                        "WebSocket stream closed by simulator. "
                        f"Received {message_count} messages."
                    )

            except asyncio.CancelledError:
                logger.info("Consumer task cancelled")
                raise

            except Exception as error:

                self.connected = False
                self.last_error = str(error)

                logger.exception(
                    "WebSocket connection error: %s",
                    error
                )

                logger.warning(
                    "Reconnecting in %s seconds...",
                    reconnect_delay
                )

                await asyncio.sleep(reconnect_delay)

                reconnect_delay = min(
                    reconnect_delay * 2,
                    RECONNECT_MAX_SECONDS
                )

            finally:

                self.connected = False

    def get_status(self):

        station_status = {}

        for station in STATIONS:

            count = len(self.buffers[station])

            latest_observation = self.latest_observations.get(station)

            station_status[station] = {
                "buffered_hours": count,
                "ready_for_forecast": self.is_ready(station),

                "latest_observation_datetime": (
                    latest_observation["datetime"].isoformat()
                    if latest_observation else None
                ),

                "latest_forecast": self.latest_forecasts.get(
                    station
                ),

                "forecast_error": self.station_errors.get(
                    station
                )
            }

        return {
            "connected": self.connected,
            "session_id": self.session_id,
            "last_sequence": self.last_sequence,
            "last_received_at": (
                self.last_received_at.isoformat()
                if self.last_received_at else None
            ),
                        "error": self.last_error,
            "database_error": self.database_error,
            "stations": station_status
        }


consumer = AirQualityConsumer()
