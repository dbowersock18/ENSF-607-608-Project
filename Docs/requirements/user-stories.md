# User Stories: Virtual Farmers Market

> **Status:** draft prepared with Claude Code from the implemented system, for the team to review and adapt before submission (see the AI section of the root README).

Each story maps to a functional requirement in [requirements.md](requirements.md). Acceptance criteria describe what must be true for the story to be done.

## Accounts and stores

**US-01 (FR-01): Register and log in**
As a **buyer or seller**, I want to create an account and log in, so that I can buy or sell food on the marketplace.
- A new account is created with the chosen role; a username or email already in use is rejected.
- Logging in with the right password signs me in; a wrong password shows an error.
- A seller can create their account and first store in one form.

**US-02 (FR-02): Manage my stores**
As a **seller**, I want to create and edit my stores with a pickup address, so that buyers know where to collect their orders.
- I can create, rename and deactivate only my own stores.
- A deactivated store's products are no longer shown to buyers.

## Listing and buying food

**US-03 (FR-03): List surplus food**
As a **seller**, I want to list my products with a price, unit, quantity and best-before date, so that buyers can order food I would otherwise waste.
- A listing can contain several products, each with its own stock.
- Invalid values (e.g. a negative price) are rejected.
- I am notified that my listing is live, and buyers whose requests it may match are notified too.

**US-04 (FR-04): Find food quickly**
As a **buyer**, I want to search and filter the marketplace, so that I can find what I need nearby, cheaply or on sale.
- I can search by name and filter by category, store, city, price and "on sale".
- I can sort by newest, price, name, biggest discount or store rating, and page through the results.
- Only products I can actually order are shown.

**US-05 (FR-05): Build a cart**
As a **buyer**, I want to add products to a cart and see how many of each I have, so that I can order several things at once.
- Adding a product checks the current stock.
- If none are left, or my cart already has all of them, I see a message explaining why.
- Successful adds are confirmed on the button, and each product card shows how many are in my cart.

**US-06 (FR-06, FR-07): Place an order**
As a **buyer**, I want to place an order and quickly learn whether the food is reserved for me, so that I can go and pick it up.
- The order is accepted immediately with status `placed`, at the current sale prices.
- Within moments it becomes `reserved` if every item is in stock, or `cancelled` with the reason if not, and I am notified either way.
- The seller is notified of the new order.

**US-07 (FR-08): Hand over or cancel an order**
As a **seller**, I want to mark an order as picked up or cancel it, so that my stock levels stay correct.
As a **buyer**, I want to cancel an order I no longer need, so that the food can be sold to someone else.
- Completing an order removes the reserved stock and creates a receipt; cancelling returns the stock.
- The other party is notified.
- A finished order cannot be completed or cancelled again.

**US-08 (FR-09): Release unclaimed food**
As a **seller**, I want reservations that are not picked up within an hour to expire, so that the food goes back on sale instead of going to waste.
- After one hour, a reserved order becomes `expired` and its stock is available again.
- The buyer and seller are both notified.

## Reducing food waste (SDG 12)

**US-09 (FR-10): Discount food**
As a **seller**, I want to put a percentage discount on a product, so that it sells before its best-before date.
- The product stands out in the marketplace with its discount, sale price and saving.
- Buyers are charged the sale price.

**US-10 (FR-11): Keep expired food off sale**
As a **buyer**, I want to only see food that is still within its best-before date, so that I never order food past it.
- Products are sellable until the end of their best-before day, then hidden from buyers.
- Ordering one that has just passed its date is refused with a clear message.

**US-11 (FR-11): Be warned before food expires**
As a **seller**, I want to be warned when an in-stock product is close to its best-before date, so that I can discount it in time.
- I am notified once per product and date, the day before and on the day itself.
- The message recommends creating a promotion, or a bigger discount if one already exists.

**US-12 (FR-12): Ask for food that is not listed**
As a **buyer**, I want to request an item that no one is selling, so that sellers with surplus can offer it to me.
- Every active seller is notified of my request; I am told how many sellers were notified.
- When a new listing may match my request (and is within my maximum price), I am notified.

**US-13 (FR-15): See the impact**
As a **seller or admin**, I want reports on food sold, inventory use and regional impact, so that I can see how much food is being recovered.
- Each role sees only its own data (sellers: their stores; buyers: their purchases; admins: everything).

## Communication and trust

**US-14 (FR-13): Stay informed**
As a **user**, I want to receive personalised notifications as things happen, so that I don't have to keep checking.
- New notifications pop up live without reloading, and an unread count is shown.
- I can open the related page from a notification and mark notifications as read.

**US-15 (FR-14): Review a store**
As a **buyer**, I want to review a store I bought from, so that other buyers can choose trustworthy sellers.
- I can leave one review per store, and edit or delete it.

## Administration

**US-16 (FR-16, FR-17): Oversee the marketplace**
As an **admin**, I want to manage users, listings, reviews and orders and see every event, so that I can keep the marketplace safe and investigate problems.
- I can deactivate users and listings, delete reviews, and cancel any unfinished order (stock is returned and both parties are notified).
- I can list every order with filters, and view the audit log of all events.

## Security

**US-17 (NFR-01): Expire my session safely**
As a **user**, I want to be logged out with a clear message when my session expires, so that the app does not break and my account stays secure.
- When my login expires, I see a "Session expired" message once and am logged out.
- If I was on a page that needs a login, I log in again and return to the same page.

## Payments

**US-18 (FR-18): Pay by card**
As a **buyer**, I want to pay for my order by card when I check out, so that pickup is quick.
- I can choose card or pay at pickup. Invalid card details are explained before the order is placed.
- I am only charged once the food is reserved for me, and I am told when the payment goes through.
- If my card is declined, I am told why, the order is cancelled and the food goes back on sale.
- If a paid order is cancelled or not picked up, I am refunded.
- (Demo: test cards are listed in the README; no real card is charged.)
