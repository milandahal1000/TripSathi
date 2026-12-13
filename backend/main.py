import os

from fastapi import FastAPI, Response
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

app = FastAPI(title="TripSathi")
engine = create_engine(
    URL.create(
        "postgresql+psycopg",
        username="tripsathi",
        password=os.environ["APP_DB_PASSWORD"],
        host="127.0.0.1",
        port=55432,
        database="tripsathi",
    ),
    connect_args={"connect_timeout": 3},
    pool_pre_ping=True,
)


@app.get("/api/health")
def health(response: Response) -> dict[str, str]:
    response.headers["Cache-Control"] = "no-store"
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        response.status_code = 503
        return {"api": "ok", "database": "unavailable"}
    return {"api": "ok", "database": "ok"}
