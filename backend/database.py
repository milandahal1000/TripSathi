import os

from sqlalchemy import URL, create_engine


def database_engine(*, admin=False):
    return create_engine(
        URL.create(
            "postgresql+psycopg",
            username="postgres" if admin else "tripsathi",
            password=os.environ["POSTGRES_PASSWORD" if admin else "APP_DB_PASSWORD"],
            host="127.0.0.1",
            port=55432,
            database=os.environ.get("TRIPSATHI_DB_NAME", "tripsathi"),
        ),
        connect_args={"connect_timeout": 3},
        pool_pre_ping=True,
        hide_parameters=True,
    )
