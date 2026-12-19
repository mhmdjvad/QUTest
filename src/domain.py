"""Domain models for QUTest software test cases and execution results."""

from dataclasses import dataclass

from . import ast_nodes as ast


@dataclass(frozen=True)
class TestCase:
    name: str
    body: ast.Block


@dataclass(frozen=True)
class TestResult:
    name: str
    passed: bool
    failures: tuple[ast.Expression, ...] = ()

    @property
    def status(self) -> str:
        return "PASS" if self.passed else "FAIL"
