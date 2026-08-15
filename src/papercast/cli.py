import argparse

from sqlalchemy import select

from papercast.config import get_settings
from papercast.db.base import SessionLocal
from papercast.db.models import User
from papercast.services.auth import issue_feed_token


def bootstrap_admin(email: str | None) -> None:
    settings = get_settings()
    normalized = (email or settings.bootstrap_admin_email or "").strip().lower()
    if not normalized:
        raise SystemExit("Set PAPERCAST_BOOTSTRAP_ADMIN_EMAIL or pass --email")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == normalized))
        if user is None:
            user = User(email=normalized, is_admin=True)
            db.add(user)
            db.flush()
            feed_token = issue_feed_token(user, settings.secret_key)
            print(f"Created administrator. Save this feed token securely: {feed_token}")
        else:
            user.is_admin = True
            user.status = "active"
            print("Administrator already exists; account was activated.")
        db.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    bootstrap = sub.add_parser("bootstrap-admin")
    bootstrap.add_argument("--email")
    args = parser.parse_args()
    if args.command == "bootstrap-admin":
        bootstrap_admin(args.email)


if __name__ == "__main__":
    main()
