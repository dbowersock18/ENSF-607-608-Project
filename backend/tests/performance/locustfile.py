from locust import HttpUser, task, between


class MarketplaceUser(HttpUser):
    # Restrict performance testing to the local test backend.
    host = "http://127.0.0.1:8001"

    # Simulate realistic pauses between user requests.
    wait_time = between(1, 3)

    def on_start(self):
        # Prevent accidental testing against another environment.
        if self.host != "http://127.0.0.1:8001":
            self.environment.runner.quit()
            raise RuntimeError("Unsafe performance test target")

        self.product_id = None

    # PERF-01: Browse the marketplace catalog.
    @task(4)
    def browse_catalog(self):
        with self.client.get(
            "/api/products/catalog",
            params={"pageSize": 100},
            name="PERF-01 Browse catalog",
            catch_response=True,
            timeout=10,
        ) as response:
            if response.status_code != 200:
                response.failure("Catalog request failed")
                return

            items = response.json()["items"]

            # NFR-04: Maximum 100 products per request.
            if len(items) > 100:
                response.failure("Catalog page exceeds 100 products")
                return

            # Save a valid product ID for the product details test.
            if items:
                self.product_id = items[0]["id"]

    # PERF-02: Retrieve marketplace listings.
    @task(2)
    def browse_listings(self):
        self.client.get(
            "/api/listings",
            name="PERF-02 Browse listings",
            timeout=10,
        )

    # PERF-03: Search for products.
    @task(3)
    def search_products(self):
        self.client.get(
            "/api/products/catalog",
            params={"q": "carrots"},
            name="PERF-03 Search products",
            timeout=10,
        )

    # PERF-04: Retrieve individual product details.
    @task(1)
    def view_product(self):
        if self.product_id is not None:
            self.client.get(
                f"/api/products/{self.product_id}",
                name="PERF-04 View product",
                timeout=10,
            )