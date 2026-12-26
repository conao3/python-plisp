from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable
from typing import Any

from . import util


class Expression:
    pass


class Atom(Expression):
    pass


@dataclasses.dataclass
class Symbol(Atom):
    name: str
    value: Expression | None = None

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f'Symbol(name={self.name!r}, value={self.value!r})'


NIL = Symbol('nil')
T = Symbol('t')


@dataclasses.dataclass
class Int(Atom):
    value: int

    def __str__(self) -> str:
        try:
            return str(self.value)
        except ValueError as exc:
            raise ArithError('Integer exceeds the decimal digit limit') from exc

    def __repr__(self) -> str:
        return f'Int(value={self.value!r})'


@dataclasses.dataclass
class String(Atom):
    value: str

    def __str__(self) -> str:
        escaped = self.value.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')

        return '"' + escaped + '"'

    def __repr__(self) -> str:
        return f'String(value={self.value!r})'


@dataclasses.dataclass
class Vector(Atom):
    items: list[Expression]

    def __str__(self) -> str:
        return '[' + ' '.join(str(elm) for elm in self.items) + ']'

    def __repr__(self) -> str:
        return f'Vector(items={self.items!r})'


@dataclasses.dataclass
class HashMap(Atom):
    items: list[tuple[Expression, Expression]]

    def __str__(self) -> str:
        return '{' + ' '.join(f'{key} {val}' for key, val in self.items) + '}'

    def __repr__(self) -> str:
        return f'HashMap(items={self.items!r})'


@dataclasses.dataclass
class Cell(Expression):
    car: Expression
    cdr: Expression

    def __str__(self) -> str:
        if (
            isinstance(self.car, Symbol) and
            self.car.name == 'quote' and
            isinstance(self.cdr, Cell) and
            self.cdr.cdr == NIL
        ):
            return "'" + str(self.cdr.car)

        lst: list[str] = []
        close = ')'
        cell = self
        while isinstance(cell, Cell):
            car = str(cell.car)
            if lst and car.startswith('.'):
                # The reader takes a dot here as the cdr marker, so nest the tail.
                car = '. (' + car
                close += ')'
            lst.append(car)
            cell = cell.cdr

        if cell != NIL:
            lst.append('. ' + str(cell))

        return '(' + ' '.join(lst) + close

    def __repr__(self) -> str:
        return f'Cell(car={self.car!r}, cdr={self.cdr!r})'


@dataclasses.dataclass
class Closure(Cell):
    env: Any

    def __repr__(self) -> str:
        return f'Closure(car={self.car!r}, cdr={self.cdr!r})'


@dataclasses.dataclass
class BuiltinFunction(Expression):
    name: str
    value: Callable[..., Expression]

    def __str__(self) -> str:
        return f'<builtin function {self.name}>'

    def __repr__(self) -> str:
        return f'BuiltinFunction(name={self.name!r}, fn={self.value!r})'


def _error_arg(arg: object) -> str:
    """Describe an error argument, even if it has no printed representation."""
    try:
        return str(arg)
    except (PlispError, RecursionError):
        return f'<{type(arg).__name__}>'


class PlispError(Exception):
    def __str__(self) -> str:
        name = util.camel_to_kebab(self.__class__.__name__)

        return f'({name} {" ".join([json.dumps(elm, default=_error_arg) for elm in self.args])})'


class SyntaxError(PlispError):
    pass


class EvalError(PlispError):
    pass


class WrongTypeArgument(PlispError):
    pass


class WrongNumberOfArguments(PlispError):
    pass


class VoidValiable(PlispError):
    pass


class ArithError(PlispError):
    pass
