"""SQLAlchemy models for the proposal's core entities."""

from app.models.destination import Destination
from app.models.destination_month import DestinationMonth
from app.models.itinerary import Itinerary
from app.models.itinerary_item import ItineraryItem
from app.models.rating import Rating
from app.models.user import User

__all__ = [
    "Destination",
    "DestinationMonth",
    "Itinerary",
    "ItineraryItem",
    "Rating",
    "User",
]
