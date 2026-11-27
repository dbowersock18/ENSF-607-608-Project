# Event Catalogue

Every event published in the system. Event names are the RabbitMQ routing keys on the `marketplace.events` exchange. All events share the same envelope:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `event_id` | UUID | Unique id; consumers use it to detect duplicate deliveries |
| `name` | string | One of the event names below |
| `occurred_at` | datetime (UTC) | When the event was created |
| `payload` | object | Event-specific data, listed below. Decimal values are sent as strings |

Defined in `backend/app/events/definitions.py`. Subscriptions are in `backend/app/events/subscriptions.py`. The audit consumer (`handlers/audit_log.py`) receives **every** event and records it in `event_log`; it is not repeated in each table below.


## Summary

| Event | Producer | Consumers (besides audit) |
| ----- | -------- | ------------------------- |
| ListingCreated | `POST /api/listings` | notifications, item request matching |
| OrderPlaced | `POST /api/orders` | inventory (reserve), notifications |
| OrderReserved | inventory consumer | payments (charge card orders), notifications |
| PaymentSucceeded | payment consumer | notifications |
| PaymentFailed | payment consumer | inventory (return reserved stock), notifications |
| OrderRejected | inventory consumer | payments (cancel the uncharged card payment), notifications |
| OrderCompleted | `POST /api/orders/{id}/complete` | inventory (remove reserved stock), notifications |
| OrderCancelled | `POST /api/orders/{id}/cancel` | inventory (return reserved stock), payments (refund), notifications |
| OrderExpired | worker's reservation expiry check (every 30 s) | inventory (return reserved stock), payments (refund), notifications |
| ItemRequestCreated | `POST /api/item-requests` | notifications |
| ItemRequestMatched | item request matching consumer | notifications |
| ProductNearBestBefore | worker's best-before check (every 5 min) | notifications |
| NotificationCreated | notification consumer, once per notification it saves | API live push (Server-Sent Events) |

## Order payload

All order and payment events carry the same fields, built by `order_payload()` in `services/orders.py`:

`order_id`, `buyer_user_id`, `buyer_name`, `store_id`, `seller_user_id`, `total_amount`

`OrderPlaced`, and the `OrderReserved` and payment events that follow it, also carry `payment_method` (`card` or `pickup`). Card details are never put in an event.

The buyer and seller ids tell the notification consumer who to notify. Consumers read order items and stock from the database.

## ListingCreated

A seller created a listing with one or more products.

| | |
| - | - |
| Producer | `services/listings.py` → `create_listing()`, called by `POST /api/listings` |
| Payload | `listing_id`, `store_id`, `seller_user_id`, `title`, `product_count` |
| Consumers | **notifications**: tells the seller the listing is live · **item request matching** (`handlers/item_requests.py` → `match_new_listing()`): publishes `ItemRequestMatched` for each open request a product may satisfy |

## OrderPlaced

A buyer placed an order. It is saved with status `placed`; stock has not been checked yet.

| | |
| - | - |
| Producer | `services/orders.py` → `place_order()`, called by `POST /api/orders` (returns `202`) |
| Payload | order payload |
| Consumers | **inventory** (`reserve_stock()`): if every item is in stock, moves the quantities from available to reserved, sets the order to `reserved` and publishes `OrderReserved`; otherwise sets it to `cancelled` and publishes `OrderRejected` · **notifications**: seller ("New order") and buyer ("Waiting for the store to confirm stock") |

## OrderReserved

Stock was available and is now reserved. The order status is `reserved` and `orders.stock_reserved` is `TRUE`.

| | |
| - | - |
| Producer | `events/handlers/inventory.py` → `reserve_stock()` |
| Payload | order payload |
| Consumers | **payments** (`handlers/payments.py` → `charge_reserved_order()`): for card orders, charges the card through the mock gateway and publishes `PaymentSucceeded` or `PaymentFailed`; pay-at-pickup orders are skipped · **notifications**: for pay-at-pickup orders, buyer ("reserved for pickup") and seller ("ready for pickup"). Card orders are confirmed by `PaymentSucceeded` instead |

## PaymentSucceeded

The card for a reserved order was charged. The payment status is `paid`; the order stays `reserved` and can now be completed.

| | |
| - | - |
| Producer | `events/handlers/payments.py` → `charge_reserved_order()` |
| Payload | order payload |
| Consumers | **notifications**: buyer ("paid and confirmed, pick up within one hour") and seller ("paid and ready for pickup") |

