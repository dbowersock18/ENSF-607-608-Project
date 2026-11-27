# Dates in the market's own time zone
from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.core.config import settings


def market_today() -> date:
    # Today's date in Calgary (settings.market_timezone). A product's best-before date is
    # a local calendar date, so "past its best-before date" must use the local date: using
    # UTC would hide products from about 5 pm the day before.
    return datetime.now(ZoneInfo(settings.market_timezone)).date()


def is_past_best_before(best_before: date | None, today: date | None = None) -> bool:
    # A product can still be sold on its best-before date; it is past it from the next day.
    return best_before is not None and best_before < (today or market_today())
