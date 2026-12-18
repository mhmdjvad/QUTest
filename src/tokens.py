from dataclasses import dataclass
from enum import Enum
from typing import Any


class TokenType(Enum):
    """All token types supported by the QUTest language."""

    # Base keywords
    FUNCTION = "FUNCTION"
    LET = "LET"
    SET = "SET"
    IF = "IF"
    ELSE = "ELSE"
    WHILE = "WHILE"
    REPEAT = "REPEAT"
    PRINT = "PRINT"
    RETURN = "RETURN"

    # Data types
    NUMBER = "NUMBER"
    STRING = "STRING"
    BOOLEAN = "BOOLEAN"

    # Boolean literals
    TRUE = "TRUE"
    FALSE = "FALSE"

    # QUTest domain-specific keywords
    TEST = "TEST"
    INPUT = "INPUT"
    EXPECT = "EXPECT"
    RUN = "RUN"

    # Identifiers and literals
    IDENTIFIER = "IDENTIFIER"
    NUMBER_LITERAL = "NUMBER_LITERAL"
    STRING_LITERAL = "STRING_LITERAL"

    # Operators
    PLUS = "PLUS"
    MINUS = "MINUS"
    MULTIPLY = "MULTIPLY"
    DIVIDE = "DIVIDE"
    EQUAL = "EQUAL"
    EQUAL_EQUAL = "EQUAL_EQUAL"
    NOT_EQUAL = "NOT_EQUAL"
    LESS = "LESS"
    GREATER = "GREATER"
    LESS_EQUAL = "LESS_EQUAL"
    GREATER_EQUAL = "GREATER_EQUAL"

    # Symbols / delimiters
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    LBRACE = "LBRACE"
    RBRACE = "RBRACE"
    COLON = "COLON"
    COMMA = "COMMA"
    SEMICOLON = "SEMICOLON"

    # End of file
    EOF = "EOF"


# Exact uppercase keyword lookup table (case-sensitive).
KEYWORDS: dict[str, TokenType] = {
    "FUNCTION": TokenType.FUNCTION,
    "LET": TokenType.LET,
    "SET": TokenType.SET,
    "IF": TokenType.IF,
    "ELSE": TokenType.ELSE,
    "WHILE": TokenType.WHILE,
    "REPEAT": TokenType.REPEAT,
    "PRINT": TokenType.PRINT,
    "RETURN": TokenType.RETURN,
    "NUMBER": TokenType.NUMBER,
    "STRING": TokenType.STRING,
    "BOOLEAN": TokenType.BOOLEAN,
    "TRUE": TokenType.TRUE,
    "FALSE": TokenType.FALSE,
    "TEST": TokenType.TEST,
    "INPUT": TokenType.INPUT,
    "EXPECT": TokenType.EXPECT,
    "RUN": TokenType.RUN,
}


SINGLE_CHAR_TOKENS: dict[str, TokenType] = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.MULTIPLY,
    "/": TokenType.DIVIDE,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    ":": TokenType.COLON,
    ",": TokenType.COMMA,
    ";": TokenType.SEMICOLON,
}


@dataclass(frozen=True)
class Token:
    """Represents a single lexical token with its start and exclusive end positions."""

    type: TokenType
    value: Any
    line: int
    column: int
    end_line: int
    end_column: int

    def __str__(self) -> str:
        return (
            f"Token(type={self.type.name}, value={self.value!r}, "
            f"line={self.line}, column={self.column}, "
            f"end_line={self.end_line}, end_column={self.end_column})"
        )
