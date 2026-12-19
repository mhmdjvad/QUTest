from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest

try:
    from interpreter import Interpreter, InterpreterError
    from lexer import Lexer
    from parser import Parser
    from semantic import SemanticError
except ImportError:
    from src.interpreter import Interpreter, InterpreterError
    from src.lexer import Lexer
    from src.parser import Parser
    from src.semantic import SemanticError


class InterpreterTests(unittest.TestCase):
    def execute(self, source):
        self.output = StringIO()
        with redirect_stdout(self.output):
            return Interpreter().execute(Parser(Lexer(source).tokenize()).parse())

    def test_examples(self):
        examples = Path(__file__).resolve().parent.parent / "examples"
        for file, count in [("example_1.qut", 1), ("example_2.qut", 2), ("lexer_test.mini", 2)]:
            with self.subTest(file=file):
                results = self.execute((examples / file).read_text(encoding="utf-8"))
                self.assertEqual([passed for _, passed in results], [True] * count)

    def test_expressions(self):
        self.execute('PRINT(-2 + +4 * 3 / 2); PRINT("a" + "b"); PRINT(2 != 3); PRINT(1 > 2);')
        self.assertEqual(self.output.getvalue(), "4.0\nab\nTRUE\nFALSE\n")

    def test_loops_and_shadowing(self):
        self.execute("""
            LET n = 3;
            REPEAT (n) { LET old = n; SET n = old - 1; }
            WHILE (n < 2) { SET n = n + 1; }
            IF (n == 0) { PRINT(0); } ELSE { LET n = 5; PRINT(n); }
            PRINT(n);
        """)
        self.assertEqual(self.output.getvalue(), "5\n2\n")

    def test_recursion_and_nested_return(self):
        self.execute("""
            FUNCTION fact(n: NUMBER) {
                WHILE (n > 1) { REPEAT (2) { RETURN n * fact(n - 1); } }
                RETURN 1;
            }
            FUNCTION stop() { RETURN; PRINT(0); }
            stop();
            PRINT(fact(5));
        """)
        self.assertEqual(self.output.getvalue(), "120\n")

    def test_lexical_scope(self):
        self.execute("""
            FUNCTION increment() { SET x = x + 1; }
            FUNCTION caller(x) { increment(); PRINT(x); }
            LET x = 1;
            caller(8);
            PRINT(x);
        """)
        self.assertEqual(self.output.getvalue(), "8\n2\n")

    def test_run_isolation_and_failure(self):
        results = self.execute("""
            TEST "unused" { PRINT(0); }
            TEST "a" { INPUT x = 1; SET x = x + 1; EXPECT x == 2; PRINT(x); }
            TEST "b" { EXPECT FALSE; EXPECT TRUE; }
            RUN "a"; RUN "b"; RUN "a";
        """)
        self.assertEqual(results, [("a", True), ("b", False), ("a", True)])
        self.assertEqual(self.output.getvalue(), "2\n2\n")

    def test_analysis_before_output(self):
        with self.assertRaises(SemanticError):
            self.execute("PRINT(1); PRINT(missing);")
        self.assertEqual(self.output.getvalue(), "")

    def test_runtime_errors(self):
        for source in [
            "PRINT(1 / 0);", "REPEAT (-1) {}", "REPEAT (1.5) {}",
            "FUNCTION f(x) { PRINT(x - 1); } f(TRUE);",
            "FUNCTION id(x) { RETURN x; } LET n: NUMBER = id(TRUE);",
            "FUNCTION f(n: NUMBER) {} FUNCTION g(x) { f(x); } g(FALSE);",
            "FUNCTION f() { PRINT(x); } f(); LET x = 1;",
        ]:
            with self.subTest(source=source), self.assertRaises(InterpreterError):
                self.execute(source)
