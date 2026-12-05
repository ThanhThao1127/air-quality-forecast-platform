
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

from app.consumer import consumer
from dashboard.app import router as dashboard_router


# Cấu hình ghi nhật ký hoạt động của ứng dụng
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)

logger = logging.getLogger(__name__)


# Khởi động và dừng hệ thống nhận dữ liệu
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


# Khởi tạo ứng dụng FastAPI
app = FastAPI(
    title="Air Quality Forecast Platform",
    description="Real-time PM2.5 forecasting for 12 Beijing stations",
    version="1.0.0",
    lifespan=lifespan
)


# Xác định đường dẫn đến thư mục giao diện
BASE_DIR = Path(__file__).resolve().parent.parent

# Kết nối các tệp CSS, JavaScript và tài nguyên giao diện
app.mount(
    "/dashboard/static",
    StaticFiles(directory=str(BASE_DIR / "dashboard" / "static")),
    name="dashboard-static"
)

# Kết nối các trang giao diện của hệ thống
app.include_router(dashboard_router)


# Trang chủ: chuyển thẳng đến giao diện Dashboard
@app.get("/")
async def root():
    return RedirectResponse(
        url="/dashboard",
        status_code=303
    )


# Kiểm tra trạng thái kết nối của hệ thống
@app.get("/health")
async def health():
    return {
        "status": "ok",
        "consumer_connected": consumer.connected
    }


# Lấy trạng thái hoạt động và dữ liệu của các trạm
@app.get("/api/status")
async def get_status():
    return consumer.get_status()


# Lấy kết quả dự báo PM2.5 mới nhất
@app.get("/api/forecasts")
async def get_forecasts():
    return {
        "forecasts": consumer.latest_forecasts
    }


# Lấy dữ liệu quan trắc mới nhất
@app.get("/api/observations")
async def get_observations():
    return {
        "observations": consumer.latest_observations
    }
