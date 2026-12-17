import argparse
import sys
from pathlib import Path

try:
    from lexer import Lexer, LexerError
    from tokens import Token, TokenType
except ImportError:
    from .lexer import Lexer, LexerError
    from .tokens import Token, TokenType


DEFAULT_SAMPLE_PATH = Path(__file__).resolve().parent.parent / "examples" / "lexer_test.mini"


def print_tokens(tokens: list[Token]) -> None:
    """Print tokens in a clean aligned table with type, value, line, and column."""
    print(f"{'#':<5} {'Line':<6} {'Col':<6} {'Token Type':<18} {'Value'}")
    print("-" * 60)
    for index, token in enumerate(tokens, start=1):
        value_str = "-" if token.type == TokenType.EOF else repr(token.value)
        print(
            f"{index:<5} {token.line:<6} {token.column:<6} "
            f"{token.type.name:<18} {value_str}"
        )


def tokenize_file(file_path: Path) -> int:
    """Read a QUTest source file, tokenize it, and print the tokens."""
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        return 1

    source = file_path.read_text(encoding="utf-8")
    print(f"=== Tokenizing: {file_path} ===")
    try:
        tokens = Lexer(source).tokenize()
    except LexerError as err:
        print(f"Lexical analysis failed: {err}")
        return 1

    print_tokens(tokens)
    print(f"\nTotal tokens (including EOF): {len(tokens)}")
    return 0


def run_lexer_tests() -> bool:
    """Run valid edge-case checks and invalid-input lexical error tests."""
    print("\n=== Running QUTest Lexer Tests ===")
    all_passed = True

    valid_cases: list[tuple[str, str, list[tuple[TokenType, object, int, int]]]] = [
        (
            "Case-sensitive keywords vs identifiers",
            "FUNCTION function Function LET let_var TRUE trueValue",
            [
                (TokenType.FUNCTION, "FUNCTION", 1, 1),
                (TokenType.IDENTIFIER, "function", 1, 10),
                (TokenType.IDENTIFIER, "Function", 1, 19),
                (TokenType.LET, "LET", 1, 28),
                (TokenType.IDENTIFIER, "let_var", 1, 32),
                (TokenType.TRUE, "TRUE", 1, 40),
                (TokenType.IDENTIFIER, "trueValue", 1, 45),
                (TokenType.EOF, None, 1, 54),
            ],
        ),
        (
            "Integers, decimals, and all two-char operators",
            "0 42 3.14 = == != < <= > >=",
            [
                (TokenType.NUMBER_LITERAL, 0, 1, 1),
                (TokenType.NUMBER_LITERAL, 42, 1, 3),
                (TokenType.NUMBER_LITERAL, 3.14, 1, 6),
                (TokenType.EQUAL, "=", 1, 11),
                (TokenType.EQUAL_EQUAL, "==", 1, 13),
                (TokenType.NOT_EQUAL, "!=", 1, 16),
                (TokenType.LESS, "<", 1, 19),
                (TokenType.LESS_EQUAL, "<=", 1, 21),
                (TokenType.GREATER, ">", 1, 24),
                (TokenType.GREATER_EQUAL, ">=", 1, 26),
                (TokenType.EOF, None, 1, 28),
            ],
        ),
        (
            "Tabs, spaces, and multi-line positions",
            "LET\tx\n\t= 5;",
            [
                (TokenType.LET, "LET", 1, 1),
                (TokenType.IDENTIFIER, "x", 1, 5),
                (TokenType.EQUAL, "=", 2, 2),
                (TokenType.NUMBER_LITERAL, 5, 2, 4),
                (TokenType.SEMICOLON, ";", 2, 5),
                (TokenType.EOF, None, 2, 6),
            ],
        ),
    ]

    for name, source, expected in valid_cases:
        try:
            tokens = Lexer(source).tokenize()
            actual = [(t.type, t.value, t.line, t.column) for t in tokens]
            if actual == expected:
                print(f"[PASS] {name}")
            else:
                print(f"[FAIL] {name}\n  Expected: {expected}\n  Actual:   {actual}")
                all_passed = False
        except LexerError as err:
            print(f"[FAIL] {name} raised unexpected error: {err}")
            all_passed = False

    invalid_cases: list[tuple[str, str, int, int]] = [
        ("Illegal character '@'", "LET x = 10 @ 5;", 1, 12),
        ("Illegal character '#'", "LET #temp = 1;", 1, 5),
        ("Standalone '!' operator", "EXPECT !TRUE;", 1, 8),
        ("Single-quoted string", "LET name = 'Ali';", 1, 12),
        ("Unterminated string at EOF", 'LET msg : STRING = "Hello;', 1, 20),
        ("Unterminated string across newline", 'LET msg = "Hello\nLET x = 1;', 1, 11),
        ("Multiple decimal points in number", "LET x : NUMBER = 12.34.56;", 1, 18),
        ("Trailing decimal point in number", "LET x : NUMBER = 12.;", 1, 18),
        ("Leading decimal point in number", "LET x : NUMBER = .5;", 1, 18),
        ("Number followed immediately by letters", "LET x : NUMBER = 12abc;", 1, 18),
        ("Standalone dot character", "LET x = .;", 1, 9),
    ]

    for name, source, expected_line, expected_col in invalid_cases:
        try:
            tokens = Lexer(source).tokenize()
            print(
                f"[FAIL] {name}: expected LexerError, "
                f"but got {len(tokens)} tokens"
            )
            all_passed = False
        except LexerError as err:
            if err.line == expected_line and err.column == expected_col:
                print(f"[PASS] {name} -> {err}")
            else:
                print(
                    f"[FAIL] {name}: expected position ({expected_line}, {expected_col}), "
                    f"got ({err.line}, {err.column}) -> {err}"
                )
                all_passed = False

    status = "ALL TESTS PASSED" if all_passed else "SOME TESTS FAILED"
    print(f"\nTest Summary: {status}")
    return all_passed


def main() -> int:
    parser = argparse.ArgumentParser(
        description="QUTest Lexical Analyzer (Phase 1: Lexer only)"
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="Optional path to a QUTest source file (defaults to examples/lexer_test.mini)",
    )
    parser.add_argument(
        "--tests-only",
        action="store_true",
        help="Run only the built-in Lexer unit and invalid-input tests",
    )
    args = parser.parse_args()

    if args.tests_only:
        return 0 if run_lexer_tests() else 1

    if args.file:
        return tokenize_file(Path(args.file))

    exit_code = tokenize_file(DEFAULT_SAMPLE_PATH)
    tests_ok = run_lexer_tests()
    return 0 if (exit_code == 0 and tests_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
