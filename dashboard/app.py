
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates


BASE_DIR = Path(__file__).resolve().parent

templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)

router = APIRouter()


# Hiển thị trang giao diện tương ứng
def render_page(request: Request, page: str, active_page: str):
    return templates.TemplateResponse(
        request=request,
        name=page,
        context={
            "request": request,
            "active_page": active_page
        }
    )


# Trang tổng quan
@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return render_page(request, "dashboard.html", "dashboard")


# Danh sách các trạm quan trắc
@router.get("/stations", response_class=HTMLResponse)
async def stations(request: Request):
    return render_page(request, "stations.html", "stations")


# Trang dự báo PM2.5
@router.get("/forecast", response_class=HTMLResponse)
async def forecast(request: Request):
    return render_page(request, "forecast.html", "forecast")


# Trang đánh giá mô hình
@router.get("/models", response_class=HTMLResponse)
async def models(request: Request):
    return render_page(request, "models.html", "models")


# Trang theo dõi hoạt động hệ thống
@router.get("/activity", response_class=HTMLResponse)
async def activity(request: Request):
    return render_page(request, "activity.html", "activity")


# Thông tin về dự án
@router.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    return render_page(request, "about.html", "about")
