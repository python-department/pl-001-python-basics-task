import time
from collections.abc import Callable

from .constants import (
    EPOCH_MS_DEFAULT,
    NODE_ID_BITS,
    NODE_ID_DEFAULT,
    NODE_ID_MAX,
    SEQUENCE_ID_BITS,
    SEQUENCE_ID_MAX,
    TIMESTAMP_BITS,
    TIMESTAMP_MS_MAX,
)


def read_current_millis(epoch_ms: int) -> int:
    return int(time.time() * 1000) - epoch_ms


def decode_timestamp_ms(snowflake_id: int, epoch_ms: int = EPOCH_MS_DEFAULT) -> int:
    return (snowflake_id >> (NODE_ID_BITS + SEQUENCE_ID_BITS)) + epoch_ms


def decode_node_id(snowflake_id: int) -> int:
    return (snowflake_id >> SEQUENCE_ID_BITS) & NODE_ID_MAX


def decode_sequence_id(snowflake_id: int) -> int:
    return snowflake_id & SEQUENCE_ID_MAX


def get_snowflake_id_generator(
    node_id: int = NODE_ID_DEFAULT,
    epoch_ms: int = EPOCH_MS_DEFAULT,
) -> Callable[[], int]:

    if node_id > NODE_ID_MAX or node_id < 0:
        raise ValueError(f"node_id must be in [0, {NODE_ID_MAX}], got {node_id}")
    if read_current_millis(epoch_ms) < 0:
        raise ValueError(f"epoch_ms must not be in the future, got {epoch_ms}")

    sequence_id = -1
    internal_time = -1

    def generator() -> int:
        nonlocal internal_time
        nonlocal sequence_id

        current_time = read_current_millis(epoch_ms)

        if internal_time != current_time:
            sequence_id = 0
            internal_time = current_time
        else:
            sequence_id += 1

        if sequence_id > SEQUENCE_ID_MAX:
            raise ValueError(
                f"sequence_id must be in [0, {SEQUENCE_ID_MAX}], got {sequence_id}"
            )

        time_id = current_time
        if time_id > TIMESTAMP_MS_MAX:
            raise ValueError(f"timestamp {time_id} ms overflows {TIMESTAMP_MS_MAX} ms")

        return int(
            bin(time_id)[2:].zfill(TIMESTAMP_BITS)
            + bin(node_id)[2:].zfill(NODE_ID_BITS)
            + bin(sequence_id)[2:].zfill(SEQUENCE_ID_BITS),
            2,
        )

    return generator
