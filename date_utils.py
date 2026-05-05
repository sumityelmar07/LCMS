"""
date_utils.py - Convert a date into its full English word representation.

Examples
--------
>>> date_to_words("2005-08-15")
'Fifteenth August Two Thousand Five'

>>> date_to_words("2000-01-01")
'First January Two Thousand'

>>> date_to_words("1999-12-31")
'Thirty First December Nineteen Ninety Nine'

>>> date_to_words("15/08/2005")   # DD/MM/YYYY also accepted
'Fifteenth August Two Thousand Five'
"""

from __future__ import annotations
import re

# ── Lookup tables ─────────────────────────────────────────────────────────────

_ONES = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight",
    "Nine", "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen",
    "Sixteen", "Seventeen", "Eighteen", "Nineteen",
]

_TENS = [
    "", "", "Twenty", "Thirty", "Forty", "Fifty",
    "Sixty", "Seventy", "Eighty", "Ninety",
]

_ORDINALS = {
    1: "First",    2: "Second",   3: "Third",    4: "Fourth",
    5: "Fifth",    6: "Sixth",    7: "Seventh",  8: "Eighth",
    9: "Ninth",   10: "Tenth",   11: "Eleventh", 12: "Twelfth",
    13: "Thirteenth", 14: "Fourteenth", 15: "Fifteenth",
    16: "Sixteenth",  17: "Seventeenth", 18: "Eighteenth",
    19: "Nineteenth", 20: "Twentieth",
    21: "Twenty First",  22: "Twenty Second", 23: "Twenty Third",
    24: "Twenty Fourth", 25: "Twenty Fifth",  26: "Twenty Sixth",
    27: "Twenty Seventh", 28: "Twenty Eighth", 29: "Twenty Ninth",
    30: "Thirtieth",     31: "Thirty First",
}

_MONTHS = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


# ── Internal helpers ──────────────────────────────────────────────────────────

def _number_below_1000(n: int) -> str:
    """Convert an integer 1–999 to words."""
    if n <= 0:
        return ""
    if n < 20:
        return _ONES[n]
    if n < 100:
        tens, ones = divmod(n, 10)
        return (_TENS[tens] + (" " + _ONES[ones] if ones else "")).strip()
    hundreds, remainder = divmod(n, 100)
    rest = (" " + _number_below_1000(remainder)) if remainder else ""
    return _ONES[hundreds] + " Hundred" + rest


def _year_to_words(year: int) -> str:
    """
    Convert a 4-digit year to natural English words.

    Strategy:
    - 1100–1999  → split into two 2-digit halves  (e.g. 1985 → Nineteen Eighty Five)
    - 2000       → Two Thousand
    - 2001–2009  → Two Thousand One … Two Thousand Nine
    - 2010–2099  → Two Thousand Ten … Two Thousand Ninety Nine
    - Other      → standard number conversion
    """
    if year <= 0:
        raise ValueError(f"Year must be a positive integer, got {year}.")

    if 1100 <= year <= 1999:
        high, low = divmod(year, 100)
        high_words = _number_below_1000(high)
        low_words  = _number_below_1000(low) if low else ""
        return (high_words + (" " + low_words if low_words else "")).strip()

    if year == 2000:
        return "Two Thousand"

    if 2001 <= year <= 2099:
        remainder = year - 2000
        return "Two Thousand " + _number_below_1000(remainder)

    # Fallback: generic conversion for years outside the above ranges
    if year < 1000:
        return _number_below_1000(year)

    thousands, remainder = divmod(year, 1000)
    rest = (" " + _number_below_1000(remainder)) if remainder else ""
    return _number_below_1000(thousands) + " Thousand" + rest


def _parse_date(date_str: str) -> tuple[int, int, int]:
    """
    Parse a date string into (day, month, year).

    Accepted formats:
        YYYY-MM-DD   (ISO 8601)
        DD/MM/YYYY
        DD-MM-YYYY
        DD.MM.YYYY
    """
    date_str = date_str.strip()

    # ISO: YYYY-MM-DD
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", date_str)
    if m:
        return int(m.group(3)), int(m.group(2)), int(m.group(1))

    # DD/MM/YYYY  or  DD-MM-YYYY  or  DD.MM.YYYY
    m = re.fullmatch(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})", date_str)
    if m:
        return int(m.group(1)), int(m.group(2)), int(m.group(3))

    raise ValueError(
        f"Unrecognised date format: '{date_str}'. "
        "Use YYYY-MM-DD or DD/MM/YYYY."
    )


# ── Public API ────────────────────────────────────────────────────────────────

def date_to_words(date_str: str) -> str:
    """
    Convert a date string to its full English word representation.

    Parameters
    ----------
    date_str : str
        Accepted formats: YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY

    Returns
    -------
    str
        e.g. "Fifteenth August Two Thousand Five"

    Raises
    ------
    ValueError
        If the format is unrecognised or the date values are out of range.
    """
    day, month, year = _parse_date(date_str)

    if not (1 <= day <= 31):
        raise ValueError(f"Day out of range: {day}")
    if not (1 <= month <= 12):
        raise ValueError(f"Month out of range: {month}")

    day_word   = _ORDINALS[day]
    month_word = _MONTHS[month]
    year_word  = _year_to_words(year)

    return f"{day_word} {month_word} {year_word}"


def date_to_words_safe(date_str: str, fallback: str = "") -> str:
    """
    Same as date_to_words() but returns `fallback` instead of raising
    on bad input. Useful for UI code where the field may be empty.
    """
    if not date_str or not date_str.strip():
        return fallback
    try:
        return date_to_words(date_str)
    except ValueError:
        return fallback


# ── Quick self-test (run: python date_utils.py) ───────────────────────────────

if __name__ == "__main__":
    tests = [
        ("2005-08-15", "Fifteenth August Two Thousand Five"),
        ("2000-01-01", "First January Two Thousand"),
        ("1999-12-31", "Thirty First December Nineteen Ninety Nine"),
        ("2024-02-29", "Twenty Ninth February Two Thousand Twenty Four"),
        ("1947-08-15", "Fifteenth August Nineteen Forty Seven"),
        ("2001-09-11", "Eleventh September Two Thousand One"),
        ("15/08/2005", "Fifteenth August Two Thousand Five"),
        ("01-01-2000", "First January Two Thousand"),
        ("31.12.1999", "Thirty First December Nineteen Ninety Nine"),
    ]

    all_passed = True
    for date_input, expected in tests:
        result = date_to_words(date_input)
        status = "✔" if result == expected else "✘"
        if result != expected:
            all_passed = False
        print(f"  {status}  {date_input:<14}  →  {result}")
        if result != expected:
            print(f"       Expected: {expected}")

    print()
    print("All tests passed." if all_passed else "Some tests FAILED.")
