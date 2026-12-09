"""Promote an existing account from the trusted application shell."""

import argparse

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import User


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email", help="email of an existing account")
    args = parser.parse_args()
    email = args.email.strip().lower()
    if "@" not in email:
        parser.error("provide a valid account email")

    with SessionLocal.begin() as session:
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            parser.error("no account exists for that email; register it first")
        if not user.is_active:
            parser.error("inactive accounts cannot be promoted")
        user.role = "admin"
    print("Administrator access granted.")


if __name__ == "__main__":
    main()
