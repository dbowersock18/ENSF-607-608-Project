# API Docs

See Details on URL: `http://localhost:8000/docs`

## 0. Health APIs

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| GET | `/api/health` | Check whether the API is responding | 200 | |
| GET | `/api/health/db` | Check database connectivity | 200, 503 | |

## 1. User APIs

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| POST | `/api/auth/register` | Register an account | 201, 409, 422 | |
| POST | `/api/auth/register/seller` | Register a Seller and create their first store in one transaction | 201, 409, 422 | |
| POST | `/api/auth/login` | Log in | 200, 401, 422 | |
| GET | `/api/users/me` | Get the current account | 200, 401 | |
| PATCH | `/api/users/me` | Change the current account's email address (`{"email": ...}`; `null` removes it) | 200, 401, 409, 422 | |
| GET | `/api/buyers/me` | Get own buyer profile | 200, 401, 403, 404 | |
| PUT | `/api/buyers/me` | Save own buyer address | 200, 401, 403, 404, 422 | |
| GET | `/api/sellers/me` | Get own seller profile | 200, 401, 403, 404 | |
| PUT | `/api/sellers/me` | Save own seller profile | 200, 401, 403, 404, 422 | |

## 2. Store APIs

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| GET | `/api/stores` | List active stores, with an optional `sellerUserId` filter | 200, 422 | |
| GET | `/api/stores/mine` | List the current Seller's stores, including inactive stores | 200, 401, 403 | |
| GET | `/api/stores/{store_id}` | Get an active store | 200, 404, 422 | |
| POST | `/api/stores` | Create a store for the current Seller | 201, 401, 403, 404, 422 | |
| PATCH | `/api/stores/{store_id}` | Update a store owned by the current Seller | 200, 401, 403, 404, 422 | |
| DELETE | `/api/stores/{store_id}` | Deactivate a store owned by the current Seller | 204, 401, 403, 404, 422 | |

Stores have a name, optional description and a public pickup `address` with street and city (province and country default to AB and Canada). `POST /api/auth/register/seller` takes the usual account fields, an optional `display_name` (defaults to the store name) and a `store` object, e.g. `{"username": "green_acres", "password": "...", "store": {"name": "Green Acres Farm Stand", "address": {"street": "1 Farm Road", "city": "Calgary"}}}`; if any part fails, nothing is created. Deactivating a store hides its listings and blocks new listings and orders; orders already placed continue to be processed.

## 3. Listing APIs

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| GET | `/api/listings` | List active listings and their active products, with an optional `storeId` filter | 200, 422 | |
| GET | `/api/listings/mine` | List the current Seller's listings and products, including inactive records | 200, 401, 403 | |
| GET | `/api/listings/{listing_id}` | Get an active listing and its active products | 200, 404, 422 | |
| POST | `/api/listings` | Create a listing with products and initial inventory in a store owned by the current Seller | 201, 401, 403, 404, 422 | `ListingCreated` |
| PATCH | `/api/listings/{listing_id}` | Update the title, description, or active status of an owned listing | 200, 401, 403, 404, 422 | |
| DELETE | `/api/listings/{listing_id}` | Deactivate a listing owned by the current Seller | 204, 401, 403, 404, 422 | |

## 4. Product APIs

