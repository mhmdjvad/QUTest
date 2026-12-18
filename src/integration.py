try:
    from .ast_nodes import TestDecl, InputDecl, ExpectStmt, RunStmt
    from .domain import TestDomain
except ImportError:
    from ast_nodes import TestDecl, InputDecl, ExpectStmt, RunStmt
    from domain import TestDomain


class DomainAdapter:
    """Bridge parser nodes to TestDomain; the runtime owns general execution."""

    def __init__(self, runtime):
        self.runtime = runtime
        self.domain = TestDomain(runtime.execute_body, runtime.evaluate,
                                 runtime.new_scope, runtime.bind_input)

    def dispatch(self, node, scope):
        if isinstance(node, TestDecl):
            return self.domain.test(node.name, node.body)
        if isinstance(node, InputDecl):
            return self.domain.input(node.name, node.value, scope)
        if isinstance(node, ExpectStmt):
            return self.domain.expect(node.condition, scope)
        if isinstance(node, RunStmt):
            return self.domain.run(node.test_name, scope)
        raise TypeError(f"Unsupported domain node: {type(node).__name__}")
