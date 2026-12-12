"""
RFC 9562 compliant UUIDv7 generator and validator for Biashara One.
Provides time-sortable (k-sorted) 128-bit identifiers with millisecond precision
for offline-first ledger replication and zero index fragmentation in PostgreSQL.
"""

import os
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Optional, Union


def uuid7() -> uuid.UUID:
    """
    Generate an RFC 9562 compliant UUIDv7 in pure Python 3.12+.

    Layout:
    - 48 bits: Unix timestamp in milliseconds (big-endian)
    - 4 bits:  Version field (0b0111 = 7)
    - 12 bits: Sub-millisecond pseudorandom bits
    - 2 bits:  Variant field (0b10 = RFC 4122/9562)
    - 62 bits: Cryptographic pseudorandom bits
    """
    timestamp_ms = int(time.time() * 1000)
    rand_bytes = os.urandom(10)

    # 48-bit timestamp
    ts_bytes = timestamp_ms.to_bytes(6, byteorder="big")

    # 4-bit version 7 (0x7000) + 12 bits random
    ver_rand = (0x7000 | (int.from_bytes(rand_bytes[:2], "big") & 0x0FFF)).to_bytes(2, byteorder="big")

    # 2-bit variant 2 (0x80) + 62 bits random
    var_rand = ((0x80 | (rand_bytes[2] & 0x3F)).to_bytes(1, "big") + rand_bytes[3:10])

    raw_bytes = ts_bytes + ver_rand + var_rand
    return uuid.UUID(bytes=raw_bytes)


def is_valid_uuid7(val: Any) -> bool:
    """
    Returns True if the given value is a valid UUIDv7 object or string.
    """
    if val is None:
        return False
    try:
        if isinstance(val, uuid.UUID):
            return val.version == 7
        u = uuid.UUID(str(val).strip())
        return u.version == 7
    except (ValueError, AttributeError, TypeError):
        return False


def extract_uuid7_datetime(val: Union[uuid.UUID, str]) -> Optional[datetime]:
    """
    Extracts the UTC timestamp from the high 48 bits of a UUIDv7 identifier.
    Returns None if the value is not a valid UUIDv7.
    """
    try:
        u = val if isinstance(val, uuid.UUID) else uuid.UUID(str(val).strip())
        if u.version != 7:
            return None
        # First 48 bits represent epoch timestamp in milliseconds
        ts_ms = u.int >> 80
        return datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc)
    except (ValueError, AttributeError, TypeError, OverflowError):
        return None
