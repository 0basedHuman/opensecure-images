"""Strict timezone-aware scanner timestamps on Python 3.10 and newer."""

import re
from datetime import datetime, timezone


def timestamp(value):
    matched = re.fullmatch(
        r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?(Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])",
        value,
        re.ASCII,
    )
    if not matched:
        raise ValueError("invalid evidence timestamp")
    seconds, fraction, zone = matched.groups()
    # Trivy timestamps can have nanosecond precision. Truncate without rounding up.
    micros = (fraction or "").ljust(6, "0")[:6]
    offset = "+00:00" if zone == "Z" else zone
    return datetime.fromisoformat(f"{seconds}.{micros}{offset}").astimezone(
        timezone.utc
    )
