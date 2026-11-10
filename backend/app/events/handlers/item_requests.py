# Item request consumer
# Listens for ListingCreated. Checks the new listing's products against buyers' open
# item requests, and publishes ItemRequestMatched for each request it may satisfy.
# This connects buyer demand with surplus supply, so less food goes unsold.
from uuid import NAMESPACE_URL, uuid5

from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import item_requests as requests_repo


def match_new_listing(event: Event, bus: EventBus) -> None:
    listing_id = event.payload["listing_id"]

    with engine.connect() as connection:
        matches = requests_repo.find_matches_for_listing(connection, listing_id)

    # One match per request, even if several products in the listing fit it.
    notified = set()
    for match in matches:
        if match["request_id"] in notified:
            continue
        notified.add(match["request_id"])

        bus.publish(Event(
            # A fixed id per (listing, request): if ListingCreated is delivered twice, the
            # same event is published again, and consumers recognise it as a duplicate.
            event_id=uuid5(NAMESPACE_URL, f"ItemRequestMatched/{listing_id}/{match['request_id']}"),
            name=EventName.ITEM_REQUEST_MATCHED,
            payload={
                "request_id": match["request_id"],
                "buyer_user_id": match["buyer_user_id"],
                "item_name": match["item_name"],
                "listing_id": listing_id,
                "listing_title": event.payload["title"],
                "store_id": event.payload["store_id"],
                "product_id": match["product_id"],
                "product_name": match["product_name"],
                "price": str(match["price"]),
            },
        ))
