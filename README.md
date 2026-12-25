<p align="center"><img src="docs/assets/banner.png" alt="plisp: A small Lisp interpreter written in Python" width="880"></p>
<p align="center"><strong>A small Lisp interpreter written in Python</strong></p>
<p align="center"><a href="https://github.com/conao3/python-plisp/actions/workflows/ci.yml"><img src="https://github.com/conao3/python-plisp/actions/workflows/ci.yml/badge.svg?branch=master" alt="CI"></a> <a href="https://github.com/conao3/python-plisp/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-plisp?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#built-in-functions">Built-in Functions</a> | <a href="#development">Development</a> | <a href="#license">License</a></p>
<h1>plisp</h1>

A Pure Lisp interpreter written in Python.

This project implements the original Lisp primitives as defined by John McCarthy, providing a minimal yet complete Lisp environment for learning and experimentation.

## Features

- Core Lisp primitives: `atom`, `eq`, `car`, `cdr`, `cons`, `cond`, `quote`
- Lambda expressions and function definitions
- Interactive REPL with command history where readline is available
- Script execution from files, standard input, or inline source
- Clean, readable implementation using Python dataclasses

## Installation

```bash
pip install plisp
```

Or install from source:

```bash
git clone https://github.com/conao3/python-plisp.git
cd python-plisp
pip install .
```

## Usage

### Interactive REPL

Start the interactive interpreter:

```bash
plisp
```

Example session:

```lisp
plisp> (car '(a b c))
a
plisp> (cdr '(a b c))
(b c)
plisp> (cons 'x '(y z))
(x y z)
plisp> (define square (lambda (x) (* x x)))
(lambda (x) (* x x))
plisp> (square 5)
25
```

### Execute a File

Run a Lisp script from a file:

```bash
plisp -i script.lisp
```

Read from standard input:

```bash
printf '%s\n' '(define x 7)' '(* x x)' | plisp -i -
# 49
```

Files and standard input may contain several forms. plisp reads the whole script,
evaluates forms in order in the same environment, and prints only the last
result. Use `(print value)` to emit intermediate output. Empty or comment-only
input produces no output. A semicolon starts a comment through the end of its
line, except inside a string.

### Evaluate Inline Source

```bash
plisp --eval '(define x 7) (* x x)'
# 49
```

`-e` is shorthand for `--eval`. Inline source follows the same rules as scripts
and cannot be combined with `--input`. Errors in scripts or inline source are
written to standard error and produce a nonzero exit status. These include
recursion or nesting that exceeds the Python recursion limit, and printing an
integer that exceeds the Python decimal digit limit.

### Debug Mode

Enable debug mode for detailed error traces:

```bash
plisp --debug
```

## Built-in Functions

| Function | Description |
|----------|-------------|
| `atom`   | Returns `t` if the argument is an atom, `nil` otherwise |
| `eq`     | Returns `t` if two atoms are equal |
| `car`    | Returns the first element of a cons cell |
| `cdr`    | Returns the rest of a cons cell |
| `cons`   | Constructs a new cons cell |
| `cond`   | Conditional expression |
| `quote`  | Returns the argument unevaluated |
| `lambda` | Creates an anonymous function |
| `define` | Binds a value to a symbol |
| `print`  | Prints a value and returns it |

## Development

Install development dependencies:

```bash
poetry install
```

Run tests:

```bash
poetry run pytest
```

## Requirements

- Python 3.11 or higher

## License

Apache-2.0. See [LICENSE](LICENSE).
