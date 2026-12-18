from typing import Callable

try:
    from ast_nodes import (
        ASTNode,
        Assignment,
        BinaryExpr,
        BinaryOperator,
        Block,
        Declaration,
        ExpectStmt,
        Expression,
        ExpressionStmt,
        FunctionCall,
        FunctionDecl,
        Identifier,
        IfStmt,
        InputDecl,
        Literal,
        Parameter,
        PrintStmt,
        Program,
        RepeatStmt,
        ReturnStmt,
        RunStmt,
        SourcePosition,
        SourceSpan,
        Statement,
        TestDecl,
        UnaryExpr,
        UnaryOperator,
        ValueType,
        VariableDecl,
        WhileStmt,
    )
    from tokens import Token, TokenType
except ImportError:
    from .ast_nodes import (
        ASTNode,
        Assignment,
        BinaryExpr,
        BinaryOperator,
        Block,
        Declaration,
        ExpectStmt,
        Expression,
        ExpressionStmt,
        FunctionCall,
        FunctionDecl,
        Identifier,
        IfStmt,
        InputDecl,
        Literal,
        Parameter,
        PrintStmt,
        Program,
        RepeatStmt,
        ReturnStmt,
        RunStmt,
        SourcePosition,
        SourceSpan,
        Statement,
        TestDecl,
        UnaryExpr,
        UnaryOperator,
        ValueType,
        VariableDecl,
        WhileStmt,
    )
    from .tokens import Token, TokenType


_TYPE_TOKENS: dict[TokenType, ValueType] = {
    TokenType.NUMBER: "NUMBER",
    TokenType.STRING: "STRING",
    TokenType.BOOLEAN: "BOOLEAN",
}

_UNARY_OPERATORS: dict[TokenType, UnaryOperator] = {
    TokenType.PLUS: "+",
    TokenType.MINUS: "-",
}

_BINARY_OPERATORS: dict[TokenType, BinaryOperator] = {
    TokenType.PLUS: "+",
    TokenType.MINUS: "-",
    TokenType.MULTIPLY: "*",
    TokenType.DIVIDE: "/",
    TokenType.EQUAL_EQUAL: "==",
    TokenType.NOT_EQUAL: "!=",
    TokenType.LESS: "<",
    TokenType.GREATER: ">",
    TokenType.LESS_EQUAL: "<=",
    TokenType.GREATER_EQUAL: ">=",
}


class ParserError(Exception):
    """Exception raised when the parser encounters invalid syntax or placement."""

    def __init__(
        self,
        message: str,
        line: int,
        column: int,
        token: Token | None = None,
    ) -> None:
        self.message = message
        self.line = line
        self.column = column
        self.position = SourcePosition(line=line, column=column)
        self.token = token
        super().__init__(f"Syntax Error at line {line}, column {column}: {message}")


