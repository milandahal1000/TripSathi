"""Grant or remove administrator access for an existing account from a local terminal."""

import argparse

from sqlalchemy import select

from accounts import accounts, administrators, sessions
from auth import normalize_email
from database import database_engine


def set_role(connection, email, grant):
    account_id = connection.scalar(
        select(accounts.c.id)
        .where(accounts.c.email == normalize_email(email))
        .with_for_update()
    )
    if not account_id:
        raise ValueError("No account with that email. Register first.")
    member = administrators.c.account_id == account_id
    if (
        bool(connection.scalar(select(administrators.c.account_id).where(member)))
        == grant
    ):
        return False
    if grant:
        connection.execute(administrators.insert().values(account_id=account_id))
    else:
        connection.execute(administrators.delete().where(member))
    # Sessions created before elevation must never inherit admin access.
    connection.execute(sessions.delete().where(sessions.c.account_id == account_id))
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["grant", "revoke"])
    parser.add_argument("email")
    args = parser.parse_args()
    try:
        with database_engine(admin=True).begin() as db:
            changed = set_role(db, args.email, args.action == "grant")
    except ValueError as exc:
        parser.error(str(exc))
    print(
        "Role updated. Sign in again."
        if changed
        else "Role already set. Nothing changed."
    )
