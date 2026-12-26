# Interpreter and test audit

Stage 1 covers all six Python modules under src/plisp, all three Python tests and both Lisp specs. Findings require independent review before edits.

No entire pytest test is unconditional. No fixed sleeps or victim sleeps occur. The CLI timeout caps a subprocess. No comments merely restate code. The listp wrapper provides TypeGuard narrowing.

## S1 Coverage

tests/test_all.py:11,38 and tests/specs/001_read.lisp:6,17

strip() turns the padded 7 and abc into exact repeats. Preserve leading spaces on input lines and verify the reader receives them.

## S2 Coverage

tests/test_all.py:13 and tests/specs/001_read.lisp:81

The whole-line comment example starts with ;; after stripping. The harness skips it as metadata. Check core.read directly for None. Separate empty-input tests cover other comments.

## S3 Weak assertion

tests/test_all.py:43-45 and tests/specs/002_eval.lisp:90-92

The undefined abc case accepts any nonempty result via .+. A successful function returning 1 passes too. Check the undefined-symbol error explicitly.

## S4 Duplication

tests/test_all.py:6-56

Both loops parse directives, compare results and stringify errors. Share the harness while retaining a fresh environment per eval file and state across its lines.

## S5 Duplication

src/plisp/builtin.py:31-51

car and cdr repeat unary extraction, evaluation and cell validation. A shared helper must evaluate exactly once and preserve the error.

## S6 Duplication

src/plisp/core.py:97,109,128,193,202

Collection and top-level readers skip trivia before Reader.read repeats the scan at the same position. Keep EOF and closing-delimiter checks and trivia handling after quotes.

## S7 Redundant methods

src/plisp/types.py:27,45,58,69,80,109

Six repr implementations mirror dataclass field output for ordinary instances. Check subclass names and cycles before changing them. Closure omits env and BuiltinFunction labels fn explicitly.

## S8 Unused API

src/plisp/core.py:77, src/plisp/types.py:152,164 and src/plisp/util.py:12

git grep finds only definitions for Reader.peek_char, EvalError, VoidValiable and camel_to_snake in src and tests. Check external callers before removal.

## S9 Binding bug

src/plisp/builtin.py:96 and src/plisp/core.py:251-256

(define t 2) t returns t and (define :x 2) :x returns :x. define stores an inaccessible binding because constants bypass lookup. Check rejection of reserved names including nil.

## S10 Round-trip bug

src/plisp/core.py:112 and src/plisp/types.py:98-107

(cons 'a (cons '.b nil)) prints (a .b). Reading that text produces (a . b), losing the second symbol. Preserve the tested compact dotted syntax when considering symbol escaping.

## S11 Validation gap

src/plisp/builtin.py:62-73

(cond (t 1) . x) returns 1 before cell_iter checks the improper tail. Confirm whether the proper argument list requirement covers cond. Validate structure without evaluating skipped clauses.
