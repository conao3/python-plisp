from __future__ import annotations

import contextlib
import re
import typing

from . import builtin, lib, types


class Env:
    def __init__(
        self,
        symbols: dict[str, types.Symbol] | None = None,
        parent: Env | None = None,
    ):
        self.parent = parent
        self.symbols = {} if symbols is None else symbols

    def find(self, name: str) -> Env | None:
        if name in self.symbols:
            return self

        if self.parent:
            return self.parent.find(name)

        return None


builtin_functions = {
    'atom': types.BuiltinFunction(name='atom', value=builtin.atom),
    'eq': types.BuiltinFunction(name='eq', value=builtin.eq),
    'car': types.BuiltinFunction(name='car', value=builtin.car),
    'cdr': types.BuiltinFunction(name='cdr', value=builtin.cdr),
    'cons': types.BuiltinFunction(name='cons', value=builtin.cons),
    'cond': types.BuiltinFunction(name='cond', value=builtin.cond),
    'quote': types.BuiltinFunction(name='quote', value=builtin.quote),
    'lambda': types.BuiltinFunction(name='lambda', value=builtin.lambda_),
    'define': types.BuiltinFunction(name='define', value=builtin.define),
    'print': types.BuiltinFunction(name='print', value=builtin.print),

    # out of scope of Pure Lisp
    'makunbound': types.BuiltinFunction(name='makunbound', value=builtin.makunbound),
    '1+': types.BuiltinFunction(name='1+', value=builtin.one_plus),
    '+': types.BuiltinFunction(name='+', value=builtin.plus),
    '-': types.BuiltinFunction(name='-', value=builtin.minus),
    '*': types.BuiltinFunction(name='*', value=builtin.multiply),
    '/': types.BuiltinFunction(name='/', value=builtin.divide),
}


def create_env() -> Env:
    return Env(symbols={elm: types.Symbol(name=elm, value=fn) for elm, fn in builtin_functions.items()})


global_env = create_env()


_TOKEN_DELIMITERS = '()[]{};"'
_TOKEN = re.compile(r'[^\s' + re.escape(_TOKEN_DELIMITERS) + ']*')
_INTEGER = re.compile(r'[+-]?[0-9]+')


class Reader:
    def __init__(self, src: str):
        self.src = src
        self.pos = 0

        self.lensrc = len(src)

    @property
    def char(self) -> str:
        if self.pos >= self.lensrc:
            raise types.PlispError('Unexpected EOF')

        return self.src[self.pos]

    @property
    def peek_char(self) -> str:
        return self.src[self.pos + 1]

    def skip_whitespace(self):
        while self.pos < self.lensrc and self.src[self.pos].isspace():
            self.pos += 1

    def skip_trivia(self) -> None:
        while True:
            self.skip_whitespace()
            if self.pos == self.lensrc or self.char != ';':
                return

            end = self.src.find('\n', self.pos)
            self.pos = self.lensrc if end == -1 else end + 1

    def read_seq(self, close: str) -> list[types.Expression]:
        items: list[types.Expression] = []

        while True:
            self.skip_trivia()
            if self.char == close:
                self.pos += 1
                return items

            items.append(self.read())

    def read_list(self) -> types.Expression:
        items: list[types.Expression] = []
        tail: types.Expression = types.NIL

        while True:
            self.skip_trivia()
            if self.char == ')':
                break
            if items and self.char == '.':
                self.pos += 1
                tail = self.read()
                self.skip_trivia()
                if self.char != ')':
                    raise types.SyntaxError("Expected ')' after cons cdr")
                break

            items.append(self.read())

        self.pos += 1
        for item in reversed(items):
            tail = types.Cell(car=item, cdr=tail)
        return tail

    def read(self) -> types.Expression:
        self.skip_trivia()

        if self.char == "'":
            self.pos += 1
            body = types.Cell(car=self.read(), cdr=types.NIL)
            return types.Cell(car=types.Symbol('quote'), cdr=body)

        if self.char == '(':
            self.pos += 1
            return self.read_list()

        if self.char == '[':
            self.pos += 1
            return types.Vector(items=self.read_seq(']'))

        if self.char == '{':
            self.pos += 1
            items = self.read_seq('}')

            if len(items) % 2 != 0:
                raise types.SyntaxError('odd number of elements in map literal')

            return types.HashMap(items=list(zip(items[::2], items[1::2])))

        if self.char in ')]}':
            raise types.SyntaxError(f'unexpected `{self.char}\'')

        if self.char == '"':
            self.pos += 1
            chars: list[str] = []

            while self.char != '"':
                if self.char == '\\':
                    self.pos += 1
                    chars.append({'n': '\n'}.get(self.char, self.char))
                else:
                    chars.append(self.char)

                self.pos += 1

            self.pos += 1
            return types.String(value=''.join(chars))

        start = self.pos
        if type(self) is Reader and type(self.src) is str:
            self.pos = _TOKEN.match(self.src, start, self.lensrc).end()
        else:  # Subclasses may override how characters are read.
            while self.pos < self.lensrc and not (
                self.char.isspace() or self.char in _TOKEN_DELIMITERS
            ):
                self.pos += 1

        token = self.src[start:self.pos]
        if _INTEGER.fullmatch(token):
            try:
                return types.Int(value=int(token))
            except ValueError as exc:
                raise types.SyntaxError('Integer literal exceeds the decimal digit limit') from exc

        return types.Symbol(name=token)


