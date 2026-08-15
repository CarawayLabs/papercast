import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from papercast.db.models import LoginToken, User


def token_hash(token: str, secret_key: str) -> str:
    return hmac.new(secret_key.encode(), token.encode(), hashlib.sha256).hexdigest()


def issue_login_token(db: Session, user: User, secret_key: str) -> str:
    raw = secrets.token_urlsafe(32)
    db.add(
        LoginToken(
            user_id=user.id,
            token_hash=token_hash(raw, secret_key),
            expires_at=datetime.now(UTC) + timedelta(minutes=15),
        )
    )
    db.commit()
    return raw


def consume_login_token(db: Session, raw: str, secret_key: str) -> User | None:
    record = db.scalar(
        select(LoginToken).where(LoginToken.token_hash == token_hash(raw, secret_key))
    )
    now = datetime.now(UTC)
    if record is None or record.consumed_at is not None:
        return None
    expires = record.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)
    if expires <= now:
        return None
    record.consumed_at = now
    user = db.get(User, record.user_id)
    db.commit()
    return user if user and user.status == "active" else None


def issue_feed_token(user: User, secret_key: str) -> str:
    raw = secrets.token_urlsafe(32)
    user.feed_token_hash = token_hash(raw, secret_key)
    user.feed_token_version = (user.feed_token_version or 0) + 1
    user.feed_rotated_at = datetime.now(UTC)
    return raw
