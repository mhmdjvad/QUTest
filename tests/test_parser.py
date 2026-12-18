from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from ast_nodes import (  # noqa: E402
        Assignment,
        BinaryExpr,
        Block,
        ExpectStmt,
        ExpressionStmt,
        FunctionCall,
        FunctionDecl,
        Identifier,
        IfStmt,
        InputDecl,
        Literal,
        Parameter,
        PrintStmt,
        Program,
        RepeatStmt,
        ReturnStmt,
        RunStmt,
        SourcePosition,
        SourceSpan,
        TestDecl,
        UnaryExpr,
        VariableDecl,
        WhileStmt,
    )
    from lexer import Lexer  # noqa: E402
    from parser import Parser, ParserError  # noqa: E402
except ImportError:
    from src.ast_nodes import (  # noqa: E402
        Assignment,
        BinaryExpr,
        Block,
        ExpectStmt,
        ExpressionStmt,
        FunctionCall,
        FunctionDecl,
        Identifier,
        IfStmt,
        InputDecl,
        Literal,
        Parameter,
        PrintStmt,
        Program,
        RepeatStmt,
        ReturnStmt,
        RunStmt,
        SourcePosition,
        SourceSpan,
        TestDecl,
        UnaryExpr,
        VariableDecl,
        WhileStmt,
    )
    from src.lexer import Lexer  # noqa: E402
    from src.parser import Parser, ParserError  # noqa: E402


EXAMPLES_DIR = PROJECT_ROOT / "examples"


def parse_source(source: str) -> Program:
    tokens = Lexer(source).tokenize()
    return Parser(tokens).parse()


def make_span(sl: int, sc: int, el: int, ec: int) -> SourceSpan:
    return SourceSpan(
        start=SourcePosition(line=sl, column=sc),
        end=SourcePosition(line=el, column=ec),
    )


