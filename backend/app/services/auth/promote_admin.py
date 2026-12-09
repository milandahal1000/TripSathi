"""Promote an existing account from the trusted application shell."""

import argparse
import re

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import User


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "account_identifier", help="email or E.164 phone number of an existing account"
    )
    args = parser.parse_args()
    identifier = args.account_identifier.strip()
    if "@" in identifier:
        identifier = identifier.lower()
        lookup = User.email == identifier
    elif re.fullmatch(r"\+[1-9][0-9]{7,14}", identifier, flags=re.ASCII):
        lookup = User.phone_number == identifier
    else:
        parser.error("provide a valid email or E.164 phone number")

    with SessionLocal.begin() as session:
        user = session.scalar(select(User).where(lookup))
        if user is None:
            parser.error("no account exists for that identifier; register it first")
        if not user.is_active:
            parser.error("inactive accounts cannot be promoted")
        user.role = "admin"
    print("Administrator access granted.")


if __name__ == "__main__":
    main()
