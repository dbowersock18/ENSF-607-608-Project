# SQL Operations: Execution Results

Results of running [`database/sql_operations_queries.sql`](../../database/sql_operations_queries.sql) on the MySQL test database after loading `database/schema.sql` and `database/seed.sql`. The data changes (20–25) run inside a transaction that is rolled back at the end, so the data is unchanged afterwards. Up to 8 rows are shown per result.

**Run:** November 27, 2026, MySQL 8.4.11, market date 2026-11-27. The same file is executed by `backend/tests/integration/test_database.py::test_every_operation_and_stored_procedure_runs`.

## 01: Find food items currently available to purchase.

48 row(s)

| product_id | product_name | category | store_name | quantity_available | unit |
|---|---|---|---|---|---|
| 13 | Apple Butter | Preserves | Foothills Fruit and Preserves | 9.000 | jar |
| 39 | Apple Danish | Bakery | Old Strathcona Bakehouse | 5.000 | pack |
| 8 | Apples | Fruit | Foothills Fruit and Preserves | 14.000 | kg |
| 27 | Baby Spinach | Vegetables | Bow Valley Greenhouse | 10.000 | bag |
| 37 | Baguette | Bakery | Old Strathcona Bakehouse | 12.000 | each |
| 18 | Blueberry Muffins | Bakery | Neighbourhood Bread Basket | 7.000 | pack |
| 11 | Bruised Apples | Fruit | Foothills Fruit and Preserves | 10.000 | kg |
| 38 | Butter Croissants | Bakery | Old Strathcona Bakehouse | 6.000 | pack |
| … 40 more |  |  |  |  |  | 

## 02: Check available and reserved quantities for one product.

1 row(s)

| product_id | name | quantity_available | quantity_reserved | unit |
|---|---|---|---|---|
| 1 | Carrots | 18.500 | 0.000 | kg |

## 03: Find listings created within the last 24 hours.

17 row(s)

| listing_id | title | store_name | is_active | created_at |
|---|---|---|---|---|
| 17 | Downtown day-old | Bread Basket Downtown | 1 | 2026-11-28 00:06 |
| 16 | Holiday baking | Neighbourhood Bread Basket | 0 | 2026-11-28 00:06 |
| 15 | Fresh berries | Three Sisters Berry Farm | 1 | 2026-11-28 00:06 |
| 14 | Pickles | Nose Creek Honey Co. | 1 | 2026-11-28 00:06 |
| 13 | Honey and jams | Nose Creek Honey Co. | 1 | 2026-11-28 00:06 |
| 12 | Pastries | Old Strathcona Bakehouse | 1 | 2026-11-28 00:06 |
| 11 | Sourdough | Old Strathcona Bakehouse | 1 | 2026-11-28 00:06 |
| 10 | Squash and pumpkins | Red Deer River Farm | 1 | 2026-11-28 00:06 |
| … 9 more |  |  |  |  | 

## 04: Count orders created during the selected month.

1 row(s)

| month_start | next_month_start | orders_created |
|---|---|---|
| 2026-11-01 | 2026-12-01 | 30 |

## 05: Rank sellers by completed order value.

8 row(s)

| seller_user_id | seller_name | completed_order_count | completed_order_value |
|---|---|---|---|
| 19 | Nose Creek Honey Co. | 3 | 54.00 |
| 16 | Bow Valley Greenhouse | 4 | 51.73 |
| 20 | Three Sisters Berry Farm | 2 | 43.00 |
| 15 | Neighbourhood Bakery | 3 | 31.50 |
| 18 | Old Strathcona Bakehouse | 2 | 29.75 |
| 14 | Foothills Orchard | 2 | 22.25 |
| 17 | Red Deer River Farm | 2 | 17.40 |
| 13 | Prairie Garden | 2 | 14.20 |

## 06: Search available products by name, category and sale price.

2 row(s)

| product_id | name | category | unit | sale_price |
|---|---|---|---|---|
| 6 | Misshapen Carrots | Vegetables | kg | 1.40 |
| 1 | Carrots | Vegetables | kg | 2.50 |

## 07: Show available products with active discounts.

10 row(s)

| product_id | name | original_price | discount_percent | sale_price | unit |
|---|---|---|---|---|---|
| 35 | Country Sourdough | 7.50 | 50.00 | 3.75 | loaf |
| 37 | Baguette | 3.50 | 50.00 | 1.75 | each |
| 7 | Swiss Chard | 1.50 | 40.00 | 0.90 | bunch |
| 38 | Butter Croissants | 7.50 | 40.00 | 4.50 | pack |
| 25 | Soft Tomatoes | 2.00 | 35.00 | 1.30 | kg |
| 15 | Sourdough Loaf | 6.00 | 30.00 | 4.20 | loaf |
| 46 | Raspberries | 6.00 | 30.00 | 4.20 | pint |
| 18 | Blueberry Muffins | 5.00 | 25.00 | 3.75 | pack |
| … 2 more |  |  |  |  |  | 

## 08: Show active stores and their pickup addresses.

8 row(s)

