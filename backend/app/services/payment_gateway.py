# Mock card payment gateway
# Stands in for a real payment provider so the payment flow can be demonstrated without
# charging real cards. It works in two steps, like a real gateway:
#   1. tokenize(): the API checks the card details and swaps them for a token. Only the
#      token, the brand and the last four digits are kept; the card number and CVC are not.
#   2. charge(): the payment consumer charges the token once the stock is reserved.
#
# Test cards (any future expiry date, any 3-digit CVC):
#   4242 4242 4242 4242  -> approved
#   4000 0000 0000 0002  -> declined ("Your card was declined")
#   4000 0000 0000 9995  -> declined ("Insufficient funds")
# Any other number that passes the card number check (Luhn) is approved.
#
# A real gateway keeps the card on its own servers and decides the outcome when charging;
# this mock records the outcome of the test card in the token instead.
import re
from dataclasses import dataclass
from uuid import uuid4

from app.core.dates import market_today
from app.services.errors import BadRequestError

DECLINES = {
    "4000000000000002": ("declined", "Your card was declined"),
    "4000000000009995": ("insufficient", "Insufficient funds"),
}
REASONS = {code: reason for code, reason in DECLINES.values()}


@dataclass
class CardToken:
    token: str
    brand: str
    last4: str


@dataclass
class ChargeResult:
    approved: bool
    reason: str | None = None


def luhn_valid(number: str) -> bool:
    # The checksum every real card number satisfies; catches typos.
    total = 0
    for position, digit in enumerate(reversed(number)):
        value = int(digit)
        if position % 2 == 1:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return total % 10 == 0


def card_brand(number: str) -> str:
    if number.startswith("4"):
        return "Visa"
    if re.match(r"5[1-5]|2(2[2-9]|[3-6]\d|7[01]|720)", number):
        return "Mastercard"
    if re.match(r"3[47]", number):
        return "Amex"
    return "Card"


def tokenize(card_number: str | None, expiry: str | None, cvc: str | None) -> CardToken:
    # Error messages never repeat the card number, so it cannot end up in logs or responses.
    number = re.sub(r"[\s-]", "", card_number or "")
    if not re.fullmatch(r"\d{12,19}", number) or not luhn_valid(number):
        raise BadRequestError("Enter a valid card number")

    match = re.fullmatch(r"(\d{2})/(\d{2})", (expiry or "").strip())
    if not match or not 1 <= int(match.group(1)) <= 12:
        raise BadRequestError("Enter the card expiry date as MM/YY")
    month, year = int(match.group(1)), 2000 + int(match.group(2))
    today = market_today()
    # A card is valid until the end of its expiry month.
    if (year, month) < (today.year, today.month):
        raise BadRequestError("This card has expired")

    if not re.fullmatch(r"\d{3,4}", (cvc or "").strip()):
        raise BadRequestError("Enter the 3 or 4 digit security code (CVC)")

    outcome = DECLINES.get(number, ("ok", None))[0]
    return CardToken(token=f"tok_{outcome}_{uuid4().hex[:16]}", brand=card_brand(number), last4=number[-4:])


def charge(token: str, amount) -> ChargeResult:
    # Charge the card behind the token. The amount is not checked by this mock.
    outcome = token.split("_")[1] if token.count("_") >= 2 else "ok"
    if outcome in REASONS:
        return ChargeResult(approved=False, reason=REASONS[outcome])
    return ChargeResult(approved=True)
