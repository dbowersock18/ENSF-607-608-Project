# Event-Driven Architecture

The backend is split into two processes that communicate only through events:

- **API** (`backend/app/`): handles HTTP requests from the Vue frontend, writes to MySQL, and **produces** events.
- **Worker** (`backend/worker/`): **consumes** events from RabbitMQ and performs the follow-up processing.

RabbitMQ (hosted on CloudAMQP) is the **event channel / broker** between them.

| Element | In this system |
| ------- | -------------- |
| Producers | Services in `backend/app/services/`, and the inventory consumer, which publishes the outcome of each order |
| Events | Defined in `backend/app/events/definitions.py`; see the [event catalogue](event-catalog.md) |
| Channel / broker | RabbitMQ topic exchange `marketplace.events`, with one durable queue per consumer |
| Consumers | Handlers in `backend/app/events/handlers/`, run by the worker |
| Subscriptions | `backend/app/events/subscriptions.py`: which consumer listens to which event |

## Overall event flow

```mermaid
flowchart LR
    subgraph API["API process (producer)"]
        LS["listings service<br/>create_listing()"]
        OS["orders service<br/>place_order()"]
    end

    subgraph Broker["RabbitMQ (channel)"]
        EX{{"exchange<br/>marketplace.events<br/>(topic)"}}
        QI[["queue<br/>inventory.reserve_stock"]]
        QN[["queue<br/>notifications.create_notification"]]
        QA[["queue<br/>audit_log.record_event"]]
    end

    subgraph Worker["Worker process (consumers)"]
        CI["inventory consumer<br/>reserve_stock()"]
        CN["notification consumer<br/>create_notification()"]
        CA["audit consumer<br/>record_event()"]
    end

    DB[("MySQL")]

    LS -- "ListingCreated" --> EX
    OS -- "OrderPlaced" --> EX
    EX -- "OrderPlaced" --> QI
    EX -- "ListingCreated, OrderPlaced,<br/>OrderReserved, OrderRejected" --> QN
    EX -- "# (all events)" --> QA
    QI --> CI
    QN --> CN
    QA --> CA
    CI -- "reserve stock,<br/>update order status" --> DB
    CI -- "OrderReserved / OrderRejected" --> EX
    CN -- "insert notification" --> DB
    CA -- "insert into event_log" --> DB
```

## Flow 1: a seller creates a listing

`POST /api/listings` → **ListingCreated** → `marketplace.events` → notification consumer → a "New listing" notification appears in `GET /api/notifications`.

## Flow 2: a buyer places an order

```mermaid
sequenceDiagram
    actor Buyer
    participant API as API<br/>orders service
    participant DB as MySQL
    participant MQ as RabbitMQ<br/>marketplace.events
    participant Inv as Worker<br/>inventory consumer
    participant Notif as Worker<br/>notification consumer

    Buyer->>API: POST /api/orders
    API->>DB: INSERT order (status = placed)
    API->>MQ: publish OrderPlaced
    API-->>Buyer: 202 Accepted (status = placed)

    MQ->>Notif: OrderPlaced
    Notif->>DB: INSERT notification "placed order #n"

    MQ->>Inv: OrderPlaced
    alt enough stock
        Inv->>DB: UPDATE listing stock, order status = reserved
        Inv->>MQ: publish OrderReserved
        MQ->>Notif: OrderReserved
        Notif->>DB: INSERT notification "Stock reserved"
    else not enough stock
        Inv->>DB: order status = cancelled
        Inv->>MQ: publish OrderRejected
        MQ->>Notif: OrderRejected
        Notif->>DB: INSERT notification "Order cancelled"
    end

    Buyer->>API: GET /api/orders/{id}
    API-->>Buyer: status = reserved or cancelled
```

The audit consumer also receives every event above and records it in `event_log` (`GET /api/events`).

## Design decisions

- **Why the order is accepted before stock is checked:** the API returns `202 Accepted` straight away and the inventory consumer decides the outcome. The frontend polls `GET /api/orders/{id}` to see the final status.
- **One queue per consumer:** each consumer receives its own copy of an event and fails independently. If the notification consumer fails, stock reservation still happens.
- **Events wait for the worker:** the API declares the exchange and queues at startup, and messages are persistent. Events published while the worker is stopped are processed when it starts.
- **At-least-once delivery:** a message is acknowledged only after its handler succeeds, so RabbitMQ may deliver an event twice. Consumers are written to be safe to run twice: inventory only acts on orders still `placed`, and the audit log ignores an `event_id` it has already recorded.
- **Publish after commit:** services commit the database transaction before publishing, so consumers always find the rows an event refers to.
- **Known limitations:** if the API crashes between the commit and the publish, the event is lost (a transactional outbox would fix this). A message whose handler fails is logged and dropped (a dead-letter queue would keep it for inspection).