| store_id | store_name | street | city | province | postal_code | country |
|---|---|---|---|---|---|---|
| 1 | Prairie Garden Stand | 262 Griffin Rd W | Cochrane | AB | T4C 2B8 | Canada |
| 2 | Foothills Fruit and Preserves | 48 Southridge Dr | Okotoks | AB | T1S 2N3 | Canada |
| 3 | Neighbourhood Bread Basket | 1414 9 Ave SE | Calgary | AB | T2G 0T3 | Canada |
| 4 | Bow Valley Greenhouse | 6220 Bowness Rd NW | Calgary | AB | T3B 0E1 | Canada |
| 5 | Red Deer River Farm | 37534 Range Rd 272 | Red Deer | AB | T4E 1A1 | Canada |
| 6 | Old Strathcona Bakehouse | 8210 104 St NW | Edmonton | AB | T6E 4E6 | Canada |
| 7 | Nose Creek Honey Co. | 301 Veterans Blvd NE | Airdrie | AB | T4B 3C3 | Canada |
| 8 | Three Sisters Berry Farm | 1702 3 Ave | Canmore | AB | T1W 2H8 | Canada |

## 09: Show a buyer's order history with store names.

5 row(s)

| order_id | store_name | status | total_amount | created_at |
|---|---|---|---|---|
| 38 | Bow Valley Greenhouse | reserved | 7.25 | 2026-11-28 00:06 |
| 28 | Bread Basket Downtown | completed | 9.00 | 2026-10-18 21:06 |
| 23 | Red Deer River Farm | completed | 7.90 | 2026-11-21 21:06 |
| 12 | Bow Valley Greenhouse | completed | 12.88 | 2026-11-04 21:06 |
| 1 | Prairie Garden Stand | completed | 7.00 | 2026-10-17 21:06 |

## 10: Show order items and calculate line totals.

2 row(s)

| product_id | product_name | quantity | unit | unit_price | line_total |
|---|---|---|---|---|---|
| 1 | Carrots | 2.000 | kg | 2.50 | 5.00 |
| 2 | Kale | 1.000 | bunch | 2.00 | 2.00 |

## 11: Summarize completed orders and their total value.

1 row(s)

| completed_order_count | completed_order_value |
|---|---|
| 28 | 355.16 |

## 12: Summarize quantities sold through completed orders.

45 row(s)

| product_id | product_name | unit | quantity_sold |
|---|---|---|---|
| 13 | Apple Butter | jar | 1.000 |
| 39 | Apple Danish | pack | 1.000 |
| 8 | Apples | kg | 3.000 |
| 27 | Baby Spinach | bag | 3.000 |
| 37 | Baguette | each | 2.000 |
| 18 | Blueberry Muffins | pack | 2.000 |
| 11 | Bruised Apples | kg | 2.000 |
| 38 | Butter Croissants | pack | 1.000 |
| … 37 more |  |  |  | 

## 13: Find stores with an average rating of at least 4. Each review belongs to an order, so a store's reviews are the reviews of its orders.

7 row(s)

| store_id | store_name | review_count | average_rating |
|---|---|---|---|
| 2 | Foothills Fruit and Preserves | 1 | 5.0 |
| 7 | Nose Creek Honey Co. | 2 | 5.0 |
| 8 | Three Sisters Berry Farm | 1 | 5.0 |
| 1 | Prairie Garden Stand | 4 | 4.5 |
| 4 | Bow Valley Greenhouse | 4 | 4.5 |
| 5 | Red Deer River Farm | 2 | 4.5 |
| 6 | Old Strathcona Bakehouse | 2 | 4.5 |

## 14: Show orders belonging to a seller's stores.

5 row(s)

| order_id | store_id | status | total_amount | created_at |
|---|---|---|---|---|
| 34 | 1 | expired | 3.00 | 2026-11-14 21:06 |
| 24 | 1 | completed | 6.00 | 2026-11-22 21:06 |
| 14 | 1 | completed | 8.20 | 2026-11-07 21:06 |
| 4 | 1 | completed | 5.63 | 2026-10-23 21:06 |
| 1 | 1 | completed | 7.00 | 2026-10-17 21:06 |

## 15: Show open item requests for sellers to review.

6 row(s)

| request_id | buyer_user_id | item_name | quantity | unit | max_unit_price | status |
|---|---|---|---|---|---|---|
| 6 | 11 | Brussels Sprouts | 1.500 | kg | 6.00 | open |
| 5 | 10 | Blackcurrants | 3.000 | kg | NULL | open |
| 4 | 8 | Rhubarb | 2.000 | kg | 5.00 | open |
| 3 | 4 | Fresh Dill | 4.000 | bunch | 2.50 | open |
| 2 | 2 | Bread Rolls | 6.000 | pack | NULL | open |
| 1 | 1 | Roma Tomatoes | 10.000 | kg | 3.50 | open |

## 16: Show inventory belonging to one seller.

7 row(s)