class Parser:
    """Recursive-descent parser for the QUTest language."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens: list[Token] = list(tokens)
        self.pos: int = 0
        self._block_depth: int = 0
        self._in_test: bool = False
        self._statement_parsers: dict[TokenType, Callable[[], Statement]] = {
            TokenType.LET: self._parse_variable_decl,
            TokenType.SET: self._parse_assignment,
            TokenType.IF: self._parse_if_stmt,
            TokenType.WHILE: self._parse_while_stmt,
            TokenType.REPEAT: self._parse_repeat_stmt,
            TokenType.PRINT: self._parse_print_stmt,
            TokenType.RETURN: self._parse_return_stmt,
            TokenType.TEST: self._parse_test_decl,
            TokenType.INPUT: self._parse_input_decl,
            TokenType.EXPECT: self._parse_expect_stmt,
            TokenType.RUN: self._parse_run_stmt,
            TokenType.IDENTIFIER: self._parse_expression_stmt,
        }

    # --- Token stream helpers ---

    def _eof_fallback(self) -> Token:
        if self.tokens:
            last = self.tokens[-1]
            if last.type == TokenType.EOF:
                return last
            return Token(
                TokenType.EOF,
                None,
                last.end_line,
                last.end_column,
                last.end_line,
                last.end_column,
            )
        return Token(TokenType.EOF, None, 1, 1, 1, 1)

    def _current(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return self._eof_fallback()

    def _peek(self, offset: int = 1) -> Token:
        target = self.pos + offset
        if 0 <= target < len(self.tokens):
            return self.tokens[target]
        return self._eof_fallback()

    def _previous(self) -> Token:
        if self.pos > 0 and self.tokens:
            return self.tokens[min(self.pos - 1, len(self.tokens) - 1)]
        return self._current()

    def _is_at_end(self) -> bool:
        return self._current().type == TokenType.EOF

    def _advance(self) -> Token:
        tok = self._current()
        if tok.type != TokenType.EOF and self.pos < len(self.tokens):
            self.pos += 1
        return tok

    def _check(self, *types: TokenType) -> bool:
        return self._current().type in types

    def _match(self, *types: TokenType) -> bool:
        if self._check(*types):
            self._advance()
            return True
        return False

    @staticmethod
    def _format_token(tok: Token) -> str:
        if tok.type == TokenType.EOF:
            return "end of file"
        return f"{tok.type.name} ({tok.value!r})"

    def _error(self, message: str, token: Token | None = None) -> ParserError:
        tok = token if token is not None else self._current()
        return ParserError(message, tok.line, tok.column, tok)

    def _expect(self, token_type: TokenType, message: str) -> Token:
        tok = self._current()
        if tok.type == token_type:
            return self._advance()
        raise self._error(f"{message}, got {self._format_token(tok)}", tok)

    # --- Source span helpers ---

    @staticmethod
    def _start_pos(token: Token) -> SourcePosition:
        return SourcePosition(line=token.line, column=token.column)

    @staticmethod
    def _end_pos(token: Token) -> SourcePosition:
        return SourcePosition(line=token.end_line, column=token.end_column)

    @classmethod
    def _span_from_token(cls, token: Token) -> SourceSpan:
        return SourceSpan(start=cls._start_pos(token), end=cls._end_pos(token))

    @classmethod
    def _span_from_tokens(cls, start_tok: Token, end_tok: Token) -> SourceSpan:
        return SourceSpan(start=cls._start_pos(start_tok), end=cls._end_pos(end_tok))

    @classmethod
    def _span_from_token_to_node(cls, start_tok: Token, end_node: ASTNode) -> SourceSpan:
        return SourceSpan(start=cls._start_pos(start_tok), end=end_node.span.end)

    @staticmethod
    def _span_from_nodes(start_node: ASTNode, end_node: ASTNode) -> SourceSpan:
        return SourceSpan(start=start_node.span.start, end=end_node.span.end)

    # --- Public parsing API ---

    def parse(self) -> Program:
        """Parse the complete token stream into a Program AST node."""
        declarations: list[Declaration] = []
        while not self._is_at_end():
            declarations.append(self.parse_declaration())

        if declarations:
            span = self._span_from_nodes(declarations[0], declarations[-1])
        else:
            span = self._span_from_token(self._current())
        return Program(declarations=declarations, span=span)

    def parse_declaration(self) -> Declaration:
        """Parse a top-level declaration (function declaration or statement)."""
        if self._check(TokenType.FUNCTION):
            return self._parse_function_decl()
        return self.parse_statement()

    def parse_statement(self) -> Statement:
        """Parse a single statement according to grammar and placement rules."""
        tok = self._current()
        handler = self._statement_parsers.get(tok.type)
        if handler is not None:
            return handler()

        if tok.type == TokenType.FUNCTION:
            raise self._error(
                "FUNCTION declarations are only allowed at the top level",
                tok,
            )

        raise self._error(
            f"Expected statement, got {self._format_token(tok)}",
            tok,
        )

    def parse_block(self) -> Block:
        """Parse a braced sequence of statements: '{' statement* '}'."""
        open_brace = self._expect(TokenType.LBRACE, "Expected '{' to start block")
        statements: list[Statement] = []
        self._block_depth += 1
        try:
            while not self._check(TokenType.RBRACE) and not self._is_at_end():
                statements.append(self.parse_statement())
            close_brace = self._expect(TokenType.RBRACE, "Expected '}' to close block")
        finally:
            self._block_depth -= 1

        return Block(
            statements=statements,
            span=self._span_from_tokens(open_brace, close_brace),
        )

    def parse_expression(self) -> Expression:
        """Parse an expression following QUTest operator precedence rules."""
        return self._parse_equality()

    # --- Declarations and statements ---

    def _parse_optional_type(self) -> ValueType | None:
        if not self._match(TokenType.COLON):
            return None
        tok = self._current()
        value_type = _TYPE_TOKENS.get(tok.type)
        if value_type is None:
            raise self._error(
                f"Expected type annotation ('NUMBER', 'STRING', or 'BOOLEAN'), "
                f"got {self._format_token(tok)}",
                tok,
            )
        self._advance()
        return value_type

    def _parse_parameter(self) -> Parameter:
        name_tok = self._expect(TokenType.IDENTIFIER, "Expected parameter name")
        type_annotation = self._parse_optional_type()
        end_tok = self._previous()
        return Parameter(
            name=name_tok.value,
            type_annotation=type_annotation,
            span=self._span_from_tokens(name_tok, end_tok),
        )

    def _parse_function_decl(self) -> FunctionDecl:
        fn_tok = self._expect(TokenType.FUNCTION, "Expected 'FUNCTION'")
        name_tok = self._expect(TokenType.IDENTIFIER, "Expected function name")
        self._expect(TokenType.LPAREN, "Expected '(' after function name")

        parameters: list[Parameter] = []
        if not self._check(TokenType.RPAREN):
            parameters.append(self._parse_parameter())
            while self._match(TokenType.COMMA):
                parameters.append(self._parse_parameter())

        self._expect(TokenType.RPAREN, "Expected ')' after function parameters")
        body = self.parse_block()
        return FunctionDecl(
            name=name_tok.value,
            parameters=parameters,
            body=body,
            span=self._span_from_token_to_node(fn_tok, body),
        )

    def _parse_variable_decl(self) -> VariableDecl:
        let_tok = self._expect(TokenType.LET, "Expected 'LET'")
        name_tok = self._expect(TokenType.IDENTIFIER, "Expected variable name after 'LET'")
        type_annotation = self._parse_optional_type()
        self._expect(TokenType.EQUAL, "Expected '=' in variable declaration")
        value = self.parse_expression()
        semi_tok = self._expect(TokenType.SEMICOLON, "Expected ';' after variable declaration")
        return VariableDecl(
            name=name_tok.value,
            value=value,
            type_annotation=type_annotation,
            span=self._span_from_tokens(let_tok, semi_tok),
        )

    def _parse_assignment(self) -> Assignment:
        set_tok = self._expect(TokenType.SET, "Expected 'SET'")
        name_tok = self._expect(TokenType.IDENTIFIER, "Expected variable name after 'SET'")
        self._expect(TokenType.EQUAL, "Expected '=' in assignment")
        value = self.parse_expression()
        semi_tok = self._expect(TokenType.SEMICOLON, "Expected ';' after assignment")
        return Assignment(
            name=name_tok.value,
            value=value,
            span=self._span_from_tokens(set_tok, semi_tok),
        )

    def _parse_if_stmt(self) -> IfStmt:
        if_tok = self._expect(TokenType.IF, "Expected 'IF'")
        self._expect(TokenType.LPAREN, "Expected '(' after 'IF'")
        condition = self.parse_expression()
        self._expect(TokenType.RPAREN, "Expected ')' after IF condition")
        then_block = self.parse_block()

        else_block: Block | None = None
        if self._match(TokenType.ELSE):
            else_block = self.parse_block()

        end_node = else_block if else_block is not None else then_block
        return IfStmt(
            condition=condition,
            then_block=then_block,
            else_block=else_block,
            span=self._span_from_token_to_node(if_tok, end_node),
        )

    def _parse_while_stmt(self) -> WhileStmt:
        while_tok = self._expect(TokenType.WHILE, "Expected 'WHILE'")
        self._expect(TokenType.LPAREN, "Expected '(' after 'WHILE'")
        condition = self.parse_expression()
        self._expect(TokenType.RPAREN, "Expected ')' after WHILE condition")
        body = self.parse_block()
        return WhileStmt(
            condition=condition,
            body=body,
            span=self._span_from_token_to_node(while_tok, body),
        )

    def _parse_repeat_stmt(self) -> RepeatStmt:
        repeat_tok = self._expect(TokenType.REPEAT, "Expected 'REPEAT'")
        self._expect(TokenType.LPAREN, "Expected '(' after 'REPEAT'")
        count = self.parse_expression()
        self._expect(TokenType.RPAREN, "Expected ')' after REPEAT count")
        body = self.parse_block()
        return RepeatStmt(
            count=count,
            body=body,
            span=self._span_from_token_to_node(repeat_tok, body),
        )

    def _parse_print_stmt(self) -> PrintStmt:
        print_tok = self._expect(TokenType.PRINT, "Expected 'PRINT'")
        self._expect(TokenType.LPAREN, "Expected '(' after 'PRINT'")
        expression = self.parse_expression()
        self._expect(TokenType.RPAREN, "Expected ')' after PRINT expression")
        semi_tok = self._expect(TokenType.SEMICOLON, "Expected ';' after PRINT statement")
        return PrintStmt(
            expression=expression,
            span=self._span_from_tokens(print_tok, semi_tok),
        )

    def _parse_return_stmt(self) -> ReturnStmt:
        ret_tok = self._expect(TokenType.RETURN, "Expected 'RETURN'")
        value: Expression | None = None
        if not self._check(TokenType.SEMICOLON):
            value = self.parse_expression()
        semi_tok = self._expect(TokenType.SEMICOLON, "Expected ';' after RETURN statement")
        return ReturnStmt(
            value=value,
            span=self._span_from_tokens(ret_tok, semi_tok),
        )

    def _parse_expression_stmt(self) -> ExpressionStmt:
        tok = self._current()
        if not self._check(TokenType.IDENTIFIER):
            raise self._error(
                f"Expected function call statement, got {self._format_token(tok)}",
                tok,
            )
        next_tok = self._peek()
        if next_tok.type != TokenType.LPAREN:
            raise self._error(
                f"Expected '(' after identifier '{tok.value}' in function call statement, "
                f"got {self._format_token(next_tok)}",
                next_tok,
            )
        call = self._parse_function_call()
        semi_tok = self._expect(
            TokenType.SEMICOLON,
            "Expected ';' after function call statement",
        )
        return ExpressionStmt(
            expression=call,
            span=SourceSpan(start=call.span.start, end=self._end_pos(semi_tok)),
        )

    def _parse_test_decl(self) -> TestDecl:
        test_tok = self._current()
        if self._in_test:
            raise self._error(
                "Nested TEST declarations are not allowed inside a TEST block",
                test_tok,
            )
        if self._block_depth > 0:
            raise self._error(
                "TEST declarations are only allowed at the top level",
                test_tok,
            )

        self._advance()
        name_tok = self._expect(
            TokenType.STRING_LITERAL,
            "Expected test name string literal after 'TEST'",
        )

        prev_in_test = self._in_test
        self._in_test = True
        try:
            body = self.parse_block()
        finally:
            self._in_test = prev_in_test

        return TestDecl(
            name=name_tok.value,
            body=body,
            span=self._span_from_token_to_node(test_tok, body),
        )

    def _parse_input_decl(self) -> InputDecl:
        input_tok = self._current()
        if not self._in_test:
            raise self._error(
                "INPUT statements are only allowed inside a TEST block",
                input_tok,
            )

        self._advance()
        name_tok = self._expect(TokenType.IDENTIFIER, "Expected input name after 'INPUT'")
        self._expect(TokenType.EQUAL, "Expected '=' in INPUT declaration")
        value = self.parse_expression()
        semi_tok = self._expect(TokenType.SEMICOLON, "Expected ';' after INPUT declaration")
        return InputDecl(
            name=name_tok.value,
            value=value,
            span=self._span_from_tokens(input_tok, semi_tok),
        )

    def _parse_expect_stmt(self) -> ExpectStmt:
        expect_tok = self._current()
        if not self._in_test:
            raise self._error(
                "EXPECT statements are only allowed inside a TEST block",
                expect_tok,
            )

        self._advance()
        condition = self.parse_expression()
        semi_tok = self._expect(TokenType.SEMICOLON, "Expected ';' after EXPECT statement")
        return ExpectStmt(
            condition=condition,
            span=self._span_from_tokens(expect_tok, semi_tok),
        )

    def _parse_run_stmt(self) -> RunStmt:
        run_tok = self._current()
        if self._in_test:
            raise self._error(
                "RUN statements are not allowed inside a TEST block",
                run_tok,
            )
        if self._block_depth > 0:
            raise self._error(
                "RUN statements are only allowed at the top level",
                run_tok,
            )

        self._advance()
        name_tok = self._expect(
            TokenType.STRING_LITERAL,
            "Expected test name string literal after 'RUN'",
        )
        semi_tok = self._expect(TokenType.SEMICOLON, "Expected ';' after RUN statement")
        return RunStmt(
            test_name=name_tok.value,
            span=self._span_from_tokens(run_tok, semi_tok),
        )

    # --- Expressions (lowest to highest precedence) ---

    def _parse_non_associative_binary(
        self,
        next_rule: Callable[[], Expression],
        category: str,
        *operators: TokenType,
    ) -> Expression:
        left = next_rule()
        if self._match(*operators):
            op_tok = self._previous()
            right = next_rule()
            if self._check(*operators):
                bad = self._current()
                raise self._error(
                    f"Chained {category} operator {bad.value!r} is not allowed; "
                    f"{category} operators are non-associative",
                    bad,
                )
            return BinaryExpr(
                left=left,
                operator=_BINARY_OPERATORS[op_tok.type],
                right=right,
                span=self._span_from_nodes(left, right),
            )
        return left

    def _parse_left_associative_binary(
        self,
        next_rule: Callable[[], Expression],
        *operators: TokenType,
    ) -> Expression:
        expr = next_rule()
        while self._match(*operators):
            op_tok = self._previous()
            right = next_rule()
            expr = BinaryExpr(
                left=expr,
                operator=_BINARY_OPERATORS[op_tok.type],
                right=right,
                span=self._span_from_nodes(expr, right),
            )
        return expr

    def _parse_equality(self) -> Expression:
        return self._parse_non_associative_binary(
            self._parse_comparison,
            "equality",
            TokenType.EQUAL_EQUAL,
            TokenType.NOT_EQUAL,
        )

    def _parse_comparison(self) -> Expression:
        return self._parse_non_associative_binary(
            self._parse_additive,
            "comparison",
            TokenType.LESS,
            TokenType.GREATER,
            TokenType.LESS_EQUAL,
            TokenType.GREATER_EQUAL,
        )

    def _parse_additive(self) -> Expression:
        return self._parse_left_associative_binary(
            self._parse_multiplicative,
            TokenType.PLUS,
            TokenType.MINUS,
        )

    def _parse_multiplicative(self) -> Expression:
        return self._parse_left_associative_binary(
            self._parse_unary,
            TokenType.MULTIPLY,
            TokenType.DIVIDE,
        )

    def _parse_unary(self) -> Expression:
        if self._match(TokenType.PLUS, TokenType.MINUS):
            op_tok = self._previous()
            operand = self._parse_unary()
            return UnaryExpr(
                operator=_UNARY_OPERATORS[op_tok.type],
                operand=operand,
                span=self._span_from_token_to_node(op_tok, operand),
            )
        return self._parse_primary()

    def _parse_primary(self) -> Expression:
        tok = self._current()

        if tok.type in (TokenType.NUMBER_LITERAL, TokenType.STRING_LITERAL):
            self._advance()
            return Literal(value=tok.value, span=self._span_from_token(tok))

        if tok.type == TokenType.TRUE:
            self._advance()
            return Literal(value=True, span=self._span_from_token(tok))

        if tok.type == TokenType.FALSE:
            self._advance()
            return Literal(value=False, span=self._span_from_token(tok))

        if tok.type == TokenType.IDENTIFIER:
            if self._peek().type == TokenType.LPAREN:
                return self._parse_function_call()
            self._advance()
            return Identifier(name=tok.value, span=self._span_from_token(tok))

        if tok.type == TokenType.LPAREN:
            lparen = self._advance()
            expr = self.parse_expression()
            rparen = self._expect(TokenType.RPAREN, "Expected ')' after expression")
            expr.span = self._span_from_tokens(lparen, rparen)
            return expr

        raise self._error(
            f"Expected expression, got {self._format_token(tok)}",
            tok,
        )

    def _parse_function_call(self) -> FunctionCall:
        callee_tok = self._expect(TokenType.IDENTIFIER, "Expected function name")
        self._expect(TokenType.LPAREN, "Expected '(' in function call")
        arguments: list[Expression] = []
        if not self._check(TokenType.RPAREN):
            arguments.append(self.parse_expression())
            while self._match(TokenType.COMMA):
                arguments.append(self.parse_expression())
        rparen_tok = self._expect(
            TokenType.RPAREN,
            "Expected ')' after function arguments",
        )
        return FunctionCall(
            callee=callee_tok.value,
            arguments=arguments,
            span=self._span_from_tokens(callee_tok, rparen_tok),
        )


__all__ = ["Parser", "ParserError"]
