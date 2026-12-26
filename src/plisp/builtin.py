from __future__ import annotations

import builtins

from . import core, lib, types


def atom(args: types.Expression, _env: core.Env) -> types.Symbol:
    (x,) = lib.extract_list(args)

    val = core.eval(x, _env)

    if isinstance(val, types.Atom):
        return types.T

    return types.NIL


def eq(args: types.Expression, _env: core.Env) -> types.Symbol:
    (x, y) = lib.extract_list(args, 2)

    x_val = core.eval(x, _env)
    y_val = core.eval(y, _env)

    if x_val == y_val:
        return types.T

    return types.NIL


def car(args: types.Expression, _env: core.Env) -> types.Expression:
    (x,) = lib.extract_list(args)

    val = core.eval(x, _env)

    if not isinstance(val, types.Cell):
        raise types.PlispError('Expected cons cell')

    return val.car


def cdr(args: types.Expression, _env: core.Env) -> types.Expression:
    (x,) = lib.extract_list(args)

    val = core.eval(x, _env)

    if not isinstance(val, types.Cell):
        raise types.PlispError('Expected cons cell')

    return val.cdr


def cons(args: types.Expression, _env: core.Env) -> types.Cell:
    (x, y) = lib.extract_list(args, 2)

    x_val = core.eval(x, _env)
    y_val = core.eval(y, _env)

    return types.Cell(car=x_val, cdr=y_val)


def cond(args: types.Expression, env: core.Env) -> types.Expression:
    for arg in list(lib.cell_iter(args)):  # check the whole clause list first
        if not isinstance(arg, types.Cell):
            raise types.PlispError('Expected cons cell')

        if (ret := core.eval(arg.car, env)) != types.NIL:
            for x in lib.cell_iter(arg.cdr):
                ret = core.eval(x, env)

            return ret

    return types.NIL


def quote(args: types.Expression, _env: core.Env) -> types.Expression:
    (x,) = lib.extract_list(args)

    return x


def lambda_(args: types.Expression, env: core.Env) -> types.Closure:
    (_params, _body) = lib.extract_list(args, 2)  # just check

    return types.Closure(car=types.Symbol('lambda'), cdr=args, env=env)


def define(args: types.Expression, env: core.Env) -> types.Expression:
    (x, y) = lib.extract_list(args, 2)

    if not isinstance(x, types.Symbol):
        raise types.PlispError('Expected symbol')

    # core.eval never looks these names up, so a binding would have no effect.
    if x.name in ('nil', 't') or x.name.startswith(':'):
        raise types.PlispError(f'Cannot define constant {x.name}')

    val = core.eval(y, env)

    env.symbols[x.name] = types.Symbol(name=x.name, value=val)

    return val


def print(args: types.Expression, _env: core.Env) -> types.Expression:
    (x,) = lib.extract_list(args)

    val = core.eval(x, _env)

    builtins.print(str(val))

    return val


def makunbound(args: types.Expression, env: core.Env) -> types.Expression:
    (x,) = lib.extract_list(args)

    x_val = core.eval(x, env)

    if not isinstance(x_val, types.Symbol):
        raise types.PlispError('Expected symbol')

    if not (e := env.find(x_val.name)):
        return x_val

    e.symbols[x_val.name].value = None

    return x_val


def one_plus(args: types.Expression, _env: core.Env) -> types.Int:
    (x,) = lib.extract_list(args)

    x_val = core.eval(x, _env)

    if not isinstance(x_val, types.Int):
        raise types.PlispError('Expected integer')

    return types.Int(value=x_val.value + 1)


def _int_args(args: types.Expression, env: core.Env) -> list[int]:
    ret: list[int] = []

    for arg in lib.cell_iter(args):
        val = core.eval(arg, env)

        if not isinstance(val, types.Int):
            raise types.WrongTypeArgument('integerp', val)

        ret.append(val.value)

    return ret


def plus(args: types.Expression, env: core.Env) -> types.Int:
    return types.Int(value=sum(_int_args(args, env)))


def minus(args: types.Expression, env: core.Env) -> types.Int:
    vals = _int_args(args, env)

    if not vals:
        return types.Int(value=0)

    if len(vals) == 1:
        return types.Int(value=-vals[0])

    return types.Int(value=vals[0] - sum(vals[1:]))


def multiply(args: types.Expression, env: core.Env) -> types.Int:
    ret = 1

    for val in _int_args(args, env):
        ret *= val

    return types.Int(value=ret)


def divide(args: types.Expression, env: core.Env) -> types.Int:
    vals = _int_args(args, env)

    if not vals:
        raise types.WrongNumberOfArguments(1, 0)

    if len(vals) == 1:
        vals = [1, vals[0]]

    ret = vals[0]

    for val in vals[1:]:
        if val == 0:
            raise types.ArithError('division by zero')

        quotient = abs(ret) // abs(val)
        ret = quotient if (ret < 0) == (val < 0) else -quotient

    return types.Int(value=ret)
