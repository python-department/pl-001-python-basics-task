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

from .constants import (  # noqa: F401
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
    """Read the number of milliseconds elapsed since the custom epoch.

    Args:
        epoch_ms: The custom epoch expressed as Unix milliseconds.

    Returns:
        The count of whole milliseconds between ``epoch_ms`` and now. Negative
        if ``epoch_ms`` lies in the future.
    """

    # TODO: реализуйте функцию (используйте своё решение части 5)
    return int(time.time() * 1000) - epoch_ms


def decode_timestamp_ms(snowflake_id: int, epoch_ms: int = EPOCH_MS_DEFAULT) -> int:
    """Read the timestamp field out of a Snowflake identifier.

    Args:
        snowflake_id: An identifier produced against the same epoch.
        epoch_ms: The epoch the identifier was generated against. Defaults to
            the original Twitter epoch (2010-11-04 01:42:54.657 UTC).

    Returns:
        The absolute Unix time in milliseconds at which the identifier was
        generated.
    """
    # TODO: реализуйте функцию (используйте своё решение части 5)
    return epoch_ms + (snowflake_id >> (NODE_ID_BITS + SEQUENCE_ID_BITS))


def decode_node_id(snowflake_id: int) -> int:
    """Read the node identifier field out of a Snowflake identifier.

    Args:
        snowflake_id: An identifier produced by a generator from
            :func:`get_snowflake_id_generator`.

    Returns:
        The node identifier packed into ``snowflake_id``, in the range
        ``[0, NODE_ID_MAX]``.
    """
    # TODO: реализуйте функцию (используйте своё решение части 5)
    return (snowflake_id >> SEQUENCE_ID_BITS) & NODE_ID_MAX


def decode_sequence_id(snowflake_id: int) -> int:
    """Read the sequence counter field out of a Snowflake identifier.

    Args:
        snowflake_id: An identifier produced by a generator from
            :func:`get_snowflake_id_generator`.

    Returns:
        The per-millisecond sequence counter packed into ``snowflake_id``, in
        the range ``[0, SEQUENCE_ID_MAX]``.
    """
    # TODO: реализуйте функцию (используйте своё решение части 5)
    return snowflake_id & SEQUENCE_ID_MAX


def get_snowflake_id_generator(
    node_id: int = NODE_ID_DEFAULT,
    epoch_ms: int = EPOCH_MS_DEFAULT,
) -> Callable[[], int]:
    """Create a stateful Snowflake identifier generator bound to one node.

    The returned closure remembers the millisecond of its previous call and the
    per-millisecond sequence counter, so callers never pass them in.

    Args:
        node_id: The identifier of this node, in the range ``[0, NODE_ID_MAX]``.
            Optional; defaults to ``NODE_ID_DEFAULT``.
        epoch_ms: The start of the epoch as Unix milliseconds. Optional;
            defaults to the original Twitter epoch (2010-11-04 01:42:54.657
            UTC).

    Returns:
        A zero-argument function ``generate_snowflake_id``. Each call returns a
        positive 63-bit integer identifier. It raises ``ValueError`` if more
        than ``SEQUENCE_ID_MAX + 1`` identifiers are requested within one
        millisecond, or if the elapsed time no longer fits in the timestamp
        field (roughly 69 years after ``epoch_ms``). A failed call does not
        break the generator: running out of sequence numbers is over once the
        clock moves on to the next millisecond.

    Raises:
        ValueError: If ``node_id`` is outside ``[0, NODE_ID_MAX]`` or
            ``epoch_ms`` lies in the future.
    """
    # TODO: реализуйте функцию

    if not (node_id >= 0 and node_id <= NODE_ID_MAX):
        raise ValueError(f"node_id must be in [0, {NODE_ID_MAX}], got {node_id}")
    if read_current_millis(epoch_ms) < 0:
        raise ValueError(f"epoch_ms must not be in the future, got {epoch_ms}")

    last_time_ms = -1
    sequence_id = 0

    def generate() -> int:
        nonlocal sequence_id, last_time_ms

        current_ms = read_current_millis(epoch_ms)
        if current_ms == last_time_ms:
            next_sequence_id = 1 + sequence_id
        else:
            next_sequence_id = 0

        if next_sequence_id > SEQUENCE_ID_MAX:
            raise ValueError(
                f"sequence_id must be in [0, {SEQUENCE_ID_MAX}], got {next_sequence_id}"
            )
        if current_ms > TIMESTAMP_MS_MAX:
            raise ValueError(
                f"timestamp {current_ms} ms overflows {TIMESTAMP_MS_MAX} ms"
            )

        sequence_id = next_sequence_id
        last_time_ms = current_ms

        return (
            (current_ms << (NODE_ID_BITS + SEQUENCE_ID_BITS))
            | (node_id << (SEQUENCE_ID_BITS))
            | sequence_id
        )

    return generate
