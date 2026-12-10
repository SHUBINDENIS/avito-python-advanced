"""Декораторы для меток времени и перенаправления стандартного вывода."""

from datetime import datetime
import functools
import os
from pathlib import Path
import sys
import tempfile
from typing import Callable, ParamSpec, TypeVar

P = ParamSpec('P')
R = TypeVar('R')

TIMESTAMP_FORMAT = '%Y-%m-%d %H:%M:%S'


def make_timed_write(
    original_write: Callable[[str], int],
) -> Callable[[str], int]:
    """Создаёт функцию записи с меткой времени в начале непустых строк."""
    at_line_start = True

    def my_write(string_text: str) -> int:
        nonlocal at_line_start
        if not string_text:
            return original_write(string_text)

        parts: list[str] = []
        for chunk in string_text.splitlines(keepends=True):
            if at_line_start and chunk not in ('\n', '\r\n', '\r'):
                timestamp = datetime.now().strftime(TIMESTAMP_FORMAT)
                parts.append(f'[{timestamp}]: {chunk}')
            else:
                parts.append(chunk)
            at_line_start = chunk.endswith('\n')

        return original_write(''.join(parts))

    setattr(my_write, '_is_timed_write', True)
    return my_write


def timed_output(function: Callable[P, R]) -> Callable[P, R]:
    """Добавляет метку времени к каждой непустой строке вывода в stdout."""

    @functools.wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        stream = sys.stdout
        original_write = stream.write
        if getattr(original_write, '_is_timed_write', False):
            return function(*args, **kwargs)

        setattr(stream, 'write', make_timed_write(original_write))
        try:
            return function(*args, **kwargs)
        finally:
            setattr(stream, 'write', original_write)

    return wrapper


def redirect_output(
    filepath: str | os.PathLike[str],
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Перенаправляет стандартный вывод функции в указанный файл."""

    def decorator(function: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(function)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            original_stdout = sys.stdout
            with open(filepath, 'w', encoding='utf-8') as output_file:
                sys.stdout = output_file
                try:
                    return function(*args, **kwargs)
                finally:
                    sys.stdout = original_stdout

        return wrapper

    return decorator


@timed_output
def print_greeting(name: str) -> None:
    """Печатает приветствие с меткой времени."""
    print(f'Hello, {name}!')


def _print_powers() -> None:
    for power in range(1, 5):
        for num in range(1, 20):
            print(num ** power, end=' ')
        print()


@redirect_output('./function_output.txt')
def calculate() -> None:
    """Записывает таблицу степеней чисел в файл ./function_output.txt."""
    _print_powers()


def _demo_my_write() -> None:
    """Задача 1: временная подмена sys.stdout.write на my_write."""
    stream = sys.stdout
    original_write = stream.write
    my_write = make_timed_write(original_write)
    setattr(stream, 'write', my_write)
    try:
        print('1, 2, 3')
    finally:
        setattr(stream, 'write', original_write)


def _demo_redirect_output() -> None:
    """Задача 3: демонстрация перенаправления вывода во временный файл."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        output_path = Path(tmp_dir) / 'function_output.txt'
        redirected_calculate = redirect_output(output_path)(_print_powers)
        redirected_calculate()
        print(output_path.read_text(encoding='utf-8'), end='')


def main() -> None:
    """Запускает демонстрацию всех трёх задач."""
    _demo_my_write()
    print_greeting('Nikita')
    _demo_redirect_output()


if __name__ == '__main__':
    main()
