import argparse
import importlib
from dataclasses import fields, is_dataclass
import sys
import unittest
from pathlib import Path

try:
    from ast_nodes import ASTNode, Program
    from lexer import Lexer, LexerError
    from parser import Parser, ParserError
    from interpreter import Interpreter, InterpreterError
    from semantic import SemanticAnalyzer, SemanticError
    from tokens import Token, TokenType
except ImportError:
    from .ast_nodes import ASTNode, Program
    from .lexer import Lexer, LexerError
    from .parser import Parser, ParserError
    from .interpreter import Interpreter, InterpreterError
    from .semantic import SemanticAnalyzer, SemanticError
    from .tokens import Token, TokenType


DEFAULT_SAMPLE_PATH = Path(__file__).resolve().parent.parent / "examples" / "lexer_test.mini"


def print_tokens(tokens: list[Token]) -> None:
    """Print tokens in a clean aligned table with type, value, and span."""
    print(f"{'#':<5} {'Line':<6} {'Col':<6} {'End':<9} {'Token Type':<18} {'Value'}")
    print("-" * 70)
    for index, token in enumerate(tokens, start=1):
        value_str = "-" if token.type == TokenType.EOF else repr(token.value)
        end_pos = f"{token.end_line}:{token.end_column}"
        print(
            f"{index:<5} {token.line:<6} {token.column:<6} {end_pos:<9} "
            f"{token.type.name:<18} {value_str}"
        )


def _lex_file(file_path: Path) -> list[Token] | None:
    """Read a source file, tokenize it, and print the token table."""
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        return None

    source = file_path.read_text(encoding="utf-8")
    print(f"=== Tokenizing: {file_path} ===")
    try:
        tokens = Lexer(source).tokenize()
    except LexerError as err:
        print(f"Lexical analysis failed: {err}")
        return None

    print_tokens(tokens)
    print(f"\nTotal tokens (including EOF): {len(tokens)}")
    return tokens


def tokenize_file(file_path: Path) -> int:
    """Read a QUTest source file, tokenize it, and print the tokens."""
    return 0 if _lex_file(file_path) is not None else 1


def format_ast(node: ASTNode, indent: int = 0) -> str:
    """Render an AST node and its children as an indented diagnostic tree."""
    pad = "  " * indent
    span = node.span
    span_str = f"[{span.start.line}:{span.start.column}-{span.end.line}:{span.end.column}]"

    scalar_parts: list[str] = []
    child_lines: list[str] = []

    for item in fields(node):
        if item.name == "span":
            continue
        value = getattr(node, item.name)
        if is_dataclass(value) and isinstance(value, ASTNode):
            child_lines.append(f"{pad}  {item.name}:")
            child_lines.append(format_ast(value, indent + 2))
        elif isinstance(value, list):
            if not value:
                scalar_parts.append(f"{item.name}=[]")
            else:
                child_lines.append(f"{pad}  {item.name}:")
                for elem in value:
                    if isinstance(elem, ASTNode):
                        child_lines.append(format_ast(elem, indent + 2))
                    else:
                        child_lines.append(f"{pad}    {elem!r}")
        else:
            scalar_parts.append(f"{item.name}={value!r}")

    attrs = f"({', '.join(scalar_parts)})" if scalar_parts else ""
    header = f"{pad}{type(node).__name__}{attrs} {span_str}"
    return "\n".join([header, *child_lines]) if child_lines else header


def parse_file(file_path: Path) -> int:
    """Read a QUTest source file, tokenize it, parse it, and print tokens and AST."""
    tokens = _lex_file(file_path)
    if tokens is None:
        return 1

    print(f"\n=== Parsing: {file_path} ===")
    try:
        program: Program = Parser(tokens).parse()
    except ParserError as err:
        print(f"Syntax analysis failed: {err}")
        return 1

    print(format_ast(program))
    print(f"\nTotal top-level declarations: {len(program.declarations)}")
    return 0


def process_file(file_path: Path, check_only: bool) -> int:
    try:
        source = file_path.read_text(encoding="utf-8")
        program = Parser(Lexer(source).tokenize()).parse()
        if check_only:
            SemanticAnalyzer().analyze(program)
            print("Semantic analysis passed")
            return 0
        results = Interpreter().execute(program)
        for name, passed in results:
            print(f"[{'PASS' if passed else 'FAIL'}] {name}")
        return int(any(not passed for _, passed in results))
    except (OSError, UnicodeError, LexerError, ParserError, SemanticError, InterpreterError) as err:
        print(f"{type(err).__name__}: {err}", file=sys.stderr)
        return 1


