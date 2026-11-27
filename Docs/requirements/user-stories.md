# User Stories: Virtual Farmers Market

> **Status:** draft prepared with Claude Code from the implemented system, for the team to review and adapt before submission (see the AI section of the root README). Priorities are a proposal for the team to confirm.

Each story maps to a functional requirement in [requirements.md](requirements.md). Acceptance criteria describe what must be true for the story to be done. The [traceability table](#traceability) at the end links each story to its requirement, priority and acceptance tests.

**Priority:** **Must** = needed for the core buy-and-sell flow, **Should** = important but the marketplace works without it, **Could** = nice to have.

## Accounts and stores

**US-01 (FR-01): Register and log in** · *Must*
As a **buyer or seller**, I want to create an account and log in, so that I can buy or sell food on the marketplace.
- A new account is created with the chosen role; a username or email already in use is rejected.
- Logging in with the right password signs me in; a wrong password shows an error.
- A seller can create their account and first store in one form.

**US-02 (FR-02): Manage my stores** · *Must*
As a **seller**, I want to create and edit my stores with a pickup address, so that buyers know where to collect their orders.
- I can create, rename and deactivate only my own stores.
- A deactivated store's products are no longer shown to buyers.

**US-21 (FR-19): Update my profile** · *Should*
As a **buyer or seller**, I want to update my account details, so that sellers and buyers have the right information to reach me.
- I can change my email address.
- As a buyer, I can save my address; as a seller, I can update my profile.
- An email address already used by another account is rejected.
- My changes are still there after I log out and back in.

## Listing and buying food

**US-03 (FR-03): List surplus food** · *Must*
As a **seller**, I want to list my products with a price, unit, quantity and best-before date, so that buyers can order food I would otherwise waste.
- A listing can contain several products, each with its own stock.
- Invalid values (e.g. a negative price) are rejected.
- I can edit or deactivate only my own listings and products; a deactivated listing is no longer shown to buyers.
- I am notified that my listing is live, and buyers whose requests it may match are notified too.

**US-04 (FR-04): Find food quickly** · *Must*
As a **buyer**, I want to search and filter the marketplace, so that I can find what I need nearby, cheaply or on sale.
- I can search by name and filter by category, store, city, price and "on sale".
- I can sort by newest, price, name, biggest discount or store rating, and page through the results.
- Only products I can actually order are shown.

**US-05 (FR-05): Build a cart** · *Must*
As a **buyer**, I want to add products to a cart and see how many of each I have, so that I can order several things at once.
- Adding a product checks the current stock.
- If none are left, or my cart already has all of them, I see a message explaining why.
- Successful adds are confirmed on the button, and each product card shows how many are in my cart.
- My cart is saved on the server, so it is still there after I refresh the page or log in on another device.

**US-06 (FR-06, FR-07): Place an order** · *Must*
As a **buyer**, I want to place an order and quickly learn whether the food is reserved for me, so that I can go and pick it up.
- The order is accepted immediately with status `placed`, at the current sale prices.
- Within a few seconds I am notified, without reloading the page, that it is `reserved` (every item is in stock) or `cancelled` with the reason.
- The seller is notified of the new order.

**US-07a (FR-08): Hand over an order** · *Must*
As a **seller**, I want to mark an order as picked up or cancel it, so that my stock levels stay correct.
- Completing an order removes the reserved stock and creates a receipt; cancelling returns the stock.
- A card order can only be handed over once it is paid.
- The buyer is notified.
- A finished order cannot be completed or cancelled again.

**US-07b (FR-08): Cancel my order** · *Must*
As a **buyer**, I want to cancel an order I no longer need, so that the food can be sold to someone else.
- I can cancel my own order while it is still `placed` or `reserved`, and the stock goes back on sale.
- I cannot see or cancel another buyer's order.
- The seller is notified.

**US-19 (FR-06, FR-08): See my orders** · *Must*
As a **buyer**, I want to see my orders and their status, so that I know what to pick up and what I have bought.
- My dashboard lists only my orders, with the store, items, total and status, and I can filter them (active, completed, cancelled or failed).
- A reserved order shows how long I have left to pick it up.
- A completed order has a receipt with the correct total and products. *(Available through the API; not yet shown in the UI.)*

**US-08 (FR-09): Release unclaimed food** · *Must*
As a **seller**, I want reservations that are not picked up within an hour to expire, so that the food goes back on sale instead of going to waste.
- After one hour, a reserved order becomes `expired` and its stock is available again.
- The buyer and seller are both notified.

**US-22 (FR-08): Follow my store's orders** · *Must*
As a **seller**, I want to see the orders for my store in one place, so that I can prepare them on time.
- My dashboard lists only orders for my store, with their status and how they are paid, and lets me complete them.

**US-23 (FR-14): See my store's reviews** · *Should*
As a **seller**, I want to see the reviews buyers have left for my store, so that I can learn from their feedback.
- My dashboard shows the rating and comment of each review of my store.

## Reducing food waste (SDG 12)

**US-09 (FR-10): Discount food** · *Must*
As a **seller**, I want to put a percentage discount on a product, so that it sells before its best-before date.
- The product stands out in the marketplace with its discount, sale price and saving.
- Buyers are charged the sale price.
- Invalid discounts are rejected, and removing a promotion returns the product to its normal price.

**US-10 (FR-11): Keep expired food off sale** · *Must*
As a **buyer**, I want to only see food that is still within its best-before date, so that I never order food past it.
- Products are sellable until the end of their best-before day, then hidden from buyers.
- Ordering one that has just passed its date is refused with a clear message.

**US-11 (FR-11): Be warned before food expires** · *Should*
As a **seller**, I want to be warned when an in-stock product is close to its best-before date, so that I can discount it in time.
- I am notified once per product and date, the day before and on the day itself.
- The message recommends creating a promotion, or a bigger discount if one already exists.

**US-12 (FR-12): Ask for food that is not listed** · *Should*
As a **buyer**, I want to request an item that no one is selling, so that sellers with surplus can offer it to me.
- Every active seller is notified of my request; I am told how many sellers were notified.
- When a new listing may match my request (and is within my maximum price), I am notified.

**US-20 (FR-12): Manage my item requests** · *Should*
As a **buyer**, I want to edit or cancel my item requests, so that sellers only see what I still need.
- My dashboard lists my requests and their status.
- I can change the item, description, quantity, unit and maximum price of an open request, or cancel it.
- Only open requests can be changed.

**US-13 (FR-15): See the impact** · *Should*
As a **buyer, seller or admin**, I want reports on food sold, inventory use and regional impact, so that I can see how much food is being recovered.
- Each role sees only its own data (buyers: their purchases; sellers: their stores; admins: everything).

## Communication and trust

**US-14 (FR-13): Stay informed** · *Should*
As a **user**, I want to receive personalised notifications as things happen, so that I don't have to keep checking.
- New notifications pop up live without reloading, and an unread count is shown.
- I can open the related page from a notification and mark notifications as read.

**US-15 (FR-14): Review a store** · *Should*
As a **buyer**, I want to review a store from one of my completed orders, so that other buyers can choose trustworthy sellers.
- I can leave a rating of 1 to 5 stars and an optional comment.
- I can leave one review per store; reviewing the same store again edits my existing review.
- I can delete my review. *(Available through the API; not yet shown in the UI.)*
- *Note:* the UI only offers a review from a completed order, but the API does not yet check that the buyer bought from the store.

## Administration

**US-16a (FR-16): Manage accounts** · *Should*
As an **admin**, I want to manage user accounts, so that I can remove people who misuse the marketplace.
- I can see every user and deactivate or reactivate their account; a deactivated user cannot log in.
- I can create another admin account.

**US-16b (FR-16): Moderate listings and reviews** · *Should*
As an **admin**, I want to remove listings and reviews that break the rules, so that buyers can trust what they see.
- I can deactivate or reactivate any listing.
- I can delete any review.
- I can see every item request.

**US-16c (FR-16, FR-17): Oversee orders and events** · *Should*
As an **admin**, I want to see every order and every event, so that I can resolve problems and investigate what happened.
- I can list every order with filters (status, store, buyer) and cancel any unfinished order; the stock is returned and both parties are notified.
- I can view the audit log of all events, and each event appears in it once, even if it was delivered more than once.
- Non-admin users cannot use any of these admin features.

## Security

**US-17 (NFR-01): Expire my session safely** · *Should*
As a **user**, I want to be logged out with a clear message when my session expires, so that the app does not break and my account stays secure.
- When my login expires, I see a "Session expired" message once and am logged out.
- If I was on a page that needs a login, I log in again and return to the same page.

## Payments

**US-18 (FR-18): Pay by card** · *Should*
As a **buyer**, I want to pay for my order by card when I check out, so that pickup is quick.
- I can choose card or pay at pickup. Invalid card details are explained before the order is placed.
- I am only charged once the food is reserved for me, and I am told when the payment goes through.
- If my card is declined, I am told why, the order is cancelled and the food goes back on sale.
- If a paid order is cancelled or not picked up, I am refunded.
- (Demo: test cards are listed in the README; no real card is charged.)

## Out of scope

These were considered (some appear in the project proposal) but are not part of this release:

- **Requesting or disputing reviews:** the proposal described sellers requesting a review from a buyer and asking a moderator to review an unfair one. Admins can delete reviews (US-16b), but there is no request or dispute flow.
- **Delivery:** orders are picked up from the seller's store; there is no delivery option.
- **Real payments:** card payments are simulated with test cards (US-18).
- **Distance-based search:** buyers can filter by city (US-04), but not by distance from their location.

## Traceability

Acceptance tests refer to the IDs in [UATTestResults.md](../quality/test-results/UATTestResults.md). "—" means no acceptance test covers the story yet.

| Story | Title | Requirement | Priority | Acceptance tests |
|---|---|---|---|---|
| US-01 | Register and log in | FR-01 | Must | UAT-USER-001 |
| US-02 | Manage my stores | FR-02 | Must | UAT-07 |
| US-03 | List surplus food | FR-03 | Must | UAT-SELLER-001, UAT-04, UAT-19 |
| US-04 | Find food quickly | FR-04 | Must | UAT-01, UAT-05 |
| US-05 | Build a cart | FR-05 | Must | UAT-06, UAT-12 |
| US-06 | Place an order | FR-06, FR-07 | Must | UAT-BUYER-001, UAT-06, UAT-10 |
| US-07a | Hand over an order | FR-08 | Must | UAT-02, UAT-13 |
| US-07b | Cancel my order | FR-08 | Must | UAT-06, UAT-11 |
| US-08 | Release unclaimed food | FR-09 | Must | — |
| US-09 | Discount food | FR-10 | Must | UAT-08, UAT-09 |
| US-10 | Keep expired food off sale | FR-11 | Must | — |
| US-11 | Be warned before food expires | FR-11 | Should | — |
| US-12 | Ask for food that is not listed | FR-12 | Should | UAT-15 |
| US-13 | See the impact | FR-15 | Should | UAT-21 |
| US-14 | Stay informed | FR-13 | Should | UAT-18 |
| US-15 | Review a store | FR-14 | Should | UAT-16 |
| US-16a | Manage accounts | FR-16 | Should | — |
| US-16b | Moderate listings and reviews | FR-16 | Should | — |
| US-16c | Oversee orders and events | FR-16, FR-17 | Should | UAT-20 |
| US-17 | Expire my session safely | NFR-01 | Should | — |
| US-18 | Pay by card | FR-18 | Should | — |
| US-19 | See my orders | FR-06, FR-08 | Must | UAT-BUYER-001, UAT-13 |
| US-20 | Manage my item requests | FR-12 | Should | UAT-15 |
| US-21 | Update my profile | FR-19 | Should | UAT-USER-001 |
| US-22 | Follow my store's orders | FR-08 | Must | UAT-02 |
| US-23 | See my store's reviews | FR-14 | Should | UAT-16 |
