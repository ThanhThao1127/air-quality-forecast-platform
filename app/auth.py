
from urllib.parse import urlparse

from pwdlib import PasswordHash
from fastapi import Request
from sqlalchemy.orm import Session

from app.db_models import User, UserActivity
from datetime import timezone, timedelta

# Khởi tạo bộ mã hóa mật khẩu
password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    Mã hóa mật khẩu trước khi lưu vào database.
    """
    return password_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """
    Kiểm tra mật khẩu người dùng nhập có khớp
    với mật khẩu đã mã hóa trong database hay không.
    """
    try:
        return password_hasher.verify(password, hashed_password)
    except Exception:
        return False


def get_current_user(request: Request, db: Session):
    """
    Lấy người dùng hiện đang đăng nhập từ session.
    Trả về None nếu chưa đăng nhập hoặc tài khoản không còn hoạt động.
    """
    user_id = request.session.get("user_id")

    if not user_id:
        return None

    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        request.session.clear()
        return None

    user = db.query(User).filter(
        User.id == user_id,
        User.is_active == 1
    ).first()

    if user is None:
        request.session.clear()

    return user


def record_user_activity(
    db: Session,
    user_id: int,
    action: str,
    description: str = ""
):
    """
    Lưu hoạt động của một tài khoản vào bảng user_activity.
    """
    activity = UserActivity(
        user_id=user_id,
        action=action,
        description=description
    )

    db.add(activity)
    db.commit()


def is_safe_redirect_url(url: str | None) -> bool:
    """
    Chỉ cho phép chuyển hướng đến đường dẫn nội bộ,
    tránh chuyển người dùng đến website bên ngoài.
    """
    if not url:
        return False

    parsed = urlparse(url)

    return (
        not parsed.scheme
        and not parsed.netloc
        and url.startswith("/")
        and not url.startswith("//")
        and "\\" not in url
    )
def to_vietnam_time(value):
    if value is None:
        return None

    vietnam_tz = timezone(timedelta(hours=7))

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(vietnam_tz)