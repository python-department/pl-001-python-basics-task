"""Twitter Snowflake identifier generator."""

import time
from collections.abc import Callable

from .constants import (
    EPOCH_MS_DEFAULT,
    NODE_ID_DEFAULT,
    NODE_ID_MAX,
    NODE_ID_SHIFT,
    SEQUENCE_ID_MAX,
    TIMESTAMP_MS_MAX,
    TIMESTAMP_SHIFT,
)


def read_current_millis(epoch_ms: int = EPOCH_MS_DEFAULT) -> int:
    return time.time_ns() // 1_000_000 - epoch_ms


def decode_timestamp_ms(snowflake_id: int, epoch_ms: int = EPOCH_MS_DEFAULT) -> int:
    return (snowflake_id >> TIMESTAMP_SHIFT) + epoch_ms


def decode_node_id(snowflake_id: int) -> int:
    return (snowflake_id >> NODE_ID_SHIFT) & NODE_ID_MAX


def decode_sequence_id(snowflake_id: int) -> int:
    return snowflake_id & SEQUENCE_ID_MAX


def get_snowflake_id_generator(
    node_id: int = NODE_ID_DEFAULT,
    epoch_ms: int = EPOCH_MS_DEFAULT,
) -> Callable[[], int]:
    if not (0 <= node_id <= NODE_ID_MAX):
        raise ValueError(f"node_id must be in [0, {NODE_ID_MAX}], got {node_id}")

    if read_current_millis(epoch_ms) < 0:
        raise ValueError(f"epoch_ms must not be in the future, got {epoch_ms}")

    last_time = -1
    sequence = 0

    def generate_snowflake_id() -> int:
        nonlocal last_time, sequence
        current_passed_ms = read_current_millis(epoch_ms)

        if current_passed_ms == last_time:
            next_sequence = sequence + 1
            if next_sequence > SEQUENCE_ID_MAX:
                sequence = next_sequence
                raise ValueError(
                    f"sequence_id must be in [0, {SEQUENCE_ID_MAX}], got {sequence}"
                )
        else:
            next_sequence = 0

        if current_passed_ms > TIMESTAMP_MS_MAX:
            raise ValueError(
                f"timestamp {current_passed_ms} ms overflows {TIMESTAMP_MS_MAX} ms"
            )

        last_time = current_passed_ms
        sequence = next_sequence

        return (
            (current_passed_ms << TIMESTAMP_SHIFT)
            | (node_id << NODE_ID_SHIFT)
            | sequence
        )

    return generate_snowflake_id
