"""Calendar events for every month (1-12) and +/- 5-day costume window matching."""

import datetime as dt

WINDOW_DAYS = 5


def _easter_sunday(year):
    """Anonymous Gregorian Easter algorithm (returns datetime.date)."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(year, month, day)


def _nth_weekday(year, month, weekday, n):
    """Returns nth occurrence (1-indexed) of weekday (0=Mon..6=Sun) in month."""
    first = dt.date(year, month, 1)
    delta = (weekday - first.weekday()) % 7
    return first + dt.timedelta(days=delta + (n - 1) * 7)


# Canonical ordered list of seasonal event costumes (covering every month 1..12)
EVENT_CATALOG = (
    ("new_year", "New Year's Day", 1, "Party Hat"),
    ("valentine", "Valentine's Day", 2, "Heart Headband"),
    ("st_patrick", "St. Patrick's Day", 3, "Mini Top Hat"),
    ("easter", "Easter", 4, "Bunny Headband"),
    ("earth_day", "Earth Day", 4, "Leaf Sprout"),
    ("may_day", "May Day", 5, "Blossom Crown"),
    ("summer", "Summer Solstice", 6, "Sun Hat"),
    ("midsummer", "Mid-Summer", 7, "Star Crown"),
    ("cat_day", "Int'l Cat Day", 8, "Cat Crown"),
    ("autumn", "Autumn Equinox", 9, "Cozy Beret"),
    ("halloween", "Halloween", 10, "Witch Hat"),
    ("thanksgiving", "Thanksgiving", 11, "Harvest Hat"),
    ("christmas", "Christmas", 12, "Santa & Scarf"),
)

EVENT_IDS = tuple(item[0] for item in EVENT_CATALOG)
EVENT_META = {
    eid: {"id": eid, "name": name, "month": month, "costume": costume}
    for eid, name, month, costume in EVENT_CATALOG
}


def events_for_year(year):
    """Returns list of (date, event_id, event_name, costume_label) for a calendar year."""
    return [
        (dt.date(year, 1, 1), "new_year", "New Year's Day", "Party Hat"),
        (dt.date(year, 2, 14), "valentine", "Valentine's Day", "Heart Headband"),
        (dt.date(year, 3, 17), "st_patrick", "St. Patrick's Day", "Mini Top Hat"),
        (_easter_sunday(year), "easter", "Easter", "Bunny Headband"),
        (dt.date(year, 4, 22), "earth_day", "Earth Day", "Leaf Sprout"),
        (dt.date(year, 5, 1), "may_day", "May Day", "Blossom Crown"),
        (dt.date(year, 6, 21), "summer", "Summer Solstice", "Sun Hat"),
        (dt.date(year, 7, 4), "midsummer", "Mid-Summer", "Star Crown"),
        (dt.date(year, 8, 8), "cat_day", "Int'l Cat Day", "Cat Crown"),
        (dt.date(year, 9, 22), "autumn", "Autumn Equinox", "Cozy Beret"),
        (dt.date(year, 10, 31), "halloween", "Halloween", "Witch Hat"),
        (_nth_weekday(year, 11, 3, 4), "thanksgiving", "Thanksgiving", "Harvest Hat"),
        (dt.date(year, 12, 25), "christmas", "Christmas", "Santa & Scarf"),
    ]


def get_active_event(today=None, window_days=WINDOW_DAYS):
    """Returns active event within +/- window_days of today, else None.

    Checks year-1, year, year+1 so Dec/Jan boundaries match accurately.
    If two windows overlap, chooses the event with smallest |diff_days|.
    """
    ref = today or dt.date.today()
    candidates = []
    for y in (ref.year - 1, ref.year, ref.year + 1):
        for ev_date, eid, name, costume in events_for_year(y):
            diff = (ev_date - ref).days  # positive = upcoming, negative = days after
            if abs(diff) <= window_days:
                candidates.append((abs(diff), diff, ev_date, eid, name, costume))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], item[1] < 0))
    _, diff, ev_date, eid, name, costume = candidates[0]
    return {
        "id": eid,
        "name": name,
        "costume": costume,
        "date": ev_date.isoformat(),
        "days_until": diff,
    }


def get_next_event(today=None):
    """Returns the next upcoming event (days_until >= 0) for UI status."""
    ref = today or dt.date.today()
    best = None
    for y in (ref.year, ref.year + 1):
        for ev_date, eid, name, costume in events_for_year(y):
            diff = (ev_date - ref).days
            if diff >= 0 and (best is None or diff < best["days_until"]):
                best = {
                    "id": eid,
                    "name": name,
                    "costume": costume,
                    "date": ev_date.isoformat(),
                    "days_until": diff,
                }
    return best
