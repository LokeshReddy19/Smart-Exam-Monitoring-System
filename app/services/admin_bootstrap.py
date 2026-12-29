from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.admin import Admin

MIN_ADMIN_PASSWORD_LENGTH = 16


def provision_admin(db: Session, username: str, password: str) -> None:
    normalized_username = username.strip()
    if not normalized_username:
        raise ValueError("ADMIN_USERNAME must not be empty.")
    if len(password) < MIN_ADMIN_PASSWORD_LENGTH:
        raise ValueError(
            f"ADMIN_PASSWORD must be at least {MIN_ADMIN_PASSWORD_LENGTH} characters."
        )

    admin = db.query(Admin).filter(Admin.username == normalized_username).first()
    if admin is None:
        db.add(
            Admin(
                username=normalized_username,
                password_hash=hash_password(password),
            )
        )
    elif not verify_password(password, admin.password_hash):
        admin.password_hash = hash_password(password)

    db.commit()
