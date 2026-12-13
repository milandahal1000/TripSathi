from fastapi import FastAPI, HTTPException, Path, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from catalog import destination_details, destinations
from database import database_engine

app = FastAPI(title="TripSathi")
engine = database_engine()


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


@app.get("/api/destinations")
def list_destinations() -> list[dict]:
    try:
        with engine.connect() as connection:
            rows = connection.execute(destinations.select().order_by(destinations.c.id))
            return [dict(row) for row in rows.mappings()]
    except SQLAlchemyError:
        raise HTTPException(503, "Catalog unavailable") from None


@app.get("/api/destinations/{destination_id}")
def get_destination(destination_id: str = Path(pattern=r"^D[0-9]{2}$")) -> dict:
    try:
        with engine.connect() as connection:
            destination = destination_details(connection, destination_id)
    except SQLAlchemyError:
        raise HTTPException(503, "Catalog unavailable") from None
    if destination is None:
        raise HTTPException(404, "Destination not found")
    return destination
