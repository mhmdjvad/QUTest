"""Minimal contract double for the two fixtures, not a QUTest interpreter."""
from ast_nodes import Literal, Identifier, BinaryExpr

class Runtime:
    def execute_program(self, program, adapter):
        self.adapter = adapter
        scope = {}
        for node in program.declarations:
            adapter.dispatch(node, scope)

    def execute_body(self, block, scope):
        for node in block.statements:
            self.adapter.dispatch(node, scope)

    def evaluate(self, expression, scope):
        if isinstance(expression, Literal):
            return expression.value
        if isinstance(expression, Identifier):
            return scope[expression.name]
        if isinstance(expression, BinaryExpr):
            left = self.evaluate(expression.left, scope)
            right = self.evaluate(expression.right, scope)
            if expression.operator == '+':
                return left + right
            if expression.operator == '==':
                return left == right
        raise NotImplementedError(type(expression).__name__)

    def new_scope(self, parent):
        return dict(parent)

    def bind_input(self, scope, name, value):
        scope[name] = value

def create_runtime():
    return Runtime()
