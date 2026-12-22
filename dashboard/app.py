from pathlib import Path
import sys

from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.db_models import User, UserActivity
from app.auth import (
    hash_password,
    verify_password,
    get_current_user,
    record_user_activity,
    is_safe_redirect_url,
    to_vietnam_time,
)

# Đưa thư mục gốc của da3 vào sys.path để import sso_guard.py
# (Nếu file này nằm ở app/routers/..., parents[2] là thư mục gốc dự án da3)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sso_guard import verify_da3


BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter()


def get_display_username(request: Request, user=None) -> str:
    session_username = (request.session.get("username") or "").strip()
    if session_username:
        return session_username
    if user is not None and getattr(user, "username", None):
        return user.username
    return ""


def render_page(
    request: Request,
    page: str,
    active_page: str,
    current_user=None,
    **extra_context
):
    guest_mode = extra_context.pop("guest_mode", current_user is None)
    context = {
        "request": request,
        "active_page": active_page,
        "current_user": current_user,
        "guest_mode": guest_mode,
        "display_username": get_display_username(request, current_user),
    }
    context.update(extra_context)

    return templates.TemplateResponse(
        request=request,
        name=page,
        context=context
    )


def require_login(request: Request, db: Session):
    user = get_current_user(request, db)

    if user is None:
        next_url = request.url.path

        return None, RedirectResponse(
            url=f"/login?next={next_url}",
            status_code=303
        )

    return user, None


def record_page_view(db: Session, user: User, page_name: str):
    if user is None:
        return
    try:
        record_user_activity(
            db=db,
            user_id=user.id,
            action="VIEW_PAGE",
            description=f"Truy cập trang {page_name}"
        )
    except Exception as exc:
        db.rollback()
        print("Lỗi ghi log hoạt động da3:", exc)


# =========================================================
# VÍ DỤ GẮN VERIFY_DA3 VÀO ROUTE DỰ ĐOÁN CỦA DA3
# (Chuyển sang route dự đoán thực tế của bạn nếu đặt ở file khác)
# =========================================================

@router.post("/api/predict")
async def api_predict_with_sso(
    payload: dict,
    sso_user: dict = Depends(verify_da3),
    db: Session = Depends(get_db),
):
    sso_user_id = sso_user.get("user_id")
    username = sso_user.get("username")

    prediction_result = {
        "received_features": payload,
        "status": "ok",
    }

    db_saved = False
    try:
        record_user_activity(
            db=db,
            user_id=sso_user_id,
            action="PREDICT_AIR_QUALITY",
            description=f"Dự đoán chất lượng không khí bởi {username}"
        )
        db_saved = True
    except Exception as exc:
        db.rollback()
        print("Lỗi lưu lịch sử dự đoán da3:", exc)

    return {
        "success": True,
        "user_id": sso_user_id,
        "username": username,
        "prediction": prediction_result,
        "db_saved": db_saved,
    }


# =========================================================
# ĐĂNG KÝ
# =========================================================

@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    if request.session.get("user_id"):
        return RedirectResponse("/dashboard", status_code=303)

    return render_page(
        request,
        "register.html",
        "register",
        error=None
    )


@router.post("/register", response_class=HTMLResponse)
async def register(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)
):
    username = username.strip()
    email = email.strip().lower()

    if len(username) < 3 or len(username) > 50:
        return render_page(
            request, "register.html", "register",
            error="Tên đăng nhập phải có từ 3 đến 50 ký tự.",
            username=username,
            email=email
        )

    if len(password) < 8 or len(password) > 128:
        return render_page(
            request, "register.html", "register",
            error="Mật khẩu phải có từ 8 đến 128 ký tự.",
            username=username,
            email=email
        )

    if password != confirm_password:
        return render_page(
            request, "register.html", "register",
            error="Mật khẩu xác nhận không khớp.",
            username=username,
            email=email
        )

    existing_user = db.query(User).filter(
        (User.username == username) |
        (User.email == email)
    ).first()

    if existing_user:
        return render_page(
            request, "register.html", "register",
            error="Tên đăng nhập hoặc email đã được sử dụng.",
            username=username,
            email=email
        )

    user = User(
        username=username,
        email=email,
        hashed_password=hash_password(password),
        is_active=1
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

        record_user_activity(
            db,
            user.id,
            "REGISTER",
            "Tạo tài khoản AirSense"
        )

    except IntegrityError:
        db.rollback()

        return render_page(
            request, "register.html", "register",
            error="Tên đăng nhập hoặc email đã tồn tại.",
            username=username,
            email=email
        )

    return RedirectResponse(
        url="/login?registered=1",
        status_code=303
    )


# =========================================================
# ĐĂNG NHẬP
# =========================================================

@router.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request,
    registered: int = 0,
    next: str = "/dashboard"
):
    if request.session.get("user_id"):
        return RedirectResponse("/dashboard", status_code=303)

    if not is_safe_redirect_url(next):
        next = "/dashboard"

    return render_page(
        request,
        "login.html",
        "login",
        error=None,
        success="Đăng ký tài khoản thành công. Hãy đăng nhập."
        if registered else None,
        next_url=next
    )


