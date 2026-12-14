"""Authenticated catalog management. Role assignment remains a local operation."""

from datetime import date, datetime
from typing import Annotated, get_args
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)
from sqlalchemy import Connection, func, literal_column, select
from sqlalchemy.exc import SQLAlchemyError

from accounts import accounts, administrators, sessions
from auth import check_request, current, is_admin
from catalog import (
    activities,
    destinations,
    prices,
    stays_and_meals,
    transport,
    valid_source,
)
from trips import Interest

router = APIRouter(prefix="/api/auth/admin", dependencies=[Depends(check_request)])
EVIDENCE = (
    "Quote needed",
    "Official fare",
    "Official fee",
    "Published fee",
    "Operator tariff",
    "Operator listing",
    "Operator from price",
    "Property listed price",
    "Aggregator estimate",
    "Aggregator listing",
    "Aggregator from price",
    "Crowdsourced benchmark",
    "Planning allowance",
    "Planning estimate",
)


def admin_connection(request: Request):
    try:
        with request.app.state.engine.begin() as connection:
            user = current(connection, request, lock=request.method != "GET")
            if not user:
                raise HTTPException(401, "Sign in to access the admin panel.")
            if not is_admin(connection, user.id):
                raise HTTPException(403, "This account does not have admin access.")
            yield connection
    except SQLAlchemyError:
        raise HTTPException(503, "Admin data unavailable. Please try again.") from None


AdminDB = Annotated[Connection, Depends(admin_connection, scope="function")]


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    version: str = Field(pattern=r"^[0-9]{1,10}$")
    checked_on: date
    source_url: HttpUrl

    @field_validator("source_url", mode="before")
    @classmethod
    def check_link(cls, value):
        if not isinstance(value, str) or not valid_source(value):
            raise ValueError("Invalid source URL")
        return value

    @field_validator("checked_on")
    @classmethod
    def check_date(cls, value):
        if value > datetime.now(ZoneInfo("Asia/Kathmandu")).date():
            raise ValueError("Source date is in the future")
        return value


class DestinationEdit(Edit):
    description: str = Field(min_length=1, max_length=2000)
    access: str = Field(min_length=1, max_length=1000)
    tags: list[Interest] = Field(min_length=1, max_length=9)

    @field_validator("tags")
    @classmethod
    def distinct_tags(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("Repeated interest")
        return value


Amount = Annotated[int, Field(strict=True, ge=0, le=10_000_000)]


class PriceEdit(Edit):
    low: Amount | None
    high: Amount | None
    evidence: str
    notes: str = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def price_range(self):
        if self.evidence not in EVIDENCE or (self.low is None) != (
            self.evidence == "Quote needed"
        ):
            raise ValueError("Incorrect price evidence")
        if self.high is not None and (self.low is None or self.high < self.low):
            raise ValueError("Incorrect price range")
        return self


def version(table):
    # PostgreSQL changes xmin on every row update. Reject stale forms atomically.
    return literal_column(f"{table.name}.xmin::text")


@router.get("/catalog")
def catalog(db: AdminDB):
    places = (
        db.execute(
            select(destinations, version(destinations).label("version")).order_by(
                destinations.c.id
            )
        )
        .mappings()
        .all()
    )
    tariffs = (
        db.execute(
            select(
                prices,
                version(prices).label("version"),
                func.coalesce(
                    activities.c.name, transport.c.route, stays_and_meals.c.name
                ).label("name"),
                transport.c.mode,
                stays_and_meals.c.kind,
            )
            .select_from(prices)
            .outerjoin(activities)
            .outerjoin(transport)
            .outerjoin(stays_and_meals)
            .order_by(prices.c.destination_id, prices.c.id)
        )
        .mappings()
        .all()
    )
    return {
        "destinations": places,
        "prices": tariffs,
        "evidence": EVIDENCE,
        "interests": get_args(Interest),
        "users": db.scalar(select(func.count()).select_from(accounts)),
    }


def save(db, table, ref, data):
    fields = data.model_dump(exclude={"version"})
    fields["source_url"] = str(data.source_url)
    changed = db.execute(
        table.update()
        .where(table.c.id == ref, version(table) == data.version)
        .values(**fields)
        .returning(table.c.id)
    ).first()
    if not changed:
        raise HTTPException(
            409,
            "This record changed. Close the editor and refresh before editing again.",
        )
    return {"saved": ref}


@router.post("/destinations/{ref}")
def update_destination(
    ref: Annotated[str, Path(pattern=r"^D[0-9]{2}$")],
    data: DestinationEdit,
    db: AdminDB,
):
    return save(db, destinations, ref, data)


@router.post("/prices/{ref}")
def update_price(
    ref: Annotated[str, Path(pattern=r"^[ATHM][0-9]{2}$")], data: PriceEdit, db: AdminDB
):
    return save(db, prices, ref, data)


class UserSearch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(default="", max_length=254)
    offset: int = Field(default=0, ge=0, le=1_000_000)


@router.post("/users")
def users(search: UserSearch, db: AdminDB):
    # Search in the body so names and emails stay out of access logs.
    query = search.query.strip()
    matches = accounts.c.name.icontains(
        query, autoescape=True
    ) | accounts.c.email.icontains(query, autoescape=True)
    active = (
        select(func.count())
        .select_from(sessions)
        .where(
            sessions.c.account_id == accounts.c.id, sessions.c.expires_at > func.now()
        )
        .scalar_subquery()
    )
    rows = (
        db.execute(
            select(
                accounts.c.id,
                accounts.c.name,
                accounts.c.email,
                accounts.c.created_at,
                administrators.c.account_id.is_not(None).label("is_admin"),
                active.label("active_sessions"),
            )
            .select_from(accounts)
            .outerjoin(administrators)
            .where(matches)
            .order_by(accounts.c.created_at.desc(), accounts.c.id)
            .limit(20)
            .offset(search.offset)
        )
        .mappings()
        .all()
    )
    total = db.scalar(select(func.count()).select_from(accounts).where(matches))
    return {"users": rows, "total": total}


@router.post("/users/{account_id}/sign-out")
def sign_out(account_id: UUID, db: AdminDB):
    if not db.scalar(
        select(accounts.c.id).where(accounts.c.id == account_id).with_for_update()
    ):
        raise HTTPException(404, "This account no longer exists.")
    if is_admin(db, account_id):
        raise HTTPException(403, "Only traveler sessions can be revoked here.")
    db.execute(sessions.delete().where(sessions.c.account_id == account_id))
    return {"signed_out": True}