## PaymentFailed

The card for a reserved order was declined. The payment status is `declined` and the order status `payment-failed`.

| | |
| - | - |
| Producer | `events/handlers/payments.py` → `charge_reserved_order()` |
| Payload | order payload + `reason` (e.g. "Your card was declined", "Insufficient funds") |
| Consumers | **inventory** (`release_unpaid_stock()`): returns the reserved stock to available (the compensating action that undoes the reservation) · **notifications**: buyer ("payment declined, try another card") and seller ("cancelled: payment declined, stock back on sale") |

## OrderRejected

There was not enough stock. The order status is `cancelled` and stock is unchanged.

| | |
| - | - |
| Producer | `events/handlers/inventory.py` → `reserve_stock()` |
| Payload | order payload, plus `reason` |
| Consumers | **notifications**: buyer and seller |

## OrderCompleted

The seller handed over a reserved order. The order status is `completed`.

| | |
| - | - |
| Producer | `services/orders.py` → `complete_order()`, called by `POST /api/orders/{id}/complete` (seller of the store; order must be `reserved`, and a card order must be paid, otherwise `409`) |
| Payload | order payload |
| Consumers | **inventory** (`remove_completed_stock()`): removes the reserved quantities from the inventory and sets `stock_reserved` to `FALSE` · **notifications**: buyer |

## OrderCancelled

The buyer or the seller cancelled an order that was `placed` or `reserved`. The order status is `cancelled`.

| | |
| - | - |
| Producer | `services/orders.py` → `cancel_order()`, called by `POST /api/orders/{id}/cancel` (the order's buyer or the store's seller; otherwise `409` or `403`) |
| Payload | order payload, plus `cancelled_by` (`buyer` or `seller`) and `reason` |
| Consumers | **inventory** (`release_cancelled_stock()`): if the order held reserved stock, moves it back to available · **payments** (`cancel_payment()`): refunds a paid card payment, or cancels one not charged yet · **notifications**: the other party (seller if the buyer cancelled, and vice versa); the buyer's message says when their card payment will be refunded |

If an order is cancelled while still `placed`, the late `OrderPlaced` is ignored by the inventory consumer, so no stock is ever reserved for it.

## OrderExpired

A reserved order was not picked up within one hour. The order status is `expired`, and its stock goes back on sale for other buyers.

| | |
| - | - |
| Producer | the worker's expiry check (`process_expired_reservations()` in `backend/worker/main.py`), which runs every 30 seconds and calls `services/orders.py` → `expire_order()` for each reserved order whose `reservation_expires_at` has passed |
| Payload | order payload, plus `reason` |
| Consumers | **inventory** (`release_expired_stock()`): moves the reserved stock back to available · **payments** (`cancel_payment()`): refunds a paid card payment · **notifications**: buyer (with a refund note for card orders) and seller |

The deadline is set by the inventory consumer when it reserves stock (`reservation_expires_at` = reservation time + 1 hour, UTC). `expire_order()` re-checks the status and deadline under a row lock, so an order that was completed or cancelled at the last moment is not expired. Each order is expired separately, so one failure does not stop the others.

## ItemRequestCreated

A buyer asked for an item that may not be listed yet.

| | |
| - | - |
| Producer | `services/item_requests.py` → `create_request()`, called by `POST /api/item-requests` |
| Payload | `request_id`, `buyer_user_id`, `item_name`, `quantity`, `unit`, `max_unit_price` (may be `null`) |
| Consumers | **notifications**: every active seller ("A buyer is looking for…") |

## ItemRequestMatched

A new listing contains a product that may satisfy an open item request: the names overlap and the price is within the buyer's maximum, if set.

| | |
| - | - |
| Producer | `events/handlers/item_requests.py` → `match_new_listing()`, on `ListingCreated` |
| Payload | `request_id`, `buyer_user_id`, `item_name`, `listing_id`, `listing_title`, `store_id`, `product_id`, `product_name`, `price` |
| Consumers | **notifications**: the buyer who made the request |

The event id is derived from the listing and request ids, so if `ListingCreated` is delivered twice the same `ItemRequestMatched` is produced and consumers ignore the duplicate.

## ProductNearBestBefore

An in-stock product is close to its best-before date: today, or within `BEST_BEFORE_ALERT_DAYS` days (default 1). The seller should promote it so it sells instead of going to waste (SDG 12).

