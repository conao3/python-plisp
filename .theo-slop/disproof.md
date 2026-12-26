# Independent disproof

Pinned commit 65b4b894e454a575c8e6a3b6e527c43a775ae6f4

The unchanged suite passed 54 tests on CPython 3.12.14. Reviewed all six modules, Python tests, Lisp specs, README, entry point, workflow and Stage 1 files. No sleeps were found. The CLI subprocess timeout of 10 seconds is a ceiling and stays unchanged. No victim sleep changes. External consumers were not assumed absent.

## Audit findings

5 survived, 4 disproved, 2 vetoed

### S1 - survived

tests/test_all.py:11,38 and tests/specs/001_read.lisp:6,17

A spy on core.read during test__001_read saw '7' twice and 'abc' twice, with zero space-prefixed inputs. The paired expectations on 001_read.lisp lines 6 and 17 therefore cannot catch loss of leading-space support. Preserve input indentation for forms while keeping directive and blank-line classification separate.

### S2 - disproved

tests/test_all.py:13 and tests/specs/001_read.lisp:81

Line 81 is skipped, but has no expectation and the next form replaces ret. Directly reading that indented comment returned None. test_empty_input_has_no_forms already checks read, read_all and rep_all on '; first\n ;; second', including indentation before a double semicolon. No distinct missing behavior justifies changing metadata parsing.

### S3 - survived

tests/test_all.py:43-45 and tests/specs/002_eval.lisp:90-92

In a fresh environment I defined abc as (lambda (a b c) 1), supplied that environment to test__002_eval and the entire spec passed. The normal call raises PlispError with 'Undefined symbol abc'. Assert that failure explicitly because ;/.+ also matches successful output.

### S4 - disproved

tests/test_all.py:6-56

The loops share directive parsing, but only test__002_eval carries an environment across definitions and uses core.print, which can return None. The reader uses str, including for None. A shared runner is optional restructuring with no demonstrated benefit beyond the targeted assertion and input fixes.

### S5 - disproved

src/plisp/builtin.py:31-51

Both names are registered independently in core.builtin_functions. Both paths extract one argument before evaluating it once, reject non-cells identically and select different fields. No divergent behavior or measured gain supports helper extraction.

### S6 - disproved

src/plisp/core.py:97,109,128,193,202

read_list and read_seq need lookahead for terminators, and read and read_all need EOF checks. The second skip_trivia usually sees a non-trivia character immediately. Reader.read also handles direct calls, quotes and dotted tails. No qualifying speedup was shown for changing dispatch. The token benchmark measures a different loop.

### S7 - vetoed

src/plisp/types.py:27,45,58,69,80,109

The six explicit repr methods fix the displayed class name. A plain Child subclass of Int printed Int(value=2), whereas dataclass generation uses the dynamic qualified name. A self-referencing Symbol raised RecursionError where generated repr would abbreviate recursion. Preserve observable representations, including Closure omitting env and BuiltinFunction using fn.

### S8 - vetoed

src/plisp/core.py:77, src/plisp/types.py:152,164 and src/plisp/util.py:12

git grep in src and tests found only definitions, but the API snapshot includes all four names and no __all__ hides them. I accessed Reader('ab').peek_char, instantiated EvalError and VoidValiable and called camel_to_snake('FooBar'). External callers can do the same. Keep all four, including the spelling.

### S9 - survived

src/plisp/builtin.py:96 and src/plisp/core.py:251-256

In separate fresh environments (define NAME 2) NAME stored Int(2) for nil, t and :x but returned nil, t and :x respectively. Ordinary x returned 2. Env.find can see the entry, but core.eval bypasses it. This violates the README binding description. Address ineffective definitions without changing constant evaluation. The precise rejection policy is unspecified.

### S10 - survived

src/plisp/core.py:112 and src/plisp/types.py:98-107

Evaluating (cons 'a (cons '.b nil)) gives a proper two-element list. Its printed (a .b) reads as a pair whose cdr is Symbol('b'). Structural equality failed. Preserve the compact dotted syntax required by test_reader_handles_comments_before_dotted_tail_and_close. The data loss is verified, but introducing new escape syntax needs separate compatibility review.

### S11 - survived

src/plisp/builtin.py:62-73

(cond (t 1) . x) returned 1 while (cond (nil 1) . x) raised WrongTypeArgument('listp', 'x'). The proper call list invariant in test_call_argument_and_parameter_lists_must_be_proper applies to the outer argument spine passed by core.eval. Early return bypasses cell_iter exhaustion. Validate only that spine and preserve short-circuiting, as (cond (t 1) (t unknown)) returns 1.

## Additional leads

1 survived, 1 disproved, 0 vetoed

### 10wh - survived

10wh.md, core.Reader.read token loop

CPython 3.12.14, Stage 1 in-memory experiment with one warmup pair and 12 alternating AB/BA pairs. For 1024 symbols of length 1024 separated by NBSP, median A/B was 29.03x and third smallest 28.75x. Every timed output was checked. All Unicode code points matched the original delimiter predicate and 30 in-process tests passed. For space-separated single-character symbols the median was only 1.04x. Limit the win to long tokens. Veto the unconditional replacement because a Reader subclass mapping comma to space in char read 'a' from 'a,b' originally and 'a,b' experimentally. Require original scanning for overrides and custom inputs.

### CI - disproved

ci-wins.md, .github/workflows/ci.yml

All five reported launcher ratios are below 1.5x (maximum about 1.43x). The direct path depends on in-project virtualenv setup and was not verified across Python 3.11 through 3.15. Caching, cancellation and timeouts lack deterministic savings. No workflow or lock action warranted.
