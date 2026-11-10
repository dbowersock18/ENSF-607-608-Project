# Item request business logic
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import item_requests as requests_repo
from app.schemas.item_requests import ItemRequestCreate, ItemRequestUpdate
from app.services.errors import ForbiddenError, NotFoundError


def list_open_requests():
    with engine.connect() as connection:
        return requests_repo.list_open_requests(connection)


def list_my_requests(user_id):
    with engine.connect() as connection:
        return requests_repo.list_my_requests(connection, user_id)


def get_request(request_id, user):
    with engine.connect() as connection:
        item_request = requests_repo.get_request(connection, request_id)
    if item_request is None:
        raise NotFoundError("Item request not found")

    is_owner = item_request["buyer_user_id"] == user["id"]
    is_open = item_request["status"] == "open"

    if user["role"] == "buyer":
        if not is_owner:
            raise ForbiddenError("You do not own this item request")
    elif user["role"] == "seller":
        if not is_open:
            raise NotFoundError("Item request not found")
    elif user["role"] == "admin":
        if not is_owner and not is_open:
            raise NotFoundError("Item request not found")
    else:
        raise ForbiddenError("Item request access is not allowed")
    return item_request


def create_request(data: ItemRequestCreate, user_id, bus: EventBus):
    with engine.begin() as connection:
        if not requests_repo.buyer_exists(connection, user_id):
            raise NotFoundError("Buyer profile not found")
        request_id = requests_repo.insert_request(connection, user_id, data.model_dump())
        item_request = requests_repo.get_request(connection, request_id)

    # Publish after the commit. The notification consumer tells sellers what buyers want,
    # so they can list surplus food instead of letting it go to waste.
    bus.publish(Event(
        name=EventName.ITEM_REQUEST_CREATED,
        payload={
            "request_id": request_id,
            "buyer_user_id": user_id,
            "item_name": item_request["item_name"],
            "quantity": str(item_request["quantity"]),
            "unit": item_request["unit"],
            "max_unit_price": None if item_request["max_unit_price"] is None else str(item_request["max_unit_price"]),
        },
    ))
    return item_request


def owned_request(connection, request_id, user_id):
    # Lock the row so an edit and a status change cannot overlap.
    item_request = requests_repo.get_request(connection, request_id, lock=True)
    if item_request is None:
        raise NotFoundError("Item request not found")
    if item_request["buyer_user_id"] != user_id:
        raise ForbiddenError("You do not own this item request")
    return item_request


def update_request(request_id, data: ItemRequestUpdate, user_id):
    with engine.begin() as connection:
        item_request = owned_request(connection, request_id, user_id)
        item_request.update(data.model_dump(exclude_unset=True))
        requests_repo.update_request(connection, request_id, item_request)
        return requests_repo.get_request(connection, request_id)


def cancel_request(request_id, user_id):
    with engine.begin() as connection:
        item_request = owned_request(connection, request_id, user_id)
        item_request["status"] = "cancelled"
        requests_repo.update_request(connection, request_id, item_request)
