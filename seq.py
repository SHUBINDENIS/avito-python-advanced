from itertools import islice
from typing import Callable, Generic, Iterator, Sequence, TypeVar

T = TypeVar("T")
U = TypeVar("U")


class Seq(Generic[T]):
    """A reusable sequence of lazy transformations."""

    def __init__(self, source: Sequence[T]) -> None:
        self._iterator: Callable[[], Iterator[T]] = lambda: iter(source)

    @classmethod
    def _from_iterator(cls, iterator: Callable[[], Iterator[T]]) -> "Seq[T]":
        result = cls(())
        result._iterator = iterator
        return result

    def map(self, transform: Callable[[T], U]) -> "Seq[U]":
        return Seq[U]._from_iterator(lambda: map(transform, self._iterator()))

    def filter(self, predicate: Callable[[T], bool]) -> "Seq[T]":
        return Seq[T]._from_iterator(
            lambda: filter(predicate, self._iterator())
        )

    def take(self, count: int) -> list[T]:
        if count < 0:
            raise ValueError("count must be non-negative")
        if count == 0:
            return []
        return list(islice(self._iterator(), count))
