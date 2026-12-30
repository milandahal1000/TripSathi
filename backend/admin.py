"""Authenticated catalog management. Role assignment remains a local operation."""

from datetime import date, datetime
from typing import Annotated, Literal, get_args
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Path, Request, Response
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)
from sqlalchemy import Connection, func, literal_column, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from accounts import accounts, administrators, sessions
from auth import check_request, current, is_admin
from catalog import (
    DESTINATION_ID,
    PUBLIC_FIELDS,
    activities,
    destinations,
    planning_rate,
    prices,
    simulated_rates,
    stays_and_meals,
    transport,
    valid_source,
)
from covers import MAX_ENCODED, process_cover
from trips import Interest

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
    except IntegrityError as error:
        if error.orig.diag.constraint_name in {
            "destination_name_ci",
            "destinations_name_key",
        }:
            raise HTTPException(
                409,
                "That destination already exists. Check drafts and archived places too.",
            ) from None
        raise HTTPException(409, "Check the changes and try again.") from None
    except SQLAlchemyError:
        raise HTTPException(503, "Admin data unavailable. Please try again.") from None


# Protect the entire router, including routes that don't take a DB argument.
# FastAPI shares the checked connection with handlers during this request.
require_admin = Depends(admin_connection, scope="function")
router = APIRouter(
    prefix="/api/auth/admin", dependencies=[Depends(check_request), require_admin]
)
AdminDB = Annotated[Connection, require_admin]


