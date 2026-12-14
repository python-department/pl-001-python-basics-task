"""Twitter Snowflake identifier generator and its bit layout.

The package re-exports the public names of its modules:

* :mod:`~src.part7.snowflake.snowflake_id` -- the generator factory, the
  functions that decode the fields of an identifier and the clock reader;
* :mod:`~src.part7.snowflake.constants` -- the bit layout of an
  identifier and the default settings of the generator.
"""

from typing import Final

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
from .snowflake_id import (
    decode_node_id,
    decode_sequence_id,
    decode_timestamp_ms,
    get_snowflake_id_generator,
    read_current_millis,
)


__all__: Final[list[str]] = [
    "EPOCH_MS_DEFAULT",
    "NODE_ID_BITS",
    "NODE_ID_DEFAULT",
    "NODE_ID_MAX",
    "SEQUENCE_ID_BITS",
    "SEQUENCE_ID_MAX",
    "TIMESTAMP_BITS",
    "TIMESTAMP_MS_MAX",
    "decode_node_id",
    "decode_sequence_id",
    "decode_timestamp_ms",
    "get_snowflake_id_generator",
    "read_current_millis",
]
