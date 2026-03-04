"""
Quick feature functions — Time, Date, Day.
"""
import datetime


def get_time() -> str:
    return datetime.datetime.now().strftime("%I:%M %p")


def get_date() -> str:
    return datetime.date.today().strftime("%B %d, %Y")


def get_day() -> str:
    return datetime.datetime.now().strftime("%A")


def execute_feature(query: str) -> str | None:
    """If the query/response contains Time/Date/Day, return the value; else None."""
    q = str(query)
    if "Time" in q:
        return f"The current time is {get_time()}"
    if "Date" in q:
        return f"Today's date is {get_date()}"
    if "Day" in q:
        return f"Today is {get_day()}"
    return None
