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