def run_lexer_tests() -> bool:
    """Run valid edge-case checks and invalid-input lexical error tests."""
    print("\n=== Running QUTest Lexer Tests ===")
    all_passed = True

    valid_cases: list[
        tuple[str, str, list[tuple[TokenType, object, int, int, int, int]]]
    ] = [
        (
            "Case-sensitive keywords vs identifiers",
            "FUNCTION function Function LET let_var TRUE trueValue",
            [
                (TokenType.FUNCTION, "FUNCTION", 1, 1, 1, 9),
                (TokenType.IDENTIFIER, "function", 1, 10, 1, 18),
                (TokenType.IDENTIFIER, "Function", 1, 19, 1, 27),
                (TokenType.LET, "LET", 1, 28, 1, 31),
                (TokenType.IDENTIFIER, "let_var", 1, 32, 1, 39),
                (TokenType.TRUE, "TRUE", 1, 40, 1, 44),
                (TokenType.IDENTIFIER, "trueValue", 1, 45, 1, 54),
                (TokenType.EOF, None, 1, 54, 1, 54),
            ],
        ),
        (
            "Integers, decimals, and all two-char operators",
            "0 42 3.14 = == != < <= > >=",
            [
                (TokenType.NUMBER_LITERAL, 0, 1, 1, 1, 2),
                (TokenType.NUMBER_LITERAL, 42, 1, 3, 1, 5),
                (TokenType.NUMBER_LITERAL, 3.14, 1, 6, 1, 10),
                (TokenType.EQUAL, "=", 1, 11, 1, 12),
                (TokenType.EQUAL_EQUAL, "==", 1, 13, 1, 15),
                (TokenType.NOT_EQUAL, "!=", 1, 16, 1, 18),
                (TokenType.LESS, "<", 1, 19, 1, 20),
                (TokenType.LESS_EQUAL, "<=", 1, 21, 1, 23),
                (TokenType.GREATER, ">", 1, 24, 1, 25),
                (TokenType.GREATER_EQUAL, ">=", 1, 26, 1, 28),
                (TokenType.EOF, None, 1, 28, 1, 28),
            ],
        ),
        (
            "Tabs, spaces, and multi-line positions",
            "LET\tx\n\t= 5;",
            [
                (TokenType.LET, "LET", 1, 1, 1, 4),
                (TokenType.IDENTIFIER, "x", 1, 5, 1, 6),
                (TokenType.EQUAL, "=", 2, 2, 2, 3),
                (TokenType.NUMBER_LITERAL, 5, 2, 4, 2, 5),
                (TokenType.SEMICOLON, ";", 2, 5, 2, 6),
                (TokenType.EOF, None, 2, 6, 2, 6),
            ],
        ),
        (
            "Decimal numbers preserving raw source end positions",
            "1.50 + 0.005",
            [
                (TokenType.NUMBER_LITERAL, 1.5, 1, 1, 1, 5),
                (TokenType.PLUS, "+", 1, 6, 1, 7),
                (TokenType.NUMBER_LITERAL, 0.005, 1, 8, 1, 13),
                (TokenType.EOF, None, 1, 13, 1, 13),
            ],
        ),
        (
            "Strings containing escaped characters and escaped quotes",
            'LET s = "a\\nb\\tc\\\\d\\re" "say \\"hi\\"";',
            [
                (TokenType.LET, "LET", 1, 1, 1, 4),
                (TokenType.IDENTIFIER, "s", 1, 5, 1, 6),
                (TokenType.EQUAL, "=", 1, 7, 1, 8),
                (TokenType.STRING_LITERAL, "a\nb\tc\\d\re", 1, 9, 1, 24),
                (TokenType.STRING_LITERAL, 'say "hi"', 1, 25, 1, 37),
                (TokenType.SEMICOLON, ";", 1, 37, 1, 38),
                (TokenType.EOF, None, 1, 38, 1, 38),
            ],
        ),
        (
            "Tokens across LF and CRLF line boundaries",
            'IF (x <= 10)\nPRINT("ok");\r\nRETURN;\n',
            [
                (TokenType.IF, "IF", 1, 1, 1, 3),
                (TokenType.LPAREN, "(", 1, 4, 1, 5),
                (TokenType.IDENTIFIER, "x", 1, 5, 1, 6),
                (TokenType.LESS_EQUAL, "<=", 1, 7, 1, 9),
                (TokenType.NUMBER_LITERAL, 10, 1, 10, 1, 12),
                (TokenType.RPAREN, ")", 1, 12, 1, 13),
                (TokenType.PRINT, "PRINT", 2, 1, 2, 6),
                (TokenType.LPAREN, "(", 2, 6, 2, 7),
                (TokenType.STRING_LITERAL, "ok", 2, 7, 2, 11),
                (TokenType.RPAREN, ")", 2, 11, 2, 12),
                (TokenType.SEMICOLON, ";", 2, 12, 2, 13),
                (TokenType.RETURN, "RETURN", 3, 1, 3, 7),
                (TokenType.SEMICOLON, ";", 3, 7, 3, 8),
                (TokenType.EOF, None, 4, 1, 4, 1),
            ],
        ),
    ]

    for name, source, expected in valid_cases:
        try:
            tokens = Lexer(source).tokenize()
            actual = [
                (t.type, t.value, t.line, t.column, t.end_line, t.end_column)
                for t in tokens
            ]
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


