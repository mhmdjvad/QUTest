"""Name resolution and type checking for QUTest ASTs."""

from collections import ChainMap
from dataclasses import dataclass, field

from . import ast_nodes as ast


class SemanticError(Exception):
    def __init__(self, node: ast.ASTNode, message: str):
        self.line = node.span.start.line
        self.column = node.span.start.column
        super().__init__(f"{message} at line {self.line}, column {self.column}")


class DuplicateTestError(SemanticError):
    """Raised when a TEST name is declared more than once."""


class UnknownTestError(SemanticError):
    """Raised when RUN references a TEST that has not been declared yet."""


@dataclass
class SymbolTable:
    variables: dict[str, str | None] = field(default_factory=dict)
    functions: dict[str, ast.FunctionDecl] = field(default_factory=dict)
    tests: dict[str, ast.TestDecl] = field(default_factory=dict)
    return_types: dict[str, str | None] = field(default_factory=dict)


def value_type(value: ast.LiteralValue) -> ast.ValueType:
    """Return the QUTest primitive type name for a Python runtime value."""
    return {bool: "BOOLEAN", str: "STRING", int: "NUMBER", float: "NUMBER"}[type(value)]


def require(node: ast.ASTNode, expected: str | None, actual: str | None, error=SemanticError):
    """Check type compatibility; None means the type is only known at runtime."""
    if expected and actual and expected != actual:
        raise error(node, f"Expected {expected}, got {actual}")


def binary_type(node: ast.BinaryExpr, left: str | None, right: str | None, error=SemanticError):
    """Validate operand types for a binary operator and return its result type."""
    if node.operator in ("==", "!="):
        require(node, left, right, error)
        return "BOOLEAN"
    if node.operator == "+" and "STRING" in (left, right):
        require(node, "STRING", left, error)
        require(node, "STRING", right, error)
        return "STRING"
    if node.operator == "+" and left is None and right is None:
        return None
    require(node.left, "NUMBER", left, error)
    require(node.right, "NUMBER", right, error)
    return "BOOLEAN" if node.operator in ("<", ">", "<=", ">=") else "NUMBER"


