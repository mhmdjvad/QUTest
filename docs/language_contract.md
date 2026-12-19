# QUTest Language Contract

- **Language Name:** QUTest
- **Domain:** Software Testing DSL
- **Implementation Language:** Python 3 (3.10+, verified on Python 3.12)
- **Execution Interface:** Command Line Interface (CLI)

---

## 1. Project Scope and Language Specification

QUTest is a small Domain-Specific Language (DSL) for defining helper logic, organizing software test cases, supplying test-local inputs, checking expectations, and explicitly executing named tests.

### 1.1 Supported Capabilities

Base language constructs (from the shared base grammar):

- Top-level function definitions (`FUNCTION`) with optional parameter type annotations
- Variable declarations (`LET`) with optional type annotations
- Variable reassignments (`SET`)
- Conditional branching (`IF` / `ELSE`)
- Condition-controlled (`WHILE`) and count-controlled (`REPEAT`) loops
- Output (`PRINT`) and function return (`RETURN`)
- Function calls (`function_call` as standalone statements or expressions)

QUTest domain-specific commands (extending `domain_statement`):

```text
TEST "name" {
    ...
}

INPUT name = expression;

EXPECT expression;

RUN "name";
```

### 1.2 Primitive Types and Literals

| Type Keyword | Description | Literals / Examples |
|---|---|---|
| `NUMBER` | Integer and floating-point numbers | `0`, `42`, `3.14` |
| `STRING` | Double-quoted text strings | `"Hello"`, `"Total Price Calculation"` |
| `BOOLEAN` | Boolean truth values | `TRUE`, `FALSE` |

### 1.3 Domain Models and Errors

Internal Interpreter concepts (not user-declarable primitive types in QUTest source code):

- **`TESTCASE`**: Internal representation of a registered test case (its unique string name and statement block).
- **`TESTRESULT`**: Internal representation of a test execution outcome (`PASS` or `FAIL`, plus assertion/diagnostic details).

Domain-specific runtime/semantic errors:

- **`DuplicateTestError`**: Raised when a `TEST` is defined with a name that already exists.
- **`UnknownTestError`**: Raised when `RUN` references a test name that has not been defined.

### 1.4 Domain Semantics and Placement Rules

- **`TEST "name" { ... }`**: Registers a `TESTCASE` under `"name"`. Defining a test does **not** execute its body. Test names must be unique across the program (`DuplicateTestError` on collision).
- **`INPUT name = expression;`**: Defines a test-local input binding inside that test execution.
- **`EXPECT expression;`**: Evaluates `expression` (which must yield a `BOOLEAN` value) and records whether the expectation passed (`TRUE`) or failed (`FALSE`).
- **`RUN "name";`**: Looks up the previously defined `TESTCASE` named `"name"` and executes its body, producing a `TESTRESULT`. Referencing an undefined test raises `UnknownTestError`. A test executes **only** when `RUN` is encountered.
- **Pass / Fail Rule**: A test execution results in `PASS` if all executed `EXPECT` statements in the test evaluate to `TRUE`; otherwise `FAIL`.
- **Unsupported Features**: Logical `AND` and `OR` operators, user-defined types beyond `NUMBER`/`STRING`/`BOOLEAN`, and extra loop/control constructs outside this specification are intentionally excluded.

#### Semantic Placement Restrictions (Enforced by Parser)

The shared EBNF keeps `domain_statement` inside `statement` so the grammar remains concise and consistent. The `Parser` (`QUTest/src/parser.py`) enforces these structural placement rules during parsing (raising `ParserError` on violations):

- **`TEST` placement:** `TEST` declarations are allowed **only** at the top-level program scope (`Program.declarations`, outside any block).
- **No nested `TEST`:** Nested `TEST` declarations (inside another `TEST` block, inside a `FUNCTION` body, or inside `IF`/`ELSE`/`WHILE`/`REPEAT` blocks) are invalid.
- **`INPUT` and `EXPECT` placement:** `INPUT` and `EXPECT` statements are allowed **only** inside a `TEST` block (including control-flow blocks nested inside that `TEST` block; never at top-level program scope, inside a `FUNCTION` body, or inside top-level control-flow blocks).
- **`RUN` placement:** `RUN` statements are allowed **only** at the top-level program scope (`Program.declarations`, outside any block).
- **No `RUN` inside `TEST`:** Placing `RUN` inside a `TEST` block (as well as inside a `FUNCTION` body or any nested control-flow block) is invalid.

### 1.5 Variable Scope Rules

- **Global Program Scope:** Top-level `LET` declarations belong to the global program scope and are visible across top-level execution, functions, and tests.
- **Function Scope:** Function parameters and `LET` declarations inside a `FUNCTION` body belong to that function call's local scope.
- **Test-Local `INPUT` Bindings:** `INPUT` bindings belong strictly to the executing `TEST` instance.
- **Independent Test Execution Scope:** Each `RUN` execution creates a fresh, independent local scope for that test execution (containing its `INPUT` bindings and any `LET` declarations inside the `TEST` block).
- **No Cross-Test Leakage:** Test-local variables and `INPUT` bindings must not leak into other test executions or persist across separate `RUN` invocations.

