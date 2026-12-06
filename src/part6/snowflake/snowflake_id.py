"""Twitter Snowflake identifier generator.

Snowflake produces roughly time-ordered 64-bit integer identifiers without
coordination between nodes. Each identifier packs the milliseconds elapsed
since a custom epoch, a node identifier and a per-millisecond sequence counter
into a single 63-bit positive integer (see ``constants`` for the layout).

The public entry point is :func:`get_snowflake_id_generator`. It validates the
node identifier once and returns a closure that keeps the sequence counter and
the last seen millisecond itself, so each new identifier needs only a call
without arguments.

Each packed field can be read back on its own with :func:`decode_timestamp_ms`,
:func:`decode_node_id` and :func:`decode_sequence_id`.
"""

import time
from collections.abc import Callable

from .constants import (
    EPOCH_MS_DEFAULT,
    NODE_ID_DEFAULT,
    NODE_ID_MAX,
    NODE_ID_SHIFT,
    NODE_ID_MASK,
    SEQUENCE_ID_MAX,
    SEQUENCE_MASK,
    TIMESTAMP_MS_MAX,
    TIMESTAMP_SHIFT,
)


def read_current_millis(epoch_ms: int) -> int:
     return int(time.time() * 1000) - epoch_ms


def decode_timestamp_ms(snowflake_id: int, epoch_ms: int = EPOCH_MS_DEFAULT) -> int:
    timestamp = snowflake_id >> TIMESTAMP_SHIFT
    return timestamp + epoch_ms


def decode_node_id(snowflake_id: int) -> int:
    return (snowflake_id >> NODE_ID_SHIFT) & NODE_ID_MASK


def decode_sequence_id(snowflake_id: int) -> int:
    return snowflake_id & SEQUENCE_MASK


def get_snowflake_id_generator(
    node_id: int = NODE_ID_DEFAULT,
    epoch_ms: int = EPOCH_MS_DEFAULT,
) -> Callable[[], int]:
    if not 0 <= node_id <= NODE_ID_MAX:
        raise ValueError(
            f"node_id must be in [0, {NODE_ID_MAX}], got {node_id}"
        )

    if epoch_ms > int(time.time() * 1000):
        raise ValueError(
            f"epoch_ms must not be in the future, got {epoch_ms}"
        )

    last_timestamp = -1
    sequence_id = 0

    def generate() -> int:
        nonlocal last_timestamp, sequence_id

        timestamp = read_current_millis(epoch_ms)

        if timestamp > last_timestamp:
            sequence_id = 0
            last_timestamp = timestamp
        else:
            sequence_id += 1

        if sequence_id > SEQUENCE_ID_MAX:
            raise ValueError(
                f"sequence_id must be in [0, {SEQUENCE_ID_MAX}], "
                f"got {sequence_id}"
            )

        if timestamp > TIMESTAMP_MS_MAX:
            raise ValueError(
                f"timestamp {timestamp} ms overflows "
                f"{TIMESTAMP_MS_MAX} ms"
            )

        return (
            (timestamp << TIMESTAMP_SHIFT)
            | (node_id << NODE_ID_SHIFT)
            | sequence_id
        )

    return generate