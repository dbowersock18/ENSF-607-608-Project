# Conceptual-to-Logical Mapping

In this document we explain how the conceptual model maps to the relational model.

## Listing–Product

A listing contains multiple products, and each product belongs to one listing. This one-to-many relationship is implemented with `products.listing_id`, a non-null foreign key referencing `listings.id`. Product details such as price, unit and best-before date belong to the product rather than the listing. Products are specific to their listing, rather than shared between sellers.

The API requires at least one product when creating a listing. The foreign key alone does not prevent an empty listing.

## Order–Product through Order Item

An order contains multiple products, and a product can appear in multiple orders. This many-to-many relationship becomes the `order_items` table, with composite primary key (`order_id`, `product_id`) and foreign keys to `orders` and `products`.

Each order item stores the quantity, purchase price, product name and unit at checkout, preserving the transaction details if the product later changes. The composite key prevents duplicate products within an order. The application requires at least one item and checks that all items belong to the order's store.

## User profiles

Common account information is stored in `users`. Buyer and Seller profiles are separate tables whose `user_id` is both their primary key and a foreign key to `users.id`. Each profile belongs to exactly one user, and a user can have at most one profile of each type.

The `admins` table has its own primary key and a unique `user_id` foreign key. Admin creation also creates Buyer and Seller profiles, so profile membership can overlap. Permissions depend on `users.role`. Registration code creates the appropriate profiles; SQL does not enforce that a user's role matches their profile rows.

## Addresses

The conceptual address components become separate columns in `addresses`: street, city, province, postal code and country. `owner_user_id` references `users.id`, allowing one user to own multiple address records.

Buyer and Seller profiles each have an optional `address_id`. These foreign keys are not unique, so SQL does not make profile-to-address relationships one-to-one. Application code checks address ownership.

Each store requires an address through a non-null, unique `stores.address_id`, meaning an address row can serve at most one store. Store creation makes a separate pickup address row owned by the seller. Different rows can still describe the same physical location. Orders preserve their original pickup details in `deliveries` rather than relying on the store's current address.