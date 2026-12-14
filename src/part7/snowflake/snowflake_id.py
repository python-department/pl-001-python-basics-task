import time
from collections.abc import Callable
from typing import Final

from .constants import (
    EPOCH_MS_DEFAULT,
    NODE_ID_BITS,
    NODE_ID_DEFAULT,
    NODE_ID_MAX,
    SEQUENCE_ID_BITS,
    SEQUENCE_ID_MAX,
    TIMESTAMP_MS_MAX,
)


NANOSECONDS_PER_MILLISECOND: Final[int] = 10**6


def read_current_millis(epoch_ms: int) -> int:
    return time.time_ns() // NANOSECONDS_PER_MILLISECOND - epoch_ms


def decode_timestamp_ms(
    snowflake_id: int,
    epoch_ms: int = EPOCH_MS_DEFAULT,
) -> int:
    stored_time = snowflake_id >> (NODE_ID_BITS + SEQUENCE_ID_BITS)
    return stored_time + epoch_ms


def decode_node_id(snowflake_id: int) -> int:
    return (snowflake_id >> SEQUENCE_ID_BITS) & NODE_ID_MAX


def decode_sequence_id(snowflake_id: int) -> int:
    return snowflake_id & SEQUENCE_ID_MAX


def _validate_generator_settings(node_id: int, epoch_ms: int) -> None:
    if not 0 <= node_id <= NODE_ID_MAX:
        raise ValueError(f"node_id must be in [0, {NODE_ID_MAX}], got {node_id}")

    if read_current_millis(epoch_ms) < 0:
        raise ValueError(f"epoch_ms must not be in the future, got {epoch_ms}")


def get_snowflake_id_generator(
    node_id: int = NODE_ID_DEFAULT,
    epoch_ms: int = EPOCH_MS_DEFAULT,
) -> Callable[[], int]:
    _validate_generator_settings(node_id, epoch_ms)

    last_timestamp: int | None = None
    sequence_id = 0

    def generate() -> int:
        nonlocal last_timestamp, sequence_id

        timestamp = read_current_millis(epoch_ms)

        if timestamp == last_timestamp:
            sequence_id += 1
        else:
            last_timestamp = timestamp
            sequence_id = 0

        if sequence_id > SEQUENCE_ID_MAX:
            raise ValueError(
                f"sequence_id must be in [0, {SEQUENCE_ID_MAX}], got {sequence_id}"
            )

        if timestamp > TIMESTAMP_MS_MAX:
            raise ValueError(
                f"timestamp {timestamp} ms overflows {TIMESTAMP_MS_MAX} ms"
            )

        return (
            (timestamp << (NODE_ID_BITS + SEQUENCE_ID_BITS))
            | (node_id << SEQUENCE_ID_BITS)
            | sequence_id
        )

    return generate
