"""Bit layout and default epoch for the Twitter Snowflake ID generator.

A Snowflake identifier is a 63-bit positive integer packed as follows, from
the most significant bit downwards:

    1 bit   unused sign bit, always zero
    41 bits milliseconds elapsed since a custom epoch
    10 bits node identifier
    12 bits per-millisecond sequence counter

The shift and mask constants should be derived from the bit widths so that
changing a width keeps everything else consistent.
"""

from typing import Final


# Twitter's original Snowflake epoch: 2010-11-04 01:42:54.657 UTC.
EPOCH_MS_DEFAULT: Final[int] = 1288834974657

# Node identifier used when the caller does not supply one.
NODE_ID_DEFAULT: Final[int] = 1

# Value of the last seen millisecond before the first call, no real one equals it.
MILLIS_NOT_SEEN: Final[int] = -1

# Width of each field, in bits.
TIMESTAMP_BITS: Final[int] = 41
NODE_ID_BITS: Final[int] = 10
SEQUENCE_ID_BITS: Final[int] = 12

# Largest value each field can hold.
TIMESTAMP_MS_MAX: Final[int] = 2**TIMESTAMP_BITS - 1
NODE_ID_MAX: Final[int] = 2**NODE_ID_BITS - 1
SEQUENCE_ID_MAX: Final[int] = 2**SEQUENCE_ID_BITS - 1

# Nanoseconds in one millisecond.
NANOSECONDS_PER_MILLISECOND: Final[int] = 1_000_000

# Bits shifts
NODE_ID_SHIFT: Final[int] = SEQUENCE_ID_BITS
TIMESTAMP_SHIFT: Final[int] = SEQUENCE_ID_BITS + NODE_ID_BITS

# Bits masks
NODE_ID_MASK: Final[int] = (1 << NODE_ID_BITS) - 1
SEQUENCE_ID_MASK: Final[int] = (1 << SEQUENCE_ID_BITS) - 1