---

## 2. Complete EBNF Grammar

```ebnf
program ::= declaration*

declaration ::= function_decl | statement

function_decl ::= "FUNCTION" IDENTIFIER
                  "(" parameters? ")"
                  block

parameters ::= parameter ("," parameter)*

parameter ::= IDENTIFIER (":" type)?

type ::= "NUMBER" | "STRING" | "BOOLEAN"

block ::= "{"
          statement*
          "}"

statement ::= variable_decl
            | assignment
            | if_statement
            | while_statement
            | repeat_statement
            | print_statement
            | return_statement
            | expression_statement
            | domain_statement

variable_decl ::= "LET" IDENTIFIER
                  (":" type)?
                  "=" expression
                  ";"

assignment ::= "SET" IDENTIFIER
               "=" expression
               ";"

if_statement ::= "IF" "(" expression ")"
                 block
                 ("ELSE" block)?

while_statement ::= "WHILE" "(" expression ")"
                    block

repeat_statement ::= "REPEAT" "(" expression ")"
                     block

print_statement ::= "PRINT" "(" expression ")" ";"

return_statement ::= "RETURN" expression? ";"

expression_statement ::= function_call ";"

domain_statement ::= test_decl
                   | input_decl
                   | expect_stmt
                   | run_stmt

test_decl ::= "TEST" STRING_LITERAL block

input_decl ::= "INPUT" IDENTIFIER "=" expression ";"

expect_stmt ::= "EXPECT" expression ";"

run_stmt ::= "RUN" STRING_LITERAL ";"

expression ::= equality

equality ::= comparison (("==" | "!=") comparison)?

comparison ::= additive (("<" | ">" | "<=" | ">=") additive)?

additive ::= multiplicative (("+" | "-") multiplicative)*

multiplicative ::= unary (("*" | "/") unary)*

unary ::= ("+" | "-") unary
        | primary

primary ::= function_call
          | NUMBER_LITERAL
          | STRING_LITERAL
          | BOOLEAN_LITERAL
          | IDENTIFIER
          | "(" expression ")"

function_call ::= IDENTIFIER
                  "(" arguments? ")"

arguments ::= expression ("," expression)*
```

### Grammar Notes

- **Non-chainable relational operators:** Both `equality` (`==`, `!=`) and `comparison` (`<`, `>`, `<=`, `>=`) allow at most one operator application (`?` rather than `*`), making expressions such as `a < b < c` or `a == b == c` syntactically invalid.
- **No logical `AND` / `OR`:** Boolean combination operators (`AND`, `OR`, `&&`, `||`, `!`) are not part of the grammar.
- **Semantic placement rules:** Placement restrictions (`TEST` and `RUN` only at top-level program scope; no nested `TEST` or `RUN` inside `TEST`; `INPUT` and `EXPECT` only inside `TEST` blocks) are contextual rules enforced directly by the `Parser` (`src/parser.py`) rather than separate grammar productions for `block`.
- **Boolean literal mapping:** In the lexical layer (`src/tokens.py`), `BOOLEAN_LITERAL` corresponds to `TokenType.TRUE | TokenType.FALSE`.

---

## 3. Operator Precedence and Associativity

Parentheses `( ... )` have the highest grouping priority and override normal operator precedence.

| Precedence | Operators | Associativity | Grammar Rule |
|---|---|---|---|
| Highest | Unary `+`, `-` | Right-to-left | `unary` |
| 2 | `*`, `/` | Left-to-right | `multiplicative` |
| 3 | `+`, `-` | Left-to-right | `additive` |
| 4 | `<`, `>`, `<=`, `>=` | Non-associative | `comparison` |
| Lowest | `==`, `!=` | Non-associative | `equality` |

### Precedence Verification Example: `1 + 2 * 3 == 7`

Expected AST structure:

```text
BinaryExpr(operator="==")
├── BinaryExpr(operator="+")
│   ├── Literal(value=1)
│   └── BinaryExpr(operator="*")
│       ├── Literal(value=2)
│       └── Literal(value=3)
└── Literal(value=7)
```

**Why multiplication is evaluated before addition:** In the grammar, `additive` calls `multiplicative`, which sits at precedence level 2 compared to `+` and `-` at precedence level 3. Therefore `2 * 3` is grouped first as the right operand of `1 + ...`, and the resulting sum `1 + (2 * 3)` becomes the left operand of `==` (lowest precedence).

---

## 4. Token and Keyword Specification

The specification below is derived directly from `QUTest/src/tokens.py` (`TokenType`, `KEYWORDS`, `SINGLE_CHAR_TOKENS`, `Token`) and `QUTest/src/lexer.py` (`Lexer`, `TWO_CHAR_OPERATORS`, `STRING_ESCAPES`).

### 4.1 Complete Token Table

