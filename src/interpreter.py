"""Tree-walking interpreter for checked QUTest programs."""

from collections import ChainMap
import operator

if __package__:
    from . import ast_nodes as ast
    from .semantic import SemanticAnalyzer, binary_type, require, value_type
else:
    import ast_nodes as ast
    from semantic import SemanticAnalyzer, binary_type, require, value_type


OPERATORS = {
    "+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv,
    "<": operator.lt, ">": operator.gt, "<=": operator.le, ">=": operator.ge,
    "==": operator.eq, "!=": operator.ne,
}


class InterpreterError(Exception):
    def __init__(self, node, message):
        self.line = node.span.start.line
        self.column = node.span.start.column
        super().__init__(f"{message} at line {self.line}, column {self.column}")


class _Return(Exception):
    """Unwind nested control flow to the nearest function call."""


class Interpreter:
    def execute(self, program: ast.Program) -> list[tuple[str, bool]]:
        if __package__:
            from .integration import DomainAdapter
        else:
            from integration import DomainAdapter
        adapter = DomainAdapter(self)
        self.execute_program(program, adapter)
        return [(result.name, result.passed) for result in adapter.domain.results]

    def execute_program(self, program, adapter):
        self.adapter = adapter
        self.symbols = SemanticAnalyzer().analyze(program)
        self.globals = ChainMap()
        for node in program.declarations:
            if isinstance(node, ast.TestDecl):
                adapter.dispatch(node, self.globals)
            elif not isinstance(node, ast.FunctionDecl):
                self._statement(node, self.globals)

    def execute_body(self, body, scope):
        self._block(body, scope)

    def evaluate(self, expression, scope):
        return self._expr(expression, scope)

    def new_scope(self, parent):
        return parent.new_child()

    def bind_input(self, scope, name, value):
        scope[name] = value

    def _block(self, block, env):
        for stmt in block.statements:
            self._statement(stmt, env)

    def _condition(self, node, env):
        value = self._expr(node, env)
        require(node, "BOOLEAN", value_type(value), InterpreterError)
        return value

    def _statement(self, node, env):
        if isinstance(node, (ast.InputDecl, ast.ExpectStmt, ast.RunStmt)) and hasattr(self, "adapter"):
            return self.adapter.dispatch(node, env)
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
        else:
            raise TypeError(type(node))

    def _call(self, node, env):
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

    def _expr(self, node, env):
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


def create_runtime():
    return Interpreter()
