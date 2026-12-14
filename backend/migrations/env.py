from alembic import context

from accounts import metadata as account_metadata
from catalog import metadata
from database import database_engine

with database_engine(admin=True).connect() as connection:
    context.configure(
        connection=connection, target_metadata=[metadata, account_metadata]
    )
    with context.begin_transaction():
        context.run_migrations()