| Token Type (`TokenType`) | Lexeme / Example | Category | `Token.value` | Description |
|---|---|---|---|---|
| `FUNCTION` | `FUNCTION` | Keyword | `"FUNCTION"` | Begins a function declaration |
| `LET` | `LET` | Keyword | `"LET"` | Begins a variable declaration |
| `SET` | `SET` | Keyword | `"SET"` | Begins a variable assignment |
| `IF` | `IF` | Keyword | `"IF"` | Begins a conditional branch |
| `ELSE` | `ELSE` | Keyword | `"ELSE"` | Begins the alternative branch of an `IF` statement |
| `WHILE` | `WHILE` | Keyword | `"WHILE"` | Begins a condition-controlled loop |
| `REPEAT` | `REPEAT` | Keyword | `"REPEAT"` | Begins a count-controlled loop |
| `PRINT` | `PRINT` | Keyword | `"PRINT"` | Outputs an expression value |
| `RETURN` | `RETURN` | Keyword | `"RETURN"` | Returns from a function |
| `NUMBER` | `NUMBER` | Type Keyword | `"NUMBER"` | Numeric type annotation |
| `STRING` | `STRING` | Type Keyword | `"STRING"` | String type annotation |
| `BOOLEAN` | `BOOLEAN` | Type Keyword | `"BOOLEAN"` | Boolean type annotation |
| `TRUE` | `TRUE` | Boolean Literal | `"TRUE"` | Boolean true literal (`BOOLEAN_LITERAL`) |
| `FALSE` | `FALSE` | Boolean Literal | `"FALSE"` | Boolean false literal (`BOOLEAN_LITERAL`) |
| `TEST` | `TEST` | Domain Keyword | `"TEST"` | Begins a QUTest test case definition |
| `INPUT` | `INPUT` | Domain Keyword | `"INPUT"` | Declares a test-local input inside `TEST` |
| `EXPECT` | `EXPECT` | Domain Keyword | `"EXPECT"` | Asserts a boolean condition inside `TEST` |
| `RUN` | `RUN` | Domain Keyword | `"RUN"` | Executes a defined test case by name |
| `IDENTIFIER` | `count`, `let_var`, `Function` | Identifier | `str` lexeme | User-defined symbol (`[A-Za-z_][A-Za-z0-9_]*`) |
| `NUMBER_LITERAL` | `0`, `42`, `3.14` | Numeric Literal | `int` or `float` | Unsigned integer or decimal numeric literal |
| `STRING_LITERAL` | `"Ali"`, `"a\nb"` | String Literal | `str` (unescaped) | Double-quoted string content without outer quotes |
| `PLUS` | `+` | Arithmetic Operator | `"+"` | Binary addition or unary plus |
| `MINUS` | `-` | Arithmetic Operator | `"-"` | Binary subtraction or unary minus |
| `MULTIPLY` | `*` | Arithmetic Operator | `"*"` | Multiplication |
| `DIVIDE` | `/` | Arithmetic Operator | `"/"` | Division |
| `EQUAL` | `=` | Assignment Operator | `"="` | Assignment / initialization delimiter |
| `EQUAL_EQUAL` | `==` | Comparison Operator | `"=="` | Equality comparison |
| `NOT_EQUAL` | `!=` | Comparison Operator | `"!="` | Inequality comparison |
| `LESS` | `<` | Comparison Operator | `"<"` | Less-than comparison |
| `GREATER` | `>` | Comparison Operator | `">"` | Greater-than comparison |
| `LESS_EQUAL` | `<=` | Comparison Operator | `"<="` | Less-than-or-equal comparison |
| `GREATER_EQUAL` | `>=` | Comparison Operator | `">="` | Greater-than-or-equal comparison |
| `LPAREN` | `(` | Punctuation | `"("` | Left parenthesis |
| `RPAREN` | `)` | Punctuation | `")"` | Right parenthesis |
| `LBRACE` | `{` | Punctuation | `"{"` | Left curly brace (opens `block`) |
| `RBRACE` | `}` | Punctuation | `"}"` | Right curly brace (closes `block`) |
| `COLON` | `:` | Punctuation | `":"` | Separates identifier and optional `type` |
| `COMMA` | `,` | Punctuation | `","` | Separates parameters or call arguments |
| `SEMICOLON` | `;` | Punctuation | `";"` | Terminates statements |
| `EOF` | *(end of input)* | End of File | `None` | Marks the end of the token stream |

### 4.2 Lexical Rules and Position Tracking Observed in `src/lexer.py`

