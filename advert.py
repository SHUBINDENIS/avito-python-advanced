"""Карточка объявления с доступом к данным JSON через атрибуты."""

import json
from keyword import iskeyword
from types import SimpleNamespace


def _as_attributes(value):
    if isinstance(value, dict):
        fields = SimpleNamespace()
        _set_fields(fields, value)
        return fields
    if isinstance(value, list):
        return [_as_attributes(item) for item in value]
    return value


def _set_fields(obj, fields):
    for key, value in fields.items():
        name = f'{key}_' if iskeyword(key) else key
        setattr(obj, name, _as_attributes(value))


class Advert:
    """Объявление с обязательным заголовком и неотрицательной ценой."""

    title: str

    def __init__(self, mapping):
        if 'title' not in mapping:
            raise ValueError('У объявления должен быть заголовок')
        fields = dict(mapping)
        self.price = fields.pop('price', 0)
        _set_fields(self, fields)

    @property
    def price(self) -> int:
        return self._price

    @price.setter
    def price(self, value: int) -> None:
        if value < 0:
            raise ValueError('Цена не может быть отрицательной')
        self._price = value

    def __str__(self) -> str:
        return f'{self.title} | {self.price} ₽'


class ColorizeMixin:
    """Добавляет цвет к строке, которую возвращает следующий класс по MRO."""

    repr_color_code: int

    def __str__(self) -> str:
        original = super().__str__()
        return f'\x1b[{self.repr_color_code}m{original}\x1b[0m'


class ColoredAdvert(ColorizeMixin, Advert):
    # В миксине super().__str__() вызывает Advert.__str__(), потому что
    # Advert следует за ColorizeMixin в порядке разрешения методов.
    repr_color_code = 33


class Message:
    """Текстовый объект для проверки повторного использования миксина."""

    def __str__(self) -> str:
        return 'Готово'


class GreenMessage(ColorizeMixin, Message):
    repr_color_code = 32


def _expect_value_error(action, *args):
    try:
        action(*args)
    except ValueError:
        return
    raise AssertionError('Ожидался ValueError')


def _check_examples():
    listing = json.loads('''{
        "title": "Вельш-корги",
        "price": 1000,
        "class": "dogs",
        "location": {"address": "Тишково"},
        "photos": [{"url": "https://example.com/corgi.jpg"}]
    }''')
    ad = Advert(listing)
    assert ad.location.address == 'Тишково'
    assert ad.photos[0].url == 'https://example.com/corgi.jpg'
    assert ad.class_ == 'dogs'
    assert str(ad) == 'Вельш-корги | 1000 ₽'

    free_ad = Advert({'title': 'Учебник'})
    assert free_ad.price == 0
    free_ad.price = 200
    assert free_ad.price == 200
    assert str(free_ad) == 'Учебник | 200 ₽'

    assert str(ColoredAdvert(listing)) == '\x1b[33mВельш-корги | 1000 ₽\x1b[0m'
    assert str(GreenMessage()) == '\x1b[32mГотово\x1b[0m'

    _expect_value_error(Advert, {'price': 1000})
    _expect_value_error(Advert, {'title': 'Учебник', 'price': -1})
    _expect_value_error(setattr, free_ad, 'price', -1)
    assert free_ad.price == 200


if __name__ == '__main__':
    _check_examples()