| product_id | product_name | store_name | quantity_available | quantity_reserved | unit |
|---|---|---|---|---|---|
| 1 | Carrots | Prairie Garden Stand | 18.500 | 0.000 | kg |
| 3 | Green Beans | Prairie Garden Stand | 6.000 | 0.000 | kg |
| 2 | Kale | Prairie Garden Stand | 11.000 | 0.000 | bunch |
| 6 | Misshapen Carrots | Prairie Garden Stand | 15.000 | 0.000 | kg |
| 5 | Oversized Zucchini | Prairie Garden Stand | 7.500 | 0.000 | kg |
| 7 | Swiss Chard | Prairie Garden Stand | 8.000 | 0.000 | bunch |
| 4 | Zucchini | Prairie Garden Stand | 9.000 | 0.000 | kg |

## 17: Retrieve the receipt for an order.

1 row(s)

| order_id | total_amount | issued_at |
|---|---|---|
| 1 | 7.00 | 2026-10-17 23:06 |

## 18: Find in-stock products that have never been ordered. These are the foods most at risk of going unsold (SDG 12), so sellers may want to promote them.

3 row(s)

| product_id | product_name | store_name | quantity_available | unit | best_before |
|---|---|---|---|---|---|
| 51 | Raisin Bread | Neighbourhood Bread Basket | 3.000 | loaf | 2026-11-26 |
| 25 | Soft Tomatoes | Bow Valley Greenhouse | 6.000 | kg | 2026-11-30 |
| 5 | Oversized Zucchini | Prairie Garden Stand | 7.500 | kg | 2026-12-03 |

## 19: Price range of food buyers can order now (lowest, highest and average sale price).

1 row(s)

| available_products | lowest_sale_price | highest_sale_price | average_sale_price |
|---|---|---|---|
| 50 | 0.90 | 12.00 | 4.47 |

1 row(s)

| order_to_review |
|---|
| 28 |

## 20: Ensure that the buyer has a shopping cart. An existing cart is reused instead of creating a duplicate.

`INSERT` affected **1** row(s).

1 row(s)

| id | buyer_user_id | created_at |
|---|---|---|
| 1 | 1 | 2026-11-28 00:06 |

## 21: Create a buyer's review of a completed order.

`INSERT` affected **1** row(s).

1 row(s)

| id | order_id | buyer_user_id | store_id | rating | comment |
|---|---|---|---|---|---|
| 19 | 28 | 1 | 9 | 4 | Good produce and a convenient pickup location. |

## 22: Update the newly created review.

`UPDATE` affected **1** row(s).

1 row(s)

| id | order_id | rating | comment |
|---|---|---|---|
| 19 | 28 | 5 | Good produce and a very convenient pickup location. |

## 23: Change a product's active promotion to 20 percent.

`UPDATE` affected **1** row(s).

1 row(s)

| promotion_id | name | discount_percent | sale_price |
|---|---|---|---|
| 2 | Sourdough Loaf | 20.00 | 4.80 |

## 24: Delete the review created.

`DELETE` affected **1** row(s).

1 row(s)

| remaining_demo_reviews |
|---|
| 0 |

## 25: Remove item requests that buyers have cancelled.

1 row(s)

| cancelled_requests_before |
|---|
| 2 |

`DELETE` affected **2** row(s).

2 row(s)

| status | requests |
|---|---|
| fulfilled | 2 |
| open | 6 |

## 26: Stored procedure with an input parameter: food close to its best-before date. Lists in-stock products at active stores that are best before within p_days days (from the market date), with any active discount, so sellers can act before the food goes to waste (SDG 12).

Procedure created.

8 row(s)

| product_id | product_name | store_name | best_before | days_left | quantity_available | unit | discount_percent |
|---|---|---|---|---|---|---|---|
| 39 | Apple Danish | Old Strathcona Bakehouse | 2026-11-29 | 2 | 5.000 | pack | 0.00 |
| 37 | Baguette | Old Strathcona Bakehouse | 2026-11-29 | 2 | 12.000 | each | 50.00 |
| 18 | Blueberry Muffins | Neighbourhood Bread Basket | 2026-11-29 | 2 | 7.000 | pack | 25.00 |
| 38 | Butter Croissants | Old Strathcona Bakehouse | 2026-11-29 | 2 | 6.000 | pack | 40.00 |
| 35 | Country Sourdough | Old Strathcona Bakehouse | 2026-11-29 | 2 | 10.000 | loaf | 50.00 |
| 46 | Raspberries | Three Sisters Berry Farm | 2026-11-29 | 2 | 10.000 | pint | 30.00 |
| 15 | Sourdough Loaf | Neighbourhood Bread Basket | 2026-11-29 | 2 | 8.000 | loaf | 30.00 |
| 7 | Swiss Chard | Prairie Garden Stand | 2026-11-29 | 2 | 8.000 | bunch | 40.00 |

## 27: Stored procedure: food recovered through completed orders, by category. Summarizes how much surplus food was sold instead of wasted (SDG 12).

Procedure created.

4 row(s)

| category | completed_orders | quantity_sold | sales_value |
|---|---|---|---|
| Vegetables | 12 | 46.250 | 120.66 |
| Bakery | 8 | 18.000 | 94.25 |
| Preserves | 6 | 11.000 | 79.50 |
| Fruit | 5 | 12.500 | 60.75 |
