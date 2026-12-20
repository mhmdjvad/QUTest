"""CLI entry point for the QUTest DSL."""

import argparse
from dataclasses import fields, is_dataclass
from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if __package__ in (None, "") and str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ast_nodes import ASTNode, Program  # noqa: E402
from src.interpreter import Interpreter, InterpreterError  # noqa: E402
from src.lexer import Lexer, LexerError  # noqa: E402
from src.parser import Parser, ParserError  # noqa: E402
from src.semantic import SemanticAnalyzer, SemanticError  # noqa: E402
from src.tokens import Token, TokenType  # noqa: E402


DEFAULT_SAMPLE_PATH = PROJECT_ROOT / "examples" / "lexer_test.mini"


def print_tokens(tokens: list[Token]) -> None:
    """Print tokens in an aligned table with type, value, and span."""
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


def format_ast(node: ASTNode, indent: int = 0) -> str:
    """Render an AST node and its children as an indented tree."""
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
    """Tokenize and parse a QUTest source file and display tokens and AST."""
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


def check_file(file_path: Path) -> int:
    """Lex, parse, and semantically check a QUTest source file without running it."""
    try:
        program = Parser(Lexer(file_path.read_text(encoding="utf-8")).tokenize()).parse()
        SemanticAnalyzer().analyze(program)
        print("Semantic analysis passed")
        return 0
    except (OSError, UnicodeError, LexerError, ParserError, SemanticError) as err:
        print(f"{type(err).__name__}: {err}", file=sys.stderr)
        return 2


def run_file(file_path: Path) -> int:
    """Analyze and execute a QUTest source file and report test results."""
    try:
        program = Parser(Lexer(file_path.read_text(encoding="utf-8")).tokenize()).parse()
        interpreter = Interpreter()
        interpreter.execute(program)
        for result in interpreter.results:
            print(f"{result.status}: {result.name}")
            for expr in result.failures:
                span = expr.span
                print(
                    f"  EXPECT at line {span.start.line}, column {span.start.column}: "
                    "expected TRUE, actual FALSE"
                )
        return 1 if any(not result.passed for result in interpreter.results) else 0
    except (OSError, UnicodeError, LexerError, ParserError, SemanticError, InterpreterError) as err:
        print(f"{type(err).__name__}: {err}", file=sys.stderr)
        return 2


def run_unit_tests() -> bool:
    """Discover and run all unit tests in the tests/ directory."""
    print("\n=== Running QUTest Unit Tests ===")
    tests_dir = PROJECT_ROOT / "tests"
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
    return runner.run(suite).wasSuccessful()


def main() -> int:
    parser = argparse.ArgumentParser(description="QUTest DSL Analyzer and Interpreter")
    parser.add_argument(
        "file",
        nargs="?",
        help="Optional path to a QUTest source file (defaults to examples/lexer_test.mini)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check semantics without execution")
    mode.add_argument("--run", action="store_true", help="Check and execute the program")
    mode.add_argument("--tests-only", action="store_true", help="Run only the unit test suite")
    args = parser.parse_args()

    target = Path(args.file) if args.file else DEFAULT_SAMPLE_PATH

    if args.check:
        return check_file(target)
    if args.run:
        return run_file(target)
    if args.tests_only:
        return 0 if run_unit_tests() else 1
    if args.file:
        return parse_file(target)

    exit_code = parse_file(DEFAULT_SAMPLE_PATH)
    tests_ok = run_unit_tests()
    return 0 if (exit_code == 0 and tests_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