- **Exact 1-based span coordinates:** Every `Token` stores inclusive start coordinates (`line`, `column`) and exclusive end coordinates (`end_line`, `end_column`), all 1-based. For example, a single-line 3-character token starting at `(1, 1)` ends at `(1, 4)`. `EOF` carries a zero-width span where `end_line == line` and `end_column == column`.
- **Raw source span preservation:** `end_line` and `end_column` always reflect the exact raw source characters consumed—including surrounding quotes and escape backslashes in `STRING_LITERAL` tokens and trailing zeros in normalized `NUMBER_LITERAL` tokens (e.g., `1.50` has `value=1.5` and `column=1, end_column=5`).
- **Case sensitivity:** Keywords in `KEYWORDS` are strictly uppercase. Lowercase or mixed-case words such as `function`, `Function`, or `trueValue` lex as `TokenType.IDENTIFIER`.
- **Whitespace:** Spaces (`' '`), tabs (`'\t'`), carriage returns (`'\r'`), and newlines (`'\n'`) are skipped between tokens. Every character advances column tracking by 1 (`'\n'` resets column to 1 and increments `line`).
- **Numbers:** Integers (`[0-9]+`) convert to Python `int`; decimals (`[0-9]+ "." [0-9]+`) convert to Python `float`. Leading dots (`.5`), trailing dots (`12.`), multiple dots (`12.34.56`), and numbers immediately followed by identifier characters (`12abc`) raise `LexerError`.
- **Strings:** Must start and end with `"` on the same line (raw `\n` or `\r` raises `LexerError`). Single quotes (`'...'`) are rejected with `LexerError`. Supported escape sequences (`STRING_ESCAPES`) are `\"`, `\\`, `\n`, `\t`, and `\r`.
- **Operators:** Standalone `!` raises `LexerError` because `!` is only valid as `!=`.

### 4.3 Documented Token / Lexer Observations and Discrepancies

The existing Lexer and Token definitions remain aligned with the grammar, with the following behaviors documented for the Parser:

1. **`BOOLEAN_LITERAL` EBNF terminal vs. `TokenType.TRUE` / `TokenType.FALSE`:**
   The EBNF writes `BOOLEAN_LITERAL` in `primary`, whereas `src/tokens.py` represents boolean literals as two distinct token types: `TokenType.TRUE` and `TokenType.FALSE`. Moreover, `Lexer._read_identifier_or_keyword` stores `Token.value` as the string `"TRUE"` or `"FALSE"` rather than a Python `bool`. The Lexer does not need to change; the Parser must accept either `TokenType.TRUE` or `TokenType.FALSE` for `BOOLEAN_LITERAL` and construct `Literal(value=True/False, span=...)`.
2. **No comment syntax:**
   `Lexer` has no comment rule. `#` raises `LexerError` (verified in `tests/test_lexer.py`), and `//` is tokenized as two `DIVIDE` tokens. QUTest programs and examples must therefore not contain comments.
3. **Unrecognized string escape sequences:**
   If a string contains an escape sequence not in `STRING_ESCAPES` (e.g., `\x`), `Lexer._read_string` retains the backslash and character (`"\\x"`) instead of raising `LexerError`.
4. **Prior documentation file:**
   `docs/Grammers.md` is the Persian design overview aligned with this document. This `docs/language_contract.md` file is the detailed, authoritative technical contract.

---

## 5. AST Architecture

Implemented in `QUTest/src/ast_nodes.py` using Python standard-library `@dataclass` classes.

### 5.1 Design Principles

- **Source location preservation:** Every AST node inherits `span: SourceSpan` from `ASTNode`, where `SourcePosition` uses 1-based `line` and `column`, `SourceSpan.start` is inclusive, and `SourceSpan.end` is exclusive. Parsers construct exact `SourceSpan` instances directly from `Token(line, column, end_line, end_column)`.
- **Precise base hierarchy:**
  - `ASTNode` -> `Declaration` -> `Statement`
  - `ASTNode` -> `Expression`
- **Safe defaults:** Optional list fields (`Program.declarations`, `Block.statements`, `FunctionCall.arguments`) use `dataclasses.field(default_factory=list)`.
- **Strict decoupling:** AST nodes contain pure syntax data only—no evaluation/execution methods, no interpreter state, no dependency on `tokens.py`, `lexer.py`, `parser.py`, or interpreter modules, and no visitor boilerplate.
- **Python `bool` vs `int` note:** Because `bool` subclasses `int` in Python, AST consumers checking `Literal.value` must check `isinstance(node.value, bool)` before `isinstance(node.value, (int, float))`.

### 5.2 AST Node Inventory

#### Source Location & Abstract Base Classes

| Class | Base Class | Fields | Notes |
|---|---|---|---|
| `SourcePosition` | `object` | `line: int`, `column: int` | 1-based source position |
| `SourceSpan` | `object` | `start: SourcePosition`, `end: SourcePosition` | Inclusive `start`, exclusive `end` |
| `ASTNode` | `object` | `span: SourceSpan` | Common base of all AST nodes |
| `Declaration` | `ASTNode` | *(inherits `span`)* | Top-level program items (`FunctionDecl` or `Statement`) |
| `Statement` | `Declaration` | *(inherits `span`)* | Executable statements allowed inside blocks and top-level |
| `Expression` | `ASTNode` | *(inherits `span`)* | Value-producing expressions |

#### Program Structure

