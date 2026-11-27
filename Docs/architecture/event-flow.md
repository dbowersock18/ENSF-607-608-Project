# Event-Driven Architecture

The backend is split into two processes that communicate only through events:

- **API** (`backend/app/`): handles HTTP requests from the Vue frontend, writes to MySQL, and **produces** events.
- **Worker** (`backend/worker/`): **consumes** events from RabbitMQ and performs the follow-up processing.

RabbitMQ (hosted on CloudAMQP) is the **event channel / broker** between them.

| Element | In this system |
| ------- | -------------- |
| Producers | Services in `backend/app/services/` (listings, orders, item requests); the worker's timed checks (`OrderExpired` every 30 s, `ProductNearBestBefore` every 5 min); and two consumers that publish follow-up events: inventory (`OrderReserved` / `OrderRejected`) and item request matching (`ItemRequestMatched`) |
| Events | 11 events, defined in `backend/app/events/definitions.py`; see the [event catalogue](event-catalog.md) |
| Channel / broker | RabbitMQ topic exchange `marketplace.events`, with one durable queue per consumer |
| Consumers | Handlers in `backend/app/events/handlers/`, run by the worker |
| Subscriptions | `backend/app/events/subscriptions.py`: which consumer listens to which event |


## Overall event flow

```mermaid
flowchart LR
    subgraph API["API process (producers)"]
        LS["listings service<br/>create_listing()"]
        OS["orders service<br/>place_order()<br/>complete_order()<br/>cancel_order()"]
        RS["item requests service<br/>create_request()"]
    end

    EXP["worker: expiry check<br/>every 30 s<br/>expire_order()"]
    BBC["worker: best-before check<br/>every 5 min<br/>alert_best_before()"]

    subgraph Broker["RabbitMQ (channel)"]
        EX{{"exchange<br/>marketplace.events<br/>(topic)"}}
        QI[["queues<br/>inventory.reserve_stock<br/>inventory.remove_completed_stock<br/>inventory.release_cancelled_stock<br/>inventory.release_expired_stock<br/>inventory.release_unpaid_stock"]]
        QP[["queues<br/>payments.charge_reserved_order<br/>payments.cancel_payment"]]
        QM[["queue<br/>item_requests.match_new_listing"]]
        QN[["queue<br/>notifications.create_notification"]]
        QA[["queue<br/>audit_log.record_event"]]
    end

    subgraph Worker["Worker process (consumers)"]
        CI["inventory consumer"]
        CP["payment consumer<br/>(mock gateway)"]
        CM["item request<br/>matching consumer"]
        CN["notification consumer"]
        CA["audit consumer"]
    end

    DB[("MySQL")]

    LS -- "ListingCreated" --> EX
    OS -- "OrderPlaced<br/>OrderCompleted<br/>OrderCancelled" --> EX
    RS -- "ItemRequestCreated" --> EX
    EXP -- "OrderExpired" --> EX
    BBC -- "ProductNearBestBefore" --> EX
    EX -- "OrderPlaced, OrderCompleted,<br/>OrderCancelled, OrderExpired,<br/>PaymentFailed" --> QI
    EX -- "OrderReserved, OrderRejected,<br/>OrderCancelled, OrderExpired" --> QP
    EX -- "ListingCreated" --> QM
    EX -- "all 12 events" --> QN
    EX -- "# (all events)" --> QA
    QI --> CI
    QP --> CP
    QM --> CM
    QN --> CN
    QA --> CA
    CI -- "reserve / remove / return stock,<br/>update order status" --> DB
    CI -- "OrderReserved / OrderRejected" --> EX
    CP -- "charge / refund card,<br/>payment-failed status" --> DB
    CP -- "PaymentSucceeded / PaymentFailed" --> EX
    CM -- "find open requests" --> DB
    CM -- "ItemRequestMatched" --> EX
    CN -- "insert notifications<br/>for buyer / seller" --> DB
    CA -- "insert into event_log" --> DB
```

## Flow 1: a buyer places an order

```mermaid
sequenceDiagram
    actor Buyer
    participant API as API<br/>orders service
    participant DB as MySQL
    participant MQ as RabbitMQ<br/>marketplace.events
    participant Inv as Worker<br/>inventory consumer
    participant Notif as Worker<br/>notification consumer

    Buyer->>API: POST /api/orders
    API->>DB: INSERT order + items (status = placed)
    API->>MQ: publish OrderPlaced
    API-->>Buyer: 202 Accepted (status = placed)

    MQ->>Notif: OrderPlaced
    Notif->>DB: notify seller "New order", buyer "Waiting for confirmation"

    MQ->>Inv: OrderPlaced
    alt every item in stock
        Inv->>DB: inventory: available → reserved<br/>order: status = reserved, stock_reserved = TRUE
        Inv->>MQ: publish OrderReserved
        MQ->>Notif: OrderReserved
        Notif->>DB: notify buyer "Reserved for pickup", seller "Ready for pickup"
    else not enough stock
        Inv->>DB: order: status = cancelled
        Inv->>MQ: publish OrderRejected
        MQ->>Notif: OrderRejected
        Notif->>DB: notify buyer and seller with the reason
    end

    Buyer->>API: GET /api/orders/{id}
    API-->>Buyer: status = reserved or cancelled
```