class TestParserValidPrograms(unittest.TestCase):
    def test_empty_program_and_whitespace_only(self) -> None:
        prog_empty = parse_source("")
        self.assertIsInstance(prog_empty, Program)
        self.assertEqual(prog_empty.declarations, [])
        self.assertEqual(prog_empty.span, make_span(1, 1, 1, 1))

        prog_ws = parse_source("   \n  ")
        self.assertEqual(prog_ws.declarations, [])
        self.assertEqual(prog_ws.span, make_span(2, 3, 2, 3))

        prog_no_tokens = Parser([]).parse()
        self.assertEqual(prog_no_tokens.declarations, [])
        self.assertEqual(prog_no_tokens.span, make_span(1, 1, 1, 1))

    def test_variable_declarations_typed_and_untyped(self) -> None:
        source = (
            'LET age: NUMBER = 25;\n'
            'LET title: STRING = "QUTest";\n'
            'LET active: BOOLEAN = TRUE;\n'
            'LET disabled = FALSE;'
        )
        prog = parse_source(source)
        self.assertEqual(len(prog.declarations), 4)
        self.assertEqual(prog.span, make_span(1, 1, 4, 22))

        d0, d1, d2, d3 = prog.declarations
        self.assertIsInstance(d0, VariableDecl)
        assert isinstance(d0, VariableDecl)
        self.assertEqual(d0.name, "age")
        self.assertEqual(d0.type_annotation, "NUMBER")
        self.assertEqual(d0.value, Literal(value=25, span=make_span(1, 19, 1, 21)))
        self.assertEqual(d0.span, make_span(1, 1, 1, 22))

        assert isinstance(d1, VariableDecl)
        self.assertEqual(d1.name, "title")
        self.assertEqual(d1.type_annotation, "STRING")
        self.assertEqual(d1.value, Literal(value="QUTest", span=make_span(2, 21, 2, 29)))

        assert isinstance(d2, VariableDecl)
        self.assertEqual(d2.name, "active")
        self.assertEqual(d2.type_annotation, "BOOLEAN")
        self.assertIsInstance(d2.value, Literal)
        assert isinstance(d2.value, Literal)
        self.assertIs(d2.value.value, True)
        self.assertIsInstance(d2.value.value, bool)

        assert isinstance(d3, VariableDecl)
        self.assertEqual(d3.name, "disabled")
        self.assertIsNone(d3.type_annotation)
        assert isinstance(d3.value, Literal)
        self.assertIs(d3.value.value, False)
        self.assertIsInstance(d3.value.value, bool)

    def test_assignment_statement(self) -> None:
        prog = parse_source("SET total = total + 1;")
        self.assertEqual(len(prog.declarations), 1)
        stmt = prog.declarations[0]
        self.assertIsInstance(stmt, Assignment)
        assert isinstance(stmt, Assignment)
        self.assertEqual(stmt.name, "total")
        self.assertEqual(stmt.span, make_span(1, 1, 1, 23))
        self.assertEqual(
            stmt.value,
            BinaryExpr(
                left=Identifier(name="total", span=make_span(1, 13, 1, 18)),
                operator="+",
                right=Literal(value=1, span=make_span(1, 21, 1, 22)),
                span=make_span(1, 13, 1, 22),
            ),
        )

    def test_arithmetic_precedence_and_associativity(self) -> None:
        expr = Parser(Lexer("1 + 2 * 3").tokenize()).parse_expression()
        self.assertEqual(
            expr,
            BinaryExpr(
                left=Literal(value=1, span=make_span(1, 1, 1, 2)),
                operator="+",
                right=BinaryExpr(
                    left=Literal(value=2, span=make_span(1, 5, 1, 6)),
                    operator="*",
                    right=Literal(value=3, span=make_span(1, 9, 1, 10)),
                    span=make_span(1, 5, 1, 10),
                ),
                span=make_span(1, 1, 1, 10),
            ),
        )

        # Left-associativity for subtraction and division
        sub_expr = Parser(Lexer("10 - 3 - 2").tokenize()).parse_expression()
        assert isinstance(sub_expr, BinaryExpr)
        self.assertEqual(sub_expr.operator, "-")
        assert isinstance(sub_expr.left, BinaryExpr)
        self.assertEqual(sub_expr.left.operator, "-")
        self.assertEqual(sub_expr.left.left, Literal(value=10, span=make_span(1, 1, 1, 3)))
        self.assertEqual(sub_expr.left.right, Literal(value=3, span=make_span(1, 6, 1, 7)))
        self.assertEqual(sub_expr.right, Literal(value=2, span=make_span(1, 10, 1, 11)))

        div_expr = Parser(Lexer("16 / 4 / 2").tokenize()).parse_expression()
        assert isinstance(div_expr, BinaryExpr)
        self.assertEqual(div_expr.operator, "/")
        assert isinstance(div_expr.left, BinaryExpr)
        self.assertEqual(div_expr.left.operator, "/")
        self.assertEqual(div_expr.right, Literal(value=2, span=make_span(1, 10, 1, 11)))

    def test_parenthesized_expressions_and_spans(self) -> None:
        expr = Parser(Lexer("(1 + 2) * 3").tokenize()).parse_expression()
        self.assertEqual(
            expr,
            BinaryExpr(
                left=BinaryExpr(
                    left=Literal(value=1, span=make_span(1, 2, 1, 3)),
                    operator="+",
                    right=Literal(value=2, span=make_span(1, 6, 1, 7)),
                    span=make_span(1, 1, 1, 8),
                ),
                operator="*",
                right=Literal(value=3, span=make_span(1, 11, 1, 12)),
                span=make_span(1, 1, 1, 12),
            ),
        )

        rhs_paren = Parser(Lexer("1 * (2 + 3)").tokenize()).parse_expression()
        self.assertEqual(rhs_paren.span, make_span(1, 1, 1, 12))

        nested_paren = Parser(Lexer("((42))").tokenize()).parse_expression()
        self.assertEqual(nested_paren, Literal(value=42, span=make_span(1, 1, 1, 7)))

        paren_cmp = Parser(Lexer("(1 < 2) < 3").tokenize()).parse_expression()
        assert isinstance(paren_cmp, BinaryExpr)
        self.assertEqual(paren_cmp.operator, "<")
        assert isinstance(paren_cmp.left, BinaryExpr)
        self.assertEqual(paren_cmp.left.operator, "<")

        paren_eq = Parser(Lexer("(1 == 2) == TRUE").tokenize()).parse_expression()
        assert isinstance(paren_eq, BinaryExpr)
        self.assertEqual(paren_eq.operator, "==")
        assert isinstance(paren_eq.left, BinaryExpr)
        self.assertEqual(paren_eq.left.operator, "==")

    def test_unary_expressions_right_associative_and_precedence(self) -> None:
        expr = Parser(Lexer("-+5").tokenize()).parse_expression()
        self.assertEqual(
            expr,
            UnaryExpr(
                operator="-",
                operand=UnaryExpr(
                    operator="+",
                    operand=Literal(value=5, span=make_span(1, 3, 1, 4)),
                    span=make_span(1, 2, 1, 4),
                ),
                span=make_span(1, 1, 1, 4),
            ),
        )

        mul_expr = Parser(Lexer("-2 * 3").tokenize()).parse_expression()
        self.assertEqual(
            mul_expr,
            BinaryExpr(
                left=UnaryExpr(
                    operator="-",
                    operand=Literal(value=2, span=make_span(1, 2, 1, 3)),
                    span=make_span(1, 1, 1, 3),
                ),
                operator="*",
                right=Literal(value=3, span=make_span(1, 6, 1, 7)),
                span=make_span(1, 1, 1, 7),
            ),
        )

        paren_unary = Parser(Lexer("-(1 + 2)").tokenize()).parse_expression()
        self.assertEqual(paren_unary.span, make_span(1, 1, 1, 9))
        assert isinstance(paren_unary, UnaryExpr)
        self.assertEqual(paren_unary.operator, "-")
        self.assertIsInstance(paren_unary.operand, BinaryExpr)

    def test_comparison_and_equality_expressions(self) -> None:
        expr = Parser(Lexer("a < b == TRUE").tokenize()).parse_expression()
        self.assertEqual(
            expr,
            BinaryExpr(
                left=BinaryExpr(
                    left=Identifier(name="a", span=make_span(1, 1, 1, 2)),
                    operator="<",
                    right=Identifier(name="b", span=make_span(1, 5, 1, 6)),
                    span=make_span(1, 1, 1, 6),
                ),
                operator="==",
                right=Literal(value=True, span=make_span(1, 10, 1, 14)),
                span=make_span(1, 1, 1, 14),
            ),
        )

        contract_expr = Parser(Lexer("1 + 2 * 3 == 7").tokenize()).parse_expression()
        assert isinstance(contract_expr, BinaryExpr)
        self.assertEqual(contract_expr.operator, "==")
        assert isinstance(contract_expr.left, BinaryExpr)
        self.assertEqual(contract_expr.left.operator, "+")
        assert isinstance(contract_expr.left.right, BinaryExpr)
        self.assertEqual(contract_expr.left.right.operator, "*")
        self.assertEqual(contract_expr.right, Literal(value=7, span=make_span(1, 14, 1, 15)))

        for op in ("<", ">", "<=", ">=", "==", "!="):
            parsed = Parser(Lexer(f"x + 1 {op} y * 2").tokenize()).parse_expression()
            assert isinstance(parsed, BinaryExpr)
            self.assertEqual(parsed.operator, op)
            assert isinstance(parsed.left, BinaryExpr)
            self.assertEqual(parsed.left.operator, "+")
            assert isinstance(parsed.right, BinaryExpr)
            self.assertEqual(parsed.right.operator, "*")

    def test_function_declarations_and_calls(self) -> None:
        source = (
            "FUNCTION greet() {\n"
            '    PRINT("hi");\n'
            "}\n"
            "FUNCTION combine(a: NUMBER, b, c: BOOLEAN) {\n"
            "    RETURN a + 1;\n"
            "}\n"
            "greet();\n"
            "LET res: NUMBER = combine(1, 2, TRUE);"
        )
        prog = parse_source(source)
        self.assertEqual(len(prog.declarations), 4)

        fn0, fn1, call_stmt, var_decl = prog.declarations
        assert isinstance(fn0, FunctionDecl)
        self.assertEqual(fn0.name, "greet")
        self.assertEqual(fn0.parameters, [])
        self.assertEqual(fn0.span, make_span(1, 1, 3, 2))

        assert isinstance(fn1, FunctionDecl)
        self.assertEqual(fn1.name, "combine")
        self.assertEqual(
            fn1.parameters,
            [
                Parameter(name="a", type_annotation="NUMBER", span=make_span(4, 18, 4, 27)),
                Parameter(name="b", type_annotation=None, span=make_span(4, 29, 4, 30)),
                Parameter(name="c", type_annotation="BOOLEAN", span=make_span(4, 32, 4, 42)),
            ],
        )
        self.assertEqual(fn1.span, make_span(4, 1, 6, 2))

        assert isinstance(call_stmt, ExpressionStmt)
        self.assertEqual(
            call_stmt.expression,
            FunctionCall(callee="greet", arguments=[], span=make_span(7, 1, 7, 8)),
        )
        self.assertEqual(call_stmt.span, make_span(7, 1, 7, 9))

        assert isinstance(var_decl, VariableDecl)
        self.assertIsInstance(var_decl.value, FunctionCall)
        assert isinstance(var_decl.value, FunctionCall)
        self.assertEqual(var_decl.value.callee, "combine")
        self.assertEqual(len(var_decl.value.arguments), 3)
        self.assertEqual(var_decl.value.span, make_span(8, 19, 8, 38))

        nested_call = Parser(Lexer("f(g(1), h(2, 3))").tokenize()).parse_expression()
        self.assertEqual(
            nested_call,
            FunctionCall(
                callee="f",
                arguments=[
                    FunctionCall(
                        callee="g",
                        arguments=[Literal(value=1, span=make_span(1, 5, 1, 6))],
                        span=make_span(1, 3, 1, 7),
                    ),
                    FunctionCall(
                        callee="h",
                        arguments=[
                            Literal(value=2, span=make_span(1, 11, 1, 12)),
                            Literal(value=3, span=make_span(1, 14, 1, 15)),
                        ],
                        span=make_span(1, 9, 1, 16),
                    ),
                ],
                span=make_span(1, 1, 1, 17),
            ),
        )

    def test_if_else_statements(self) -> None:
        source = (
            "IF (x > 0) {\n"
            "    PRINT(x);\n"
            "}\n"
            "IF (flag) {\n"
            "    SET x = 1;\n"
            "} ELSE {\n"
            "    SET x = 2;\n"
            "}"
        )
        prog = parse_source(source)
        self.assertEqual(len(prog.declarations), 2)

        if_no_else, if_with_else = prog.declarations
        assert isinstance(if_no_else, IfStmt)
        self.assertIsInstance(if_no_else.condition, BinaryExpr)
        self.assertIsNone(if_no_else.else_block)
        self.assertEqual(len(if_no_else.then_block.statements), 1)
        self.assertEqual(if_no_else.span, make_span(1, 1, 3, 2))

        assert isinstance(if_with_else, IfStmt)
        self.assertEqual(if_with_else.condition, Identifier(name="flag", span=make_span(4, 5, 4, 9)))
        self.assertIsNotNone(if_with_else.else_block)
        assert if_with_else.else_block is not None
        self.assertEqual(len(if_with_else.then_block.statements), 1)
        self.assertEqual(len(if_with_else.else_block.statements), 1)
        self.assertEqual(if_with_else.span, make_span(4, 1, 8, 2))

    def test_while_and_repeat_loops(self) -> None:
        source = (
            "WHILE (n > 0) {\n"
            "    SET n = n - 1;\n"
            "}\n"
            "REPEAT (3) {\n"
            '    PRINT("tick");\n'
            "}"
        )
        prog = parse_source(source)
        self.assertEqual(len(prog.declarations), 2)

        while_stmt, repeat_stmt = prog.declarations
        assert isinstance(while_stmt, WhileStmt)
        self.assertIsInstance(while_stmt.condition, BinaryExpr)
        self.assertEqual(len(while_stmt.body.statements), 1)
        self.assertEqual(while_stmt.span, make_span(1, 1, 3, 2))

        assert isinstance(repeat_stmt, RepeatStmt)
        self.assertEqual(repeat_stmt.count, Literal(value=3, span=make_span(4, 9, 4, 10)))
        self.assertEqual(len(repeat_stmt.body.statements), 1)
        self.assertEqual(repeat_stmt.span, make_span(4, 1, 6, 2))

    def test_print_and_return_statements(self) -> None:
        source = (
            'PRINT("hello");\n'
            "RETURN;\n"
            "RETURN x * 2;"
        )
        prog = parse_source(source)
        self.assertEqual(len(prog.declarations), 3)

        p_stmt, r_empty, r_val = prog.declarations
        assert isinstance(p_stmt, PrintStmt)
        self.assertEqual(p_stmt.expression, Literal(value="hello", span=make_span(1, 7, 1, 14)))
        self.assertEqual(p_stmt.span, make_span(1, 1, 1, 16))

        assert isinstance(r_empty, ReturnStmt)
        self.assertIsNone(r_empty.value)
        self.assertEqual(r_empty.span, make_span(2, 1, 2, 8))

        assert isinstance(r_val, ReturnStmt)
        self.assertIsInstance(r_val.value, BinaryExpr)
        self.assertEqual(r_val.span, make_span(3, 1, 3, 14))

    def test_domain_statements_and_nested_control_flow_in_test(self) -> None:
        source = (
            'TEST "Nested Control Flow" {\n'
            "    INPUT x = 5;\n"
            "    IF (x > 0) {\n"
            "        EXPECT x == 5;\n"
            "    } ELSE {\n"
            "        EXPECT FALSE;\n"
            "    }\n"
            "    REPEAT (2) {\n"
            "        EXPECT TRUE;\n"
            "    }\n"
            "}\n"
            'RUN "Nested Control Flow";'
        )
        prog = parse_source(source)
        self.assertEqual(len(prog.declarations), 2)

        test_decl, run_stmt = prog.declarations
        assert isinstance(test_decl, TestDecl)
        self.assertEqual(test_decl.name, "Nested Control Flow")
        self.assertEqual(test_decl.span, make_span(1, 1, 11, 2))
        self.assertEqual(len(test_decl.body.statements), 3)
        self.assertIsInstance(test_decl.body.statements[0], InputDecl)
        self.assertIsInstance(test_decl.body.statements[1], IfStmt)
        self.assertIsInstance(test_decl.body.statements[2], RepeatStmt)

        assert isinstance(run_stmt, RunStmt)
        self.assertEqual(run_stmt.test_name, "Nested Control Flow")
        self.assertEqual(run_stmt.span, make_span(12, 1, 12, 27))

    def test_example_1_ast_structure(self) -> None:
        source = (EXAMPLES_DIR / "example_1.qut").read_text(encoding="utf-8")
        prog = parse_source(source)
        self.assertEqual(len(prog.declarations), 3)

        fn_decl, test_decl, run_stmt = prog.declarations
        assert isinstance(fn_decl, FunctionDecl)
        self.assertEqual(fn_decl.name, "computeTotal")
        self.assertEqual(
            [(p.name, p.type_annotation) for p in fn_decl.parameters],
            [("price", "NUMBER"), ("quantity", "NUMBER")],
        )
        self.assertEqual(len(fn_decl.body.statements), 1)
        ret_stmt = fn_decl.body.statements[0]
        assert isinstance(ret_stmt, ReturnStmt)
        # (price * quantity + 5) - (4 / 2)
        assert isinstance(ret_stmt.value, BinaryExpr)
        self.assertEqual(ret_stmt.value.operator, "-")
        left_add = ret_stmt.value.left
        right_div = ret_stmt.value.right
        assert isinstance(left_add, BinaryExpr)
        self.assertEqual(left_add.operator, "+")
        assert isinstance(left_add.left, BinaryExpr)
        self.assertEqual(left_add.left.operator, "*")
        self.assertEqual(left_add.left.left, Identifier(name="price", span=make_span(2, 12, 2, 17)))
        self.assertEqual(left_add.left.right, Identifier(name="quantity", span=make_span(2, 20, 2, 28)))
        self.assertEqual(left_add.right, Literal(value=5, span=make_span(2, 31, 2, 32)))
        assert isinstance(right_div, BinaryExpr)
        self.assertEqual(right_div.operator, "/")
        self.assertEqual(right_div.left, Literal(value=4, span=make_span(2, 35, 2, 36)))
        self.assertEqual(right_div.right, Literal(value=2, span=make_span(2, 39, 2, 40)))

        assert isinstance(test_decl, TestDecl)
        self.assertEqual(test_decl.name, "Total Price Calculation")
        self.assertEqual(len(test_decl.body.statements), 3)
        in0, in1, exp0 = test_decl.body.statements
        assert isinstance(in0, InputDecl)
        self.assertEqual(in0.name, "unitPrice")
        self.assertEqual(in0.value, Literal(value=10, span=make_span(6, 23, 6, 25)))
        assert isinstance(in1, InputDecl)
        self.assertEqual(in1.name, "count")
        self.assertEqual(in1.value, Literal(value=3, span=make_span(7, 19, 7, 20)))
        assert isinstance(exp0, ExpectStmt)
        assert isinstance(exp0.condition, BinaryExpr)
        self.assertEqual(exp0.condition.operator, "==")
        assert isinstance(exp0.condition.left, FunctionCall)
        self.assertEqual(exp0.condition.left.callee, "computeTotal")
        self.assertEqual(
            exp0.condition.left.arguments,
            [
                Identifier(name="unitPrice", span=make_span(8, 25, 8, 34)),
                Identifier(name="count", span=make_span(8, 36, 8, 41)),
            ],
        )
        self.assertEqual(exp0.condition.right, Literal(value=33, span=make_span(8, 46, 8, 48)))

        assert isinstance(run_stmt, RunStmt)
        self.assertEqual(run_stmt.test_name, "Total Price Calculation")
        self.assertEqual(run_stmt.span, make_span(11, 1, 11, 31))

    def test_example_2_ast_structure(self) -> None:
        source = (EXAMPLES_DIR / "example_2.qut").read_text(encoding="utf-8")
        prog = parse_source(source)
        self.assertEqual(len(prog.declarations), 8)

        fn_sum, fn_report, var_target, var_expected, test1, test2, run1, run2 = prog.declarations

        assert isinstance(fn_sum, FunctionDecl)
        self.assertEqual(fn_sum.name, "sumUpTo")
        self.assertEqual([(p.name, p.type_annotation) for p in fn_sum.parameters], [("limit", "NUMBER")])
        self.assertEqual(len(fn_sum.body.statements), 4)
        self.assertIsInstance(fn_sum.body.statements[0], VariableDecl)
        self.assertIsInstance(fn_sum.body.statements[1], VariableDecl)
        assert isinstance(fn_sum.body.statements[1], VariableDecl)
        self.assertIsNone(fn_sum.body.statements[1].type_annotation)
        while_stmt = fn_sum.body.statements[2]
        assert isinstance(while_stmt, WhileStmt)
        assert isinstance(while_stmt.condition, BinaryExpr)
        self.assertEqual(while_stmt.condition.operator, "<=")
        self.assertEqual(len(while_stmt.body.statements), 2)
        self.assertIsInstance(while_stmt.body.statements[0], Assignment)
        self.assertIsInstance(while_stmt.body.statements[1], Assignment)
        self.assertIsInstance(fn_sum.body.statements[3], ReturnStmt)

        assert isinstance(fn_report, FunctionDecl)
        self.assertEqual(fn_report.name, "reportStatus")
        self.assertEqual([(p.name, p.type_annotation) for p in fn_report.parameters], [("passed", "BOOLEAN")])
        if_report = fn_report.body.statements[0]
        assert isinstance(if_report, IfStmt)
        assert if_report.else_block is not None
        self.assertIsInstance(if_report.then_block.statements[0], PrintStmt)
        self.assertIsInstance(if_report.else_block.statements[0], PrintStmt)

        assert isinstance(var_target, VariableDecl)
        self.assertEqual((var_target.name, var_target.type_annotation), ("target", "NUMBER"))
        assert isinstance(var_expected, VariableDecl)
        self.assertEqual((var_expected.name, var_expected.type_annotation), ("expectedSum", "NUMBER"))

        assert isinstance(test1, TestDecl)
        self.assertEqual(test1.name, "Sum Up To Four")
        self.assertEqual(len(test1.body.statements), 4)
        self.assertIsInstance(test1.body.statements[0], InputDecl)
        self.assertIsInstance(test1.body.statements[1], VariableDecl)
        if_test1 = test1.body.statements[2]
        assert isinstance(if_test1, IfStmt)
        assert if_test1.else_block is not None
        then_call_stmt = if_test1.then_block.statements[0]
        else_call_stmt = if_test1.else_block.statements[0]
        assert isinstance(then_call_stmt, ExpressionStmt)
        assert isinstance(else_call_stmt, ExpressionStmt)
        self.assertIs(then_call_stmt.expression.arguments[0].value, True)  # type: ignore[attr-defined]
        self.assertIs(else_call_stmt.expression.arguments[0].value, False)  # type: ignore[attr-defined]
        self.assertIsInstance(test1.body.statements[3], ExpectStmt)

        assert isinstance(test2, TestDecl)
        self.assertEqual(test2.name, "Zero Limit Edge Case")
        self.assertEqual(len(test2.body.statements), 2)
        self.assertIsInstance(test2.body.statements[0], InputDecl)
        self.assertIsInstance(test2.body.statements[1], ExpectStmt)

        assert isinstance(run1, RunStmt)
        self.assertEqual(run1.test_name, "Sum Up To Four")
        assert isinstance(run2, RunStmt)
        self.assertEqual(run2.test_name, "Zero Limit Edge Case")

    def test_lexer_test_mini_parses_cleanly(self) -> None:
        source = (EXAMPLES_DIR / "lexer_test.mini").read_text(encoding="utf-8")
        prog = parse_source(source)
        self.assertEqual(len(prog.declarations), 14)

    def test_public_granular_parser_methods(self) -> None:
        decl = Parser(Lexer("FUNCTION f(x: NUMBER) { RETURN x; }").tokenize()).parse_declaration()
        self.assertIsInstance(decl, FunctionDecl)

        stmt = Parser(Lexer("LET a = 10;").tokenize()).parse_statement()
        self.assertIsInstance(stmt, VariableDecl)

        block = Parser(Lexer("{ SET a = 2; }").tokenize()).parse_block()
        self.assertIsInstance(block, Block)
        self.assertEqual(len(block.statements), 1)
        self.assertEqual(block.span, make_span(1, 1, 1, 15))