Products accept an optional `bestBefore` date (`YYYY-MM-DD`) on creation, including products created inside listings. Omit it in a PATCH to keep the saved date or send `"bestBefore": null` to clear it. Product and listing responses include the date, and an `isPastBestBefore` flag. A product can be sold until the end of its best-before date (in the market's time zone, `America/Edmonton`). From the next day it is hidden from buyers (`GET /api/products`, `/api/products/catalog`, `/api/products/{id}` and public listings) and `POST /api/orders` rejects it with `400`; sellers still see it in `/api/products/mine` and `/api/listings/mine` with `isPastBestBefore: true`. The worker warns the seller (`ProductNearBestBefore` notification) when an in-stock product is best before today or tomorrow, recommending a promotion.

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| GET | `/api/products` | List active products from active listings and stores, with an optional `sellerUserId` filter | 200, 422 | |
| GET | `/api/products/catalog` | Marketplace catalog: products buyers can order now (active and in stock), one page at a time. See below | 200, 422 | |
| GET | `/api/products/mine` | List the current Seller's products, including inactive products | 200, 401, 403 | |
| GET | `/api/products/{product_id}` | Get an active product from an active listing and store | 200, 404, 422 | |
| POST | `/api/products` | Add a product and its initial inventory to an owned listing | 201, 401, 403, 404, 422 | |
| PATCH | `/api/products/{product_id}` | Update a product owned by the current Seller | 200, 401, 403, 404, 422 | |
| DELETE | `/api/products/{product_id}` | Deactivate a product owned by the current Seller | 204, 401, 403, 404, 422 | |

Deactivating a product hides it from buyers and blocks new orders for it; orders already placed continue to be processed. `PATCH {"isActive": true}` reactivates it.

### Catalog parameters (`GET /api/products/catalog`)

All optional. Example: `/api/products/catalog?q=tomato&category=Vegetables&category=Fruit&maxPrice=5&onSale=true&sort=price_asc&page=2&pageSize=20`

| Parameter | Description |
|---|---|
| `q` | Search product name, description, listing title and store name (case-insensitive, up to 100 characters) |
| `category` | `Vegetables`, `Fruit`, `Bakery` or `Preserves`; repeat for several |
| `storeId`, `sellerUserId` | Only one store's, or one seller's, products |
| `city` | Store's city, e.g. `Calgary` |
| `minPrice`, `maxPrice` | Range of the **sale price** (after any promotion) |
| `onSale` | `true` for products with an active promotion only |
| `sort` | `newest` (default), `price_asc`, `price_desc`, `name_asc`, `name_desc`, `discount_desc`, `rating_desc` |
| `page`, `pageSize` | Page number from 1; page size 1–100 (default 20) |

Response: `{"items": [...], "total", "page", "pageSize", "totalPages"}`. Each item has the product's `price`, `discountPercent`, `salePrice`, `onSale`, `quantityAvailable`, `category`, `unit`, plus `listing {id, title}`, `store {id, name, city, province}`, `seller {userId, name}` and the store's `rating {average, count}`. Orders are charged the same `salePrice`.

## 5. Promotion APIs

All endpoints require a seller token; sellers can manage only promotions for their own products.

| Method | Endpoint | Description | Status Codes |
|---|---|---|---|
| GET | `/api/promotions` | List own promotions, including inactive records | 200, 401, 403 |
| GET | `/api/promotions/{id}` | Get an owned promotion | 200, 401, 403, 404, 422 |
| POST | `/api/promotions` | Create with `productId` and `discountPercent`; one per product | 201, 400, 401, 403, 404, 422 |
| PATCH | `/api/promotions/{id}` | Update `discountPercent` or `isActive` | 200, 401, 403, 404, 422 |
| DELETE | `/api/promotions/{id}` | Deactivate an owned promotion | 204, 401, 403, 404, 422 |

Product responses include `price` (original), `discountPercent` (zero without an active promotion), and `salePrice`. The same fields appear inside listings. The sale unit price is rounded to cents; orders calculate their line totals from it and save it in `order_items.unit_price`, so later price or promotion changes do not affect existing orders. Clients cannot set purchase prices. No dates or stacked discounts are supported in this version.

## 6. Order APIs

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| POST | `/api/orders` | Submit a multi-item order as an authenticated Buyer. `storeId` is optional: the store comes from the products, which must all belong to one store (`400` otherwise). Optional `payment` (see below); without it the order is paid at pickup | 202, 400, 401, 403, 404, 422 | `OrderPlaced` |
| GET | `/api/orders` | List the current Buyer's orders or orders assigned to the current Seller's stores | 200, 401, 403 | |
| GET | `/api/orders/{order_id}` | Get an order and its items as the Buyer or the Seller of the assigned store | 200, 401, 403, 404, 422 | |
| POST | `/api/orders/{order_id}/complete` | Hand over a `reserved` order as the Seller of the assigned store. A card order must be paid first (`409` otherwise) | 200, 401, 403, 404, 409, 422 | `OrderCompleted` |
| GET | `/api/orders/{order_id}/receipt` | Read a completed order's receipt as its Buyer or the Seller of the assigned store | 200, 401, 403, 404, 409, 422 | |
| POST | `/api/orders/{order_id}/cancel` | Cancel a `placed` or `reserved` order as its Buyer or the Seller of the assigned store | 200, 401, 403, 404, 409, 422 | `OrderCancelled` |

**Payments (mock, no real card is charged).** Send `"payment": {"method": "pickup"}` to pay the seller at pickup, or `"payment": {"method": "card", "cardNumber": "4242 4242 4242 4242", "expiry": "12/28", "cvc": "123"}` to pay by card. Invalid card details (number that fails the Luhn check, past expiry, CVC not 3–4 digits) return `400` before the order is saved. The API keeps only the card brand and last four digits. After the stock is reserved, the payment consumer charges the card and publishes `PaymentSucceeded`, or `PaymentFailed` (order status `payment-failed`, stock released). Paid card orders are refunded if they are cancelled or expire.

| Test card | Result |
|---|---|
| `4242 4242 4242 4242` | Approved |
| `4000 0000 0000 0002` | Declined: "Your card was declined" |
| `4000 0000 0000 9995` | Declined: "Insufficient funds" |
| Any other valid card number | Approved |

Order responses include `payment`: `method` (`card` or `pickup`), `status` (`pending`, `paid`, `declined`, `refunded`, `cancelled` (never charged) or `pay_at_pickup`), `cardBrand`, `cardLast4` and `failureReason` (`null` for orders placed before payments were recorded). Receipts include `paymentStatus` (`paid`, `paid_at_pickup`, or `unrecorded` for older orders), `paymentMethod`, `cardBrand` and `cardLast4`.

## 7. Notification and Event APIs

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| GET | `/api/notifications` | List the current user's latest 50 notifications, newest first (with `title`, `link`, `isRead`) | 200, 401 | |
| GET | `/api/notifications/unread-count` | `{"unreadCount": n}` for the unread badge | 200, 401 | |
| GET | `/api/notifications/stream` | Live stream (Server-Sent Events): each new notification is sent as an event named `notification`, in the same JSON shape as the list. Send the token in the `Authorization` header | 200, 401 | |
| POST | `/api/notifications/{notification_id}/read` | Mark one of your notifications as read | 200, 401, 404 | |
| POST | `/api/notifications/read-all` | Mark all your notifications as read | 200, 401 | |
| GET | `/api/events` | List events recorded by the audit worker as an Admin | 200, 401, 403 | |

## 8. Review APIs

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| GET | `/api/reviews?storeId=1` | List a store's reviews (the reviews of its orders), newest first | 200, 404, 422 | |
| GET | `/api/reviews/mine` | Buyer JWT; the signed-in buyer's reviews | 200, 401, 403 | |
| GET | `/api/reviews/{review_id}` | Get a review | 200, 404, 422 | |
| POST | `/api/reviews` | Buyer JWT; review one of your completed orders (one review per order) | 201, 401, 403, 404, 409, 422 | |
| PATCH | `/api/reviews/{review_id}` | Buyer JWT; update an owned review | 200, 401, 403, 404, 422 | |
| DELETE | `/api/reviews/{review_id}` | Buyer JWT; delete an owned review | 204, 401, 403, 404, 422 | |

Reviews belong to orders. Create with `orderId`, an integer `rating` from 1 to 5, and an optional `comment` (up to 2000 characters). Only the order's buyer can review it (`403` otherwise), only once it is `completed` (`409`), and only once (`409` for a second review; update the existing one instead). A buyer who ordered from a store more than once can review each order. Responses include `orderId`, plus `buyerUserId` and `storeId` read from the order. PATCH accepts `rating` and/or `comment`; `comment: null` clears the comment. A store's catalog rating is the average of the reviews of its orders.
## 9. Item Request APIs

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| GET | `/api/item-requests` | List open requests as a Seller | 200, 401, 403 | |
| GET | `/api/item-requests/mine` | List the current Buyer's requests, including fulfilled and cancelled requests | 200, 401, 403 | |
| GET | `/api/item-requests/{request_id}` | Get an owned request as a Buyer, or an open request as a Seller | 200, 401, 403, 404, 422 | |
| POST | `/api/item-requests` | Create a request as a Buyer | 201, 401, 403, 404, 422 | `ItemRequestCreated` |
| PATCH | `/api/item-requests/{request_id}` | Update an owned request as a Buyer: item, description, quantity, unit, maximum price, or `status` (`fulfilled` or `open`) | 200, 401, 403, 404, 422 | |
| DELETE | `/api/item-requests/{request_id}` | Cancel an owned request as a Buyer | 204, 401, 403, 404, 422 | |

## 10. Admin APIs

All endpoints require an active account with `role: admin`.
Public registration permits only Buyer and Seller accounts.
Only an existing Admin may create another Admin through the API. Admin creation accepts `username`, `password`, and optional `email`.
- Admins may inspect all orders.
- Admins may cancel any placed or reserved order.
- Admins may activate or deactivate any listing.
- Admins may delete any review.


| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| GET | `/api/admin/users` | List users | 200, 401, 403 | |
| POST | `/api/admin/users` | Create an Admin account with Buyer, Seller, and Admin profiles | 201, 401, 403, 409, 422 | |
| PATCH | `/api/admin/users/{user_id}/status` | Activate or deactivate an ordinary user account | 200, 400, 401, 403, 404, 422 | |
| GET | `/api/admin/listings` | List listings, including inactive records | 200, 401, 403 | |
| PATCH | `/api/admin/listings/{listing_id}/status` | Activate or deactivate a listing | 200, 401, 403, 404, 422 | |
| GET | `/api/admin/item-requests` | List all item requests across all users and statuses | 200, 401, 403 | |
| DELETE | `/api/admin/reviews/{review_id}` | Delete any review | 204, 401, 403, 404, 422 | |
| GET | `/api/admin/orders` | List every order, newest first, with items, `storeName` and `sellerUserId`. Optional filters: `status`, `storeId`, `buyerUserId`; pagination: `limit` (1–500, default 100), `offset` | 200, 401, 403, 422 | |
| GET | `/api/admin/orders/{order_id}` | Get any order | 200, 401, 403, 404, 422 | |
| POST | `/api/admin/orders/{order_id}/cancel` | Cancel any `placed` or `reserved` order; reserved stock is returned and both parties are notified | 200, 401, 403, 404, 409, 422 | `OrderCancelled` |

## 11. Shopping Cart APIs

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| GET | `/api/cart` | Load the authenticated buyer's saved cart | 200, 401, 403 | |
| PUT | `/api/cart` | Replace the authenticated buyer's saved cart | 200, 401, 403, 404, 422 | |

The frontend restores the buyer's cart on sign-in and saves additions, quantity changes, and removals. Guest carts are merged on sign-in, keeping the higher quantity for products present in both carts. Checkout submits one order per store. Order creation removes purchased quantities from the saved cart in the same transaction. Unavailable products remain visible for removal.

## 12. Report APIs

Sustainability reports for SDG 12. Every report requires a buyer, seller or admin token, and the data returned depends on the signed-in user's role: admins see the whole marketplace, sellers see their own stores, and buyers see their own purchases. The role and user always come from the token, never from the request. See [Sustainability_Reports.md](Sustainability_Reports.md) for what each figure measures.

| Method | Endpoint | Description | Status Codes | Event published |
|---|---|---|---|---|
| GET | `/api/reports/marketplace-activity` | Listings, orders, order value and quantities | 200, 401, 403 | |
| GET | `/api/reports/food-recovery` | Quantities sold through completed orders, by product and unit | 200, 401, 403 | |
| GET | `/api/reports/inventory-utilization` | Available and reserved stock with best-before dates (admins and sellers; buyers get an empty list) | 200, 401, 403 | |
| GET | `/api/reports/regional-impact` | Completed sales grouped by store region | 200, 401, 403 | |
