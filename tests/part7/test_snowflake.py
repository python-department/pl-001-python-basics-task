import pytest
from src.part7.snowflake import snowflake_id
from src.part7.snowflake.constants import (
    EPOCH_MS_DEFAULT,
    NODE_ID_BITS,
    NODE_ID_DEFAULT,
    NODE_ID_MAX,
    NODE_ID_SHIFT,
    SEQUENCE_ID_BITS,
    SEQUENCE_ID_MAX,
    TIMESTAMP_BITS,
    TIMESTAMP_MS_MAX,
    TIMESTAMP_SHIFT,
)
from src.part7.snowflake.snowflake_id import (
    decode_node_id,
    decode_sequence_id,
    decode_timestamp_ms,
    get_snowflake_id_generator,
    read_current_millis,
)


class FakeClock:
    """A clock returning a millisecond value the test controls itself."""

    def __init__(self, now_ms: int = 0) -> None:
        self.now_ms = now_ms

    def read(self, epoch_ms: int) -> int:
        return self.now_ms - epoch_ms


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    fake_clock = FakeClock()
    monkeypatch.setattr(snowflake_id, "read_current_millis", fake_clock.read)
    return fake_clock


def test_constants() -> None:
    assert EPOCH_MS_DEFAULT == 1288834974657
    assert NODE_ID_DEFAULT == 1
    assert (TIMESTAMP_BITS, NODE_ID_BITS, SEQUENCE_ID_BITS) == (41, 10, 12)

    # Maximums are derived from the bit widths.
    assert TIMESTAMP_MS_MAX == 2**TIMESTAMP_BITS - 1
    assert NODE_ID_MAX == 2**NODE_ID_BITS - 1
    assert SEQUENCE_ID_MAX == 2**SEQUENCE_ID_BITS - 1

    # Fields do not overlap and together fill the identifier.
    assert (NODE_ID_SHIFT, TIMESTAMP_SHIFT) == (SEQUENCE_ID_BITS, 22)
    assert NODE_ID_SHIFT == SEQUENCE_ID_BITS
    assert TIMESTAMP_SHIFT == NODE_ID_BITS + SEQUENCE_ID_BITS
    assert TIMESTAMP_SHIFT + TIMESTAMP_BITS == 63


