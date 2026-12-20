import os

from sqlalchemy import URL, create_engine, make_url


def database_engine(*, admin=False):
    if os.getenv("DATABASE_URL") or os.getenv("MIGRATION_DATABASE_URL"):
        key = "MIGRATION_DATABASE_URL" if admin else "DATABASE_URL"
        url = make_url(os.environ[key]).set(drivername="postgresql+psycopg")
        return create_engine(
            url,
            connect_args={"connect_timeout": 10, "prepare_threshold": None},
            pool_pre_ping=True,
            hide_parameters=True,
        )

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