class TestParserErrorsAndPlacement(unittest.TestCase):
    def assert_parser_error(
        self,
        source: str,
        expected_line: int,
        expected_col: int,
        substring: str | None = None,
    ) -> ParserError:
        tokens = Lexer(source).tokenize()
        with self.assertRaises(ParserError) as ctx:
            Parser(tokens).parse()
        err = ctx.exception
        self.assertEqual((err.line, err.column), (expected_line, expected_col), str(err))
        self.assertEqual(err.position, SourcePosition(expected_line, expected_col))
        if substring is not None:
            self.assertIn(substring, err.message)
        return err

    def test_invalid_chained_comparisons(self) -> None:
        for expr_src, col in (
            ("1 < 2 < 3", 7),
            ("1 <= 2 > 3", 8),
            ("a >= b <= c", 8),
        ):
            with self.subTest(expr_src=expr_src):
                tokens = Lexer(expr_src).tokenize()
                with self.assertRaises(ParserError) as ctx:
                    Parser(tokens).parse_expression()
                self.assertEqual((ctx.exception.line, ctx.exception.column), (1, col))
                self.assertIn("Chained comparison", ctx.exception.message)

        self.assert_parser_error(
            'TEST "bad" {\n    EXPECT 1 < 2 < 3;\n}',
            2,
            18,
            "Chained comparison",
        )

    def test_invalid_chained_equalities(self) -> None:
        for expr_src, col in (
            ("1 == 2 == 3", 8),
            ("a == b != c", 8),
            ("1 != 2 == 3", 8),
        ):
            with self.subTest(expr_src=expr_src):
                tokens = Lexer(expr_src).tokenize()
                with self.assertRaises(ParserError) as ctx:
                    Parser(tokens).parse_expression()
                self.assertEqual((ctx.exception.line, ctx.exception.column), (1, col))
                self.assertIn("Chained equality", ctx.exception.message)

        self.assert_parser_error(
            'TEST "bad" {\n    EXPECT 1 == 2 == 3;\n}',
            2,
            19,
            "Chained equality",
        )

    def test_input_outside_test(self) -> None:
        self.assert_parser_error("INPUT x = 10;", 1, 1, "INPUT")
        self.assert_parser_error("FUNCTION f() {\n    INPUT x = 10;\n}", 2, 5, "INPUT")
        self.assert_parser_error("IF (TRUE) {\n    INPUT x = 10;\n}", 2, 5, "INPUT")

    def test_expect_outside_test(self) -> None:
        self.assert_parser_error("EXPECT TRUE;", 1, 1, "EXPECT")
        self.assert_parser_error("FUNCTION f() {\n    EXPECT 1 == 1;\n}", 2, 5, "EXPECT")
        self.assert_parser_error("REPEAT (2) {\n    EXPECT TRUE;\n}", 2, 5, "EXPECT")

    def test_nested_test_inside_blocks(self) -> None:
        self.assert_parser_error(
            'TEST "outer" {\n    TEST "inner" {}\n}',
            2,
            5,
            "TEST",
        )
        self.assert_parser_error(
            'FUNCTION f() {\n    TEST "inside_fn" {}\n}',
            2,
            5,
            "TEST",
        )
        self.assert_parser_error(
            'IF (TRUE) {\n    TEST "inside_if" {}\n}',
            2,
            5,
            "TEST",
        )
        self.assert_parser_error(
            'TEST "outer" {\n    IF (TRUE) {\n        TEST "inner" {}\n    }\n}',
            3,
            9,
            "TEST",
        )

    def test_run_inside_test_and_other_blocks(self) -> None:
        self.assert_parser_error(
            'TEST "t" {\n    RUN "t";\n}',
            2,
            5,
            "RUN",
        )
        self.assert_parser_error(
            'FUNCTION f() {\n    RUN "t";\n}',
            2,
            5,
            "RUN",
        )
        self.assert_parser_error(
            'IF (TRUE) {\n    RUN "t";\n}',
            2,
            5,
            "RUN",
        )
        self.assert_parser_error(
            'TEST "t" {\n    WHILE (TRUE) {\n        RUN "t";\n    }\n}',
            3,
            9,
            "RUN",
        )

    def test_syntax_errors_and_positions(self) -> None:
        cases: list[tuple[str, str, int, int]] = [
            ("Missing semicolon in LET", "LET x = 1\nLET y = 2;", 2, 1),
            ("Missing semicolon in SET", "SET x = 1", 1, 10),
            ("Missing semicolon in PRINT", "PRINT(1)", 1, 9),
            ("Missing semicolon in RETURN", "RETURN 1", 1, 9),
            ("Missing semicolon in INPUT", 'TEST "t" { INPUT x = 1 }', 1, 24),
            ("Missing semicolon in EXPECT", 'TEST "t" { EXPECT TRUE }', 1, 24),
            ("Missing semicolon in RUN", 'RUN "t"', 1, 8),
            ("Missing semicolon in call stmt", "foo()", 1, 6),
            ("Missing closing paren in IF", "IF (TRUE { PRINT(1); }", 1, 10),
            ("Missing opening paren in WHILE", "WHILE TRUE) { PRINT(1); }", 1, 7),
            ("Missing closing paren in group", "LET x = (1 + 2;", 1, 15),
            ("Missing closing brace in block", "FUNCTION f() {\n    RETURN 1;\n", 3, 1),
            ("Missing opening brace in TEST", 'TEST "t" EXPECT TRUE;', 1, 10),
            ("Missing equals in LET", "LET x 5;", 1, 7),
            ("Missing equals in SET", "SET x 5;", 1, 7),
            ("Invalid type annotation", "LET x: INT = 5;", 1, 8),
            ("Missing type after colon", "LET x: = 5;", 1, 8),
            ("Trailing comma in params", "FUNCTION f(a,) {}", 1, 14),
            ("Trailing comma in args", "f(1,);", 1, 5),
            ("Bare identifier statement", "x;", 1, 2),
            ("Assignment without SET", "x = 5;", 1, 3),
            ("Bare literal statement", "1 + 2;", 1, 1),
            ("Nested FUNCTION inside FUNCTION", "FUNCTION a() { FUNCTION b() {} }", 1, 16),
            ("ELSE without IF", "ELSE { PRINT(1); }", 1, 1),
            ("ELSE IF without braces", "IF (TRUE) {} ELSE IF (FALSE) {}", 1, 19),
            ("Incomplete binary expression", "LET x = 1 + ;", 1, 13),
            ("Incomplete unary expression", "LET x = -;", 1, 10),
            ("Unexpected closing brace", "LET x = 1; }", 1, 12),
            ("Non-string test name in TEST", "TEST foo {}", 1, 6),
            ("Non-string test name in RUN", "RUN foo;", 1, 5),
        ]

        for label, source, exp_line, exp_col in cases:
            with self.subTest(label=label):
                self.assert_parser_error(source, exp_line, exp_col)


if __name__ == "__main__":
    unittest.main()
