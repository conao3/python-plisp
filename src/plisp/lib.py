from __future__ import annotations

import typing
from typing import TypeGuard

from . import types


def listp(exp: types.Expression) -> TypeGuard[types.Cell]:
    return isinstance(exp, types.Cell)


def extract_list(arg: types.Expression, num: int = 1) -> list[types.Expression]:
    items = list(cell_iter(arg))
    if len(items) != num:
        raise types.WrongNumberOfArguments(num, len(items))
    return items


def cell_iter(arg: types.Expression) -> typing.Iterator[types.Expression]:
    while listp(arg):
        yield arg.car
        arg = arg.cdr

    if arg != types.NIL:
        raise types.WrongTypeArgument('listp', arg)
