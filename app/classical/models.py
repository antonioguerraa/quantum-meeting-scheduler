"""Block math utilities for classical scheduling."""

from __future__ import annotations

from datetime import datetime, timedelta


def time_to_block(dt: datetime, block_size_minutes: int = 15) -> int:
    """Convert a UTC datetime to a block index (blocks since midnight)."""
    return (dt.hour * 60 + dt.minute) // block_size_minutes


def block_to_time(block: int, base_date: datetime, block_size_minutes: int = 15) -> datetime:
    """Convert a block index back to a UTC datetime."""
    minutes = block * block_size_minutes
    return base_date.replace(
        hour=minutes // 60,
        minute=minutes % 60,
        second=0,
        microsecond=0,
    )