## Flow 1b: paying by card

When the buyer pays by card, `POST /api/orders` checks the card details and swaps them for a token from the mock gateway (`services/payment_gateway.py`); only the card brand and last four digits are saved. The card is charged after the stock is reserved, so nobody pays for food that is not available. If the card is declined, releasing the stock undoes the reservation: a compensating action, as in the saga pattern. Pay-at-pickup orders skip the payment consumer and are confirmed by `OrderReserved` as in Flow 1.

```mermaid
sequenceDiagram
    actor Buyer
    participant API as API<br/>orders service
    participant DB as MySQL
    participant MQ as RabbitMQ<br/>marketplace.events
    participant Inv as Worker<br/>inventory consumer
    participant Pay as Worker<br/>payment consumer
    participant Notif as Worker<br/>notification consumer

    Buyer->>API: POST /api/orders (payment: card)
    API->>API: check card, get token (mock gateway)
    API->>DB: INSERT order (placed) + payment (pending, last 4 digits)
    API->>MQ: publish OrderPlaced
    API-->>Buyer: 202 Accepted

    MQ->>Inv: OrderPlaced
    Inv->>DB: reserve stock, order: status = reserved
    Inv->>MQ: publish OrderReserved
    MQ->>Pay: OrderReserved
    Pay->>Pay: charge token (mock gateway)
    alt card approved
        Pay->>DB: payment: status = paid
        Pay->>MQ: publish PaymentSucceeded
        MQ->>Notif: PaymentSucceeded
        Notif->>DB: notify buyer "Paid and confirmed", seller "Paid and ready for pickup"
    else card declined
        Pay->>DB: payment: status = declined<br/>order: status = payment-failed
        Pay->>MQ: publish PaymentFailed
        MQ->>Inv: PaymentFailed
        Inv->>DB: inventory: reserved → available (compensation)
        MQ->>Notif: PaymentFailed
        Notif->>DB: notify buyer "Payment declined", seller "Stock back on sale"
    end
```

If a paid order is later cancelled or expires, the payment consumer refunds it when it handles `OrderCancelled` or `OrderExpired`. The seller cannot complete a card order until it is paid (`409`).

Test cards (any future expiry date, any CVC): `4242 4242 4242 4242` is approved, `4000 0000 0000 0002` is declined, and `4000 0000 0000 9995` is declined for insufficient funds. Any other valid card number is approved.

## Flow 2: the order is completed or cancelled

```mermaid
sequenceDiagram
    actor User as Seller or buyer
    participant API as API<br/>orders service
    participant DB as MySQL
    participant MQ as RabbitMQ<br/>marketplace.events
    participant Inv as Worker<br/>inventory consumer
    participant Notif as Worker<br/>notification consumer

    alt seller hands over the order
        User->>API: POST /api/orders/{id}/complete
        API->>DB: status = completed (only if reserved)
        API->>MQ: publish OrderCompleted
        MQ->>Inv: OrderCompleted
        Inv->>DB: inventory: remove reserved quantity<br/>order: stock_reserved = FALSE
        MQ->>Notif: OrderCompleted
        Notif->>DB: notify buyer "Thank you for buying local!"
    else buyer or seller cancels
        User->>API: POST /api/orders/{id}/cancel
        API->>DB: status = cancelled (only if placed or reserved)
        API->>MQ: publish OrderCancelled
        MQ->>Inv: OrderCancelled
        Inv->>DB: if stock_reserved: reserved → available<br/>order: stock_reserved = FALSE
        MQ->>Notif: OrderCancelled
        Notif->>DB: notify the other party
    end
```

## Flow 2b: a reservation expires

A reserved order holds stock for one hour. If nobody picks it up, the stock goes back on sale so the food can still be sold instead of going to waste (SDG 12).

```mermaid
sequenceDiagram
    participant Timer as Worker<br/>expiry check (every 30 s)
    participant DB as MySQL
    participant MQ as RabbitMQ<br/>marketplace.events
    participant Inv as Worker<br/>inventory consumer
    participant Notif as Worker<br/>notification consumer

    Timer->>DB: find reserved orders past reservation_expires_at
    loop each overdue order
        Timer->>DB: lock order, re-check, status = expired
        Timer->>MQ: publish OrderExpired
    end
    MQ->>Inv: OrderExpired
    Inv->>DB: inventory: reserved → available<br/>order: stock_reserved = FALSE
    MQ->>Notif: OrderExpired
    Notif->>DB: notify buyer and seller
```

## Flow 2c: a product nears its best-before date

Food that is close to its best-before date should be sold at a discount rather than thrown away (SDG 12). The worker warns the seller in time to create a promotion, and once the date has passed, buyers can no longer see or order the product.

