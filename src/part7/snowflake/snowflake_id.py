import time
from collections.abc import Callable

from .constants import (
    EPOCH_MS_DEFAULT,
    NODE_ID_DEFAULT,
    NODE_ID_MASK,
    NODE_ID_MAX,
    NODE_ID_SHIFT,
    SEQUENCE_ID_MASK,
    SEQUENCE_ID_MAX,
    TIMESTAMP_MS_MAX,
    TIMESTAMP_SHIFT,
)


def read_current_millis(epoch_ms: int) -> int:
    return int(time.time() * 1000) - epoch_ms


def decode_timestamp_ms(snowflake_id: int, epoch_ms: int = EPOCH_MS_DEFAULT) -> int:
    return (snowflake_id >> TIMESTAMP_SHIFT) + epoch_ms


def decode_node_id(snowflake_id: int) -> int:
    return (snowflake_id >> NODE_ID_SHIFT) & NODE_ID_MASK


def decode_sequence_id(snowflake_id: int) -> int:
    return snowflake_id & SEQUENCE_ID_MASK


def get_snowflake_id_generator(
    node_id: int = NODE_ID_DEFAULT,
    epoch_ms: int = EPOCH_MS_DEFAULT,
) -> Callable[[], int | None] | None:

    if not (0 <= node_id <= NODE_ID_MAX):
        raise ValueError(f"node_id must be in [0, {NODE_ID_MAX}], got {node_id}")

    if read_current_millis(epoch_ms) < 0:
        raise ValueError(f"epoch_ms must not be in the future, got {epoch_ms}")
    sequence = 0
    last_timestamp = -1

    def generate_id() -> int:
        nonlocal last_timestamp, sequence
        current_timestamp = read_current_millis(epoch_ms)

        if current_timestamp > last_timestamp:
            sequence = 0
            last_timestamp = current_timestamp
            id = (
                current_timestamp << TIMESTAMP_SHIFT
                | node_id << NODE_ID_SHIFT
                | sequence
            )
            sequence += 1

        elif current_timestamp == last_timestamp:
            if sequence > SEQUENCE_ID_MAX:
                raise ValueError(
                    f"sequence_id must be in [0, {SEQUENCE_ID_MAX}], got {sequence}"
                )
            id = (
                current_timestamp << TIMESTAMP_SHIFT
                | node_id << NODE_ID_SHIFT
                | sequence
            )
            sequence += 1

        if current_timestamp > TIMESTAMP_MS_MAX:
            raise ValueError(
                f"timestamp {current_timestamp} ms overflows {TIMESTAMP_MS_MAX} ms"
            )

        return id

    return generate_id