def read(x: str | None) -> types.Expression | None:
    """Read the first form, or return None if there are no forms."""
    if not x:
        return None

    reader = Reader(x)
    reader.skip_trivia()
    return reader.read() if reader.pos < reader.lensrc else None


def read_all(x: str) -> list[types.Expression]:
    """Read every form without evaluating it."""
    reader = Reader(x)
    forms: list[types.Expression] = []
    while True:
        reader.skip_trivia()
        if reader.pos == reader.lensrc:
            return forms

        forms.append(reader.read())


def lambda_apply(proc: types.Expression, raw_cdr: types.Expression, env: Env) -> types.Expression:
    if not isinstance(proc, types.Cell):
        raise types.PlispError(f'Expected function, got {proc}')

    if not isinstance(proc.car, types.Symbol) or proc.car.name != 'lambda':
        raise types.PlispError(f'Expected lambda, got {proc}')

    (params, body) = lib.extract_list(proc.cdr, 2)

    params_lst = list(lib.cell_iter(params))
    if not all(isinstance(elm, types.Symbol) for elm in params_lst):
        raise types.PlispError(f'Expected list of symbols, got {params}')

    raw_args = list(lib.cell_iter(raw_cdr))
    if len(params_lst) != len(raw_args):
        raise types.WrongNumberOfArguments(len(params_lst), len(raw_args))

    args = [eval(arg, env) for arg in raw_args]
    params_syms = typing.cast(list[types.Symbol], params_lst)
    fn_symbols = {
        param.name: types.Symbol(name=param.name, value=value)
        for param, value in zip(params_syms, args)
    }

    parent = proc.env if isinstance(proc, types.Closure) else env

    return eval(body, Env(fn_symbols, parent))


@typing.overload
def eval(x: None, env: Env = ...) -> None: ...

@typing.overload
def eval(x: types.Expression, env: Env = ...) -> types.Expression: ...

def eval(
    x: types.Expression | None, env: Env = global_env
) -> types.Expression | None:
    if not x:
        return

    if isinstance(x, types.Symbol):
        if x.name == 'nil':
            return types.NIL
        if x.name == 't':
            return types.T
        if x.name.startswith(':'):
            return x

        if (
            (not (e := env.find(x.name))) or
            (not (ret := e.symbols[x.name].value))
        ):
            raise types.PlispError(f'Undefined symbol {x.name}')

        return ret

    if isinstance(x, types.Vector):
        return types.Vector(items=[eval(elm, env) for elm in x.items])

    if isinstance(x, types.HashMap):
        return types.HashMap(items=[(key, eval(val, env)) for key, val in x.items])

    if not isinstance(x, types.Cell):
        return x

    proc = eval(x.car, env)

    if isinstance(proc, types.Symbol):
        proc = eval(proc, env)

    if isinstance(proc, types.BuiltinFunction):
        return proc.value(x.cdr, env)

    return lambda_apply(proc, x.cdr, env)


def print(x: types.Expression | None) -> str | None:
    if not x:
        return

    return str(x)


@contextlib.contextmanager
def _recursion_guard() -> typing.Iterator[None]:
    """Report exhaustion of the Python stack as a Lisp error."""
    try:
        yield
    except RecursionError as exc:
        raise types.PlispError('Recursion depth exceeded') from exc


@_recursion_guard()
def rep(x: str) -> str | None:
    return print(eval(read(x)))


@_recursion_guard()
def rep_all(x: str, env: Env = global_env) -> str | None:
    """Evaluate all forms in order and return the last printed representation."""
    result = None
    for form in read_all(x):
        result = eval(form, env)
    return print(result)
