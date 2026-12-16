import pytest

from seq import Seq


def test_take_reads_only_as_far_as_needed() -> None:
    mapped: list[int] = []
    checked: list[int] = []

    def double(value: int) -> int:
        mapped.append(value)
        return value * 2

    def divisible_by_four(value: int) -> bool:
        checked.append(value)
        return value % 4 == 0

    pipeline = Seq(range(1, 100)).map(double).filter(divisible_by_four)
    assert mapped == checked == []
    assert pipeline.take(0) == []
    assert mapped == checked == []
    assert pipeline.take(2) == [4, 8]
    assert mapped == [1, 2, 3, 4]
    assert checked == [2, 4, 6, 8]


def test_filter_before_map() -> None:
    def stringify(value: int) -> str:
        assert value % 2 == 0
        return str(value)

    assert Seq([1, 2, 3, 4]).filter(
        lambda value: value % 2 == 0
    ).map(stringify).take(2) == ["2", "4"]


def test_pipeline_can_be_reused_and_branched() -> None:
    source = Seq((1, 2, 3))
    pipeline = source.map(str)
    assert pipeline.take(1) == ["1"]
    assert pipeline.take(5) == ["1", "2", "3"]
    assert source.take(2) == [1, 2]
    assert source.filter(lambda value: value > 1).take(1) == [2]


def test_sequence_of_characters() -> None:
    assert Seq("python").take(2) == ["p", "y"]


def test_empty_result() -> None:
    assert Seq[int]([]).take(3) == []
    assert Seq([1]).filter(lambda value: value > 1).take(3) == []


def test_negative_count() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        Seq([1]).take(-1)