| Class | Base Class | Fields | EBNF Construct |
|---|---|---|---|
| `Program` | `ASTNode` | `declarations: list[Declaration] = []` | `program` |
| `FunctionDecl` | `Declaration` | `name: str`, `parameters: list[Parameter]`, `body: Block` | `function_decl` |
| `Parameter` | `ASTNode` | `name: str`, `type_annotation: ValueType \| None = None` | `parameter` |
| `Block` | `ASTNode` | `statements: list[Statement] = []` | `block` |

#### Standard Statements

| Class | Base Class | Fields | EBNF Construct |
|---|---|---|---|
| `VariableDecl` | `Statement` | `name: str`, `value: Expression`, `type_annotation: ValueType \| None = None` | `variable_decl` |
| `Assignment` | `Statement` | `name: str`, `value: Expression` | `assignment` |
| `IfStmt` | `Statement` | `condition: Expression`, `then_block: Block`, `else_block: Block \| None = None` | `if_statement` |
| `WhileStmt` | `Statement` | `condition: Expression`, `body: Block` | `while_statement` |
| `RepeatStmt` | `Statement` | `count: Expression`, `body: Block` | `repeat_statement` |
| `PrintStmt` | `Statement` | `expression: Expression` | `print_statement` |
| `ReturnStmt` | `Statement` | `value: Expression \| None = None` | `return_statement` |
| `ExpressionStmt` | `Statement` | `expression: FunctionCall` | `expression_statement` |

#### QUTest Domain-Specific Statements

| Class | Base Class | Fields | EBNF Construct |
|---|---|---|---|
| `TestDecl` | `Statement` | `name: str`, `body: Block` | `test_decl` |
| `InputDecl` | `Statement` | `name: str`, `value: Expression` | `input_decl` |
| `ExpectStmt` | `Statement` | `condition: Expression` | `expect_stmt` |
| `RunStmt` | `Statement` | `test_name: str` | `run_stmt` |

#### Expressions

| Class | Base Class | Fields | EBNF Construct |
|---|---|---|---|
| `BinaryExpr` | `Expression` | `left: Expression`, `operator: BinaryOperator`, `right: Expression` | `equality`, `comparison`, `additive`, `multiplicative` |
| `UnaryExpr` | `Expression` | `operator: UnaryOperator`, `operand: Expression` | `unary` |
| `Literal` | `Expression` | `value: LiteralValue` (`int \| float \| str \| bool`) | `NUMBER_LITERAL`, `STRING_LITERAL`, `BOOLEAN_LITERAL` |
| `Identifier` | `Expression` | `name: str` | `IDENTIFIER` (in `primary`) |
| `FunctionCall` | `Expression` | `callee: str`, `arguments: list[Expression] = []` | `function_call` |

---

## 6. Parser API Contract

Implemented in `QUTest/src/parser.py`. The recursive-descent `Parser` consumes a token stream produced by `Lexer.tokenize()`, enforces grammar and contextual placement rules, and returns AST nodes defined in `QUTest/src/ast_nodes.py`.

### 6.1 Public Interface

```python
class ParserError(Exception):
    message: str
    line: int
    column: int
    position: SourcePosition
    token: Token | None

    def __init__(
        self,
        message: str,
        line: int,
        column: int,
        token: Token | None = None,
    ) -> None:
        ...


class Parser:
    def __init__(self, tokens: list[Token]) -> None:
        ...

    def parse(self) -> Program:
        ...

    def parse_declaration(self) -> Declaration:  # subclass of ASTNode
        ...

    def parse_statement(self) -> Statement:      # subclass of ASTNode
        ...

    def parse_block(self) -> Block:
        ...

    def parse_expression(self) -> Expression:    # subclass of ASTNode
        ...
```

*(Note: `Declaration`, `Statement`, and `Expression` inherit from `ASTNode`, satisfying the `ASTNode` return contract with stronger static typing.)*

### 6.2 Method Specifications

| Method | Input / Precondition | Output | Responsibility |
|---|---|---|---|
| `__init__(self, tokens: list[Token])` | `list[Token]` (typically from `Lexer.tokenize()`, ending with `TokenType.EOF`) | `None` | Initializes token stream, cursor index (`0`), and contextual placement tracking (`_block_depth`, `_in_test`); safely synthesizes `EOF` via `_eof_fallback()` if an empty or non-EOF-terminated list is passed |
| `parse(self) -> Program` | Positioned at start of token list | `Program` | Parses zero or more declarations via `parse_declaration()` until `TokenType.EOF`; spans from the first declaration's start to the last declaration's exclusive end (or the `EOF` token span when empty) |
| `parse_declaration(self) -> Declaration` | Current token starts a declaration | `FunctionDecl` or `Statement` | Dispatches to `_parse_function_decl()` on `TokenType.FUNCTION`; otherwise delegates to `parse_statement()` |
| `parse_statement(self) -> Statement` | Current token starts a statement | `Statement` subclass | Dispatches on leading keyword (`LET`, `SET`, `IF`, `WHILE`, `REPEAT`, `PRINT`, `RETURN`, `TEST`, `INPUT`, `EXPECT`, `RUN`) or `IDENTIFIER` (`ExpressionStmt`); rejects `FUNCTION` inside blocks and raises `ParserError` on invalid tokens or placement violations (`TEST`/`RUN` top-level only; `INPUT`/`EXPECT` inside `TEST` only) |
| `parse_block(self) -> Block` | Current token is `TokenType.LBRACE` | `Block` | Increments `_block_depth` (restored via `try ... finally`), consumes `{`, parses zero or more statements via `parse_statement()` until `}`, and consumes `}`; spans from `{` start to `}` exclusive end (`Token.end_line`, `Token.end_column`) |
| `parse_expression(self) -> Expression` | Current token starts an expression | `Expression` subclass | Entry point for expressions; delegates to `_parse_equality()` |

