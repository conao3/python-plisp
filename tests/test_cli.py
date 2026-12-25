import subprocess
import sys

import pytest


def run_cli(*args, stdin=""):
    return subprocess.run(
        [sys.executable, "-m", "plisp.cli", *args],
        input=stdin,
        text=True,
        capture_output=True,
        check=False,
        timeout=10,
    )


def test_utf8_script_runs_multiple_forms(tmp_path):
    script = tmp_path / "example.lisp"
    script.write_text('(define greeting "こんにちは")\n(print greeting)\n(+ 2 3)\n', encoding="utf-8")

    result = run_cli("-i", str(script))

    assert result.returncode == 0
    assert result.stdout == '"こんにちは"\n5\n'
    assert result.stderr == ""


@pytest.mark.parametrize(
    ("args", "stdin", "output"),
    [
        (["--input", "-"], "(define x 7)\n(* x x); EOF", "49\n"),
        (["-i", "-"], "; comment only", ""),
        (["-i", "-"], "nil", "nil\n"),
        (["--eval", "(define x 2) (+ x 1)"], "", "3\n"),
        (["-e", ""], "", ""),
    ],
)
def test_cli_reads_stdin_and_inline_source(args, stdin, output):
    result = run_cli(*args, stdin=stdin)

    assert result.returncode == 0
    assert result.stdout == output
    assert result.stderr == ""


@pytest.mark.parametrize("source", ["(print 5) (", "(car 5) (print 9)"])
def test_cli_stops_on_syntax_and_eval_errors(source):
    result = run_cli("-e", source)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.startswith("Error: ")
    assert "Traceback" not in result.stderr


BIG_INT = f"(* {'9' * 4000} {'9' * 4000})"
LIMIT_SOURCES = [
    ("(define f (lambda (x) (f x))) (f 1)", "Recursion depth exceeded"),
    ("(" * 3000 + ")" * 3000, "Recursion depth exceeded"),
    (BIG_INT, "decimal digit limit"),
    (f"(print {BIG_INT})", "decimal digit limit"),
    (f"({BIG_INT})", "decimal digit limit"),
    (f"(+ 1 (cons {BIG_INT} nil))", '(wrong-type-argument "integerp" "<Cell>")'),
]


@pytest.mark.parametrize(("source", "message"), LIMIT_SOURCES)
def test_cli_reports_interpreter_limits_as_lisp_errors(source, message):
    result = run_cli("-i", "-", stdin=source)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.startswith("Error: ")
    assert message in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(("source", "message"), LIMIT_SOURCES)
def test_repl_continues_after_interpreter_limits(source, message):
    # The REPL reads one form per line.
    lines = source.replace(") (f 1)", ")\n(f 1)")
    result = run_cli(stdin=f"{lines}\n(+ 1 2)\n")

    assert result.returncode == 0
    assert message in result.stdout
    assert result.stdout.endswith("plisp> 3\nplisp> ")
    assert result.stderr == ""


def test_cli_debug_mode_shows_traceback():
    result = run_cli("--debug", "-e", "unknown")

    assert result.returncode == 1
    assert "Undefined symbol unknown" in result.stderr
    assert "Traceback" in result.stderr


def test_cli_reports_missing_and_non_utf8_files(tmp_path):
    missing = tmp_path / "missing.lisp"
    bad_encoding = tmp_path / "bad.lisp"
    bad_encoding.write_bytes(b"\xff")

    for path in [missing, bad_encoding]:
        result = run_cli("-i", str(path))

        assert result.returncode == 1
        assert result.stdout == ""
        assert result.stderr.startswith("Error: ")
        assert "Traceback" not in result.stderr


def test_cli_rejects_conflicting_input_options():
    result = run_cli("--eval", "1", "-i", "-")

    assert result.returncode == 2
    assert "not allowed with argument" in result.stderr


def test_repl_keeps_single_form_behavior_and_ignores_comment_lines():
    result = run_cli(stdin="; comment\n(+ 2 3) (+ 6 7)\n")

    assert result.returncode == 0
    assert result.stdout == "plisp> plisp> 5\nplisp> "
    assert result.stderr == ""