class Versioned(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    version: str = Field(pattern=r"^[0-9]{1,10}$")


class Sourced(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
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


class DestinationWrite(Sourced):
    name: str = Field(min_length=1, max_length=120)
    district: str = Field(min_length=1, max_length=100)
    hub: str = Field(min_length=1, max_length=100)
    cover: str | None = Field(default=None, min_length=1, max_length=MAX_ENCODED)
    publish: bool = Field(default=False, strict=True)
    description: str = Field(min_length=1, max_length=2000)
    access: str = Field(min_length=1, max_length=1000)
    tags: list[Interest] = Field(min_length=1, max_length=9)

    @field_validator("tags")
    @classmethod
    def distinct_tags(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("Repeated interest")
        return value


class DestinationEdit(DestinationWrite, Versioned):
    pass


DestinationRef = Annotated[str, Path(pattern=DESTINATION_ID)]
Amount = Annotated[int, Field(strict=True, ge=0, le=10_000_000)]


Capacity = Annotated[int, Field(strict=True, ge=1, le=20)]


class Assumption(BaseModel):
    model_config = ConfigDict(extra="forbid")
    low: Amount
    high: Amount
    capacity: Capacity | None
    confirmed_capacity: Capacity | None

    @model_validator(mode="after")
    def check_values(self):
        if self.low > self.high or (self.confirmed_capacity and not self.capacity):
            raise ValueError("Check the simulated range and capacity.")
        return self


class PriceEdit(Sourced, Versioned):
    assumption: Assumption | None = None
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


# Transport schedules refer to the original hub by name.
HAS_TRANSPORT = (
    select(transport.c.id)
    .join(prices, transport.c.id == prices.c.id)
    .where(prices.c.destination_id == destinations.c.id)
    .exists()
)


@router.get("/catalog")
def catalog(db: AdminDB):
    places = (
        db.execute(
            select(
                *PUBLIC_FIELDS,
                destinations.c.status,
                HAS_TRANSPORT.label("hub_locked"),
                version(destinations).label("version"),
            ).order_by(func.length(destinations.c.id), destinations.c.id)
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
    assumptions = {
        row.id: dict(row) for row in db.execute(select(simulated_rates)).mappings()
    }
    rates = []
    for tariff in tariffs:
        fallback = assumptions.get(tariff.id)
        rate = planning_rate(dict(tariff), fallback)
        if fallback:
            rate["assumption"] = {k: v for k, v in fallback.items() if k != "id"}
        rates.append(rate)
    return {
        "destinations": places,
        "prices": rates,
        "evidence": EVIDENCE,
        "interests": get_args(Interest),
        "users": db.scalar(select(func.count()).select_from(accounts)),
    }


def save(db, table, ref, version_id, fields):
    changed = db.execute(
        table.update()
        .where(table.c.id == ref, version(table) == version_id)
        .values(**fields)
        .returning(table.c.id)
    ).first()
    if not changed:
        raise HTTPException(
            409,
            "This record changed. Close the editor and refresh before editing again.",
        )
    return {"saved": ref}


def destination_fields(data):
    fields = data.model_dump(exclude={"version", "cover", "publish"})
    fields["source_url"] = str(data.source_url)
    # An omitted photo keeps the existing upload. Explicit null resets it.
    if "cover" in data.model_fields_set:
        fields["cover"] = process_cover(data.cover) if data.cover else None
    if data.publish:
        fields["status"] = "published"
    return fields


@router.post("/destinations", status_code=201)
def create_destination(data: DestinationWrite, db: AdminDB):
    statement = destinations.insert().values(**destination_fields(data))
    return {"saved": db.scalar(statement.returning(destinations.c.id))}


@router.post("/destinations/{ref}")
def update_destination(ref: DestinationRef, data: DestinationEdit, db: AdminDB):
    current = db.execute(
        select(
            destinations.c.hub, destinations.c.status, HAS_TRANSPORT.label("locked")
        ).where(destinations.c.id == ref)
    ).one_or_none()
    if not current:
        raise HTTPException(404, "Destination not found.")
    if current.status == "archived":
        raise HTTPException(409, "Restore this destination before editing it.")
    if current.locked and data.hub != current.hub:
        raise HTTPException(409, "The planning hub is linked to existing transport.")
    return save(db, destinations, ref, data.version, destination_fields(data))


@router.post("/destinations/{ref}/{action}")
def change_status(
    ref: DestinationRef,
    action: Literal["archive", "restore", "publish"],
    data: Versioned,
    db: AdminDB,
):
    current = db.scalar(select(destinations.c.status).where(destinations.c.id == ref))
    if not current:
        raise HTTPException(404, "Destination not found.")
    transitions = {
        ("draft", "publish"): "published",
        ("published", "archive"): "archived",
        ("draft", "archive"): "archived",
        ("archived", "restore"): "draft",
    }
    status = transitions.get((current, action))
    if not status:
        raise HTTPException(
            409, "Refresh the catalog to check this destination’s status."
        )
    return save(db, destinations, ref, data.version, {"status": status})


@router.get("/destinations/{ref}/cover")
def admin_cover(ref: DestinationRef, db: AdminDB):
    image = db.scalar(select(destinations.c.cover).where(destinations.c.id == ref))
    if not image:
        raise HTTPException(404, "Cover not found")
    return Response(
        image, media_type="image/jpeg", headers={"Cache-Control": "no-store"}
    )


@router.post("/prices/{ref}")
def update_price(
    ref: Annotated[str, Path(pattern=r"^[ATHM][0-9]{2}$")], data: PriceEdit, db: AdminDB
):
    fields = data.model_dump(exclude={"version", "assumption"})
    fields["source_url"] = str(data.source_url)
    if data.assumption and ref in {"A24", "A29"} and data.low is not None:
        fields["charge_unit"] = "Person / visit"
    # Editing either part always versions the parent price. Stale edits and
    # invalid capacity changes roll back both updates together.
    result = save(db, prices, ref, data.version, fields)
    if data.assumption:
        assumption = data.assumption
        if (assumption.capacity is not None) != (ref[0] in "TH"):
            raise HTTPException(422, "Only rooms and vehicles need a capacity.")
        saved = db.scalar(
            simulated_rates.update()
            .where(simulated_rates.c.id == ref)
            .values(**assumption.model_dump())
            .returning(simulated_rates.c.id)
        )
        if not saved:
            raise HTTPException(422, "This price has no simulated estimate.")
    return result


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
