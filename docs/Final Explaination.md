# گزارش فنی و راهنمای جامع کدهای پروژه QUTest

- **نام زبان:** QUTest (موضوع شماره ۸: Software Testing DSL)
- **درس:** طراحی زبان‌های برنامه‌نویسی
- **زبان پیاده‌سازی:** Python 3.10+ (آزمایش‌شده روی Python 3.12، بدون وابستگی خارجی)
- **نوع مفسر:** Tree-Walking Interpreter واقعی (بدون استفاده از `eval` یا `exec`)
- **رابط اجرا:** خط فرمان (CLI)

> این سند توضیح کامل تمام فایل‌های کد پروژه (`src/` و `tests/`)، نحوهٔ اجرا، کدهای خروج، خروجی واقعی برنامه‌های نمونه و خطاها، تصمیم‌های طراحی، نکات ظریف پیاده‌سازی و راهنمای گسترش زبان را پوشش می‌دهد.
> برای اسناد مرجع طراحی زبان می‌توانید به [Grammers.md](Grammers.md)، [language_contract.md](language_contract.md) و [../README.md](../README.md) مراجعه کنید.

---

## فهرست مطالب

1. [معرفی، الزامات پروژه و تقسیم کار](#۱-معرفی-الزامات-پروژه-و-تقسیم-کار)
2. [معماری کلی و ساختار پوشه‌ها](#۲-معماری-کلی-و-ساختار-پوشه‌ها)
3. [شرح کامل فایل‌های کد منبع (`src/`)](#۳-شرح-کامل-فایل‌های-کد-منبع-src)
   - [۳.۱. `src/__init__.py`](#۳۱-src__init__py)
   - [۳.۲. `src/tokens.py`](#۳۲-srctokenspy)
   - [۳.۳. `src/lexer.py`](#۳۳-srclexerpy)
   - [۳.۴. `src/ast_nodes.py`](#۳۴-srcast_nodespy)
   - [۳.۵. `src/parser.py`](#۳۵-srcparserpy)
   - [۳.۶. `src/domain.py`](#۳۶-srcdomainpy)
   - [۳.۷. `src/semantic.py`](#۳۷-srcsemanticpy)
   - [۳.۸. `src/interpreter.py`](#۳۸-srcinterpreterpy)
   - [۳.۹. `src/main.py`](#۳۹-srcmainpy)
4. [شرح مجموعه تست‌های واحد (`tests/`)](#۴-شرح-مجموعه-تست‌های-واحد-tests)
5. [نحوه اجرا و کدهای خروج](#۵-نحوه-اجرا-و-کدهای-خروج)
6. [نمونه برنامه‌ها و خروجی‌های واقعی اجرا](#۶-نمونه-برنامه‌ها-و-خروجی‌های-واقعی-اجرا)
7. [تصمیم‌های طراحی و نکات ظریف / محدودیت‌های فعلی](#۷-تصمیم‌های-طراحی-و-نکات-ظریف--محدودیت‌های-فعلی)
8. [راهنمای گسترش و تغییرات متداول در کد](#۸-راهنمای-گسترش-و-تغییرات-متداول-در-کد)

---

## ۱. معرفی، الزامات پروژه و تقسیم کار

**QUTest** یک زبان دامنه‌محور (DSL) کوچک برای نوشتن منطق کمکی، تعریف سناریوهای تست نرم‌افزاری، مقداردهی ورودی‌های محلی تست، بررسی شرط‌های مورد انتظار و اجرای مستقل تست‌هاست.

### تطبیق با الزامات پروژه

| الزام | پیاده‌سازی در QUTest |
|---|---|
| گرامر پایه مشترک | `FUNCTION`، `LET`، `SET`، `IF/ELSE`، `WHILE`، `REPEAT`، `PRINT`، `RETURN`، فراخوانی تابع، انواع `NUMBER`/`STRING`/`BOOLEAN` و عملگرهای حسابی و مقایسه‌ای |
| حداقل ۴ دستور اختصاصی حوزه | `TEST`، `INPUT`، `EXPECT`، `RUN` |
| حداقل ۲ مفهوم/مدل اختصاصی | `TestCase` و `TestResult` در [`src/domain.py`](../src/domain.py) |
| حداقل ۲ خطای اختصاصی | `DuplicateTestError` و `UnknownTestError` در [`src/semantic.py`](../src/semantic.py) |
| مفسر واقعی بدون `eval`/`exec` | پیمایش مستقیم AST در [`src/interpreter.py`](../src/interpreter.py) با `OPERATORS` و `ChainMap` |
| حداقل ۲ برنامه معتبر | [`student_scores.qut`](../examples/Program/student_scores.qut)، [`order_and_recursion.qut`](../examples/Program/order_and_recursion.qut) و ۵ نمونهٔ دیگر |
| حداقل ۱ نمونه از هر نوع خطا | ۶ فایل خطا در [`examples/Errors/`](../examples/Errors/) (`lexical`، `syntax`، `semantic`، `runtime`، `duplicate_test`، `unknown_test`) |

### تقسیم کار اعضای گروه

| عضو گروه | بخش‌های اصلی |
|---|---|
| **mhmdjvad** | طراحی گرامر و قرارداد زبان (`docs/language_contract.md`)، `tokens.py`، `lexer.py`، `ast_nodes.py`، `parser.py`، `test_parser.py`، برنامه‌های نمونه و مستندات |
| **AliSalsali** | تحلیل‌گر معنایی (`semantic.py`)، مفسر tree-walking (`interpreter.py`)، `test_semantic.py`، `test_interpreter.py` و گزینه‌های `--check` و `--run` |
| **porya13** | مدل‌های دامنه (`domain.py`)، گزارش خط/ستون شکست `EXPECT` در CLI، `test_domain.py`، `test_integration.py` و نمونه‌های `pass.mini` و `fail.mini` |

### شفاف‌سازی استفاده از ابزارهای هوش مصنوعی

مطابق مستندات پروژه ([`README.md`](../README.md))، در پیاده‌سازی کدها از ابزارهای هوش مصنوعی (**Antigravity** و **Codex**) کمک گرفته شده است. طراحی معماری، ساختار پروژه، تصمیم‌گیری‌های فنی و طراحی کلی زبان بر عهدهٔ اعضای گروه بوده است.

---

## ۲. معماری کلی و ساختار پوشه‌ها

### پایپ‌لاین پردازش برنامه

```mermaid
flowchart TD
    A["QUTest Source File (.qut / .mini)"] --> B["Lexer (src/lexer.py, src/tokens.py)"]
    B --> C["Token Stream (ending with EOF)"]
    C --> D["Parser (src/parser.py)"]
    D --> E["AST (src/ast_nodes.py)"]
    E --> F["SemanticAnalyzer (src/semantic.py)"]
    F --> G["SymbolTable & Checked AST"]
    G --> H["Interpreter (src/interpreter.py)"]
    H --> I["TestCase / TestResult (src/domain.py)"]
    I --> J["CLI Output & Exit Code (src/main.py)"]
```

### ساختار پوشه‌های پروژه

```text
QUTest/
├── src/
│   ├── __init__.py          # تعریف پکیج Python برای importهای نسبی تمیز
│   ├── tokens.py            # تعریف TokenType، KEYWORDS، SINGLE_CHAR_TOKENS و Token
│   ├── lexer.py             # تحلیل‌گر واژگانی کاراکتربه‌کاراکتر و LexerError
│   ├── ast_nodes.py         # ۲۷ dataclass برای موقعیت‌ها و گره‌های خالص AST
│   ├── parser.py            # پارسر بازگشتی نزولی (Recursive Descent) و کنترل جایگاه DSL
│   ├── domain.py            # مدل‌های تغییرناپذیر TestCase و TestResult
│   ├── semantic.py          # تحلیل‌گر معنایی، بررسی نوع‌ها، Scope و خطاهای اختصاصی تست
│   ├── interpreter.py       # مفسر واقعی tree-walking با ChainMap و ایزوله‌سازی هر RUN
│   └── main.py              # رابط خط فرمان (CLI) برای نمایش توکن/AST، check، run و test
├── tests/
│   ├── test_lexer.py        # ۲ متد تست (۶ سناریوی معتبر + ۱۱ سناریوی نامعتبر)
│   ├── test_parser.py       # ۲۳ متد تست (۱۶ معتبر + ۷ خطا و کنترل جایگاه)
│   ├── test_semantic.py     # ۵ متد تست معنایی
│   ├── test_interpreter.py  # ۸ متد تست اجرای مفسر
│   ├── test_domain.py       # ۴ متد تست مدل‌های دامنه، ایزوله‌سازی و خطاها
│   └── test_integration.py  # ۲ متد تست یکپارچه‌سازی CLI
├── examples/
│   ├── Program/
│   │   ├── student_scores.qut
│   │   └── order_and_recursion.qut
│   ├── Errors/
│   │   ├── lexical_error.qut
│   │   ├── syntax_error.qut
│   │   ├── semantic_error.qut
│   │   ├── runtime_error.qut
│   │   ├── duplicate_test_error.qut
│   │   └── unknown_test_error.qut
│   ├── example_1.qut
│   ├── example_2.qut
│   ├── lexer_test.mini
│   ├── pass.mini
│   └── fail.mini
├── docs/
│   ├── Grammers.md
│   ├── language_contract.md
│   └── Final Explaination.md
└── README.md
```

---

## ۳. شرح کامل فایل‌های کد منبع (`src/`)

### ۳.۱. `src/__init__.py`

فایل خالی تعریف پکیج `src` است تا ماژول‌های داخل آن از importهای نسبی تمیز (مانند `from .tokens import Token, TokenType`) استفاده کنند و فایل `src/main.py` هم به‌شکل `python src/main.py` و هم به‌شکل `python -m src.main` قابل اجرا باشد.

---

### ۳.۲. `src/tokens.py`

این فایل فرهنگ لغت زبان QUTest را در ۱۲۰ خط تعریف می‌کند:

- **`TokenType(Enum)` (خطوط ۶ تا ۶۳):** شامل **۴۰ نوع توکن** در ۶ دسته:
  - کلمات کلیدی پایه (۹ مورد): `FUNCTION`، `LET`، `SET`، `IF`، `ELSE`، `WHILE`، `REPEAT`، `PRINT`، `RETURN`
  - انواع داده (۳ مورد): `NUMBER`، `STRING`، `BOOLEAN`
  - لیترال‌های بولی (۲ مورد): `TRUE`، `FALSE`
  - کلمات کلیدی اختصاصی QUTest (۴ مورد): `TEST`، `INPUT`، `EXPECT`، `RUN`
  - شناسه‌ها و لیترال‌ها (۳ مورد): `IDENTIFIER`، `NUMBER_LITERAL`، `STRING_LITERAL`
  - عملگرها (۱۱ مورد): `PLUS`، `MINUS`، `MULTIPLY`، `DIVIDE`، `EQUAL`، `EQUAL_EQUAL`، `NOT_EQUAL`، `LESS`، `GREATER`، `LESS_EQUAL`، `GREATER_EQUAL`
  - علائم و جداکننده‌ها (۷ مورد): `LPAREN`، `RPAREN`، `LBRACE`، `RBRACE`، `COLON`، `COMMA`، `SEMICOLON`
  - پایان فایل (۱ مورد): `EOF`
- **`KEYWORDS` (خطوط ۶۷ تا ۸۶):** دیکشنری **۱۸ کلمه کلیدی** که همگی تماماً با حروف بزرگ تعریف شده‌اند (بنابراین زبان نسبت به حروف بزرگ و کوچک حساس است: `FUNCTION` کلمه کلیدی و `function` شناسه است).
- **`SINGLE_CHAR_TOKENS` (خطوط ۸۹ تا ۱۰۱):** شامل **۱۱ نماد تک‌کاراکتری قطعی** (`+ - * / ( ) { } : , ;`). کاراکترهای `=`، `!`، `<` و `>` عمداً اینجا نیستند چون می‌توانند آغاز عملگرهای دوکاراکتری (`==`، `!=`، `<=`، `>=`) باشند.
- **`Token` (خطوط ۱۰۴ تا ۱۲۰):** یک `@dataclass(frozen=True)` (تغییرناپذیر) با فیلدهای:
  - `type: TokenType`
  - `value: Any` (برای اعداد `int`/`float`، برای رشته‌ها محتوای unescape شده بدون کوتیشن، برای `TRUE`/`FALSE` رشته `"TRUE"`/`"FALSE"`، برای `EOF` مقدار `None`)
  - `line`, `column`, `end_line`, `end_column`: مختصات **۱-مبنا**؛ موقعیت شروع **شامل (inclusive)** و پایان **ناشامل (exclusive)** است. مثلاً `LET` در ابتدای خط ۱ دارای `line=1, column=1, end_line=1, end_column=4` است و `EOF` بازه‌ای با عرض صفر دارد (`end_line == line` و `end_column == column`).

---

### ۳.۳. `src/lexer.py`

این فایل متن خام برنامه را کاراکتربه‌کاراکتر به لیست توکن‌ها تبدیل می‌کند (۲۸۵ خط):

#### ثابت‌ها و خطا
- **`TWO_CHAR_OPERATORS` (خطوط ۴ تا ۹):**
  ```python
  "=": (TokenType.EQUAL_EQUAL, TokenType.EQUAL),
  "!": (TokenType.NOT_EQUAL, None),      # None یعنی '!' به‌تنهایی غیرمجاز است
  "<": (TokenType.LESS_EQUAL, TokenType.LESS),
  ">": (TokenType.GREATER_EQUAL, TokenType.GREATER),
  ```
- **`STRING_ESCAPES` (خطوط ۱۱ تا ۱۷):** توالی‌های فرار پشتیبانی‌شده عبارت‌اند از `\"`، `\\`، `\n`، `\t` و `\r`.
- **`LexerError` (خطوط ۲۰ تا ۲۷):** استثنای اختصاصی تحلیل واژگانی با فیلدهای `message`، `line` و `column` و قالب پیام `Lexical Error at line {line}, column {column}: {message}`.
- **توابع کمکی ASCII (خطوط ۳۰ تا ۴۱):** `_is_digit` (`0..9`)، `_is_identifier_start` (`a..z`، `A..Z`، `_`) و `_is_identifier_part` (شروع شناسه یا رقم).

#### متدهای کلاس `Lexer`
- **`__init__` (خطوط ۴۷ تا ۵۲):** ذخیره `source`، `length`، `position=0`، `line=1`، `column=1`.
- **`_current_char` و `_peek(offset=1)` (خطوط ۵۴ تا ۶۳):** مشاهده کاراکتر فعلی یا بعدی بدون تغییر مکان‌نما (یا `None` در پایان متن).
- **`_advance` (خطوط ۶۵ تا ۷۵):** تنها محل حرکت مکان‌نما؛ با دیدن `\n` شماره خط را افزایش و ستون را `1` می‌کند، وگرنه ستون را `1` واحد افزایش می‌دهد.
- **`_skip_whitespace` (خطوط ۷۷ تا ۷۹):** کاراکترهای `" "`، `"\t"`، `"\r"` و `"\n"` را رد می‌کند. *(قاعده کامنت تعریف نشده است.)*
- **`_consume_invalid_number_tail` (خطوط ۸۱ تا ۸۸):** در صورت بروز خطا در یک لیترال عددی، دنباله نامعتبر (حروف/ارقام/نقطه) را یکجا مصرف می‌کند تا پیام خطای کامل بسازد.
- **`_read_identifier_or_keyword` (خطوط ۹۰ تا ۱۰۷):** کاراکترهای شناسه را می‌خواند و با `KEYWORDS.get(lexeme, TokenType.IDENTIFIER)` کلمه کلیدی را از شناسه تفکیک می‌کند.
- **`_read_number` (خطوط ۱۰۹ تا ۱۵۹):**
  - اعداد صحیح را به `int` و اعشاری (`digits.digits`) را به `float` تبدیل می‌کند.
  - حالت‌های نامعتبر شامل `.5`، نقطه تنهای `.`، `12.`، `12.34.56` و `12abc` همگی با `LexerError` رد می‌شوند.
  - بازه مکانی (`end_column`) بر اساس کاراکترهای خام ورودی حفظ می‌شود (مثلاً `1.50` مقدار `1.5` و طول بازه ۴ کاراکتر دارد).
- **`_read_string` (خطوط ۱۶۱ تا ۲۰۲):**
  - رشته باید با `"` آغاز و در **همان خط** بسته شود؛ برخورد با `None`، `\n` یا `\r` خطای `Unterminated string literal` می‌دهد (رشته‌های تک‌کوتیشن `'...'` نیز پشتیبانی نمی‌شوند).
  - اگر `\` دیده شود، کاراکتر بعدی در `STRING_ESCAPES` جایگزین می‌شود؛ در غیر این صورت (مانند `\x`) به‌صورت `"\\" + escaped` حفظ می‌شود و خطا صادر نمی‌شود.
- **`_read_operator_or_symbol` (خطوط ۲۰۴ تا ۲۴۹):**
  - ابتدا `SINGLE_CHAR_TOKENS` را چک می‌کند.
  - سپس `TWO_CHAR_OPERATORS` را با یک کاراکتر نگاه به جلو (`=`) بررسی می‌کند (بیشینه انطباق / maximal munch). اگر `single_type is None` باشد (یعنی `!` تنها)، `LexerError` صادر می‌کند.
  - هر کاراکتر ناشناخته دیگر (مثل `@`، `#`، `'`) خطای `Unexpected character` می‌دهد.
- **`next_token` (خطوط ۲۵۱ تا ۲۷۵):** به ترتیب فضای خالی را رد کرده، سپس `EOF` → شناسه/کلمه کلیدی → عدد/نقطه → رشته → عملگر/نماد را تشخیص می‌دهد.
- **`tokenize` (خطوط ۲۷۷ تا ۲۸۵):** در حلقه `next_token()` را صدا می‌زند و همیشه توکن `EOF` را به‌عنوان آخرین عنصر لیست برمی‌گرداند.

---

### ۳.۴. `src/ast_nodes.py`

این فایل ساختار **درخت نحوی انتزاعی (AST)** را صرفاً به‌صورت داده‌های خالص پایتون (۲۷ `@dataclass` در ۲۴۵ خط) تعریف می‌کند و هیچ وابستگی به سایر ماژول‌ها و هیچ متد اجرایی ندارد.

#### Type Aliasها (خطوط ۴ تا ۹)
- `ValueType = Literal["NUMBER", "STRING", "BOOLEAN"]`
- `BinaryOperator = Literal["+", "-", "*", "/", "==", "!=", "<", ">", "<=", ">="]`
- `UnaryOperator = Literal["+", "-"]`
- `LiteralValue = int | float | str | bool`

#### سلسله‌مراتب کلاس‌ها

```text
SourcePosition(line: int, column: int)
SourceSpan(start: SourcePosition, end: SourcePosition)

ASTNode(span: SourceSpan)
├── Program(declarations: list[Declaration] = [])
├── Parameter(name: str, type_annotation: ValueType | None = None)
├── Block(statements: list[Statement] = [])
├── Declaration
│   ├── FunctionDecl(name: str, parameters: list[Parameter], body: Block)
│   └── Statement
│       ├── VariableDecl(name: str, value: Expression, type_annotation: ValueType | None = None)
│       ├── Assignment(name: str, value: Expression)
│       ├── IfStmt(condition: Expression, then_block: Block, else_block: Block | None = None)
│       ├── WhileStmt(condition: Expression, body: Block)
│       ├── RepeatStmt(count: Expression, body: Block)
│       ├── PrintStmt(expression: Expression)
│       ├── ReturnStmt(value: Expression | None = None)
│       ├── ExpressionStmt(expression: FunctionCall)
│       ├── TestDecl(name: str, body: Block)
│       ├── InputDecl(name: str, value: Expression)
│       ├── ExpectStmt(condition: Expression)
│       └── RunStmt(test_name: str)
└── Expression
    ├── BinaryExpr(left: Expression, operator: BinaryOperator, right: Expression)
    ├── UnaryExpr(operator: UnaryOperator, operand: Expression)
    ├── Literal(value: LiteralValue)
    ├── Identifier(name: str)
    └── FunctionCall(callee: str, arguments: list[Expression] = [])
```

#### نکات کلیدی طراحی AST
- **جداسازی کامل:** به‌جای الگوی Visitor پرحجم، `SemanticAnalyzer` و `Interpreter` از بررسی `isinstance` استفاده می‌کنند که برای یک DSL کوچک خواناتر و ساده‌تر است.
- **چرا `Statement` زیرکلاس `Declaration` است؟** طبق EBNF (`declaration ::= function_decl | statement`)، در سطح بالای برنامه (`Program.declarations`) هم `FunctionDecl` و هم `Statement` مجازند، اما در `Block.statements` فقط `Statement` قرار می‌گیرد.
- **چرا `TestDecl` و `RunStmt` زیرکلاس `Statement` هستند؟** برای هماهنگی با گرامر پایه مشترک که `domain_statement` را درون `statement` قرار می‌دهد؛ محدودیت جایگاه آن‌ها در `Parser` اعمال می‌شود.
- **چرا `ExpressionStmt.expression` از نوع `FunctionCall` است؟** طبق EBNF (`expression_statement ::= function_call ";"`)، عبارات مستقل مانند `1 + 2;` دستور معتبر نیستند.
- **تفاوت `TestDecl` با `TestCase`:** `TestDecl` صرفاً گره نحوی (AST) تعریف تست است، ولی `TestCase` و `TestResult` مدل‌های زمان اجرا در `domain.py` هستند.
- **نکته پایتونی `VariableDecl` و `field(default_factory=list)`:** در `VariableDecl` فیلد `value` پیش از `type_annotation` آمده چون `type_annotation` مقدار پیش‌فرض `None` دارد. تمام فیلدهای لیستی از `default_factory=list` استفاده می‌کنند تا بین نمونه‌ها مشترک نشوند.
- **تله `bool` زیرکلاس `int`:** چون در پایتون `isinstance(True, int)` برابر `True` است، مصرف‌کنندگان `Literal.value` باید `bool` را پیش از `int`/`float` (یا با `type(value)` دقیق) بررسی کنند.

---

### ۳.۵. `src/parser.py`

این فایل یک پارسر **Recursive Descent** (بازگشتی نزولی) با حداکثر نگاه به جلو **LL(2)** است (۶۴۷ خط).

#### نگاشت‌ها، خطا و وضعیت داخلی
- **نگاشت‌ها (خطوط ۳۸ تا ۶۰):** `_TYPE_TOKENS`، `_UNARY_OPERATORS` و `_BINARY_OPERATORS`.
- **`ParserError` (خطوط ۶۳ تا ۷۸):** دارای `message`، `line`، `column`، `position: SourcePosition` و `token`. قالب پیام: `Syntax Error at line {line}, column {column}: {message}`.
- **`__init__` (خطوط ۸۴ تا ۱۰۲):**
  - کپی امن لیست توکن‌ها در `self.tokens` و شروع `self.pos = 0`.
  - دو متغیر زمینه‌ای برای کنترل جایگاه: `self._block_depth = 0` و `self._in_test = False`.
  - دیکشنری توزیع **`self._statement_parsers`** با ۱۲ ورودی (`LET`، `SET`، `IF`، `WHILE`، `REPEAT`، `PRINT`، `RETURN`، `TEST`، `INPUT`، `EXPECT`، `RUN`، `IDENTIFIER`) به‌جای یک زنجیره طولانی `if/elif`.

#### متدهای کمکی
- **حرکت روی توکن‌ها (خطوط ۱۰۶ تا ۱۶۹):** `_eof_fallback` (تولید ایمن `EOF` در صورت خالی بودن یا نبود `EOF` انتهایی)، `_current`، `_peek`، `_previous`، `_is_at_end`، `_advance`، `_check`، `_match`، `_format_token`، `_error` و `_expect`.
- **ساخت `SourceSpan` (خطوط ۱۷۳ تا ۱۹۵):** `_start_pos`، `_end_pos`، `_span_from_token`، `_span_from_tokens`، `_span_from_token_to_node` و `_span_from_nodes`.

#### API عمومی (خطوط ۱۹۹ تا ۲۵۴)
- `parse() -> Program`: تا رسیدن به `EOF` دستور/اعلان می‌خواند.
- `parse_declaration() -> Declaration`: در صورت دیدن `FUNCTION` آن را می‌خواند، وگرنه به `parse_statement()` می‌سپارد.
- `parse_statement() -> Statement`: از `_statement_parsers` متد مناسب را صدا می‌زند؛ در صورت دیدن `FUNCTION` درون بلوک پیام اختصاصی می‌دهد.
- `parse_block() -> Block`: `{` را مصرف کرده، `_block_depth` را در بلوک `try...finally` افزایش و سپس کاهش می‌دهد و تا `}` یا `EOF` دستور می‌خواند.
- `parse_expression() -> Expression`: نقطه ورود عبارات (ارجاع به `_parse_equality()`).

#### کنترل جایگاه دستورات (Contextual Placement Rules)

| دستور | متد | شرط مجاز بودن | توضیح |
|---|---|---|---|
| `FUNCTION` | `parse_declaration` / `parse_statement` | فقط سطح بالا | داخل هر بلوکی `ParserError` می‌دهد |
| `TEST` | `_parse_test_decl` (خطوط ۴۱۷ تا ۴۴۷) | `not _in_test` و `_block_depth == 0` | نام تست باید `STRING_LITERAL` باشد؛ `_in_test` با `try...finally` مدیریت می‌شود |
| `INPUT` | `_parse_input_decl` (خطوط ۴۴۹ تا ۴۶۶) | `_in_test == True` | داخل `IF`/`WHILE`/`REPEAT` درون `TEST` نیز مجاز است |
| `EXPECT` | `_parse_expect_stmt` (خطوط ۴۶۸ تا ۴۸۲) | `_in_test == True` | داخل `IF`/`WHILE`/`REPEAT` درون `TEST` نیز مجاز است |
| `RUN` | `_parse_run_stmt` (خطوط ۴۸۴ تا ۵۰۶) | `not _in_test` و `_block_depth == 0` | نام تست باید `STRING_LITERAL` باشد؛ درون هیچ بلوکی مجاز نیست |

#### دو نقطه LL(2)
1. **`_parse_expression_stmt` (خطوط ۳۹۳ تا ۴۱۵):** با `self._peek()` چک می‌کند بعد از `IDENTIFIER` حتماً `(` آمده باشد.
2. **`_parse_primary` (خطوط ۶۱۰ تا ۶۱۴):** با `self._peek().type == TokenType.LPAREN` بین `FunctionCall` و `Identifier` تمایز قائل می‌شود.

همچنین در `_parse_primary` (خطوط ۶۰۲ تا ۶۰۸) توکن‌های `TRUE`/`FALSE` به `Literal(value=True/False)` پایتون تبدیل می‌شوند، و برای عبارت‌های پرانتزی (خطوط ۶۱۶ تا ۶۲۱)، بازه `expr.span` به بازه `(` تا `)` گسترش می‌یابد.

#### سطوح تقدم عملگرها (خطوط ۵۱۰ تا ۵۹۳)

دو تابع کمکی مشترک از تکرار کد جلوگیری می‌کنند:
- **`_parse_non_associative_binary` (خطوط ۵۱۰ تا ۵۳۳):** با یک `if` (نه `while`) فقط یک عملگر می‌خواند و سپس با `if self._check(*operators):` جلوی زنجیره‌ای شدن را می‌گیرد (حتی در فراخوانی مستقیم `parse_expression()` روی `1 < 2 < 3` یا `1 == 2 == 3`).
- **`_parse_left_associative_binary` (خطوط ۵۳۵ تا ۵۵۰):** با حلقه `while` عبارت‌ها را چپ‌به‌راست می‌بندد (مثلاً `10 - 3 - 2` به‌صورت `(10 - 3) - 2`).

| اولویت | متد | عملگرها | شرکت‌پذیری |
|---|---|---|---|
| کمترین | `_parse_equality` | `==`, `!=` | غیرشرکت‌پذیر |
| ۴ | `_parse_comparison` | `<`, `>`, `<=`, `>=` | غیرشرکت‌پذیر |
| ۳ | `_parse_additive` | `+`, `-` | چپ‌به‌راست |
| ۲ | `_parse_multiplicative` | `*`, `/` | چپ‌به‌راست |
| بیشترین | `_parse_unary` | `+`, `-` (یگانی) | راست‌به‌چپ (بازگشتی) |
| پایه | `_parse_primary` | فراخوانی تابع، لیترال، شناسه، `( expr )` | — |

برای مثال در `1 + 2 * 3 == 7`، ریشه `==`، فرزند چپش `+` و فرزند راست `+` گره `2 * 3` است.

---

### ۳.۶. `src/domain.py`

مدل‌های تغییرناپذیر حوزهٔ تست نرم‌افزار در ۲۲ خط:

- **`TestCase` (خطوط ۸ تا ۱۱):** `@dataclass(frozen=True)` با فیلدهای `name: str` و `body: ast.Block` که نمایندهٔ یک تست ثبت‌شده (پیش از اجرا) است.
- **`TestResult` (خطوط ۱۴ تا ۲۲):** `@dataclass(frozen=True)` با فیلدهای `name: str`، `passed: bool` و `failures: tuple[ast.Expression, ...] = ()` که گره‌های شرط مربوط به `EXPECT`های شکست‌خورده را نگهداری می‌کند. خاصیت `status` رشته `"PASS"` یا `"FAIL"` برمی‌گرداند.

---

### ۳.۷. `src/semantic.py`

تحلیل‌گر معنایی کل AST را پیش از اجرا از نظر نام‌ها، Scope، نوع‌ها، فراخوانی‌ها، مسیرهای `RETURN` و قواعد تست‌ها بررسی می‌کند (۲۰۹ خط).

#### خطاها و جدول نمادها
- **`SemanticError` (خطوط ۹ تا ۱۳):** خط و ستون را از `node.span.start` می‌گیرد.
- **`DuplicateTestError(SemanticError)` (خطوط ۱۶ تا ۱۷):** تعریف تکراری تستی با نام یکسان.
- **`UnknownTestError(SemanticError)` (خطوط ۲۰ تا ۲۱):** ارجاع `RUN` به تستی که تا آن خط تعریف نشده است.
  *(به‌دلیل ارث‌بری از `SemanticError`، در `main.py` هر دو با یک `except` گرفته می‌شوند ولی با نام کلاس دقیق خودشان گزارش می‌شوند.)*
- **`SymbolTable` (خطوط ۲۴ تا ۲۹):** شامل ۴ دیکشنری: `variables`، `functions`، `tests` و `return_types`.

#### سه تابع کمکی مشترک با مفسر (خطوط ۳۲ تا ۵۶)
برای جلوگیری از تکرار قواعد نوع بین تحلیل ایستا و زمان اجرا، مفسر هم همین سه تابع را با `error=InterpreterError` صدا می‌زند:

1. **`value_type(value)`:** با `{bool: "BOOLEAN", str: "STRING", int: "NUMBER", float: "NUMBER"}[type(value)]` نوع دقیق را بدون تله `bool`/`int` برمی‌گرداند.
2. **`require(node, expected, actual, error=SemanticError)`:** فقط وقتی خطا می‌دهد که **هر دو** نوع شناخته‌شده (`not None`) و نابرابر باشند؛ در غیر این صورت بررسی به زمان اجرا موکول می‌شود (نوع‌دهی اختیاری/تدریجی).
3. **`binary_type(node, left, right, error=SemanticError)`:**
   - `==` و `!=`: دو عملوند باید هم‌نوع باشند (مثلاً `1 == TRUE` یا `10 == "10"` خطاست) ← خروجی `"BOOLEAN"`.
   - `+` اگر حداقل یکی `"STRING"` باشد: هر دو باید `"STRING"` باشند ← خروجی `"STRING"`.
   - `+` اگر هر دو `None` باشند: خروجی `None` (در زمان اجرا مشخص می‌شود).
   - بقیه عملگرها (`-`, `*`, `/`, `<`, `>`, `<=`, `>=` و `+` عددی): هر دو `"NUMBER"` ← خروجی برای مقایسه‌ها `"BOOLEAN"` و برای حسابی‌ها `"NUMBER"`.

#### حلقه نقطه ثابت برای Forward Call (خطوط ۶۰ تا ۷۸)
- `_collect_functions` ابتدا همه توابع سطح بالا را جمع می‌کند (تعریف تکراری تابع خطاست) و `return_types[name]` را برابر `None` می‌گذارد.
- سپس `analyze()` یک حلقه `while True` اجرا می‌کند و کل برنامه را تا زمانی که `return_types` تغییر نکند دوباره بررسی می‌کند. به این ترتیب فراخوانی تابع پیش از تعریف (مثل خط ۱ [`student_scores.qut`](../examples/Program/student_scores.qut): `LET passingGrade: NUMBER = getPassingGrade();`) به‌درستی از نظر نوع بررسی می‌شود.
- از آن‌جا که تعداد توابع متناهی است و نوع خروجی هر تابع فقط از `None` به یک نوع مشخص حرکت می‌کند، حلقه همیشه متوقف می‌شود.

#### ترتیب بررسی، Scope و Shadowing (خطوط ۸۰ تا ۱۲۹)
- `_check_program` در ابتدای هر دور حلقه `variables.clear()` و `tests.clear()` انجام می‌دهد تا دور دوم خطای تکراری کاذب ندهد.
- ابتدا همه دستورات سطح بالا (غیر از `FunctionDecl`) به ترتیب بررسی می‌شوند و سپس بدنه توابع با `globals_scope.new_child()` چک می‌شود.
- **پیامد ۱:** `RUN` فقط تست‌هایی را می‌بیند که قبلاً در `self.symbols.tests` ثبت شده‌اند؛ پس `RUN` باید **بعد** از `TEST` بیاید (برخلاف `FUNCTION` که forward call مجاز دارد).
- **مدیریت Scope با `ChainMap`:**
  - `_declare` فقط قاب داخلی (`scope.maps[0]`) را چک می‌کند ← تعریف تکراری در همان بلوک خطاست، ولی تعریف هم‌نام در بلوک تو در تو (**Shadowing**) مجاز است.
  - در `VariableDecl` و `InputDecl` (خطوط ۱۳۳ تا ۱۳۷)، عبارت مقدار اولیه **پیش** از `_declare` بررسی می‌شود (پس `LET x = x;` خطای `Undefined variable` می‌دهد). در نبود اعلان نوع، نوع از مقدار اولیه استنتاج می‌شود (`annotation or expr_type`).
  - در `Assignment` (`SET`)، نوع عبارت سمت راست با نوع ذخیره‌شده متغیر چک می‌شود.

#### تحلیل محافظه‌کارانه مسیرهای `RETURN` (خطوط ۹۳ تا ۱۱۷ و ۱۴۴ تا ۱۷۶)
- `_current_returns` خارج از تابع `None` است؛ پس `RETURN` بیرون تابع (حتی داخل `TEST`) خطای `RETURN outside function` می‌دهد.
- `ReturnStmt` نوع خروجی (یا `"VOID"` برای `RETURN;` خالی) را ثبت کرده و `True` برمی‌گرداند.
- `IfStmt` فقط وقتی `True` برمی‌گرداند که `else_block` داشته باشد و هر دو شاخه حتماً `RETURN` کنند.
- `WhileStmt` و `RepeatStmt` همیشه `False` برمی‌گردانند (ممکن است صفر بار اجرا شوند).
- در پایان تابع:
  - وجود بیش از یک نوع شناخته‌شده یا ترکیب `"VOID"` و `None` ← `Inconsistent RETURN`
  - وجود حداقل یک `RETURN` مقداردار در حالی که `not always_returns` ← `Missing RETURN path`
  - فراخوانی تابع `"VOID"` به‌عنوان عبارت خطای `returns no value` می‌دهد، ولی به‌عنوان دستور مستقل (`ExpressionStmt`) مجاز است.

---

### ۳.۸. `src/interpreter.py`

مفسر واقعی tree-walking که بدون هیچ `eval`/`exec` درخت AST را اجرا می‌کند (۱۷۵ خط):

- **`OPERATORS` (خطوط ۱۸ تا ۲۹):** نگاشت ۱۰ عملگر باینری به توابع ماژول استاندارد `operator` پایتون (`add`، `sub`، `mul`، `truediv`، `lt`، `gt`، `le`، `ge`، `eq`، `ne`).
- **`InterpreterError` (خطوط ۳۲ تا ۳۶):** خطای زمان اجرا همراه با خط و ستون دقیق گره AST (`node.span.start`).
- **`_Return(Exception)` (خطوط ۳۹ تا ۴۰):** استثنای داخلی برای خروج سریع `RETURN` از میان حلقه‌ها و شرط‌های تو در تو به نزدیک‌ترین قاب `_call`.

#### جریان اصلی `execute(program)` (خطوط ۴۴ تا ۶۲)
1. در اولین خط، `SemanticAnalyzer().analyze(program)` صدا زده می‌شود تا در صورت خطای معنایی، هیچ خروجی `PRINT` پیش از کشف خطا چاپ نشود.
2. وضعیت تازه ساخته می‌شود: `self.globals = ChainMap()`، `self.tests = {}`، `self.results = []` و `self._active_failures = None`.
3. روی `program.declarations`:
   - `FunctionDecl` ← نادیده گرفته می‌شود (در `self.symbols.functions` ثبت شده است).
   - `TestDecl` ← به‌صورت `TestCase(node.name, node.body)` در `self.tests` ثبت می‌شود (بدون اجرا!).
   - سایر دستورات (`LET`، `SET`، `PRINT`، `RUN` و ...) ← با `_statement` اجرا می‌شوند.
4. در پایان لیستی از `(result.name, result.passed)` برمی‌گرداند و اشیاء کامل `TestResult` در `self.results` باقی می‌مانند.

#### اجرای تست و ایزوله‌سازی `_run_test` (خطوط ۷۳ تا ۸۸)
1. `TestCase` را از `self.tests` پیدا می‌کند (اگر نباشد `UnknownTestError`).
2. `self._active_failures` را موقتاً برابر `[]` می‌گذارد (بازگردانی با `try...finally`).
3. بدنه تست را با **`self.globals.new_child()`** اجرا می‌کند ← هر فراخوانی `RUN` (حتی اگر یک تست دو بار اجرا شود) یک محیط محلی کاملاً تازه و مستقل دارد.
4. هر `EXPECT` نادرست بدون متوقف کردن تست، گره `node.condition` را به `_active_failures` اضافه می‌کند.
5. در پایان، `TestResult(name=test_case.name, passed=not failures, failures=tuple(failures))` ثبت می‌شود؛ بنابراین تست بدون `EXPECT` موفق (`PASS`) محسوب می‌شود.

#### اجرای دستورات، توابع و عبارات (خطوط ۹۰ تا ۱۷۵)
- **`VariableDecl` / `InputDecl`:** مقدار در قاب اول (`env.maps[0]`) نوشته می‌شود (Shadowing).
- **`Assignment` (`SET`):** روی `env.maps` جستجو کرده و **نزدیک‌ترین** متغیر هم‌نام را پس از تطبیق نوع زمان اجرا با مقدار قبلی (`value_type(frame[node.name])`) تغییر می‌دهد.
- **`PrintStmt`:** مقادیر بولی را به‌شکل حروف بزرگ (`TRUE` / `FALSE`) چاپ می‌کند.
- **`IfStmt` / `WhileStmt` / `RepeatStmt`:** هر بلوک شرط و هر تکرار حلقه یک `env.new_child()` مستقل دارد. در `REPEAT` مقدار شمارنده باید `NUMBER`، غیرمنفی و صحیح باشد (`is_integer()`).
- **`_call` (خطوط ۱۳۵ تا ۱۵۰):**
  - **Lexical Scoping (نه Dynamic):** محیط محلی تابع از **`self.globals.new_child()`** ساخته می‌شود (نه `env.new_child()`)، پس تابع به متغیرهای محلی صدا زننده دسترسی ندارد. آرگومان‌ها در `env` صدا زننده ارزیابی می‌شوند.
  - خطای `RecursionError` پایتون به `InterpreterError("Maximum call depth exceeded")` تبدیل می‌شود.
- **`_expr` (خطوط ۱۵۲ تا ۱۷۵):**
  - نوع عملوندها در زمان اجرا دوباره با `binary_type(..., InterpreterError)` کنترل می‌شود.
  - تقسیم بر صفر (`node.operator == "/" and right == 0`) ← `InterpreterError("Division by zero")`.
  - سرریز عددی (`OverflowError`) ← `InterpreterError("Numeric overflow")`.

---

### ۳.۹. `src/main.py`

رابط خط فرمان (CLI) پروژه در ۱۹۰ خط:

- **خطوط ۹ تا ۱۱:** اضافه کردن `PROJECT_ROOT` به `sys.path` در حالت اجرای مستقیم (`__package__ in (None, "")`) تا هم `python src/main.py` و هم `python -m src.main` بدون مشکل کار کنند.
- **`DEFAULT_SAMPLE_PATH` (خط ۲۱):** مسیر پیش‌فرض `examples/lexer_test.mini`.
- **`print_tokens` و `_lex_file` (خطوط ۲۴ تا ۵۲):** چاپ جدول هم‌تراز توکن‌ها (شماره، خط، ستون، پایان، نوع، مقدار) و گزارش `LexerError`.
- **`format_ast` (خطوط ۵۵ تا ۸۶):** نمایش درختی AST به‌صورت عمومی و بازگشتی با استفاده از `dataclasses.fields` همراه با بازه `[start_line:start_col-end_line:end_col]`. به‌این‌ترتیب افزودن گره جدید به `ast_nodes.py` بدون تغییر این تابع پشتیبانی می‌شود.
- **`parse_file` (خطوط ۸۹ تا ۱۰۴):** توکن‌سازی و پارس فایل و چاپ توکن‌ها و AST (کد خروج `0` یا `1`).
- **`check_file` (خطوط ۱۰۷ تا ۱۱۶):** اجرای `Lexer → Parser → SemanticAnalyzer` بدون اجرای برنامه؛ چاپ `Semantic analysis passed` و کد خروج `0` یا چاپ خطا در `stderr` و کد خروج `2`.
- **`run_file` (خطوط ۱۱۹ تا ۱۳۶):** اجرای `Interpreter.execute(program)`، چاپ `PASS: <name>` یا `FAIL: <name>` به‌همراه خط و ستون هر `EXPECT` شکست‌خورده (`EXPECT at line L, column C: expected TRUE, actual FALSE`). کد خروج `0` (همه `PASS`)، `1` (حداقل یک `FAIL`)، `2` (هر خطای فایل/واژگانی/نحوی/معنایی/زمان اجرا).
- **`run_unit_tests` (خطوط ۱۳۹ تا ۱۵۷):** اجرای `unittest.defaultTestLoader.discover` روی پوشه `tests/` با الگوی `test_*.py`.
- **`main` (خطوط ۱۶۰ تا ۱۸۶):** مدیریت آرگومان‌ها با `argparse` و گروه انحصاری `mutually_exclusive_group` (`--check`، `--run`، `--tests-only`).

---

## ۴. شرح مجموعه تست‌های واحد (`tests/`)

کل مجموعه تست‌ها شامل **۴۴ متد تست** در ۶ فایل است (با `python src/main.py --tests-only` همگی در حدود `0.6s` پاس می‌شوند):

| فایل | تعداد متد تست | موارد تحت پوشش |
|---|---|---|
| [`test_lexer.py`](../tests/test_lexer.py) | ۲ (شامل ۱۷ `subTest`) | **۶ سناریوی معتبر:** حساسیت به حروف بزرگ، اعداد صحیح/اعشاری و عملگرهای دوکاراکتری، تب/فاصله/چندخطی، حفظ موقعیت خام `1.50` و `0.005`، escapeها در رشته‌ها، مرزهای LF/CRLF.<br>**۱۱ سناریوی خطا:** `@`، `#`، `!` تنها، رشته تک‌کوتیشن، رشته باز در EOF و در `\n`، `12.34.56`، `12.`، `.5`، `12abc`، `.` تنها. |
| [`test_parser.py`](../tests/test_parser.py) | ۲۳ (۱۶ معتبر + ۷ خطا) | برنامه خالی/بدون توکن، `LET` با/بدون نوع، `SET`، تقدم و شرکت‌پذیری حسابی، پرانتزها و بازه‌ها، عملگرهای یگانی راست‌به‌چپ، مقایسه‌ها و برابری‌ها، تعریف و فراخوانی توابع تو در تو، `IF/ELSE`، `WHILE`/`REPEAT`، `PRINT`/`RETURN`، دستورات DSL تو در تو، تطابق کامل AST برای `example_1.qut` و `example_2.qut` و `lexer_test.mini`، متدهای عمومی گرانولار.<br>**خطاها:** مقایسه‌ها و برابری‌های زنجیره‌ای، `INPUT`/`EXPECT` بیرون از `TEST`، `TEST` تو در تو، `RUN` داخل بلوک و ۳۰ سناریوی خطای نحوی با خط/ستون دقیق. |
| [`test_semantic.py`](../tests/test_semantic.py) | ۵ | جدول نمادها و فراخوانی پیش‌رو (`first → second`)، نام‌ها و Scope و Shadowing، سازگاری نوع و تعداد آرگومان، قواعد `RETURN` (بیرون تابع، `VOID` در عبارت، مسیر گم‌شده و ناسازگار)، موقعیت دقیق `DuplicateTestError` و `UnknownTestError`. |
| [`test_interpreter.py`](../tests/test_interpreter.py) | ۸ | اجرای فایل‌های مثال، عبارات و نوع خروجی (`4.0`, `ab`, `TRUE`, `FALSE`)، حلقه‌ها و shadowing، بازگشت و `RETURN` تو در تو، Lexical Scoping (`caller(x)` که به `increment()` نشت نمی‌کند)، ایزوله‌سازی هر `RUN` و عدم اجرای تست بدون `RUN`، تحلیل معنایی پیش از تولید خروجی `PRINT`، و ۷ خطای زمان اجرا (از جمله تقسیم بر صفر، `REPEAT` منفی/اعشاری، ناسازگاری نوع پویا و خواندن گلوبال مقداردهی‌نشده). |
| [`test_domain.py`](../tests/test_domain.py) | ۴ | بررسی `TestCase` و `TestResult` (`status` و `failures`)، قبولی تست خالی و ایزوله‌سازی، خطاهای `DuplicateTestError`/`UnknownTestError` و خط/ستون دقیق برای `EXPECT` غیربولی پویا. |
| [`test_integration.py`](../tests/test_integration.py) | ۲ | اجرای واقعی CLI با `subprocess` روی `pass.mini` (exit `0`)، `fail.mini` (exit `1` با پیام خط و ستون `EXPECT`)، `--check` روی `example_1.qut` (exit `0`) و فایل ناموجود (exit `2`). |

---

## ۵. نحوه اجرا و کدهای خروج

### پیش‌نیازها
- **Python 3.10** یا بالاتر (بدون نیاز به `pip install` یا کتابخانه خارجی)
- تمام دستورها را از داخل پوشه اصلی **`QUTest`** اجرا کنید.

> **نکته مهم:** اگر دستور `python -m unittest discover -s QUTest/tests` را از پوشه والد اجرا کنید، سه فایل تست به‌دلیل پیدا نشدن پکیج `src` خطای `ModuleNotFoundError: No module named 'src'` می‌دهند. روش مطمئن اجرای تست‌ها رفتن به پوشه `QUTest` و اجرای `python src/main.py --tests-only` یا `python -m unittest discover -s tests -v` است.

### جدول حالت‌های اجرای CLI

| دستور | عملکرد | کد خروج `0` | کد خروج `1` | کد خروج `2` |
|---|---|---|---|---|
| `python src/main.py` | نمایش توکن‌ها و AST فایل `examples/lexer_test.mini` + اجرای ۴۴ تست واحد | پارس و تست‌ها موفق | خطای پارس/فایل یا شکست تست | — |
| `python src/main.py <file>` | نمایش جدول توکن‌ها و AST فایل دلخواه | موفق | خطای lex/parse/فایل | — |
| `python src/main.py --check [file]` | تحلیل واژگانی، نحوی و معنایی بدون اجرا | `Semantic analysis passed` | — | هر خطای فایل/lex/parse/semantic |
| `python src/main.py --run [file]` | تحلیل و اجرای واقعی برنامه و چاپ نتایج تست | تمام تست‌ها `PASS` | حداقل یک تست `FAIL` | هر خطای فایل/lex/parse/semantic/runtime |
| `python src/main.py --tests-only` | اجرای فقط ۴۴ تست واحد | همه تست‌ها `OK` | شکست در تست‌ها | — |

*(در حالت‌های `--check` و `--run` اگر نام فایل داده نشود، `examples/lexer_test.mini` استفاده می‌شود.)*

---

## ۶. نمونه برنامه‌ها و خروجی‌های واقعی اجرا

تمام خروجی‌های زیر مستقیماً از اجرای واقعی برنامه روی کد فعلی پروژه ثبت شده‌اند.

### ۶.۱. نمایش توکن‌ها و AST (`python src/main.py examples/example_1.qut`)

```text
=== Tokenizing: examples\example_1.qut ===
#     Line   Col    End       Token Type         Value
----------------------------------------------------------------------
1     1      1      1:9       FUNCTION           'FUNCTION'
2     1      10     1:22      IDENTIFIER         'computeTotal'
3     1      22     1:23      LPAREN             '('
4     1      23     1:28      IDENTIFIER         'price'
5     1      28     1:29      COLON              ':'
6     1      30     1:36      NUMBER             'NUMBER'
7     1      36     1:37      COMMA              ','
8     1      38     1:46      IDENTIFIER         'quantity'
9     1      46     1:47      COLON              ':'
10    1      48     1:54      NUMBER             'NUMBER'
11    1      54     1:55      RPAREN             ')'
12    1      56     1:57      LBRACE             '{'
13    2      5      2:11      RETURN             'RETURN'
14    2      12     2:17      IDENTIFIER         'price'
15    2      18     2:19      MULTIPLY           '*'
16    2      20     2:28      IDENTIFIER         'quantity'
17    2      29     2:30      PLUS               '+'
18    2      31     2:32      NUMBER_LITERAL     5
19    2      33     2:34      MINUS              '-'
20    2      35     2:36      NUMBER_LITERAL     4
21    2      37     2:38      DIVIDE             '/'
22    2      39     2:40      NUMBER_LITERAL     2
23    2      40     2:41      SEMICOLON          ';'
24    3      1      3:2       RBRACE             '}'
25    5      1      5:5       TEST               'TEST'
26    5      6      5:31      STRING_LITERAL     'Total Price Calculation'
27    5      32     5:33      LBRACE             '{'
28    6      5      6:10      INPUT              'INPUT'
29    6      11     6:20      IDENTIFIER         'unitPrice'
30    6      21     6:22      EQUAL              '='
31    6      23     6:25      NUMBER_LITERAL     10
32    6      25     6:26      SEMICOLON          ';'
33    7      5      7:10      INPUT              'INPUT'
34    7      11     7:16      IDENTIFIER         'count'
35    7      17     7:18      EQUAL              '='
36    7      19     7:20      NUMBER_LITERAL     3
37    7      20     7:21      SEMICOLON          ';'
38    8      5      8:11      EXPECT             'EXPECT'
39    8      12     8:24      IDENTIFIER         'computeTotal'
40    8      24     8:25      LPAREN             '('
41    8      25     8:34      IDENTIFIER         'unitPrice'
42    8      34     8:35      COMMA              ','
43    8      36     8:41      IDENTIFIER         'count'
44    8      41     8:42      RPAREN             ')'
45    8      43     8:45      EQUAL_EQUAL        '=='
46    8      46     8:48      NUMBER_LITERAL     33
47    8      48     8:49      SEMICOLON          ';'
48    9      1      9:2       RBRACE             '}'
49    11     1      11:4      RUN                'RUN'
50    11     5      11:30     STRING_LITERAL     'Total Price Calculation'
51    11     30     11:31     SEMICOLON          ';'
52    12     1      12:1      EOF                -

Total tokens (including EOF): 52

=== Parsing: examples\example_1.qut ===
Program [1:1-11:31]
  declarations:
    FunctionDecl(name='computeTotal') [1:1-3:2]
      parameters:
        Parameter(name='price', type_annotation='NUMBER') [1:23-1:36]
        Parameter(name='quantity', type_annotation='NUMBER') [1:38-1:54]
      body:
        Block [1:56-3:2]
          statements:
            ReturnStmt [2:5-2:41]
              value:
                BinaryExpr(operator='-') [2:12-2:40]
                  left:
                    BinaryExpr(operator='+') [2:12-2:32]
                      left:
                        BinaryExpr(operator='*') [2:12-2:28]
                          left:
                            Identifier(name='price') [2:12-2:17]
                          right:
                            Identifier(name='quantity') [2:20-2:28]
                      right:
                        Literal(value=5) [2:31-2:32]
                  right:
                    BinaryExpr(operator='/') [2:35-2:40]
                      left:
                        Literal(value=4) [2:35-2:36]
                      right:
                        Literal(value=2) [2:39-2:40]
    TestDecl(name='Total Price Calculation') [5:1-9:2]
      body:
        Block [5:32-9:2]
          statements:
            InputDecl(name='unitPrice') [6:5-6:26]
              value:
                Literal(value=10) [6:23-6:25]
            InputDecl(name='count') [7:5-7:21]
              value:
                Literal(value=3) [7:19-7:20]
            ExpectStmt [8:5-8:49]
              condition:
                BinaryExpr(operator='==') [8:12-8:48]
                  left:
                    FunctionCall(callee='computeTotal') [8:12-8:42]
                      arguments:
                        Identifier(name='unitPrice') [8:25-8:34]
                        Identifier(name='count') [8:36-8:41]
                  right:
                    Literal(value=33) [8:46-8:48]
    RunStmt(test_name='Total Price Calculation') [11:1-11:31]

Total top-level declarations: 3
```

*(کد خروج: `0`)*

### ۶.۲. بررسی معنایی (`--check`)

```text
> python src/main.py --check examples/example_2.qut
Semantic analysis passed
(exit code: 0)
```

### ۶.۳. اجرای برنامه‌های معتبر (`--run`)

**`examples/Program/student_scores.qut`** (کد خروج `0`):
```text
QUTest "Student Scores" Suite
Student: Ali
12
-10
PASS: Score Computation And Bonus
PASS: Isolation And Repeated Loop
PASS: Isolation And Repeated Loop
PASS: Global Scope Remains Unchanged
```

**`examples/Program/order_and_recursion.qut`** (کد خروج `0`):
```text
=== Order And Recursion Report ===
Currency: USD
TRUE
120
Note:	ok
PASS: Pricing And Arithmetic Precedence
PASS: Recursion And Control Flow
PASS: Recursion And Control Flow
PASS: Empty Expectations Pass
```

**`examples/example_1.qut`** (کد خروج `0`):
```text
PASS: Total Price Calculation
```

**`examples/example_2.qut`** (کد خروج `0`):
```text
OK
PASS: Sum Up To Four
PASS: Zero Limit Edge Case
```

**`examples/lexer_test.mini`** (کد خروج `0`):
```text
QUTest Smoke Suite
15.75
Below limit
tick
tick
PASS: Score Calculation Test
PASS: Threshold Comparison Test
```

**`examples/pass.mini`** (کد خروج `0`):
```text
PASS: addition passes
```

### ۶.۴. نمونه شکست تست (`examples/fail.mini`)

```text
> python src/main.py --run examples/fail.mini
FAIL: addition fails
  EXPECT at line 4, column 12: expected TRUE, actual FALSE
(exit code: 1)
```

### ۶.۵. خروجی تمام ۶ فایل خطا (`examples/Errors/`)

همه خطاهای تحلیل و زمان اجرا روی `stderr` چاپ می‌شوند و کد خروج **`2`** دارند:

| فایل | خروجی دقیق | علت |
|---|---|---|
| `lexical_error.qut` | `LexerError: Lexical Error at line 1, column 25: Unexpected character '@'` | کاراکتر غیرمجاز `@` |
| `syntax_error.qut` | `ParserError: Syntax Error at line 2, column 1: Expected ';' after variable declaration, got PRINT ('PRINT')` | نبود `;` در انتهای `LET` |
| `semantic_error.qut` | `SemanticError: Expected NUMBER, got STRING at line 1, column 1` | انتساب رشته به متغیر `NUMBER` |
| `runtime_error.qut` | `InterpreterError: Division by zero at line 3, column 7` | تقسیم بر متغیر دارای مقدار `0` (ستون ۷ آغاز عبارت `numerator / denominator` است) |
| `duplicate_test_error.qut` | `DuplicateTestError: Duplicate test 'Addition Test' at line 5, column 1` | تعریف دو `TEST` با نام یکسان |
| `unknown_test_error.qut` | `UnknownTestError: Unknown test 'Missing Test' at line 1, column 1` | اجرای `RUN` برای تست تعریف‌نشده |

### ۶.۶. اجرای تست‌های واحد (`python src/main.py --tests-only`)

```text
=== Running QUTest Unit Tests ===
test_duplicate_and_unknown_errors (test_domain.DomainTests.test_duplicate_and_unknown_errors) ... ok
test_dynamic_non_boolean_expect_reports_location (test_domain.DomainTests.test_dynamic_non_boolean_expect_reports_location) ... ok
test_empty_test_passes_and_isolation (test_domain.DomainTests.test_empty_test_passes_and_isolation) ... ok
test_testcase_and_testresult_models (test_domain.DomainTests.test_testcase_and_testresult_models) ... ok
test_check_and_missing_file_errors (test_integration.CliIntegrationTests.test_check_and_missing_file_errors) ... ok
test_pass_and_fail_fixtures_through_cli (test_integration.CliIntegrationTests.test_pass_and_fail_fixtures_through_cli) ... ok
...
Ran 44 tests in 0.603s

OK
```

---

## ۷. تصمیم‌های طراحی
- کلمات کلیدی تماماً با حروف بزرگ و حساس به case هستند.
- مقادیر بولی به‌شکل `TRUE` و `FALSE` نوشته و چاپ می‌شوند.
- عملگرهای منطقی (`AND`، `OR`، `!`) و قواعد کامنت در این نسخه تعریف نشده‌اند (`#` خطای واژگانی می‌دهد و `//` به‌صورت دو توکن `DIVIDE` توکن‌سازی می‌شود).
- مقایسه‌ها و برابری‌های زنجیره‌ای (`1 < 2 < 3`، `1 == 2 == 3`) از نظر نحوی نامعتبرند (ولی `1 < 2 == TRUE` مجاز است).
- `TEST` و `RUN` فقط در سطح بالا مجازند؛ `INPUT` و `EXPECT` فقط درون `TEST` (شامل بلوک‌های کنترل جریان داخلی آن) مجازند.
- فراخوانی تابع پیش از تعریف مجاز است؛ `RUN` باید پس از تعریف `TEST` بیاید.
- Scoping توابع **ایستا (Lexical)** است و هر `IF` و هر تکرار حلقه و هر `RUN` محیط محلی جدید دارد.
- نوع‌دهی ترکیبی (ایستا برای انواع معلوم و استنتاج‌شده، پویا در زمان اجرا برای انواع `None`) با منطق مشترک در `semantic.py` انجام می‌شود.
