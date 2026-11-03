# Event Catalogue

Every event published in the system. Event names are the RabbitMQ routing keys on the `marketplace.events` exchange. All events share the same envelope:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `event_id` | UUID | Unique id; consumers use it to detect duplicate deliveries |
| `name` | string | One of the event names below |
| `occurred_at` | datetime (UTC) | When the event was created |
| `payload` | object | Event-specific data, listed below. Decimal values are sent as strings |

Defined in `backend/app/events/definitions.py`. Subscriptions are in `backend/app/events/subscriptions.py`.

## ListingCreated

A seller added a new listing.

| | |
| - | - |
| Producer | `services/listings.py` → `create_listing()`, called by `POST /api/listings` |
| Payload | `listing_id`, `store_id`, `product_id`, `product`, `price`, `unit`, `quantity` |
| Consumers | notification consumer: "New listing" notification · audit consumer: logs the event |

## OrderPlaced

A buyer placed an order. The order is saved with status `placed`; stock has not been checked yet.

| | |
| - | - |
| Producer | `services/orders.py` → `place_order()`, called by `POST /api/orders` |
| Payload | `order_id`, `listing_id`, `buyer_name`, `quantity`, `product`, `unit` |
| Consumers | inventory consumer: reserves stock, publishes `OrderReserved` or `OrderRejected` · notification consumer · audit consumer |

## OrderReserved

Stock was available and has been taken off the listing. The order status is now `reserved`.

| | |
| - | - |
| Producer | `events/handlers/inventory.py` → `reserve_stock()` |
| Payload | same as `OrderPlaced` |
| Consumers | notification consumer · audit consumer |

## OrderRejected

There was not enough stock. The order status is now `cancelled` and stock is unchanged.

| | |
| - | - |
| Producer | `events/handlers/inventory.py` → `reserve_stock()` |
| Payload | same as `OrderPlaced`, plus `reason` |
| Consumers | notification consumer · audit consumer |

## Adding an event

1. Add the name to `EventName` in `backend/app/events/definitions.py`.
2. Publish it from a service (after the database commit) or from a consumer.
3. Write or reuse a handler in `backend/app/events/handlers/`, and add a `Subscription` line in `subscriptions.py`.
4. Add a section to this catalogue and update [event-flow.md](event-flow.md).
5. Add tests in `backend/tests/events/` and `backend/tests/api/`.
