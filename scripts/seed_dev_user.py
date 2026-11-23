"""Create (or reset) a verified dev user for local frontend testing."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.security import get_password_hash  # noqa: E402
from app.core.time import utcnow  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.schemas.user import UserCreate  # noqa: E402
from app.services.user_service import UserService  # noqa: E402

EMAIL = "dev@example.com"
USERNAME = "devuser"
PASSWORD = "DevPassw0rd!123"


async def main() -> None:
    db = SessionLocal()
    try:
        service = UserService()
        user = await service.get_user_by_email(db, EMAIL)
        if user is None:
            await service.create_user(
                db, UserCreate(email=EMAIL, username=USERNAME, password=PASSWORD)
            )
            user = await service.get_user_by_email(db, EMAIL)
        user.hashed_password = get_password_hash(PASSWORD)
        user.is_active = True
        user.email_verified_at = utcnow()
        db.commit()
        print(f"Ready: {USERNAME} / {EMAIL} / {PASSWORD}")
    finally:
        db.close()


asyncio.run(main())
