try:
    from tokens import KEYWORDS, SINGLE_CHAR_TOKENS, Token, TokenType
except ImportError:
    from .tokens import KEYWORDS, SINGLE_CHAR_TOKENS, Token, TokenType


TWO_CHAR_OPERATORS: dict[str, tuple[TokenType, TokenType | None]] = {
    "=": (TokenType.EQUAL_EQUAL, TokenType.EQUAL),
    "!": (TokenType.NOT_EQUAL, None),
    "<": (TokenType.LESS_EQUAL, TokenType.LESS),
    ">": (TokenType.GREATER_EQUAL, TokenType.GREATER),
}

STRING_ESCAPES: dict[str, str] = {
    '"': '"',
    "\\": "\\",
    "n": "\n",
    "t": "\t",
    "r": "\r",
}


class LexerError(Exception):
    """Exception raised when the lexer encounters invalid input."""

    def __init__(self, message: str, line: int, column: int) -> None:
        self.message = message
        self.line = line
        self.column = column
        super().__init__(f"Lexical Error at line {line}, column {column}: {message}")


def _is_digit(ch: str | None) -> bool:
    return ch is not None and "0" <= ch <= "9"


def _is_identifier_start(ch: str | None) -> bool:
    return ch is not None and (
        ("a" <= ch <= "z") or ("A" <= ch <= "Z") or ch == "_"
    )


def _is_identifier_part(ch: str | None) -> bool:
    return _is_identifier_start(ch) or _is_digit(ch)


class Lexer:
    """Character-by-character lexical analyzer for the QUTest language."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.length = len(source)
        self.position = 0
        self.line = 1
        self.column = 1

    def _current_char(self) -> str | None:
        if self.position >= self.length:
            return None
        return self.source[self.position]

    def _peek(self, offset: int = 1) -> str | None:
        target = self.position + offset
        if target >= self.length:
            return None
        return self.source[target]

    def _advance(self) -> str | None:
        ch = self._current_char()
        if ch is None:
            return None
        self.position += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def _skip_whitespace(self) -> None:
        while self._current_char() in (" ", "\t", "\r", "\n"):
            self._advance()

    def _consume_invalid_number_tail(self, chars: list[str]) -> str:
        while True:
            curr = self._current_char()
            if _is_identifier_part(curr) or curr == ".":
                chars.append(self._advance() or "")
            else:
                break
        return "".join(chars)

    def _read_identifier_or_keyword(self) -> Token:
        start_line = self.line
        start_col = self.column
        chars: list[str] = []

        while _is_identifier_part(self._current_char()):
            chars.append(self._advance() or "")

        lexeme = "".join(chars)
        token_type = KEYWORDS.get(lexeme, TokenType.IDENTIFIER)
        return Token(
            token_type,
            lexeme,
            start_line,
            start_col,
            self.line,
            self.column,
        )

    def _read_number(self) -> Token:
        start_line = self.line
        start_col = self.column
        chars: list[str] = []

        if self._current_char() == ".":
            if _is_digit(self._peek()):
                bad_lexeme = self._consume_invalid_number_tail(chars)
                raise LexerError(
                    f"Invalid number literal '{bad_lexeme}'",
                    start_line,
                    start_col,
                )
            self._advance()
            raise LexerError("Unexpected character '.'", start_line, start_col)

        has_dot = False
        while self._current_char() is not None:
            curr = self._current_char()
            if _is_digit(curr):
                chars.append(self._advance() or "")
            elif curr == ".":
                if has_dot:
                    bad_lexeme = self._consume_invalid_number_tail(chars)
                    raise LexerError(
                        f"Invalid number literal '{bad_lexeme}'",
                        start_line,
                        start_col,
                    )
                has_dot = True
                chars.append(self._advance() or "")
                if not _is_digit(self._current_char()):
                    bad_lexeme = self._consume_invalid_number_tail(chars)
                    raise LexerError(
                        f"Invalid number literal '{bad_lexeme}'",
                        start_line,
                        start_col,
                    )
            elif _is_identifier_start(curr):
                bad_lexeme = self._consume_invalid_number_tail(chars)
                raise LexerError(
                    f"Invalid number literal '{bad_lexeme}'",
                    start_line,
                    start_col,
                )
            else:
                break

        lexeme = "".join(chars)
        value: int | float = float(lexeme) if has_dot else int(lexeme)
        return Token(
            TokenType.NUMBER_LITERAL,
            value,
            start_line,
            start_col,
            self.line,
            self.column,
        )

    def _read_string(self) -> Token:
        start_line = self.line
        start_col = self.column
        self._advance()  # Consume opening double quote
        chars: list[str] = []

        while True:
            curr = self._current_char()
            if curr is None or curr in ("\n", "\r"):
                raise LexerError(
                    "Unterminated string literal",
                    start_line,
                    start_col,
                )

            if curr == '"':
                self._advance()  # Consume closing double quote
                return Token(
                    TokenType.STRING_LITERAL,
                    "".join(chars),
                    start_line,
                    start_col,
                    self.line,
                    self.column,
                )

            if curr == "\\":
                self._advance()
                escaped = self._current_char()
                if escaped is None or escaped in ("\n", "\r"):
                    raise LexerError(
                        "Unterminated string literal",
                        start_line,
                        start_col,
                    )
                self._advance()
                if escaped in STRING_ESCAPES:
                    chars.append(STRING_ESCAPES[escaped])
                else:
                    chars.append("\\" + escaped)
            else:
                chars.append(self._advance() or "")

    def _read_operator_or_symbol(self) -> Token:
        start_line = self.line
        start_col = self.column
        curr = self._current_char()

        if curr is not None and curr in SINGLE_CHAR_TOKENS:
            self._advance()
            return Token(
                SINGLE_CHAR_TOKENS[curr],
                curr,
                start_line,
                start_col,
                self.line,
                self.column,
            )

        if curr is not None and curr in TWO_CHAR_OPERATORS:
            eq_type, single_type = TWO_CHAR_OPERATORS[curr]
            self._advance()
            if self._current_char() == "=":
                self._advance()
                return Token(
                    eq_type,
                    curr + "=",
                    start_line,
                    start_col,
                    self.line,
                    self.column,
                )
            if single_type is None:
                raise LexerError(
                    f"Unexpected character {curr!r} (expected '{curr}=')",
                    start_line,
                    start_col,
                )
            return Token(
                single_type,
                curr,
                start_line,
                start_col,
                self.line,
                self.column,
            )

        self._advance()
        raise LexerError(f"Unexpected character {curr!r}", start_line, start_col)

    def next_token(self) -> Token:
        """Scan and return the next token from the source string."""
        self._skip_whitespace()

        curr = self._current_char()
        if curr is None:
            return Token(
                TokenType.EOF,
                None,
                self.line,
                self.column,
                self.line,
                self.column,
            )

        if _is_identifier_start(curr):
            return self._read_identifier_or_keyword()

        if _is_digit(curr) or curr == ".":
            return self._read_number()

        if curr == '"':
            return self._read_string()

        return self._read_operator_or_symbol()

    def tokenize(self) -> list[Token]:
        """Convert the full source text into a list of tokens ending with EOF."""
        tokens: list[Token] = []
        while True:
            token = self.next_token()
            tokens.append(token)
            if token.type == TokenType.EOF:
                break
        return tokens
