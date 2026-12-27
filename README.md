<p align="center"><img src="docs/assets/banner.png" alt="plisp: A small Lisp interpreter written in Python" width="880"></p>
<p align="center"><strong>A small Lisp interpreter written in Python</strong></p>
<p align="center"><a href="https://github.com/conao3/python-plisp/actions/workflows/ci.yml"><img src="https://github.com/conao3/python-plisp/actions/workflows/ci.yml/badge.svg?branch=master" alt="CI"></a> <a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-plisp" alt="License"></a> <a href="https://github.com/conao3/python-plisp/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-plisp?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#built-in-functions">Built-in Functions</a> | <a href="#license">License</a></p>

Understanding how a minimal Lisp evaluates S-expressions is easiest with a compact, readable implementation. `plisp` is a small Pure Lisp interpreter written in Python that provides an interactive REPL, file and stdin execution, and inline expression evaluation.

## Installation

Clone the repository and install the package locally:

```bash
git clone https://github.com/conao3/python-plisp.git
cd python-plisp
pip install .
```

## Usage

Run `plisp` interactively, evaluate a file or stdin, or pass a one-liner with `-e`:

```bash
# Start the interactive REPL
plisp

# Evaluate an inline expression
plisp -e '(car (cons (quote a) (quote b)))'
# a

# Run a script file or read from stdin
plisp -i script.lisp
echo '(print (quote hello))' | plisp -i -

# Print debug trace during evaluation
plisp --debug -e '(eq (quote x) (quote x))'
```

Example REPL session:

```lisp
> (define second (lambda (xs) (car (cdr xs))))
> (second (quote (a b c)))
b
```

## Built-in Functions

`plisp` implements ten core Pure Lisp primitives and forms:

| Form | Description |
| --- | --- |
| `atom` | Returns true when the argument is an atom |
| `eq` | Tests equality of two atoms |
| `car` | Returns the first element of a cons cell |
| `cdr` | Returns the rest of a cons cell |
| `cons` | Constructs a new pair from two values |
| `cond` | Evaluates conditional clauses in order |
| `quote` | Returns an expression without evaluating it |
| `lambda` | Creates an anonymous function |
| `define` | Binds a symbol in the current environment |
| `print` | Writes an evaluated value to stdout |

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE) for details.
