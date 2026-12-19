import time
from collections.abc import Callable

from .constants import (
    EPOCH_MS_DEFAULT,
    NODE_ID_BITS,
    NODE_ID_DEFAULT,
    NODE_ID_MAX,
    SEQUENCE_ID_BITS,
    SEQUENCE_ID_MAX,
    TIMESTAMP_MS_MAX,
)


def read_current_millis(epoch_ms: int) -> int:
    return int(time.time() * 1000) - epoch_ms


def decode_timestamp_ms(snowflake_id: int, epoch_ms: int = EPOCH_MS_DEFAULT) -> int:
    shift = NODE_ID_BITS + SEQUENCE_ID_BITS
    return ((snowflake_id >> shift) & TIMESTAMP_MS_MAX) + epoch_ms


def decode_node_id(snowflake_id: int) -> int:
    return (snowflake_id >> SEQUENCE_ID_BITS) & NODE_ID_MAX


def decode_sequence_id(snowflake_id: int) -> int:
    return snowflake_id & SEQUENCE_ID_MAX


def get_snowflake_id_generator(
    node_id: int = NODE_ID_DEFAULT,
    epoch_ms: int = EPOCH_MS_DEFAULT,
) -> Callable[[], int]:
    if not 0 <= node_id <= NODE_ID_MAX:
        raise ValueError(f"A node id must be in [0, {NODE_ID_MAX}], got {node_id}")
    if epoch_ms > int(time.time() * 1000):
        raise ValueError(f"The epoch {epoch_ms} lies in the future")

    last_ms: int = -1
    sequence: int = 0

    def generate_snowflake_id() -> int:
        nonlocal last_ms, sequence

        current_ms = read_current_millis(epoch_ms)
        if current_ms > TIMESTAMP_MS_MAX:
            raise ValueError("The timestamp field is exhausted; the epoch is too old")
        current_ms = max(current_ms, last_ms)

        if current_ms == last_ms:
            sequence += 1
        else:
            sequence = 0
        last_ms = current_ms

        if sequence > SEQUENCE_ID_MAX:
            raise ValueError(
                f"More than {SEQUENCE_ID_MAX + 1} identifiers per millisecond"
            )

        return (
            (current_ms << (NODE_ID_BITS + SEQUENCE_ID_BITS))
            | (node_id << SEQUENCE_ID_BITS)
            | sequence
        )

    return generate_snowflake_id
