from sqlalchemy.orm import Session

from papercast.db.models import User
from papercast.services.auth import (
    consume_login_token,
    issue_feed_token,
    issue_login_token,
    token_hash,
)


def test_login_token_is_hashed_single_use(db: Session, settings) -> None:  # type: ignore[no-untyped-def]
    user = User(email="invited@example.com")
    db.add(user)
    db.commit()
    raw = issue_login_token(db, user, settings.secret_key)
    assert raw != token_hash(raw, settings.secret_key)
    assert consume_login_token(db, raw, settings.secret_key).id == user.id  # type: ignore[union-attr]
    assert consume_login_token(db, raw, settings.secret_key) is None


def test_feed_rotation_changes_hash(db: Session, settings) -> None:  # type: ignore[no-untyped-def]
    user = User(email="feed@example.com")
    first = issue_feed_token(user, settings.secret_key)
    previous = user.feed_token_hash
    second = issue_feed_token(user, settings.secret_key)
    assert first != second
    assert user.feed_token_hash != previous
