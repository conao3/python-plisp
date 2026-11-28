import re

from plisp import core
from plisp import types


def test__001_read():
    with open('./tests/specs/001_read.lisp', 'r') as f:
        ret = None

        for line in f:
            line = line.strip()

            if line.startswith(';;') or line.startswith(';>>>'):
                continue

            if line.startswith(';/'):
                assert re.match(line[len(';/'):], ret)
                continue

            if line.startswith(';'):
                assert ret == line[len(';=>'):]
                continue

            if line:
                print(repr(line))
                try:
                    ret = str(core.read(line))
                except types.PlispError as e:
                    ret = str(e)


def test__002_eval():
    with open('./tests/specs/002_eval.lisp', 'r') as f:
        ret = None
        env = core.create_env()

        for line in f:
            line = line.strip()

            if line.startswith(';;') or line.startswith(';>>>'):
                continue

            if line.startswith(';/'):
                assert re.match(line[len(';/'):], ret)
                continue

            if line.startswith(';'):
                assert ret == line[len(';=>'):]
                continue

            if line:
                print(repr(line))
                try:
                    ret = core.print(core.eval(core.read(line), env))
                except types.PlispError as e:
                    ret = str(e)