### 6.3 Internal Parsing Methods and Span Behavior

- **Declarations, Statements & Helpers:**
  - `_parse_optional_type(self) -> ValueType | None` and `_parse_parameter(self) -> Parameter`: parse optional `: NUMBER | STRING | BOOLEAN` annotations and function parameters.
  - `_parse_function_decl(self) -> FunctionDecl`: parses `"FUNCTION" IDENTIFIER "(" parameters? ")" block`.
  - `_parse_variable_decl(self) -> VariableDecl`: parses `"LET" IDENTIFIER (":" type)? "=" expression ";"`.
  - `_parse_assignment(self) -> Assignment`: parses `"SET" IDENTIFIER "=" expression ";"`.
  - `_parse_if_stmt(self) -> IfStmt`: parses `"IF" "(" expression ")" block ("ELSE" block)?`.
  - `_parse_while_stmt(self) -> WhileStmt`: parses `"WHILE" "(" expression ")" block`.
  - `_parse_repeat_stmt(self) -> RepeatStmt`: parses `"REPEAT" "(" expression ")" block`.
  - `_parse_print_stmt(self) -> PrintStmt`: parses `"PRINT" "(" expression ")" ";"`.
  - `_parse_return_stmt(self) -> ReturnStmt`: parses `"RETURN" expression? ";"`.
  - `_parse_expression_stmt(self) -> ExpressionStmt`: parses `function_call ";"`.
  - `_parse_test_decl(self) -> TestDecl`: parses `"TEST" STRING_LITERAL block`; enforces top-level placement (`_block_depth == 0` and `not _in_test`) and enters `_in_test` context for the block body.
  - `_parse_input_decl(self) -> InputDecl`: parses `"INPUT" IDENTIFIER "=" expression ";"`; enforces `_in_test` placement.
  - `_parse_expect_stmt(self) -> ExpectStmt`: parses `"EXPECT" expression ";"`; enforces `_in_test` placement.
  - `_parse_run_stmt(self) -> RunStmt`: parses `"RUN" STRING_LITERAL ";"`; enforces top-level placement (`_block_depth == 0` and `not _in_test`).
