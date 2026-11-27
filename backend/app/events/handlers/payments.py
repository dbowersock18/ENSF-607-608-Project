# Payment consumer
# Charges card orders through the mock gateway (app/services/payment_gateway.py):
#   OrderReserved  -> card order with a pending payment: charge the card
#                       approved -> payment "paid",                    publishes PaymentSucceeded
#                       declined -> payment "declined", order "payment-failed", publishes PaymentFailed
#                                   (the inventory consumer then releases the reserved stock)
#   OrderRejected  -> the card payment is cancelled (never charged: there was not enough stock)
#   OrderCancelled -> a paid card payment is refunded; one not charged yet is cancelled
#   OrderExpired   -> a paid card payment is refunded
# Orders paid at pickup are left alone.
#
# The card is charged only after the stock is reserved, so a buyer is never charged for
# food that is not available. If the charge fails, releasing the stock undoes the
# reservation (a compensating action).
#
# Each handler locks the order and its payment and checks their status first, so a
# redelivered event never charges or refunds a card twice.
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import orders as orders_repo
from app.repositories import payments as payments_repo
from app.services import payment_gateway


def charge_reserved_order(event: Event, bus: EventBus) -> None:
    order_id = event.payload["order_id"]

    with engine.begin() as connection:
        # Lock the order first, in the same order as the other consumers, to avoid deadlocks.
        order = orders_repo.get_order(connection, order_id, lock=True)
        payment = payments_repo.get_payment(connection, order_id, lock=True)

        # Only charge reserved card orders that have not been charged yet. This skips
        # redeliveries, pay-at-pickup orders, and orders cancelled before this ran.
        if (order is None or payment is None or order["status"] != "reserved"
                or payment["method"] != "card" or payment["status"] != "pending"):
            return

        result = payment_gateway.charge(payment["gateway_token"], order["total_amount"])

        if result.approved:
            payments_repo.update_status(connection, order_id, "paid")
            outcome = Event(name=EventName.PAYMENT_SUCCEEDED, payload=event.payload)
        else:
            payments_repo.update_status(connection, order_id, "declined", result.reason)
            orders_repo.update_status(connection, order_id, "payment-failed",
                                      f"Payment declined: {result.reason}")
            outcome = Event(name=EventName.PAYMENT_FAILED,
                            payload={**event.payload, "reason": result.reason})

    # Publish after the commit, so the next consumers see the new statuses.
    bus.publish(outcome)


def cancel_payment(event: Event, bus: EventBus) -> None:
    # OrderRejected / OrderCancelled / OrderExpired: give back a card payment that was already
    # taken, or cancel one that was not charged yet (the order never reached "reserved").
    order_id = event.payload["order_id"]

    with engine.begin() as connection:
        orders_repo.get_order(connection, order_id, lock=True)
        payment = payments_repo.get_payment(connection, order_id, lock=True)
        if payment is None or payment["method"] != "card":
            return
        if payment["status"] == "paid":
            # The mock gateway has nothing to call; a real one would refund the charge here.
            payments_repo.update_status(connection, order_id, "refunded")
        elif payment["status"] == "pending":
            payments_repo.update_status(connection, order_id, "cancelled")