| | |
| - | - |
| Producer | the worker's best-before check (`process_best_before_alerts()` in `backend/worker/main.py`), every 5 minutes. It calls `services/products.py` → `alert_best_before()` for each active, in-stock product whose `best_before` is in the window and whose seller has not been warned about that date yet |
| Payload | `product_id`, `store_id`, `seller_user_id`, `best_before`, `days_left` |
| Consumers | **notifications**: the seller, recommending a promotion (or a bigger discount if the product already has one), linking to the seller dashboard |

`products.best_before_alert_for` records which best-before date the seller was warned about, so each date is warned about once; if the seller changes the date, they are warned again. "Today" is the market's local date (`MARKET_TIMEZONE`, default `America/Edmonton`). The notification consumer checks the product again when it handles the event, and sends nothing if it has sold out, been removed, or passed its date in the meantime.

Products past their best-before date (from the day after the date) are not events: they are simply hidden from buyers and rejected by `POST /api/orders`.

## NotificationCreated

The notification consumer saved a notification for one user. The API pushes it to that user's open browser tabs straight away.

| | |
| - | - |
| Producer | `events/handlers/notifications.py` → `create_notification()`, after the notifications are committed. One event per notification; none if the notification already existed (a redelivered event) |
| Payload | `user_id`, and `notification`: `id`, `user_id`, `type`, `title`, `message`, `link`, `severity`, `is_read`, `created_at` |
| Consumers | **API live push** (`events/push.py` → `NotificationHub.handle_event()`): each API process listens on its own temporary queue (`RabbitMQEventBus.consume_live()`) and sends the notification to the recipient's open `GET /api/notifications/stream` connections |

Who is notified for each event:

| Event | Buyer | Seller(s) |
| ----- | ----- | --------- |
| ListingCreated | | the listing's seller: "listing is live" |
| OrderPlaced | "order received" | "new order" |
| OrderReserved | "confirmed, pick up within one hour" (pay-at-pickup orders only) | "ready for pickup" (pay-at-pickup orders only) |
| PaymentSucceeded | "paid and confirmed, pick up within one hour" | "paid and ready for pickup" |
| PaymentFailed | "payment declined, try another card" | "cancelled: payment declined" |
| OrderRejected | "could not be filled" + reason | "could not be filled" + reason |
| OrderCompleted | "thanks for buying local" | "you handed over the order" |
| OrderCancelled | confirmation if they cancelled, alert otherwise | confirmation if they cancelled, alert otherwise (both alerted if an admin cancelled) |
| OrderExpired | "reservation expired" | "not picked up in time" |
| ItemRequestCreated | "shared with N sellers" | **every active seller**: "a buyer is looking for…" |
| ItemRequestMatched | "a new listing may match your request" | |
| ProductNearBestBefore | | the product's seller: "best before tomorrow, create a promotion" |

Messages are personalised: they greet the recipient by name (seller display name, or username) and name the store, the items ordered and the total. The consumer reads these from the database, not the event payload.

## Duplicate deliveries

RabbitMQ may deliver an event more than once, so every consumer is safe to run twice:

| Consumer | How duplicates are ignored |
| -------- | -------------------------- |
| inventory: reserve | only acts on orders whose status is still `placed` |
| payments: charge | only charges orders still `reserved` whose card payment is still `pending` |
| payments: cancel | only refunds payments that are `paid` (marking them `refunded`) and cancels ones still `pending` |
| inventory: remove / return stock | only acts while `orders.stock_reserved` is `TRUE`, and sets it to `FALSE` in the same transaction. If the inventory holds less reserved stock than the order, it raises and rolls back instead of losing stock silently |
| expiry check | `expire_order()` only expires orders still `reserved` and past their deadline |
| best-before check | publishes with a fixed event id per product and date, then records the date in `products.best_before_alert_for` |
| notifications | `(event_id, user_id)` is unique in `notifications` |
| audit | `event_id` is the primary key of `event_log` |
| item request matching | publishes match events with a fixed id per listing and request |

## Adding an event

1. Add the name to `EventName` in `backend/app/events/definitions.py`.
2. Publish it from a service (after the database commit) or from a consumer.
3. Write or reuse a handler in `backend/app/events/handlers/`, and add a `Subscription` line in `subscriptions.py`. Make sure the handler is safe to run twice.
4. Add a section to this catalogue and update [event-flow.md](event-flow.md).
5. Add tests in `backend/tests/events/` and `backend/tests/api/`.
