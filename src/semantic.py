"""Name resolution and type checking for QUTest ASTs."""

from collections import ChainMap
from dataclasses import dataclass, field

if __package__:
    from . import ast_nodes as ast
else:
    import ast_nodes as ast


class SemanticError(Exception):
    def __init__(self, node: ast.ASTNode, message: str):
        self.line = node.span.start.line
        self.column = node.span.start.column
        super().__init__(f"{message} at line {self.line}, column {self.column}")


class DuplicateTestError(SemanticError):
    pass


class UnknownTestError(SemanticError):
    pass


@dataclass
class SymbolTable:
    variables: dict[str, str | None] = field(default_factory=dict)
    functions: dict[str, ast.FunctionDecl] = field(default_factory=dict)
    tests: dict[str, ast.TestDecl] = field(default_factory=dict)
    return_types: dict[str, str | None] = field(default_factory=dict)


def value_type(value: ast.LiteralValue) -> ast.ValueType:
    return {bool: "BOOLEAN", str: "STRING", int: "NUMBER", float: "NUMBER"}[type(value)]


def require(node, expected, actual, error=SemanticError):
    """None denotes a type that can only be checked at runtime."""
    if expected and actual and expected != actual:
        raise error(node, f"Expected {expected}, got {actual}")


def binary_type(node, left, right, error=SemanticError):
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
        functions = self.symbols.functions
        for node in program.declarations:
            if isinstance(node, ast.FunctionDecl):
                if node.name in functions:
                    raise SemanticError(node, f"Duplicate function '{node.name}'")
                functions[node.name] = node
                self.symbols.return_types[node.name] = None

        # Propagate known types through forward calls, including global initializers.
        # Recursive cycles without a known result remain dynamically checked.
        while True:
            previous = self.symbols.return_types.copy()
            self.symbols.variables.clear()
            self.symbols.tests.clear()
            globals_scope = ChainMap(self.symbols.variables)
            self.returns = None
            for node in program.declarations:
                if not isinstance(node, ast.FunctionDecl):
                    self._statement(node, globals_scope)
            for function in functions.values():
                self._function(function, globals_scope.new_child())
            if previous == self.symbols.return_types:
                return self.symbols

    def _function(self, function, scope):
        for param in function.parameters:
            self._declare(param, scope, param.type_annotation)
        self.returns = []
        guaranteed = self._block(function.body, scope)
        known = {kind for kind in self.returns if kind is not None}
        if len(known) > 1 or ("VOID" in known and None in self.returns):
            raise SemanticError(function, f"Inconsistent RETURN in '{function.name}'")
        if any(kind != "VOID" for kind in self.returns) and not guaranteed:
            raise SemanticError(function, f"Missing RETURN path in '{function.name}'")
        result = next(iter(known), None) if self.returns else "VOID"
        self.symbols.return_types[function.name] = result
        self.returns = None

    def _block(self, block, scope):
        guaranteed = False
        for stmt in block.statements:
            if self._statement(stmt, scope):
                guaranteed = True
        return guaranteed

    @staticmethod
    def _declare(node, scope, kind):
        if node.name in scope.maps[0]:
            raise SemanticError(node, f"Duplicate variable '{node.name}'")
        scope[node.name] = kind

    @staticmethod
    def _lookup(node, scope):
        if node.name not in scope:
            raise SemanticError(node, f"Undefined variable '{node.name}'")
        return scope[node.name]

    def _statement(self, node, scope) -> bool:
        """Check a statement and report whether it always returns."""
        if isinstance(node, (ast.VariableDecl, ast.InputDecl)):
            kind = self._expr(node.value, scope)
            annotation = node.type_annotation if isinstance(node, ast.VariableDecl) else None
            require(node, annotation, kind)
            self._declare(node, scope, annotation or kind)
        elif isinstance(node, ast.Assignment):
            require(node, self._lookup(node, scope), self._expr(node.value, scope))
        elif isinstance(node, ast.PrintStmt):
            self._expr(node.expression, scope)
        elif isinstance(node, ast.ExpressionStmt):
            self._call(node.expression, scope)
        elif isinstance(node, ast.ReturnStmt):
            if self.returns is None:
                raise SemanticError(node, "RETURN outside function")
            self.returns.append(self._expr(node.value, scope) if node.value else "VOID")
            return True
        elif isinstance(node, ast.IfStmt):
            require(node.condition, "BOOLEAN", self._expr(node.condition, scope))
            yes = self._block(node.then_block, scope.new_child())
            no = node.else_block is not None and self._block(node.else_block, scope.new_child())
            return yes and no
        elif isinstance(node, ast.WhileStmt):
            require(node.condition, "BOOLEAN", self._expr(node.condition, scope))
            self._block(node.body, scope.new_child())
        elif isinstance(node, ast.RepeatStmt):
            require(node.count, "NUMBER", self._expr(node.count, scope))
            self._block(node.body, scope.new_child())
        elif isinstance(node, ast.TestDecl):
            if node.name in self.symbols.tests:
                raise DuplicateTestError(node, f"Duplicate test '{node.name}'")
            self.symbols.tests[node.name] = node
            self._block(node.body, scope.new_child())
        elif isinstance(node, ast.RunStmt):
            if node.test_name not in self.symbols.tests:
                raise UnknownTestError(node, f"Unknown test '{node.test_name}'")
        elif isinstance(node, ast.ExpectStmt):
            require(node.condition, "BOOLEAN", self._expr(node.condition, scope))
        else:
            raise TypeError(type(node))
        return False

    def _call(self, node, scope):
        function = self.symbols.functions.get(node.callee)
        if function is None:
            raise SemanticError(node, f"Undefined function '{node.callee}'")
        count = len(function.parameters)
        if len(node.arguments) != count:
            raise SemanticError(node, f"'{node.callee}' expects {count} arguments, got {len(node.arguments)}")
        for param, arg in zip(function.parameters, node.arguments):
            require(arg, param.type_annotation, self._expr(arg, scope))
        return self.symbols.return_types[node.callee]

    def _expr(self, node, scope) -> str | None:
        if isinstance(node, ast.Literal):
            return value_type(node.value)
        if isinstance(node, ast.Identifier):
            return self._lookup(node, scope)
        if isinstance(node, ast.UnaryExpr):
            require(node, "NUMBER", self._expr(node.operand, scope))
            return "NUMBER"
        if isinstance(node, ast.BinaryExpr):
            return binary_type(node, self._expr(node.left, scope), self._expr(node.right, scope))
        if isinstance(node, ast.FunctionCall):
            result = self._call(node, scope)
            if result == "VOID":
                raise SemanticError(node, f"'{node.callee}' returns no value")
            return result
        raise TypeError(type(node))
