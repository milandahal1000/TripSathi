from alembic import context

from catalog import metadata
from database import database_engine

with database_engine(admin=True).connect() as connection:
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()