- **Expression Precedence Hierarchy (lowest to highest):**
  - `_parse_equality(self) -> Expression`: delegates to `_parse_non_associative_binary()` for `==` and `!=`.
  - `_parse_comparison(self) -> Expression`: delegates to `_parse_non_associative_binary()` for `<`, `>`, `<=`, `>=`. Both equality and comparison use a single `if` match plus a follow-up check that raises `ParserError` on chained operators (including direct `parse_expression()` calls such as `1 < 2 < 3` or `1 == 2 == 3`).
  - `_parse_additive(self) -> Expression`: delegates to `_parse_left_associative_binary()` (`while` loop) for `+` and `-`.
  - `_parse_multiplicative(self) -> Expression`: delegates to `_parse_left_associative_binary()` (`while` loop) for `*` and `/`.
  - `_parse_unary(self) -> Expression`: `("+" | "-") unary | primary` (recursive call for right-to-left associativity).
  - `_parse_primary(self) -> Expression`: handles `IDENTIFIER` lookahead for `(` (`_parse_function_call`) vs variable `Identifier`, `NUMBER_LITERAL`, `STRING_LITERAL`, `TRUE`/`FALSE` (`Literal(value=True/False)`), or parenthesized `"(" expression ")"` (updating the returned expression's `span` to span from `(` start to `)` exclusive end so composite parent expressions cover all tokens).
  - `_parse_function_call(self) -> FunctionCall`: parses `IDENTIFIER "(" arguments? ")"`.

### 6.4 CLI Integration, Semantic Analysis, Interpreter, and Verification

- **Package Layout:** `QUTest/src/__init__.py` defines `src` as a proper Python package. Internal modules use clean relative imports, and `src/main.py` supports both `python src/main.py` and `python -m src.main`.
- **Domain Models (`QUTest/src/domain.py`):** Defines immutable dataclasses `TestCase(name, body)` and `TestResult(name, passed, failures)` with a `status` property returning `"PASS"` or `"FAIL"`.
- **Semantic Analyzer (`QUTest/src/semantic.py`):** Builds `SymbolTable`, validates scopes, declarations, reassignments, types, function calls (including forward calls via iterative return-type propagation), conservative return-path consistency, test name uniqueness (`DuplicateTestError`), and prior test definitions for `RUN` (`UnknownTestError`). `DuplicateTestError` and `UnknownTestError` inherit from `SemanticError` and carry 1-based `line` and `column` coordinates.
- **Interpreter (`QUTest/src/interpreter.py`):** A genuine tree-walking interpreter (no `eval` or `exec`) using `ChainMap` for lexical scopes and fresh per-`RUN` test isolation. It manages `TestCase` registration (`self.tests`), `EXPECT` evaluation (raising `InterpreterError` with exact source position if a dynamically typed expression yields a non-boolean value), and `TestResult` recording (`self.results`). `Interpreter.execute(program)` returns `list[tuple[str, bool]]`.
- **CLI Frontend (`QUTest/src/main.py`):**
  - Default / `<file>`: tokenizes and parses a file (defaulting to `examples/lexer_test.mini`), prints tokens and AST via `format_ast`, and runs the unit test suite when invoked with no arguments.
  - `--check [file]`: runs lexing, parsing, and semantic analysis without executing (`Semantic analysis passed`, exit code `0` on success or `2` on error).
  - `--run [file]`: executes the program with `Interpreter`, prints `PASS: <name>` or `FAIL: <name>` (listing each failed `EXPECT` with its `line` and `column`), and exits with `0` (all passed), `1` (any test failed), or `2` (input/lex/parse/semantic/runtime error).
  - `--tests-only`: discovers and runs the full `unittest` suite in `tests/`.
- **Test & Example Suites:** `tests/` contains `test_lexer.py`, `test_parser.py`, `test_semantic.py`, `test_interpreter.py`, `test_domain.py`, and `test_integration.py` (44 tests total). `examples/` contains `Program/student_scores.qut`, `Program/order_and_recursion.qut`, six diagnostic error files in `Errors/`, and the baseline fixtures (`example_1.qut`, `example_2.qut`, `lexer_test.mini`, `pass.mini`, `fail.mini`).

---

## 7. Complete Example Programs and Expected ASTs

### 7.1 Example 1 (`examples/example_1.qut`)

Demonstrates: `FUNCTION` with typed parameters, `RETURN`, arithmetic operator precedence (`*`, `/`, `+`, `-`), `TEST`, `INPUT`, `EXPECT`, and `RUN`.

#### Source Code

```text
FUNCTION computeTotal(price: NUMBER, quantity: NUMBER) {
    RETURN price * quantity + 5 - 4 / 2;
}

TEST "Total Price Calculation" {
    INPUT unitPrice = 10;
    INPUT count = 3;
    EXPECT computeTotal(unitPrice, count) == 33;
}

RUN "Total Price Calculation";
```

#### Expected AST Structure

*(Every node also carries `span: SourceSpan` tracking its inclusive start and exclusive end positions.)*

```text
Program
└── declarations:
    ├── FunctionDecl(name="computeTotal")
    │   ├── parameters:
    │   │   ├── Parameter(name="price", type_annotation="NUMBER")
    │   │   └── Parameter(name="quantity", type_annotation="NUMBER")
    │   └── body: Block
    │       └── statements:
    │           └── ReturnStmt
    │               └── value: BinaryExpr(operator="-")
    │                   ├── left: BinaryExpr(operator="+")
    │                   │   ├── left: BinaryExpr(operator="*")
    │                   │   │   ├── left: Identifier(name="price")
    │                   │   │   └── right: Identifier(name="quantity")
    │                   │   └── right: Literal(value=5)
    │                   └── right: BinaryExpr(operator="/")
    │                       ├── left: Literal(value=4)
    │                       └── right: Literal(value=2)
    ├── TestDecl(name="Total Price Calculation")
    │   └── body: Block
    │       └── statements:
    │           ├── InputDecl(name="unitPrice")
    │           │   └── value: Literal(value=10)
    │           ├── InputDecl(name="count")
    │           │   └── value: Literal(value=3)
    │           └── ExpectStmt
    │               └── condition: BinaryExpr(operator="==")
    │                   ├── left: FunctionCall(callee="computeTotal")
    │                   │   └── arguments:
    │                   │       ├── Identifier(name="unitPrice")
    │                   │       └── Identifier(name="count")
    │                   └── right: Literal(value=33)
    └── RunStmt(test_name="Total Price Calculation")
```

---

### 7.2 Example 2 (`examples/example_2.qut`)

Demonstrates: `LET` (typed and untyped), `SET`, `IF`/`ELSE`, `WHILE`, `PRINT`, standalone and expression-level `FunctionCall`, and multiple `TEST`/`RUN` cases.

#### Source Code

```text
FUNCTION sumUpTo(limit: NUMBER) {
    LET total: NUMBER = 0;
    LET current = 1;
    WHILE (current <= limit) {
        SET total = total + current;
        SET current = current + 1;
    }
    RETURN total;
}

FUNCTION reportStatus(passed: BOOLEAN) {
    IF (passed) {
        PRINT("OK");
    } ELSE {
        PRINT("FAIL");
    }
}

LET target: NUMBER = 4;
LET expectedSum: NUMBER = 10;

TEST "Sum Up To Four" {
    INPUT n = target;
    LET actual: NUMBER = sumUpTo(n);
    IF (actual == expectedSum) {
        reportStatus(TRUE);
    } ELSE {
        reportStatus(FALSE);
    }
    EXPECT actual == expectedSum;
}

TEST "Zero Limit Edge Case" {
    INPUT n = 0;
    EXPECT sumUpTo(n) == 0;
}

RUN "Sum Up To Four";
RUN "Zero Limit Edge Case";
```

#### Expected AST Structure

```text
Program
└── declarations:
    ├── FunctionDecl(name="sumUpTo")
    │   ├── parameters:
    │   │   └── Parameter(name="limit", type_annotation="NUMBER")
    │   └── body: Block
    │       └── statements:
    │           ├── VariableDecl(name="total", type_annotation="NUMBER")
    │           │   └── value: Literal(value=0)
    │           ├── VariableDecl(name="current", type_annotation=None)
    │           │   └── value: Literal(value=1)
    │           ├── WhileStmt
    │           │   ├── condition: BinaryExpr(operator="<=")
    │           │   │   ├── left: Identifier(name="current")
    │           │   │   └── right: Identifier(name="limit")
    │           │   └── body: Block
    │           │       └── statements:
    │           │           ├── Assignment(name="total")
    │           │           │   └── value: BinaryExpr(operator="+")
    │           │           │       ├── left: Identifier(name="total")
    │           │           │       └── right: Identifier(name="current")
    │           │           └── Assignment(name="current")
    │           │               └── value: BinaryExpr(operator="+")
    │           │                   ├── left: Identifier(name="current")
    │           │                   └── right: Literal(value=1)
    │           └── ReturnStmt
    │               └── value: Identifier(name="total")
    ├── FunctionDecl(name="reportStatus")
    │   ├── parameters:
    │   │   └── Parameter(name="passed", type_annotation="BOOLEAN")
    │   └── body: Block
    │       └── statements:
    │           └── IfStmt
    │               ├── condition: Identifier(name="passed")
    │               ├── then_block: Block
    │               │   └── statements:
    │               │       └── PrintStmt
    │               │           └── expression: Literal(value="OK")
    │               └── else_block: Block
    │                   └── statements:
    │                       └── PrintStmt
    │                           └── expression: Literal(value="FAIL")
    ├── VariableDecl(name="target", type_annotation="NUMBER")
    │   └── value: Literal(value=4)
    ├── VariableDecl(name="expectedSum", type_annotation="NUMBER")
    │   └── value: Literal(value=10)
    ├── TestDecl(name="Sum Up To Four")
    │   └── body: Block
    │       └── statements:
    │           ├── InputDecl(name="n")
    │           │   └── value: Identifier(name="target")
    │           ├── VariableDecl(name="actual", type_annotation="NUMBER")
    │           │   └── value: FunctionCall(callee="sumUpTo")
    │           │       └── arguments:
    │           │           └── Identifier(name="n")
    │           ├── IfStmt
    │           │   ├── condition: BinaryExpr(operator="==")
    │           │   │   ├── left: Identifier(name="actual")
    │           │   │   └── right: Identifier(name="expectedSum")
    │           │   ├── then_block: Block
    │           │   │   └── statements:
    │           │   │       └── ExpressionStmt
    │           │   │           └── expression: FunctionCall(callee="reportStatus")
    │           │   │               └── arguments:
    │           │   │                   └── Literal(value=True)
    │           │   └── else_block: Block
    │           │       └── statements:
    │           │           └── ExpressionStmt
    │           │               └── expression: FunctionCall(callee="reportStatus")
    │           │                   └── arguments:
    │           │                       └── Literal(value=False)
    │           └── ExpectStmt
    │               └── condition: BinaryExpr(operator="==")
    │                   ├── left: Identifier(name="actual")
    │                   └── right: Identifier(name="expectedSum")
    ├── TestDecl(name="Zero Limit Edge Case")
    │   └── body: Block
    │       └── statements:
    │           ├── InputDecl(name="n")
    │           │   └── value: Literal(value=0)
    │           └── ExpectStmt
    │               └── condition: BinaryExpr(operator="==")
    │                   ├── left: FunctionCall(callee="sumUpTo")
    │                   │   └── arguments:
    │                   │       └── Identifier(name="n")
    │                   └── right: Literal(value=0)
    ├── RunStmt(test_name="Sum Up To Four")
    └── RunStmt(test_name="Zero Limit Edge Case")
```