@router.post("/login", response_class=HTMLResponse)
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    next: str = Form("/dashboard"),
    db: Session = Depends(get_db)
):
    email = email.strip().lower()

    user = db.query(User).filter(
        User.email == email,
        User.is_active == 1
    ).first()

    if user is None or not verify_password(
        password,
        user.hashed_password
    ):
        return render_page(
            request,
            "login.html",
            "login",
            error="Email hoặc mật khẩu không chính xác.",
            success=None,
            next_url=next if is_safe_redirect_url(next) else "/dashboard",
            email=email
        )

    request.session.clear()
    request.session["user_id"] = user.id
    request.session["username"] = user.username

    record_user_activity(
        db,
        user.id,
        "LOGIN",
        "Đăng nhập vào hệ thống AirSense"
    )

    destination = next if is_safe_redirect_url(next) else "/dashboard"

    return RedirectResponse(
        url=destination,
        status_code=303
    )


# =========================================================
# ĐĂNG XUẤT
# =========================================================

@router.post("/logout")
async def logout(
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)

    if user:
        record_user_activity(
            db,
            user.id,
            "LOGOUT",
            "Đăng xuất khỏi hệ thống AirSense"
        )

    request.session.clear()

    return RedirectResponse(
        url="/login",
        status_code=303
    )


# =========================================================
# TRANG LỊCH SỬ HOẠT ĐỘNG TÀI KHOẢN
# =========================================================

@router.get("/account/activity", response_class=HTMLResponse)
async def account_activity(
    request: Request,
    db: Session = Depends(get_db)
):
    user, redirect = require_login(request, db)

    if redirect:
        return redirect

    record_page_view(db, user, "Lịch sử tài khoản")

    activities = db.query(UserActivity).filter(
        UserActivity.user_id == user.id
    ).order_by(UserActivity.created_at.desc()).limit(100).all()

    for activity in activities:
        activity.vietnam_time = to_vietnam_time(activity.created_at)

    return render_page(
        request,
        "account_activity.html",
        "account_activity",
        current_user=user,
        guest_mode=False,
        activities=activities
    )


# =========================================================
# CÁC TRANG AIRSENSE (HỖ TRỢ CHẾ ĐỘ KHÁCH)
# =========================================================

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    record_page_view(db, user, "Tổng quan")

    return render_page(
        request, "dashboard.html", "dashboard",
        current_user=user,
        guest_mode=user is None
    )


@router.get("/stations", response_class=HTMLResponse)
async def stations(
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    record_page_view(db, user, "Trạm quan trắc")

    return render_page(
        request, "stations.html", "stations",
        current_user=user,
        guest_mode=user is None
    )


@router.get("/forecast", response_class=HTMLResponse)
async def forecast(
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    record_page_view(db, user, "Dự báo PM2.5")

    return render_page(
        request, "forecast.html", "forecast",
        current_user=user,
        guest_mode=user is None
    )


@router.get("/models", response_class=HTMLResponse)
async def models(
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    record_page_view(db, user, "Hiệu suất mô hình")

    return render_page(
        request, "models.html", "models",
        current_user=user,
        guest_mode=user is None
    )


@router.get("/activity", response_class=HTMLResponse)
async def activity(
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    record_page_view(db, user, "Hoạt động trực tiếp")

    return render_page(
        request, "activity.html", "activity",
        current_user=user,
        guest_mode=user is None
    )


# =========================================================
# GIỚI THIỆU DỰ ÁN
# =========================================================

@router.get("/about", response_class=HTMLResponse)
async def about(
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)

    return render_page(
        request,
        "about.html",
        "about",
        current_user=user,
        guest_mode=user is None
    )