class SemanticAnalyzer:
    def analyze(self, program: ast.Program) -> SymbolTable:
        self.symbols = SymbolTable()
        self._collect_functions(program)

        # Re-check until inferred function return types stop changing so
        # forward calls (including inside global initializers) get checked.
        while True:
            previous_returns = self.symbols.return_types.copy()
            self._check_program(program)
            if previous_returns == self.symbols.return_types:
                return self.symbols

    def _collect_functions(self, program: ast.Program) -> None:
        for node in program.declarations:
            if isinstance(node, ast.FunctionDecl):
                if node.name in self.symbols.functions:
                    raise SemanticError(node, f"Duplicate function '{node.name}'")
                self.symbols.functions[node.name] = node
                self.symbols.return_types[node.name] = None

    def _check_program(self, program: ast.Program) -> None:
        self.symbols.variables.clear()
        self.symbols.tests.clear()
        globals_scope = ChainMap(self.symbols.variables)
        self._current_returns: list[str | None] | None = None

        for node in program.declarations:
            if not isinstance(node, ast.FunctionDecl):
                self._check_statement(node, globals_scope)

        for function in self.symbols.functions.values():
            self._check_function(function, globals_scope.new_child())

    def _check_function(self, function: ast.FunctionDecl, scope: ChainMap) -> None:
        for param in function.parameters:
            self._declare(param, scope, param.type_annotation)

        self._current_returns = []
        always_returns = self._check_block(function.body, scope)
        found_returns = self._current_returns
        self._current_returns = None

        known_types = {t for t in found_returns if t is not None}
        if len(known_types) > 1 or ("VOID" in known_types and None in found_returns):
            raise SemanticError(function, f"Inconsistent RETURN in '{function.name}'")
        if any(t != "VOID" for t in found_returns) and not always_returns:
            raise SemanticError(function, f"Missing RETURN path in '{function.name}'")

        self.symbols.return_types[function.name] = (
            next(iter(known_types), None) if found_returns else "VOID"
        )

    def _check_block(self, block: ast.Block, scope: ChainMap) -> bool:
        always_returns = False
        for stmt in block.statements:
            if self._check_statement(stmt, scope):
                always_returns = True
        return always_returns

    @staticmethod
    def _declare(node, scope: ChainMap, value_kind: str | None) -> None:
        if node.name in scope.maps[0]:
            raise SemanticError(node, f"Duplicate variable '{node.name}'")
        scope[node.name] = value_kind

    @staticmethod
    def _lookup(node, scope: ChainMap) -> str | None:
        if node.name not in scope:
            raise SemanticError(node, f"Undefined variable '{node.name}'")
        return scope[node.name]

    def _check_statement(self, node: ast.Statement, scope: ChainMap) -> bool:
        """Validate a statement and return True if it always exits via RETURN."""
        if isinstance(node, (ast.VariableDecl, ast.InputDecl)):
            expr_type = self._check_expr(node.value, scope)
            annotation = node.type_annotation if isinstance(node, ast.VariableDecl) else None
            require(node, annotation, expr_type)
            self._declare(node, scope, annotation or expr_type)
        elif isinstance(node, ast.Assignment):
            require(node, self._lookup(node, scope), self._check_expr(node.value, scope))
        elif isinstance(node, ast.PrintStmt):
            self._check_expr(node.expression, scope)
        elif isinstance(node, ast.ExpressionStmt):
            self._check_call(node.expression, scope)
        elif isinstance(node, ast.ReturnStmt):
            if self._current_returns is None:
                raise SemanticError(node, "RETURN outside function")
            ret_type = self._check_expr(node.value, scope) if node.value else "VOID"
            self._current_returns.append(ret_type)
            return True
        elif isinstance(node, ast.IfStmt):
            require(node.condition, "BOOLEAN", self._check_expr(node.condition, scope))
            then_returns = self._check_block(node.then_block, scope.new_child())
            else_returns = (
                node.else_block is not None
                and self._check_block(node.else_block, scope.new_child())
            )
            return then_returns and else_returns
        elif isinstance(node, ast.WhileStmt):
            require(node.condition, "BOOLEAN", self._check_expr(node.condition, scope))
            self._check_block(node.body, scope.new_child())
        elif isinstance(node, ast.RepeatStmt):
            require(node.count, "NUMBER", self._check_expr(node.count, scope))
            self._check_block(node.body, scope.new_child())
        elif isinstance(node, ast.TestDecl):
            if node.name in self.symbols.tests:
                raise DuplicateTestError(node, f"Duplicate test '{node.name}'")
            self.symbols.tests[node.name] = node
            self._check_block(node.body, scope.new_child())
        elif isinstance(node, ast.RunStmt):
            if node.test_name not in self.symbols.tests:
                raise UnknownTestError(node, f"Unknown test '{node.test_name}'")
        elif isinstance(node, ast.ExpectStmt):
            require(node.condition, "BOOLEAN", self._check_expr(node.condition, scope))
        else:
            raise TypeError(type(node))
        return False

    def _check_call(self, node: ast.FunctionCall, scope: ChainMap) -> str | None:
        function = self.symbols.functions.get(node.callee)
        if function is None:
            raise SemanticError(node, f"Undefined function '{node.callee}'")
        expected_count = len(function.parameters)
        if len(node.arguments) != expected_count:
            raise SemanticError(
                node,
                f"'{node.callee}' expects {expected_count} arguments, got {len(node.arguments)}",
            )
        for param, arg in zip(function.parameters, node.arguments):
            require(arg, param.type_annotation, self._check_expr(arg, scope))
        return self.symbols.return_types[node.callee]

    def _check_expr(self, node: ast.Expression, scope: ChainMap) -> str | None:
        if isinstance(node, ast.Literal):
            return value_type(node.value)
        if isinstance(node, ast.Identifier):
            return self._lookup(node, scope)
        if isinstance(node, ast.UnaryExpr):
            require(node, "NUMBER", self._check_expr(node.operand, scope))
            return "NUMBER"
        if isinstance(node, ast.BinaryExpr):
            left = self._check_expr(node.left, scope)
            right = self._check_expr(node.right, scope)
            return binary_type(node, left, right)
        if isinstance(node, ast.FunctionCall):
            result_type = self._check_call(node, scope)
            if result_type == "VOID":
                raise SemanticError(node, f"'{node.callee}' returns no value")
            return result_type
        raise TypeError(type(node))
