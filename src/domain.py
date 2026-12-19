from dataclasses import dataclass
from typing import Any, Callable


class DuplicateTestError(Exception):
    pass


class UnknownTestError(Exception):
    pass


@dataclass(frozen=True)
class TestCase:
    name: str
    body: Any


@dataclass(frozen=True)
class TestResult:
    name: str
    passed: bool
    failures: tuple = ()

    @property
    def status(self):
        return 'PASS' if self.passed else 'FAIL'


class TestDomain:
    """Domain hooks called by the interpreter in source order."""

    def __init__(self, execute_body: Callable, evaluate: Callable, new_scope: Callable, bind_input: Callable):
        self.execute_body = execute_body
        self.evaluate = evaluate
        self.new_scope = new_scope
        self.bind_input = bind_input
        self.tests = {}
        self.results = []
        self._active = []

    def test(self, name, body):
        if not isinstance(name, str):
            raise TypeError('TEST name must be a string')
        if name in self.tests:
            raise DuplicateTestError(f"Test '{name}' is already defined.")
        self.tests[name] = TestCase(name, body)

    def input(self, name, expression, scope):
        if not self._active:
            raise RuntimeError('INPUT is only valid inside TEST')
        self.bind_input(scope, name, self.evaluate(expression, scope))

    def expect(self, expression, scope):
        if not self._active:
            raise RuntimeError('EXPECT is only valid inside TEST')
        value = self.evaluate(expression, scope)
        if type(value) is not bool:
            raise TypeError('EXPECT must evaluate to BOOLEAN')
        self._active[-1].append((value, expression))

    def run(self, name, parent_scope):
        if name not in self.tests:
            raise UnknownTestError(f"Test '{name}' is not defined.")
        checks = []
        self._active.append(checks)
        try:
            scope = self.new_scope(parent_scope)
            self.execute_body(self.tests[name].body, scope)
        finally:
            self._active.pop()
        failures = tuple(expr for value, expr in checks if not value)
        result = TestResult(name, not failures, failures)
        self.results.append(result)
        return result
