# Use Case Diagram: Virtual Farmers Market

> **Status:** draft prepared with Claude Code from the implemented system, for the team to review and adapt before submission (see the AI section of the root README).

Actors on the outside, use cases (rounded) inside the system boundary. The **Worker** is the system's background process: it consumes events from RabbitMQ and runs timed checks, so it acts on its own rather than for a user. Use case ids (UC-xx) map to the [requirements](requirements.md) and [user stories](user-stories.md).

```mermaid
flowchart LR
    Buyer["👤 Buyer"]
    Seller["👤 Seller"]
    Admin["👤 Admin"]
    Worker["⚙️ Worker<br/>(background process)"]

    subgraph System["Virtual Farmers Market"]
        direction TB
        UC01(["UC-01 Register / log in"])
        UC02(["UC-02 Manage stores"])
        UC03(["UC-03 List products<br/>(price, stock, best-before)"])
        UC04(["UC-04 Browse and search catalog"])
        UC05(["UC-05 Manage cart"])
        UC06(["UC-06 Place order"])
        UC07(["UC-07 Reserve stock"])
        UC08(["UC-08 Complete order<br/>(receipt)"])
        UC09(["UC-09 Cancel order"])
        UC10(["UC-10 Expire unclaimed reservation"])
        UC11(["UC-11 Create promotion"])
        UC12(["UC-12 Warn seller near best-before"])
        UC13(["UC-13 Request an item"])
        UC14(["UC-14 Match requests to new listings"])
        UC15(["UC-15 Receive notifications"])
        UC16(["UC-16 Review a store"])
        UC17(["UC-17 View sustainability reports"])
        UC18(["UC-18 Moderate users, listings, reviews, orders"])
        UC19(["UC-19 View event log"])
        UC20(["UC-20 Pay by card<br/>(mock gateway)"])
    end

    Buyer --- UC01
    Buyer --- UC04
    Buyer --- UC05
    Buyer --- UC06
    Buyer --- UC09
    Buyer --- UC13
    Buyer --- UC15
    Buyer --- UC16
    Buyer --- UC20
    Buyer --- UC17

    Seller --- UC01
    Seller --- UC02
    Seller --- UC03
    Seller --- UC08
    Seller --- UC09
    Seller --- UC11
    Seller --- UC15
    Seller --- UC17

    Admin --- UC01
    Admin --- UC09
    Admin --- UC17
    Admin --- UC18
    Admin --- UC19

    UC07 --- Worker
    UC10 --- Worker
    UC12 --- Worker
    UC14 --- Worker
    UC20 --- Worker

    UC06 -. "«include»" .-> UC07
    UC03 -. "«include»" .-> UC14
    UC11 -. "«extend»" .-> UC12
    UC06 -. "«include»" .-> UC15
    UC20 -. "«extend»" .-> UC06
```

## Use cases

| ID | Use case | Primary actor | Requirement | Event(s) |
| --- | --- | --- | --- | --- |
| UC-01 | Register / log in | Buyer, Seller, Admin | FR-01 | |
| UC-02 | Manage stores | Seller | FR-02 | |
| UC-03 | List products | Seller | FR-03 | `ListingCreated` |
| UC-04 | Browse and search catalog | Buyer | FR-04 | |
| UC-05 | Manage cart | Buyer | FR-05 | |
| UC-06 | Place order | Buyer | FR-06 | `OrderPlaced` |
| UC-07 | Reserve stock | Worker (inventory consumer) | FR-07 | `OrderReserved` / `OrderRejected` |
| UC-08 | Complete order | Seller | FR-08 | `OrderCompleted` |
| UC-09 | Cancel order | Buyer, Seller, Admin | FR-08, FR-16 | `OrderCancelled` |
| UC-10 | Expire unclaimed reservation | Worker (timed check, every 30 s) | FR-09 | `OrderExpired` |
| UC-11 | Create promotion | Seller | FR-10 | |
| UC-12 | Warn seller near best-before | Worker (timed check, every 5 min) | FR-11 | `ProductNearBestBefore` |
| UC-13 | Request an item | Buyer | FR-12 | `ItemRequestCreated` |
| UC-14 | Match requests to new listings | Worker (matching consumer) | FR-12 | `ItemRequestMatched` |
| UC-15 | Receive notifications | Buyer, Seller | FR-13 | `NotificationCreated` |
| UC-16 | Review a store | Buyer | FR-14 | |
| UC-17 | View sustainability reports | Buyer, Seller, Admin | FR-15 | |
| UC-18 | Moderate users, listings, reviews, orders | Admin | FR-16 | |
| UC-19 | View event log | Admin | FR-16, FR-17 | |
| UC-20 | Pay by card | Buyer; charged by the Worker (payment consumer) | FR-18 | `PaymentSucceeded` / `PaymentFailed` |

Relationships:
- **Place order «include» Reserve stock:** every order is reserved (or rejected) by the inventory consumer.
- **List products «include» Match requests:** every new listing is checked against open item requests.
- **Pay by card «extend» Place order:** paying by card is optional (buyers can pay at pickup), so it extends placing an order. The worker's payment consumer charges the card after the stock is reserved.
- **Create promotion «extend» Warn seller near best-before:** after a warning, the seller may go on to create a promotion (optional, so it extends the warning).
- **Place order «include» Receive notifications:** most use cases notify the people involved; this one is shown as the example.

## PlantUML version

The same diagram in standard UML notation, for tools that render PlantUML (e.g. the PlantUML website or IDE plugins):

```plantuml
@startuml
left to right direction
actor Buyer
actor Seller
actor Admin
actor "Worker\n(background process)" as Worker

rectangle "Virtual Farmers Market" {
  usecase "Register / log in" as UC01
  usecase "Manage stores" as UC02
  usecase "List products" as UC03
  usecase "Browse and search catalog" as UC04
  usecase "Manage cart" as UC05
  usecase "Place order" as UC06
  usecase "Reserve stock" as UC07
  usecase "Complete order" as UC08
  usecase "Cancel order" as UC09
  usecase "Expire unclaimed reservation" as UC10
  usecase "Create promotion" as UC11
  usecase "Warn seller near best-before" as UC12
  usecase "Request an item" as UC13
  usecase "Match requests to new listings" as UC14
  usecase "Receive notifications" as UC15
  usecase "Review a store" as UC16
  usecase "View sustainability reports" as UC17
  usecase "Moderate users, listings,\nreviews, orders" as UC18
  usecase "View event log" as UC19
  usecase "Pay by card" as UC20
}

Buyer -- UC01
Buyer -- UC04
Buyer -- UC05
Buyer -- UC06
Buyer -- UC09
Buyer -- UC13
Buyer -- UC15
Buyer -- UC16
Buyer -- UC20
Buyer -- UC17
Seller -- UC01
Seller -- UC02
Seller -- UC03
Seller -- UC08
Seller -- UC09
Seller -- UC11
Seller -- UC15
Seller -- UC17
Admin -- UC01
Admin -- UC09
Admin -- UC17
Admin -- UC18
Admin -- UC19
UC07 -- Worker
UC10 -- Worker
UC12 -- Worker
UC14 -- Worker
UC20 -- Worker

UC06 ..> UC07 : <<include>>
UC03 ..> UC14 : <<include>>
UC11 ..> UC12 : <<extend>>
UC20 ..> UC06 : <<extend>>
UC06 ..> UC15 : <<include>>
@enduml
```
