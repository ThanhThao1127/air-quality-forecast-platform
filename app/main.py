
import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

from app.consumer import consumer
from dashboard.app import router as dashboard_router


# Đọc biến môi trường từ file .env
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)

logger = logging.getLogger(__name__)


# Khóa bí mật dùng để ký session cookie
SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")

if not SESSION_SECRET_KEY:
    raise RuntimeError(
        "Chưa cấu hình SESSION_SECRET_KEY trong file .env"
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Air Quality Forecast Platform...")

    consumer_task = asyncio.create_task(consumer.run())
    app.state.consumer_task = consumer_task

    try:
        yield
    finally:
        logger.info("Stopping Air Quality Consumer...")

        consumer_task.cancel()

        try:
            await consumer_task
        except asyncio.CancelledError:
            logger.info("Consumer stopped")

        logger.info("Application stopped")


app = FastAPI(
    title="Air Quality Forecast Platform",
    description="Real-time PM2.5 forecasting for 12 Beijing stations",
    version="1.0.0",
    lifespan=lifespan
)


# Middleware quản lý phiên đăng nhập
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    session_cookie="airsense_session",
    max_age=60 * 60 * 24 * 7,
    same_site="lax",
    https_only=os.getenv("APP_ENV", "development").lower() == "production"
)


# Thư mục giao diện tĩnh
BASE_DIR = Path(__file__).resolve().parent.parent

app.mount(
    "/dashboard/static",
    StaticFiles(
        directory=str(BASE_DIR / "dashboard" / "static")
    ),
    name="dashboard-static"
)


# Đăng ký các trang giao diện
app.include_router(dashboard_router)


@app.get("/")
async def root():
    return RedirectResponse(
        url="/dashboard",
        status_code=303
    )


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "consumer_connected": consumer.connected
    }


@app.get("/api/status")
async def get_status():
    return consumer.get_status()


@app.get("/api/forecasts")
async def get_forecasts():
    return {
        "forecasts": consumer.latest_forecasts
    }


@app.get("/api/observations")
async def get_observations():
    return {
        "observations": consumer.latest_observations
    }
