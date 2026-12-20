import unittest

from src.domain import TestCase, TestResult
from src.interpreter import Interpreter, InterpreterError
from src.lexer import Lexer
from src.parser import Parser
from src.semantic import DuplicateTestError, UnknownTestError


def run_program(source: str) -> Interpreter:
    interpreter = Interpreter()
    interpreter.execute(Parser(Lexer(source).tokenize()).parse())
    return interpreter


class DomainTests(unittest.TestCase):
    def test_testcase_and_testresult_models(self):
        interp = run_program("""
            TEST "pass_case" {
                INPUT x = 1;
                EXPECT x == 1;
            }
            TEST "fail_case" {
                INPUT x = 1;
                EXPECT x == 1;
                EXPECT x == 2;
            }
            RUN "pass_case";
            RUN "fail_case";
        """)
        self.assertIsInstance(interp.tests["pass_case"], TestCase)
        self.assertEqual(len(interp.results), 2)
        self.assertIsInstance(interp.results[0], TestResult)
        self.assertEqual(interp.results[0].status, "PASS")
        self.assertEqual(interp.results[0].failures, ())
        self.assertEqual(interp.results[1].status, "FAIL")
        self.assertEqual(len(interp.results[1].failures), 1)

    def test_empty_test_passes_and_isolation(self):
        interp = run_program("""
            LET x = 10;
            TEST "empty" {}
            TEST "shadow" {
                INPUT x = 20;
                EXPECT x == 20;
            }
            TEST "check_outer" {
                EXPECT x == 10;
            }
            RUN "empty";
            RUN "shadow";
            RUN "check_outer";
        """)
        self.assertEqual([r.status for r in interp.results], ["PASS", "PASS", "PASS"])

    def test_duplicate_and_unknown_errors(self):
        with self.assertRaises(DuplicateTestError):
            run_program('TEST "a" {} TEST "a" {}')
        with self.assertRaises(UnknownTestError):
            run_program('RUN "missing";')

    def test_dynamic_non_boolean_expect_reports_location(self):
        with self.assertRaises(InterpreterError) as caught:
            run_program('FUNCTION id(x) { RETURN x; }\nTEST "bad" { EXPECT id(1); }\nRUN "bad";')
        self.assertEqual((caught.exception.line, caught.exception.column), (2, 21))
