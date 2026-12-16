from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence

try:
    import readline  # noqa: F401  # Enable interactive line editing and history.
except ImportError:
    pass  # Readline is optional (for example, on Windows).

from . import core, types

logger = logging.getLogger(__name__)


def repl(debug=False):
    while True:
        try:
            line = input("plisp> ")
            if (ret := core.rep(line)) is not None:
                print(ret)

        except types.PlispError as e:
            print(f'Error: {e}')
            if debug:
                logger.exception('')

        except (KeyboardInterrupt, EOFError):
            break

        except Exception:
            logger.exception('Plisp internal error')


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="plisp")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("-i", "--input", help="read a UTF-8 file (use - for stdin)")
    source.add_argument("-e", "--eval", help="evaluate Lisp source on the command line")
    parser.add_argument("--debug", action="store_true", help="show error tracebacks")
    args = parser.parse_args(argv)

    if args.input is None and args.eval is None:
        repl(debug=args.debug)
        return 0

    try:
        if args.eval is not None:
            text = args.eval
        elif args.input == "-":
            text = sys.stdin.read()
        else:
            with open(args.input, encoding="utf-8") as infile:
                text = infile.read()

        if (ret := core.rep_all(text)) is not None:
            print(ret)
    except (types.PlispError, OSError, UnicodeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.debug:
            logger.exception("Plisp could not run the input")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
