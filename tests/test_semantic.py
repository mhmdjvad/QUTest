import unittest

try:
    from lexer import Lexer
    from parser import Parser
    from semantic import DuplicateTestError, SemanticAnalyzer, SemanticError, UnknownTestError
except ImportError:
    from src.lexer import Lexer
    from src.parser import Parser
    from src.semantic import DuplicateTestError, SemanticAnalyzer, SemanticError, UnknownTestError


def analyze(source):
    return SemanticAnalyzer().analyze(Parser(Lexer(source).tokenize()).parse())


class SemanticTests(unittest.TestCase):
    def test_symbols_and_forward_calls(self):
        symbols = analyze("""
            LET result = first();
            FUNCTION first() { RETURN second(); }
            FUNCTION second() { RETURN 1; }
            TEST "sample" { INPUT n = result; EXPECT n == 1; }
        """)
        self.assertEqual(symbols.variables, {"result": "NUMBER"})
        self.assertEqual(symbols.return_types, {"first": "NUMBER", "second": "NUMBER"})
        self.assertIn("sample", symbols.tests)

    def test_names_and_scopes(self):
        for source in [
            "LET x = x;", "SET x = 1;", "LET x = 1; LET x = 2;",
            "FUNCTION f(a,a) {}", "FUNCTION f(a) { LET a = 1; }",
            "FUNCTION f() {} FUNCTION f() {}", "missing();",
            "IF (TRUE) { LET x = 1; } PRINT(x);",
            'TEST "a" { INPUT x = 2; } TEST "b" { PRINT(x); }',
            'TEST "a" { INPUT x = 2; LET x = 3; }',
            "FUNCTION f() { PRINT(x); } FUNCTION g(x) { f(); }",
        ]:
            with self.subTest(source=source), self.assertRaises(SemanticError):
                analyze(source)

    def test_types_and_arguments(self):
        for source in [
            "LET x: NUMBER = TRUE;", 'LET x = 1; SET x = "a";',
            "IF (1) {}", 'WHILE ("a") {}', "REPEAT (FALSE) {}",
            'TEST "a" { EXPECT 1; }', "PRINT(-TRUE);", "PRINT(TRUE == 1);",
            'PRINT("a" < "b");', "PRINT(1 + FALSE);",
            "FUNCTION f(x) {} f();", "FUNCTION f() {} f(1);",
            "FUNCTION f(x: NUMBER) {} f(FALSE);",
            "FUNCTION f() { RETURN TRUE; } LET x: STRING = f();",
        ]:
            with self.subTest(source=source), self.assertRaises(SemanticError):
                analyze(source)

    def test_return_rules(self):
        for source in [
            "IF (TRUE) { RETURN; }", 'TEST "a" { RETURN 1; }',
            "FUNCTION f() {} PRINT(f());",
            "FUNCTION f(x) { IF (x) { RETURN 1; } }",
            "FUNCTION f(x) { IF (x) { RETURN; } RETURN 1; }",
            "FUNCTION f(x) { IF (x) { RETURN TRUE; } RETURN 1; }",
        ]:
            with self.subTest(source=source), self.assertRaises(SemanticError):
                analyze(source)

    def test_test_names_and_location(self):
        with self.assertRaises(DuplicateTestError) as caught:
            analyze('TEST "x" {}\n  TEST "x" {}')
        self.assertEqual((caught.exception.line, caught.exception.column), (2, 3))
        with self.assertRaises(UnknownTestError):
            analyze('RUN "x"; TEST "x" {}')
