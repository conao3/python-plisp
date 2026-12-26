import sys

import pytest

from plisp import core, types


@pytest.mark.parametrize("source", ["", " \n\t", "; EOF", "; first\n ;; second"])
def test_empty_input_has_no_forms(source):
    assert core.read(source) is None
    assert core.read_all(source) == []
    assert core.rep_all(source) is None


def test_read_still_consumes_only_the_first_form():
    assert core.read("one two ]") == types.Symbol("one")


def test_read_all_handles_comments_and_adjacent_forms():
    source = ';; header\nalpha; adjacent comment\n(+ 1 2)[3; comment\n4] {";" "a;b"}; EOF'
    assert [str(form) for form in core.read_all(source)] == [
        "alpha", "(+ 1 2)", "[3 4]", '{";" "a;b"}',
    ]


def test_reader_handles_comments_before_dotted_tail_and_close():
    assert str(core.read("(a ; head\n . ; tail\n b; close\n)")) == "(a . b)"
    assert str(core.read("(a .b)")) == "(a . b)"


def test_read_whitespace_and_comment_after_symbol_inside_list():
    assert str(core.read("(alpha; note\nbeta\u00a02)")) == "(alpha beta 2)"


def test_reader_does_not_recurse_for_flat_lists_or_comment_blocks():
    elements = " ".join(str(i) for i in range(2500))
    comments = "; line\n" * 2500
    source = f"{comments}({elements})"
    assert str(core.read(source)) == f"({elements})"


@pytest.mark.parametrize("source", ["('; no form", "[1 ; unclosed", "(a . b c)", "';", "{a}", "]"])
def test_invalid_forms_raise_lisp_errors(source):
    with pytest.raises(types.PlispError):
        core.read_all(source)


def test_rep_all_shares_environment_and_returns_only_last_value():
    env = core.create_env()
    assert core.rep_all("(define x 7) (* x x)", env) == "49"
    assert core.eval(core.read("x"), env) == types.Int(7)


def test_rep_all_reads_entire_script_before_evaluating():
    env = core.create_env()
    with pytest.raises(types.PlispError):
        core.rep_all("(define x 7) (", env)
    assert env.find("x") is None


def test_fresh_environments_do_not_share_bindings():
    first, second = core.Env(), core.Env()
    first.symbols["x"] = types.Symbol("x")
    assert second.find("x") is None


def test_define_does_not_mutate_reader_forms_or_quoted_symbols():
    form = core.read("(define x 'x)")
    env = core.create_env()
    assert core.eval(form, env) == types.Symbol("x")
    assert core.eval(form, env) == types.Symbol("x")
    assert core.rep_all("(eq x 'x)", env) == "t"


@pytest.mark.parametrize(
    ("source", "arity"),
    [
        ("((lambda (x y) x) 1)", (2, 1)),
        ("((lambda (x) x) 1 2 3)", (1, 3)),
        ("((lambda () 4) (print 5))", (0, 1)),
        ("(car)", (1, 0)),
        ("(cons 'a 'b 'c 'd)", (2, 4)),
    ],
)
def test_argument_counts_are_checked_before_evaluation(source, arity, capsys):
    with pytest.raises(types.WrongNumberOfArguments) as exc:
        core.rep_all(source, core.create_env())
    assert exc.value.args == arity
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("source", ["(+ . x)", "((lambda x 1))", "((lambda (x . y) x) 1)"])
def test_call_argument_and_parameter_lists_must_be_proper(source):
    with pytest.raises(types.WrongTypeArgument):
        core.rep_all(source, core.create_env())


def test_nested_closure_captures_its_defining_scope():
    source = """
    (define make-adder (lambda (x) (lambda (y) (+ x y))))
    (define add-seven (make-adder 7))
    (define x 100)
    (add-seven 2)
    """
    assert core.rep_all(source, core.create_env()) == "9"


@pytest.mark.parametrize("name", ["nil", "t", ":x"])
def test_define_rejects_constants_before_evaluation(name, capsys):
    env = core.create_env()
    with pytest.raises(types.PlispError, match=f"Cannot define constant {name}"):
        core.rep_all(f"(define {name} (print 2))", env)
    assert env.find(name) is None
    assert core.rep_all(name, env) == name
    assert capsys.readouterr().out == ""


def test_cond_requires_a_proper_clause_list_and_short_circuits():
    for source in ["(cond (t 1) . x)", "(cond (nil 1) . x)"]:
        with pytest.raises(types.WrongTypeArgument):
            core.rep_all(source, core.create_env())
    assert core.rep_all("(cond (t 1) (t unknown))", core.create_env()) == "1"
    assert core.rep_all("(cond (t 1) 2)", core.create_env()) == "1"


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ("(cons 'a (cons '.b nil))", "(a . (.b))"),
        ("(cons 'a (cons '.b (cons '.c 'd)))", "(a . (.b . (.c . d)))"),
        ("(cons 'a (cons '. '.b))", "(a . (. . .b))"),
        ("(cons '.a (cons 'b nil))", "(.a b)"),
        ("(cons 'a '.b)", "(a . .b)"),
    ],
)
def test_dot_leading_symbols_in_lists_round_trip(source, printed):
    value = core.eval(core.read(source), core.create_env())
    assert str(value) == printed
    assert core.read(printed) == value


def test_symbols_end_at_every_whitespace_character_and_delimiter():
    ends = {chr(i) for i in range(sys.maxunicode + 1) if chr(i).isspace()} | set('()[]{};"')
    chars = map(chr, range(sys.maxunicode + 1))
    assert {char for char in chars if not core._TOKEN.fullmatch(char)} == ends

    long_name = "x" * 1024
    for end in ends:
        reader = core.Reader(long_name + end)
        assert reader.read() == types.Symbol(long_name)
        assert reader.pos == len(long_name)


def test_reader_subclass_can_override_characters():
    class CommaReader(core.Reader):
        @property
        def char(self):
            return " " if super().char == "," else super().char

    assert CommaReader("a,b").read() == types.Symbol("a")
