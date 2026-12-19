import unittest

from src.lexer import Lexer, LexerError
from src.tokens import TokenType


class LexerTests(unittest.TestCase):
    def test_valid_token_sequences_and_spans(self):
        valid_cases = [
            (
                "Case-sensitive keywords vs identifiers",
                "FUNCTION function Function LET let_var TRUE trueValue",
                [
                    (TokenType.FUNCTION, "FUNCTION", 1, 1, 1, 9),
                    (TokenType.IDENTIFIER, "function", 1, 10, 1, 18),
                    (TokenType.IDENTIFIER, "Function", 1, 19, 1, 27),
                    (TokenType.LET, "LET", 1, 28, 1, 31),
                    (TokenType.IDENTIFIER, "let_var", 1, 32, 1, 39),
                    (TokenType.TRUE, "TRUE", 1, 40, 1, 44),
                    (TokenType.IDENTIFIER, "trueValue", 1, 45, 1, 54),
                    (TokenType.EOF, None, 1, 54, 1, 54),
                ],
            ),
            (
                "Integers, decimals, and all two-char operators",
                "0 42 3.14 = == != < <= > >=",
                [
                    (TokenType.NUMBER_LITERAL, 0, 1, 1, 1, 2),
                    (TokenType.NUMBER_LITERAL, 42, 1, 3, 1, 5),
                    (TokenType.NUMBER_LITERAL, 3.14, 1, 6, 1, 10),
                    (TokenType.EQUAL, "=", 1, 11, 1, 12),
                    (TokenType.EQUAL_EQUAL, "==", 1, 13, 1, 15),
                    (TokenType.NOT_EQUAL, "!=", 1, 16, 1, 18),
                    (TokenType.LESS, "<", 1, 19, 1, 20),
                    (TokenType.LESS_EQUAL, "<=", 1, 21, 1, 23),
                    (TokenType.GREATER, ">", 1, 24, 1, 25),
                    (TokenType.GREATER_EQUAL, ">=", 1, 26, 1, 28),
                    (TokenType.EOF, None, 1, 28, 1, 28),
                ],
            ),
            (
                "Tabs, spaces, and multi-line positions",
                "LET\tx\n\t= 5;",
                [
                    (TokenType.LET, "LET", 1, 1, 1, 4),
                    (TokenType.IDENTIFIER, "x", 1, 5, 1, 6),
                    (TokenType.EQUAL, "=", 2, 2, 2, 3),
                    (TokenType.NUMBER_LITERAL, 5, 2, 4, 2, 5),
                    (TokenType.SEMICOLON, ";", 2, 5, 2, 6),
                    (TokenType.EOF, None, 2, 6, 2, 6),
                ],
            ),
            (
                "Decimal numbers preserving raw source end positions",
                "1.50 + 0.005",
                [
                    (TokenType.NUMBER_LITERAL, 1.5, 1, 1, 1, 5),
                    (TokenType.PLUS, "+", 1, 6, 1, 7),
                    (TokenType.NUMBER_LITERAL, 0.005, 1, 8, 1, 13),
                    (TokenType.EOF, None, 1, 13, 1, 13),
                ],
            ),
            (
                "Strings containing escaped characters and escaped quotes",
                'LET s = "a\\nb\\tc\\\\d\\re" "say \\"hi\\"";',
                [
                    (TokenType.LET, "LET", 1, 1, 1, 4),
                    (TokenType.IDENTIFIER, "s", 1, 5, 1, 6),
                    (TokenType.EQUAL, "=", 1, 7, 1, 8),
                    (TokenType.STRING_LITERAL, "a\nb\tc\\d\re", 1, 9, 1, 24),
                    (TokenType.STRING_LITERAL, 'say "hi"', 1, 25, 1, 37),
                    (TokenType.SEMICOLON, ";", 1, 37, 1, 38),
                    (TokenType.EOF, None, 1, 38, 1, 38),
                ],
            ),
            (
                "Tokens across LF and CRLF line boundaries",
                'IF (x <= 10)\nPRINT("ok");\r\nRETURN;\n',
                [
                    (TokenType.IF, "IF", 1, 1, 1, 3),
                    (TokenType.LPAREN, "(", 1, 4, 1, 5),
                    (TokenType.IDENTIFIER, "x", 1, 5, 1, 6),
                    (TokenType.LESS_EQUAL, "<=", 1, 7, 1, 9),
                    (TokenType.NUMBER_LITERAL, 10, 1, 10, 1, 12),
                    (TokenType.RPAREN, ")", 1, 12, 1, 13),
                    (TokenType.PRINT, "PRINT", 2, 1, 2, 6),
                    (TokenType.LPAREN, "(", 2, 6, 2, 7),
                    (TokenType.STRING_LITERAL, "ok", 2, 7, 2, 11),
                    (TokenType.RPAREN, ")", 2, 11, 2, 12),
                    (TokenType.SEMICOLON, ";", 2, 12, 2, 13),
                    (TokenType.RETURN, "RETURN", 3, 1, 3, 7),
                    (TokenType.SEMICOLON, ";", 3, 7, 3, 8),
                    (TokenType.EOF, None, 4, 1, 4, 1),
                ],
            ),
        ]

        for name, source, expected in valid_cases:
            with self.subTest(case=name):
                tokens = Lexer(source).tokenize()
                actual = [
                    (t.type, t.value, t.line, t.column, t.end_line, t.end_column)
                    for t in tokens
                ]
                self.assertEqual(actual, expected)

    def test_lexical_errors_and_positions(self):
        invalid_cases = [
            ("Illegal character '@'", "LET x = 10 @ 5;", 1, 12),
            ("Illegal character '#'", "LET #temp = 1;", 1, 5),
            ("Standalone '!' operator", "EXPECT !TRUE;", 1, 8),
            ("Single-quoted string", "LET name = 'Ali';", 1, 12),
            ("Unterminated string at EOF", 'LET msg : STRING = "Hello;', 1, 20),
            ("Unterminated string across newline", 'LET msg = "Hello\nLET x = 1;', 1, 11),
            ("Multiple decimal points in number", "LET x : NUMBER = 12.34.56;", 1, 18),
            ("Trailing decimal point in number", "LET x : NUMBER = 12.;", 1, 18),
            ("Leading decimal point in number", "LET x : NUMBER = .5;", 1, 18),
            ("Number followed immediately by letters", "LET x : NUMBER = 12abc;", 1, 18),
            ("Standalone dot character", "LET x = .;", 1, 9),
        ]

        for name, source, expected_line, expected_col in invalid_cases:
            with self.subTest(case=name):
                with self.assertRaises(LexerError) as caught:
                    Lexer(source).tokenize()
                self.assertEqual((caught.exception.line, caught.exception.column), (expected_line, expected_col))
