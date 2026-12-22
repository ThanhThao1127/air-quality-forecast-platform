import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.consumer import consumer
from dashboard.app import router as dashboard_router
from sso_guard import verify_da3

# Đọc biến môi trường từ file .env
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
)

logger = logging.getLogger(__name__)

# Khóa bí mật dùng để ký session cookie
SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")

if not SESSION_SECRET_KEY:
    raise RuntimeError("Chưa cấu hình SESSION_SECRET_KEY trong file .env")

SSO_BASE_URL = os.getenv("SSO_BASE_URL", "http://127.0.0.1:8010").rstrip("/")


async def _fetch_sso_user(token: str) -> dict | None:
    token = (token or "").strip()
    if not token:
        return None

    for path in ("/api/auth/me", "/auth/me", "/api/me"):
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                res = await client.get(
                    f"{SSO_BASE_URL}{path}",
                    headers={"Authorization": f"Bearer {token}"},
                )
            if res.status_code == 200:
                payload = res.json()
                if isinstance(payload, dict) and isinstance(payload.get("user"), dict):
                    return payload["user"]
                if isinstance(payload, dict):
                    return payload
        except Exception as exc:
            logger.warning("SSO verify error (%s): %s", path, exc)

    return None


def _write_sso_session(request: Request, sso_user: dict, token: str | None = None) -> dict:
    uid = sso_user.get("user_id") or sso_user.get("id")
    username = (
        sso_user.get("username")
        or sso_user.get("display_name")
        or sso_user.get("full_name")
    )
    role = sso_user.get("role", "user")

    request.session.clear()
    if uid is not None:
        request.session["user_id"] = uid
    if username:
        request.session["username"] = username
    request.session["role"] = role
    if token:
        request.session["sso_token"] = token

    return {
        "user_id": uid,
        "username": username,
        "role": role,
    }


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
    lifespan=lifespan,
)

# Middleware quản lý phiên đăng nhập
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    session_cookie="airsense_session",
    max_age=60 * 60 * 24 * 7,
    same_site="lax",
    https_only=os.getenv("APP_ENV", "development").lower() == "production",
)

# Thư mục giao diện tĩnh (đặt main.py ở thư mục gốc dự án da3)
BASE_DIR = Path(__file__).resolve().parent.parent

app.mount(
    "/dashboard/static",
    StaticFiles(
        directory=str(BASE_DIR / "dashboard" / "static")
    ),
    name="dashboard-static",
)

# Đăng ký các trang giao diện
app.include_router(dashboard_router)


@app.get("/")
async def root(sso_token: str | None = None):
    target = "/dashboard"
    if sso_token:
        target = f"/dashboard?sso_token={sso_token}"
    return RedirectResponse(url=target, status_code=303)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "consumer_connected": consumer.connected,
    }


@app.get("/api/status")
async def get_status():
    return consumer.get_status()


@app.get("/api/forecasts")
async def get_forecasts():
    return {
        "forecasts": consumer.latest_forecasts,
    }


@app.get("/api/observations")
async def get_observations():
    return {
        "observations": consumer.latest_observations,
    }


@app.get("/api/auth/session")
async def get_session_status(request: Request):
    user_id = request.session.get("user_id")
    username = request.session.get("username")
    is_guest = user_id is None
    return {
        "authenticated": not is_guest,
        "guest_mode": is_guest,
        "user_id": user_id,
        "username": username or "Khách",
        "role": request.session.get("role", "guest" if is_guest else "user"),
    }


@app.get("/api/auth/sso-callback")
async def sso_callback(request: Request, sso_token: str | None = None):
    sso_user = await _fetch_sso_user(sso_token or "")
    if not sso_user:
        return JSONResponse(
            status_code=401,
            content={"ok": False, "detail": "Token SSO không hợp lệ hoặc đã hết hạn"},
        )

    session_info = _write_sso_session(request, sso_user, token=sso_token)
    return {"ok": True, **session_info}


@app.post("/api/auth/sso-session")
async def create_sso_session(
    request: Request,
    sso_user: dict = Depends(verify_da3),
):
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.removeprefix("Bearer ").strip() if auth_header.startswith("Bearer ") else None
    session_info = _write_sso_session(request, sso_user, token=token)

    return {
        "ok": True,
        **session_info,
    }


@app.post("/api/auth/logout")
async def logout_api(request: Request):
    request.session.clear()
    return {"ok": True, "message": "Đã đăng xuất"}


@app.get("/logout")
async def logout_redirect(request: Request):
    request.session.clear()
    return RedirectResponse(url="/dashboard", status_code=303)