```mermaid
sequenceDiagram
    participant Timer as Worker<br/>best-before check (every 5 min)
    participant DB as MySQL
    participant MQ as RabbitMQ<br/>marketplace.events
    participant Notif as Worker<br/>notification consumer
    actor Seller

    Timer->>DB: in-stock products best before today or tomorrow,<br/>not yet warned about that date
    loop each product
        Timer->>MQ: publish ProductNearBestBefore
        Timer->>DB: best_before_alert_for = best_before
    end
    MQ->>Notif: ProductNearBestBefore
    Notif->>DB: re-check product, notify seller:<br/>"best before tomorrow, create a promotion"
    Seller->>DB: POST /api/promotions (discount)
    Note over DB: After the date: hidden from buyers,<br/>POST /api/orders returns 400
```

## Flow 3: matching buyer requests with new listings

Connects what buyers want with what sellers have, so surplus food finds a buyer instead of going to waste (SDG 12).

```mermaid
sequenceDiagram
    actor Buyer
    actor Seller
    participant API as API
    participant DB as MySQL
    participant MQ as RabbitMQ<br/>marketplace.events
    participant Match as Worker<br/>item request matching
    participant Notif as Worker<br/>notification consumer

    Buyer->>API: POST /api/item-requests "3 kg Tomatoes, max $7/kg"
    API->>DB: INSERT item request (open)
    API->>MQ: publish ItemRequestCreated
    MQ->>Notif: ItemRequestCreated
    Notif->>DB: notify every active seller "A buyer is looking for 3 kg of Tomatoes"

    Seller->>API: POST /api/listings with "Cherry Tomatoes" at $6.50/kg
    API->>DB: INSERT listing, products, inventory
    API->>MQ: publish ListingCreated
    MQ->>Match: ListingCreated
    Match->>DB: find open requests matching the new products
    Match->>MQ: publish ItemRequestMatched (one per request)
    MQ->>Notif: ItemRequestMatched
    Notif->>DB: notify the buyer "'Cherry Tomatoes' may match your request"
```

The audit consumer also receives every event above and records it in `event_log`, which admins can view at `GET /api/events`. Users see their own notifications at `GET /api/notifications`.

## Flow 4: live notification push

Every event above produces notifications. Instead of the browser polling for them, the API pushes each one to the recipient's open tab.

```mermaid
sequenceDiagram
    participant MQ as RabbitMQ<br/>marketplace.events
    participant Notif as Worker<br/>notification consumer
    participant DB as MySQL
    participant API as API<br/>live push (NotificationHub)
    actor Browser as Recipient's browser

    Browser->>API: GET /api/notifications/stream (stays open)
    MQ->>Notif: e.g. OrderReserved
    Notif->>DB: INSERT personalised notifications for buyer and seller
    Notif->>MQ: publish NotificationCreated (one per notification)
    MQ->>API: NotificationCreated (temporary queue for this API process)
    API-->>Browser: event: notification (Server-Sent Events)
    Note over Browser: unread badge +1, pop-up message
```

If the recipient has no tab open, nothing is lost: the notification is in the database and appears the next time they load `GET /api/notifications`.

## Design decisions

- **Why the order is accepted before stock is checked:** the API returns `202 Accepted` straight away and the inventory consumer decides the outcome. The frontend polls `GET /api/orders/{id}` to see the final status.
- **Status changes are synchronous, stock changes are events:** completing or cancelling an order updates its status in the request, so the user gets an immediate answer (or `409` if the change is not allowed). The inventory consumer then settles the stock in the background.
- **One queue per consumer:** each consumer receives its own copy of an event and fails independently. If the notification consumer fails, stock reservation still happens.
- **Events wait for the worker:** the API declares the exchange and queues at startup, and messages are persistent. Events published while the worker is stopped are processed when it starts.
- **At-least-once delivery:** a message is acknowledged only after its handler succeeds, so RabbitMQ may deliver an event twice. Every consumer is safe to run twice; see "Duplicate deliveries" in the [event catalogue](event-catalog.md).
- **Publish after commit:** services commit the database transaction before publishing, so consumers always find the rows an event refers to.
- **Notifications have recipients:** each notification belongs to one user, chosen by the notification consumer from the `buyer_user_id` / `seller_user_id` in the event payload.
- **Charge after reserving, compensate on failure:** charging the card only once the stock is reserved means a buyer is never charged for food that is not there. A declined card is handled with a compensating event (`PaymentFailed` releases the reservation) instead of a distributed transaction.
- **Mock payment gateway:** no real card is charged. The gateway is one module (`services/payment_gateway.py`) with a real gateway's two steps (tokenize, then charge), so it could be swapped for a provider such as Stripe. With a real provider, the browser would send the card straight to the provider and the API would only see the token.
- **Known limitations:** if the API crashes between the commit and the publish, the event is lost (a transactional outbox would fix this). A message whose handler fails is logged and dropped (a dead-letter queue would keep it for inspection).
