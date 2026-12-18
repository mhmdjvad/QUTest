from dataclasses import dataclass, field
import typing

ValueType: typing.TypeAlias = typing.Literal["NUMBER", "STRING", "BOOLEAN"]
BinaryOperator: typing.TypeAlias = typing.Literal[
    "+", "-", "*", "/", "==", "!=", "<", ">", "<=", ">="
]
UnaryOperator: typing.TypeAlias = typing.Literal["+", "-"]
LiteralValue: typing.TypeAlias = int | float | str | bool


@dataclass
class SourcePosition:
    """1-based line and column coordinate in source text."""

    line: int
    column: int


@dataclass
class SourceSpan:
    """Source range with an inclusive start and an exclusive end position."""

    start: SourcePosition
    end: SourcePosition


@dataclass
class ASTNode:
    """Base class for all QUTest AST nodes."""

    span: SourceSpan


@dataclass
class Declaration(ASTNode):
    """Base class for top-level declarations in a QUTest program."""


@dataclass
class Statement(Declaration):
    """Base class for QUTest statements."""


@dataclass
class Expression(ASTNode):
    """Base class for QUTest expressions."""


@dataclass
class Parameter(ASTNode):
    """Function parameter with an optional primitive type annotation."""

    name: str
    type_annotation: ValueType | None = None


@dataclass
class Block(ASTNode):
    """Braced sequence of statements."""

    statements: list[Statement] = field(default_factory=list)


@dataclass
class BinaryExpr(Expression):
    """Binary arithmetic, comparison, or equality expression."""

    left: Expression
    operator: BinaryOperator
    right: Expression


@dataclass
class UnaryExpr(Expression):
    """Unary prefix arithmetic expression (+ or -)."""

    operator: UnaryOperator
    operand: Expression


@dataclass
class Literal(Expression):
    """Numeric, string, or boolean literal value."""

    value: LiteralValue


@dataclass
class Identifier(Expression):
    """Variable reference inside an expression."""

    name: str


@dataclass
class FunctionCall(Expression):
    """Function invocation with zero or more argument expressions."""

    callee: str
    arguments: list[Expression] = field(default_factory=list)


@dataclass
class VariableDecl(Statement):
    """Variable declaration via LET with an optional type annotation."""

    name: str
    value: Expression
    type_annotation: ValueType | None = None


@dataclass
class Assignment(Statement):
    """Variable reassignment via SET."""

    name: str
    value: Expression


@dataclass
class IfStmt(Statement):
    """Conditional branch with an optional ELSE block."""

    condition: Expression
    then_block: Block
    else_block: Block | None = None


@dataclass
class WhileStmt(Statement):
    """Condition-controlled WHILE loop."""

    condition: Expression
    body: Block


@dataclass
class RepeatStmt(Statement):
    """Count-controlled REPEAT loop."""

    count: Expression
    body: Block


@dataclass
class PrintStmt(Statement):
    """Output statement via PRINT."""

    expression: Expression


@dataclass
class ReturnStmt(Statement):
    """Function return statement with an optional return expression."""

    value: Expression | None = None


@dataclass
class ExpressionStmt(Statement):
    """Standalone function call statement."""

    expression: FunctionCall


@dataclass
class TestDecl(Statement):
    """QUTest test case definition via TEST."""

    name: str
    body: Block


@dataclass
class InputDecl(Statement):
    """QUTest test-local input declaration via INPUT."""

    name: str
    value: Expression


@dataclass
class ExpectStmt(Statement):
    """QUTest boolean expectation assertion via EXPECT."""

    condition: Expression


@dataclass
class RunStmt(Statement):
    """QUTest test execution statement via RUN."""

    test_name: str


@dataclass
class FunctionDecl(Declaration):
    """Top-level function declaration."""

    name: str
    parameters: list[Parameter]
    body: Block


@dataclass
class Program(ASTNode):
    """Root AST node representing a complete QUTest program."""

    declarations: list[Declaration] = field(default_factory=list)


__all__ = [
    "ASTNode",
    "Assignment",
    "BinaryExpr",
    "BinaryOperator",
    "Block",
    "Declaration",
    "ExpectStmt",
    "Expression",
    "ExpressionStmt",
    "FunctionCall",
    "FunctionDecl",
    "Identifier",
    "IfStmt",
    "InputDecl",
    "Literal",
    "LiteralValue",
    "Parameter",
    "PrintStmt",
    "Program",
    "RepeatStmt",
    "ReturnStmt",
    "RunStmt",
    "SourcePosition",
    "SourceSpan",
    "Statement",
    "TestDecl",
    "UnaryExpr",
    "UnaryOperator",
    "ValueType",
    "VariableDecl",
    "WhileStmt",
]