def test_read_current_millis(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(snowflake_id.time, "time", lambda: 1000.5)

    assert read_current_millis(500) == 1000000
    assert read_current_millis(2_000_000) < 0


def test_decode_fields_of_a_packed_identifier() -> None:
    timestamp, node, sequence = 123_456, 77, 9
    snowflake_identifier = (
        (timestamp << (NODE_ID_BITS + SEQUENCE_ID_BITS))
        | (node << SEQUENCE_ID_BITS)
        | sequence
    )

    assert decode_timestamp_ms(snowflake_identifier, 1000) == timestamp + 1000
    assert decode_timestamp_ms(snowflake_identifier) == timestamp + EPOCH_MS_DEFAULT
    assert decode_node_id(snowflake_identifier) == node
    assert decode_sequence_id(snowflake_identifier) == sequence


def test_decode_fields_of_extreme_identifiers() -> None:
    all_ones = 2**63 - 1

    assert decode_timestamp_ms(all_ones, 0) == TIMESTAMP_MS_MAX
    assert decode_node_id(all_ones) == NODE_ID_MAX
    assert decode_sequence_id(all_ones) == SEQUENCE_ID_MAX
    assert decode_timestamp_ms(0, 5) == 5
    assert decode_node_id(0) == 0
    assert decode_sequence_id(0) == 0


def test_generator_rejects_out_of_range_node_id() -> None:
    with pytest.raises(ValueError, match=r"node_id must be in \[0, 1023\], got -1"):
        get_snowflake_id_generator(node_id=-1)

    with pytest.raises(ValueError, match=r"node_id must be in \[0, 1023\], got 1024"):
        get_snowflake_id_generator(node_id=NODE_ID_MAX + 1)


def test_generator_rejects_future_epoch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(snowflake_id.time, "time", lambda: 1000.0)

    with pytest.raises(
        ValueError, match=r"epoch_ms must not be in the future, got 1000001"
    ):
        get_snowflake_id_generator(epoch_ms=1_000_001)

    # An epoch equal to the current time is not an error.
    get_snowflake_id_generator(epoch_ms=1_000_000)


def test_generator_counts_sequence_within_a_millisecond(clock: FakeClock) -> None:
    clock.now_ms = 12345
    generate = get_snowflake_id_generator(node_id=7, epoch_ms=1000)

    first = generate()
    second = generate()

    assert decode_sequence_id(first) == 0
    assert decode_sequence_id(second) == 1

    clock.now_ms = 12346
    third = generate()

    # A new millisecond restarts the counter from zero.
    assert decode_sequence_id(third) == 0
    assert decode_node_id(third) == 7
    assert decode_timestamp_ms(third, 1000) == 12346


def test_generator_factory_does_not_consume_the_counter(clock: FakeClock) -> None:
    clock.now_ms = 500
    generate = get_snowflake_id_generator(epoch_ms=0)
    generate()

    fresh = get_snowflake_id_generator(epoch_ms=0)
    assert decode_sequence_id(fresh()) == 0


def test_generator_identifiers_are_unique_and_growing() -> None:
    generate = get_snowflake_id_generator()

    identifiers = [generate() for _ in range(1000)]

    assert len(set(identifiers)) == 1000
    assert identifiers == sorted(identifiers)
    assert all(0 < identifier < 2**63 for identifier in identifiers)


def test_generator_matches_the_decoding_invariants() -> None:
    generate = get_snowflake_id_generator()

    before_ms = read_current_millis(EPOCH_MS_DEFAULT)
    identifier = generate()
    after_ms = read_current_millis(EPOCH_MS_DEFAULT)

    elapsed_ms = decode_timestamp_ms(identifier, 0)
    assert before_ms <= elapsed_ms <= after_ms
    assert decode_node_id(identifier) == NODE_ID_DEFAULT


def test_generator_raises_on_sequence_overflow(clock: FakeClock) -> None:
    clock.now_ms = 5000
    generate = get_snowflake_id_generator(epoch_ms=0)

    for _ in range(SEQUENCE_ID_MAX + 1):
        generate()

    with pytest.raises(
        ValueError,
        match=rf"sequence_id must be in \[0, {SEQUENCE_ID_MAX}\], got "
        rf"{SEQUENCE_ID_MAX + 1}",
    ):
        generate()

    # The next millisecond makes the generator work again, from zero.
    clock.now_ms = 5001
    assert decode_sequence_id(generate()) == 0


def test_generator_raises_on_timestamp_overflow(clock: FakeClock) -> None:
    clock.now_ms = TIMESTAMP_MS_MAX + 1
    generate = get_snowflake_id_generator(epoch_ms=0)

    with pytest.raises(
        ValueError,
        match=rf"timestamp {TIMESTAMP_MS_MAX + 1} ms overflows {TIMESTAMP_MS_MAX} ms",
    ):
        generate()


def test_generator_accepts_a_full_timestamp(clock: FakeClock) -> None:
    clock.now_ms = TIMESTAMP_MS_MAX
    generate = get_snowflake_id_generator(epoch_ms=0)

    assert decode_timestamp_ms(generate(), 0) == TIMESTAMP_MS_MAX


def test_generators_do_not_affect_each_other(clock: FakeClock) -> None:
    generate_first = get_snowflake_id_generator(node_id=1, epoch_ms=0)
    generate_second = get_snowflake_id_generator(node_id=2, epoch_ms=0)

    clock.now_ms = 100
    first = generate_first()
    second = generate_second()

    assert decode_sequence_id(first) == 0
    assert decode_sequence_id(second) == 0
    assert decode_node_id(first) == 1
    assert decode_node_id(second) == 2
