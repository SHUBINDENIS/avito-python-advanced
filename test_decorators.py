"""Тесты для модуля decorators."""

from datetime import datetime
from pathlib import Path
import re
import sys
from typing import TextIO

import pytest

import decorators
from decorators import (
    TIMESTAMP_FORMAT,
    _demo_my_write,
    calculate,
    make_timed_write,
    print_greeting,
    redirect_output,
    timed_output,
)

FIXED_NOW = datetime(2021, 12, 5, 12, 0, 0)
FIXED_PREFIX = '[2021-12-05 12:00:00]: '
TIMESTAMP_LINE_RE = re.compile(
    r'^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]: (.*)$'
)


class _FixedDateTime:
    @classmethod
    def now(cls) -> datetime:
        return FIXED_NOW


def test_my_write_formats_print_without_extra_timestamp(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет формат таймстампа, отсутствие дубля на \\n и возврат."""
    stream = sys.stdout
    original_write = stream.write
    my_write = make_timed_write(original_write)
    setattr(stream, 'write', my_write)
    try:
        print('1, 2, 3')
    finally:
        setattr(stream, 'write', original_write)

    assert sys.stdout.write == original_write
    captured = capsys.readouterr().out
    lines = captured.splitlines()
    assert len(lines) == 1
    match = TIMESTAMP_LINE_RE.match(lines[0])
    assert match is not None
    datetime.strptime(match.group(1), TIMESTAMP_FORMAT)
    assert match.group(2) == '1, 2, 3'


def test_my_write_returns_written_char_count(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет контракт write() -> int для текста, пустой строки и \\n."""
    monkeypatch.setattr(decorators, 'datetime', _FixedDateTime)
    stream = sys.stdout
    original_write = stream.write
    my_write = make_timed_write(original_write)
    setattr(stream, 'write', my_write)
    try:
        empty_count = sys.stdout.write('')
        text_count = sys.stdout.write('Hello')
        newline_count = sys.stdout.write('\n')
    finally:
        setattr(stream, 'write', original_write)

    assert empty_count == 0
    assert text_count == len(f'{FIXED_PREFIX}Hello')
    assert newline_count == 1
    assert capsys.readouterr().out == f'{FIXED_PREFIX}Hello\n'


def test_my_write_handles_empty_multiple_args_and_multiline(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет пустые строки, print с несколькими аргументами и переносы."""
    monkeypatch.setattr(decorators, 'datetime', _FixedDateTime)
    stream = sys.stdout
    original_write = stream.write
    setattr(stream, 'write', make_timed_write(original_write))
    try:
        print()
        print('')
        print('a', 'b', 'c')
        print('line 1\nline 2')
    finally:
        setattr(stream, 'write', original_write)

    expected = (
        '\n'
        '\n'
        f'{FIXED_PREFIX}a b c\n'
        f'{FIXED_PREFIX}line 1\n'
        f'{FIXED_PREFIX}line 2\n'
    )
    assert capsys.readouterr().out == expected


def test_demo_my_write_restores_stdout_write(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет демонстрацию задачи 1 и восстановление sys.stdout.write."""
    original_write = sys.stdout.write
    _demo_my_write()
    assert sys.stdout.write == original_write

    print('plain')
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert TIMESTAMP_LINE_RE.match(lines[0]) is not None
    assert lines[0].endswith(': 1, 2, 3')
    assert lines[1] == 'plain'


def test_timed_output_formats_print_greeting(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет пример print_greeting из задания."""
    monkeypatch.setattr(decorators, 'datetime', _FixedDateTime)
    print_greeting('Nikita')
    assert capsys.readouterr().out == f'{FIXED_PREFIX}Hello, Nikita!\n'


def test_timed_output_preserves_metadata_and_return_value(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет сохранение __name__, __doc__ и возвращаемого значения."""
    monkeypatch.setattr(decorators, 'datetime', _FixedDateTime)

    @timed_output
    def add_and_report(left: int, right: int, *, label: str = 'sum') -> int:
        """Складывает два числа и печатает результат."""
        total = left + right
        print(f'{label}={total}')
        return total

    assert add_and_report.__name__ == 'add_and_report'
    assert add_and_report.__doc__ == (
        'Складывает два числа и печатает результат.'
    )

    result = add_and_report(2, 3, label='total')
    assert result == 5
    assert capsys.readouterr().out == f'{FIXED_PREFIX}total=5\n'


def test_timed_output_write_contract_inside_decorated_function(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет возвращаемое число символов write() внутри timed_output."""
    monkeypatch.setattr(decorators, 'datetime', _FixedDateTime)

    @timed_output
    def write_direct() -> int:
        return sys.stdout.write('abc')

    written = write_direct()
    assert isinstance(written, int)
    assert written == len(f'{FIXED_PREFIX}abc')
    assert capsys.readouterr().out == f'{FIXED_PREFIX}abc'


def test_timed_output_restores_stdout_write_after_normal_call(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет восстановление sys.stdout.write после обычного вызова."""
    monkeypatch.setattr(decorators, 'datetime', _FixedDateTime)
    original_write = sys.stdout.write

    @timed_output
    def say_hi() -> None:
        print('hi')

    say_hi()
    assert sys.stdout.write == original_write
    print('plain')
    assert capsys.readouterr().out == f'{FIXED_PREFIX}hi\nplain\n'


def test_timed_output_restores_stdout_write_on_exception(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет восстановление sys.stdout.write при исключении."""
    monkeypatch.setattr(decorators, 'datetime', _FixedDateTime)
    original_write = sys.stdout.write

    @timed_output
    def fail_after_print() -> None:
        print('before error')
        raise RuntimeError('boom')

    with pytest.raises(RuntimeError, match='boom'):
        fail_after_print()

    assert sys.stdout.write == original_write
    print('after error')
    assert capsys.readouterr().out == (
        f'{FIXED_PREFIX}before error\n'
        'after error\n'
    )


def test_timed_output_nested_calls_do_not_duplicate_timestamp(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет отсутствие двойного таймстампа при вложенных вызовах."""
    monkeypatch.setattr(decorators, 'datetime', _FixedDateTime)

    @timed_output
    def inner() -> None:
        print('inner')

    @timed_output
    def outer() -> None:
        print('outer')
        inner()
        print('done')

    outer()
    expected = (
        f'{FIXED_PREFIX}outer\n'
        f'{FIXED_PREFIX}inner\n'
        f'{FIXED_PREFIX}done\n'
    )
    assert capsys.readouterr().out == expected


def test_redirect_output_calculate_from_task(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет calculate() из задания и содержимое function_output.txt."""
    monkeypatch.chdir(tmp_path)
    original_stdout = sys.stdout

    calculate()

    assert sys.stdout is original_stdout
    assert capsys.readouterr().out == ''

    output_file = tmp_path / 'function_output.txt'
    assert output_file.exists()

    expected_lines = [
        ' '.join(str(num ** power) for num in range(1, 20)) + ' '
        for power in range(1, 5)
    ]
    assert output_file.read_text(encoding='utf-8').splitlines() == (
        expected_lines
    )


def test_redirect_output_preserves_metadata_return_value_and_utf8(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет сохранение метаданных, возвращаемого значения и UTF-8."""
    target = tmp_path / 'greeting.txt'

    @redirect_output(target)
    def greet(name: str, greeting: str = 'Привет') -> str:
        """Печатает приветствие в файл и возвращает строку."""
        message = f'{greeting}, {name}!'
        print(message)
        return message

    assert greet.__name__ == 'greet'
    assert greet.__doc__ == 'Печатает приветствие в файл и возвращает строку.'

    result = greet('Денис', greeting='Здравствуй')
    assert result == 'Здравствуй, Денис!'
    assert capsys.readouterr().out == ''
    assert target.read_text(encoding='utf-8') == 'Здравствуй, Денис!\n'


def test_redirect_output_restores_stdout_and_closes_file_on_exception(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет восстановление sys.stdout и закрытие файла при ошибке."""
    target = tmp_path / 'partial.txt'
    original_stdout = sys.stdout
    captured_stream: list[TextIO] = []

    @redirect_output(target)
    def fail_inside() -> None:
        captured_stream.append(sys.stdout)
        print('written before error')
        raise ValueError('unexpected failure')

    with pytest.raises(ValueError, match='unexpected failure'):
        fail_inside()

    assert sys.stdout is original_stdout
    assert len(captured_stream) == 1
    assert captured_stream[0].closed is True
    assert target.read_text(encoding='utf-8') == 'written before error\n'

    print('back to console')
    assert capsys.readouterr().out == 'back to console\n'


def test_redirect_output_can_be_called_repeatedly(tmp_path: Path) -> None:
    """Проверяет повторные вызовы декорированной функции."""
    target = tmp_path / 'repeated.txt'

    @redirect_output(target)
    def emit(value: str) -> None:
        print(value)

    emit('first')
    assert target.read_text(encoding='utf-8') == 'first\n'

    emit('second')
    assert target.read_text(encoding='utf-8') == 'second\n'


def test_redirect_output_combined_with_timed_output(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Проверяет совместную работу redirect_output и timed_output."""
    monkeypatch.setattr(decorators, 'datetime', _FixedDateTime)
    target = tmp_path / 'timed.txt'
    original_stdout = sys.stdout

    @redirect_output(target)
    @timed_output
    def log_message(text: str) -> int:
        print(text)
        return len(text)

    result = log_message('Готово')
    assert result == 6
    assert sys.stdout is original_stdout
    assert capsys.readouterr().out == ''
    assert target.read_text(encoding='utf-8') == f'{FIXED_PREFIX}Готово\n'
