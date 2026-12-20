"""Tree-walking interpreter for checked QUTest programs."""

from collections import ChainMap
import operator

from . import ast_nodes as ast
from .domain import TestCase, TestResult
from .semantic import (
    DuplicateTestError,
    SemanticAnalyzer,
    UnknownTestError,
    binary_type,
    require,
    value_type,
)


OPERATORS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
    "<": operator.lt,
    ">": operator.gt,
    "<=": operator.le,
    ">=": operator.ge,
    "==": operator.eq,
    "!=": operator.ne,
}


class InterpreterError(Exception):
    def __init__(self, node: ast.ASTNode, message: str):
        self.line = node.span.start.line
        self.column = node.span.start.column
        super().__init__(f"{message} at line {self.line}, column {self.column}")


class _Return(Exception):
    """Unwind nested control flow to the nearest function call."""


class Interpreter:
    def execute(self, program: ast.Program) -> list[tuple[str, bool]]:
        """Analyze and run a program; store TestResult items in self.results."""
        self.symbols = SemanticAnalyzer().analyze(program)
        self.globals = ChainMap()
        self.tests: dict[str, TestCase] = {}
        self.results: list[TestResult] = []
        self._active_failures: list[ast.Expression] | None = None

        for node in program.declarations:
            if isinstance(node, ast.FunctionDecl):
                continue
            if isinstance(node, ast.TestDecl):
                if node.name in self.tests:
                    raise DuplicateTestError(node, f"Duplicate test '{node.name}'")
                self.tests[node.name] = TestCase(node.name, node.body)
            else:
                self._statement(node, self.globals)

        return [(result.name, result.passed) for result in self.results]

    def _block(self, block: ast.Block, env: ChainMap) -> None:
        for stmt in block.statements:
            self._statement(stmt, env)

    def _condition(self, node: ast.Expression, env: ChainMap) -> bool:
        value = self._expr(node, env)
        require(node, "BOOLEAN", value_type(value), InterpreterError)
        return value

    def _run_test(self, node: ast.RunStmt) -> TestResult:
        test_case = self.tests.get(node.test_name)
        if test_case is None:
            raise UnknownTestError(node, f"Unknown test '{node.test_name}'")

        failures: list[ast.Expression] = []
        previous_failures = self._active_failures
        self._active_failures = failures
        try:
            self._block(test_case.body, self.globals.new_child())
        finally:
            self._active_failures = previous_failures

        result = TestResult(name=test_case.name, passed=not failures, failures=tuple(failures))
        self.results.append(result)
        return result

    def _statement(self, node: ast.Statement, env: ChainMap) -> None:
        if isinstance(node, (ast.VariableDecl, ast.InputDecl)):
            value = self._expr(node.value, env)
            if isinstance(node, ast.VariableDecl):
                require(node, node.type_annotation, value_type(value), InterpreterError)
            env[node.name] = value
        elif isinstance(node, ast.Assignment):
            for frame in env.maps:
                if node.name in frame:
                    value = self._expr(node.value, env)
                    require(node, value_type(frame[node.name]), value_type(value), InterpreterError)
                    frame[node.name] = value
                    return
            raise InterpreterError(node, f"Uninitialized variable '{node.name}'")
        elif isinstance(node, ast.PrintStmt):
            value = self._expr(node.expression, env)
            print(str(value).upper() if isinstance(value, bool) else value)
        elif isinstance(node, ast.ExpressionStmt):
            self._call(node.expression, env)
        elif isinstance(node, ast.ReturnStmt):
            raise _Return(self._expr(node.value, env) if node.value else None)
        elif isinstance(node, ast.IfStmt):
            block = node.then_block if self._condition(node.condition, env) else node.else_block
            if block:
                self._block(block, env.new_child())
        elif isinstance(node, ast.WhileStmt):
            while self._condition(node.condition, env):
                self._block(node.body, env.new_child())
        elif isinstance(node, ast.RepeatStmt):
            count = self._expr(node.count, env)
            require(node.count, "NUMBER", value_type(count), InterpreterError)
            if count < 0 or (isinstance(count, float) and not count.is_integer()):
                raise InterpreterError(node.count, "REPEAT requires a non-negative integer")
            for _ in range(int(count)):
                self._block(node.body, env.new_child())
        elif isinstance(node, ast.RunStmt):
            self._run_test(node)
        elif isinstance(node, ast.ExpectStmt):
            if self._active_failures is None:
                raise InterpreterError(node, "EXPECT is only valid inside TEST")
            if not self._condition(node.condition, env):
                self._active_failures.append(node.condition)
        else:
            raise TypeError(type(node))

    def _call(self, node: ast.FunctionCall, env: ChainMap):
        function = self.symbols.functions[node.callee]
        local = self.globals.new_child()
        for param, arg in zip(function.parameters, node.arguments):
            value = self._expr(arg, env)
            require(arg, param.type_annotation, value_type(value), InterpreterError)
            local[param.name] = value
        try:
            self._block(function.body, local)
        except _Return as result:
            value = result.args[0]
            if value is not None:
                require(node, self.symbols.return_types[node.callee], value_type(value), InterpreterError)
            return value
        except RecursionError:
            raise InterpreterError(node, "Maximum call depth exceeded") from None

    def _expr(self, node: ast.Expression, env: ChainMap):
        if isinstance(node, ast.Literal):
            return node.value
        if isinstance(node, ast.Identifier):
            if node.name not in env:
                raise InterpreterError(node, f"Uninitialized variable '{node.name}'")
            return env[node.name]
        if isinstance(node, ast.FunctionCall):
            return self._call(node, env)
        if isinstance(node, ast.UnaryExpr):
            value = self._expr(node.operand, env)
            require(node, "NUMBER", value_type(value), InterpreterError)
            return -value if node.operator == "-" else value
        if isinstance(node, ast.BinaryExpr):
            left = self._expr(node.left, env)
            right = self._expr(node.right, env)
            binary_type(node, value_type(left), value_type(right), InterpreterError)
            if node.operator == "/" and right == 0:
                raise InterpreterError(node, "Division by zero")
            try:
                return OPERATORS[node.operator](left, right)
            except OverflowError:
                raise InterpreterError(node, "Numeric overflow") from None
        raise TypeError(type(node))