def run_unit_tests() -> bool:
    """Run the QUTest unit test suite."""
    print("\n=== Running QUTest Unit Tests ===")
    project_root = Path(__file__).resolve().parent.parent
    tests_dir = project_root / "tests"
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    if not tests_dir.exists():
        print(f"[FAIL] Unit test directory not found: {tests_dir}")
        return False

    suite = unittest.defaultTestLoader.discover(
        start_dir=str(tests_dir),
        pattern="test_*.py",
        top_level_dir=str(tests_dir),
    )
    if suite.countTestCases() == 0:
        print(f"[FAIL] No unit tests discovered in {tests_dir}")
        return False

    runner = unittest.TextTestRunner(stream=sys.stdout, verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="QUTest"
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="Optional path to a QUTest source file (defaults to examples/lexer_test.mini)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check semantics without execution")
    mode.add_argument("--run", action="store_true", help="Check and execute the program")
    mode.add_argument(
        "--tests-only",
        action="store_true",
        help="Run only the built-in Lexer and unit tests",
    )
    parser.add_argument("--runtime", help="Python module exposing create_runtime()")
    args = parser.parse_args()

    if args.runtime and not args.run:
        parser.error("--runtime requires --run")

    if args.check:
        return process_file(Path(args.file) if args.file else DEFAULT_SAMPLE_PATH, check_only=True)

    if args.run:
        target = Path(args.file) if args.file else DEFAULT_SAMPLE_PATH
        try:
            try:
                from integration import DomainAdapter
            except ImportError:
                from .integration import DomainAdapter
            program = Parser(Lexer(target.read_text(encoding="utf-8")).tokenize()).parse()
            runtime = importlib.import_module(
                args.runtime or ("src.interpreter" if __package__ else "interpreter")
            ).create_runtime()
            adapter = DomainAdapter(runtime)
            runtime.execute_program(program, adapter)
            for result in adapter.domain.results:
                print(f"{result.status}: {result.name}")
                for expression in result.failures:
                    span = getattr(expression, "span", None)
                    location = (
                        f" at line {span.start.line}, column {span.start.column}"
                        if span
                        else ""
                    )
                    print(f"  EXPECT{location}: expected TRUE, actual FALSE")
            return 1 if any(not result.passed for result in adapter.domain.results) else 0
        except Exception as err:
            print(f"Execution error: {err}", file=sys.stderr)
            return 2

    if args.tests_only:
        lexer_ok = run_lexer_tests()
        unit_ok = run_unit_tests()
        return 0 if (lexer_ok and unit_ok) else 1

    if args.file:
        return parse_file(Path(args.file))

    exit_code = parse_file(DEFAULT_SAMPLE_PATH)
    lexer_ok = run_lexer_tests()
    unit_ok = run_unit_tests()
    return 0 if (exit_code == 0 and lexer_ok and unit_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
