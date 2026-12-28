# QUTest

**QUTest** یک زبان دامنه‌محور (DSL) کوچک برای تعریف، سازمان‌دهی و اجرای تست‌های نرم‌افزاری است. این پروژه برای درس «طراحی زبان‌های برنامه‌نویسی» (موضوع شماره ۸: Software Testing DSL) با **Python 3** پیاده‌سازی شده است.

تمام مراحل اصلی زبان شامل **Lexer**، **AST**، **Parser**، **Semantic Analyzer**، **Interpreter** واقعی (بدون `eval`/`exec`) و مدل‌های **TestCase / TestResult** با ساختاری ساده و خوانا پیاده‌سازی شده‌اند و برنامه به‌صورت کامل از طریق خط فرمان (CLI) قابل تحلیل و اجراست.

---

## قابلیت‌های پیاده‌سازی‌شده

### زبان پایه (مطابق گرامر مشترک)

- تعریف تابع در سطح بالای برنامه با `FUNCTION` و پارامترهای دارای نوع اختیاری
- تعریف متغیر با `LET` و نوع اختیاری (`NUMBER`، `STRING`، `BOOLEAN`)
- انتساب مجدد مقدار با `SET`
- شرط `IF / ELSE`
- حلقه‌های `WHILE` و `REPEAT`
- چاپ خروجی با `PRINT`
- بازگشت مقدار یا خروج از تابع با `RETURN`
- فراخوانی تابع به‌صورت عبارت یا دستور مستقل
- انواع داده پایه: `NUMBER` (صحیح و اعشاری)، `STRING` و `BOOLEAN` (`TRUE` / `FALSE`)
- عملگرهای حسابی (`+`, `-`, `*`, `/`)، مقایسه‌ای (`<`, `>`, `<=`, `>=`)، برابری (`==`, `!=`) و یگانی (`+`, `-`) با تقدم و شرکت‌پذیری مشخص‌شده در [docs/language_contract.md](docs/language_contract.md)
- الحاق دو رشته با عملگر `+`

### دستورهای اختصاصی QUTest

| دستور | کاربرد |
|---|---|
| `TEST "name" { ... }` | تعریف یک سناریوی تست (`TestCase`) در سطح بالای برنامه |
| `INPUT name = expression;` | تعریف ورودی محلی داخل بلوک `TEST` |
| `EXPECT expression;` | بررسی شرط بولی داخل بلوک `TEST` و ثبت نتیجه در `TestResult` |
| `RUN "name";` | اجرای تست تعریف‌شده با محیط محلی مستقل در سطح بالای برنامه |

### مدل‌ها و خطاهای اختصاصی حوزه

- **مدل‌های دامنه (`src/domain.py`):**
  - `TestCase(name, body)` — نمایندهٔ یک تست ثبت‌شده
  - `TestResult(name, passed, failures)` — نمایندهٔ نتیجهٔ اجرای تست (`PASS` / `FAIL`) به‌همراه عبارت‌های `EXPECT` شکست‌خورده
- **خطاهای اختصاصی (`src/semantic.py`):**
  - `DuplicateTestError` — تعریف تکراری تستی با نام یکسان
  - `UnknownTestError` — ارجاع به تست تعریف‌نشده در دستور `RUN`

---

## معماری

```text
QUTest Source File
        |
        v
      Lexer (src/lexer.py, src/tokens.py)
        |
        v
      Tokens
        |
        v
      Parser (src/parser.py)
        |
        v
       AST (src/ast_nodes.py)
        |
        v
 Semantic Analyzer (src/semantic.py)
        |
        v
   Interpreter (src/interpreter.py)  --->  TestCase / TestResult (src/domain.py)
```

اجزای پروژه:

- **Lexer (`src/tokens.py`, `src/lexer.py`):** تبدیل متن برنامه به توکن با موقعیت دقیق و گزارش `LexerError`
- **AST (`src/ast_nodes.py`):** گره‌های درخت نحوی انتزاعی همراه با `SourceSpan`
- **Parser (`src/parser.py`):** تحلیل نحوی به روش Recursive Descent، کنترل جایگاه دستورهای اختصاصی و گزارش `ParserError`
- **Semantic Analyzer (`src/semantic.py`):** جدول نمادها، بررسی نام‌ها، Scope، نوع‌ها، فراخوانی‌ها، مسیرهای `RETURN` و خطاهای `DuplicateTestError` / `UnknownTestError`
- **Interpreter (`src/interpreter.py`):** مفسر واقعی tree-walking (بدون `eval`/`exec`) با `ChainMap` برای محیط محلی مستقل، مدیریت مستقیم `TestCase` / `TestResult` و گزارش `InterpreterError` (شامل خط و ستون دقیق برای خطاهای زمان اجرا)
- **Domain Models (`src/domain.py`):** کلاس‌های سادهٔ `TestCase` و `TestResult`
- **CLI (`src/main.py`):** رابط خط فرمان برای نمایش توکن/AST، بررسی معنایی (`--check`)، اجرای برنامه (`--run`) و اجرای تست‌های پروژه (`--tests-only`)

---

## ساختار پوشه‌ها

```text
QUTest/
├── src/
│   ├── __init__.py         # تعریف پکیج src برای import تمیز و یکپارچه
│   ├── tokens.py           # تعریف TokenType، کلمات کلیدی و کلاس Token
│   ├── lexer.py            # تحلیل‌گر واژگانی (Lexer)
│   ├── ast_nodes.py        # تعریف گره‌های AST و SourceSpan
│   ├── parser.py           # تحلیل‌گر نحوی (Recursive Descent Parser)
│   ├── domain.py           # مدل‌های TestCase و TestResult
│   ├── semantic.py         # تحلیل‌گر معنایی، بررسی نوع‌ها و خطاهای اختصاصی تست
│   ├── interpreter.py      # مفسر tree-walking زبان و اجرای تست‌ها
│   └── main.py             # رابط خط فرمان (CLI)
├── tests/
│   ├── test_lexer.py       # تست‌های Lexer (۲ متد شامل ۱۷ سناریوی معتبر و نامعتبر)
│   ├── test_parser.py      # تست‌های Parser (۲۳ تست)
│   ├── test_semantic.py    # تست‌های Semantic Analyzer (۵ تست)
│   ├── test_interpreter.py # تست‌های Interpreter (۸ تست)
│   ├── test_domain.py      # تست‌های TestCase، TestResult، خطاها و ایزوله‌سازی (۴ تست)
│   └── test_integration.py # تست‌های یکپارچه‌سازی CLI (۲ تست)
├── examples/
│   ├── Program/                # برنامه‌های نمونهٔ جامع و معتبر
│   │   ├── student_scores.qut      # پوشش اکثر قابلیت‌های زبان و تست ایزوله‌سازی
│   │   └── order_and_recursion.qut # بازگشت، حلقه‌ها، تقدم عملگرها و تست بدون EXPECT
│   ├── Errors/                 # فایل‌های نمونه برای ارزیابی انواع خطاها
│   │   ├── lexical_error.qut       # خطای واژگانی (LexerError)
│   │   ├── syntax_error.qut        # خطای نحوی (ParserError)
│   │   ├── semantic_error.qut      # خطای معنایی (SemanticError)
│   │   ├── runtime_error.qut       # خطای زمان اجرا (InterpreterError)
│   │   ├── duplicate_test_error.qut # خطای تعریف تکراری تست (DuplicateTestError)
│   │   └── unknown_test_error.qut  # خطای ارجاع به تست ناموجود (UnknownTestError)
│   ├── lexer_test.mini         # برنامهٔ دودآزمای کامل شامل چاپ، شرط، حلقه و تست
│   ├── example_1.qut           # نمونهٔ ۱: محاسبه قیمت کل با تابع و تست
│   ├── example_2.qut           # نمونهٔ ۲: محاسبه مجموع با WHILE، IF/ELSE و چند تست
│   ├── pass.mini               # نمونهٔ تست موفق
│   └── fail.mini               # نمونهٔ تست ناموفق (نمایش خط/ستون EXPECT)
├── docs/
│   ├── Grammers.md             # سند طراحی گرامر زبان (فارسی)
│   ├── language_contract.md    # قرارداد کامل زبان، EBNF، Tokenها، AST، Parser و Runtime
│   ├── Final Explaination.md   # راهنمای جامع تمامی کدهای پروژه، نحوه اجرا و خروجی‌های واقعی (Markdown)
│   └── Final Explaination.pdf  # نسخه PDF راهنمای جامع تمامی کدهای پروژه
└── README.md
```

---

## پیش‌نیازها

- **Python 3.10** یا بالاتر (آزمایش‌شده روی Python 3.12)
- بدون نیاز به نصب هیچ کتابخانهٔ خارجی

---

## راه‌اندازی و اجرا

تمام دستورها را از پوشهٔ اصلی `QUTest` اجرا کنید (هر دو شکل `python src/main.py` و `python -m src.main` پشتیبانی می‌شوند).

### ۱. اجرای پیش‌فرض (تحلیل نمونهٔ پیش‌فرض + اجرای تمام تست‌ها)

```bash
python src/main.py
```

### ۲. نمایش توکن‌ها و AST یک فایل دلخواه

```bash
python src/main.py examples/example_1.qut
python src/main.py examples/example_2.qut
```

### ۳. بررسی معنایی بدون اجرا (`--check`)

```bash
python src/main.py --check examples/example_2.qut
```

در صورت نبود خطا، پیام `Semantic analysis passed` با کد خروج `0` نمایش داده می‌شود و در صورت خطا کد خروج `2` است.

### ۴. اجرای واقعی برنامه (`--run`)

```bash
python src/main.py --run examples/Program/student_scores.qut
python src/main.py --run examples/Program/order_and_recursion.qut
python src/main.py --run examples/example_1.qut
python src/main.py --run examples/example_2.qut
python src/main.py --run examples/pass.mini
python src/main.py --run examples/fail.mini
```

برای مشاهدهٔ نمونهٔ خطاها (همگی با کد خروج `2`):

```bash
python src/main.py --run examples/Errors/lexical_error.qut
python src/main.py --run examples/Errors/syntax_error.qut
python src/main.py --run examples/Errors/semantic_error.qut
python src/main.py --run examples/Errors/runtime_error.qut
python src/main.py --run examples/Errors/duplicate_test_error.qut
python src/main.py --run examples/Errors/unknown_test_error.qut
```

اگر مسیری داده نشود، فایل پیش‌فرض `examples/lexer_test.mini` اجرا می‌شود.

**کدهای خروج در حالت `--run`:**
- `0`: تمام تست‌های اجراشده `PASS` شدند
- `1`: حداقل یک تست `FAIL` شد
- `2`: خطای ورودی یا تحلیل/اجرا (واژگانی، نحوی، معنایی یا زمان اجرا)

### ۵. اجرای تست‌های پروژه

```bash
python src/main.py --tests-only
```

یا مستقیم با `unittest`:

```bash
python -m unittest discover -s tests -v
```

مجموعهٔ تست‌ها شامل **۴۴ تست واحد** در ۶ فایل داخل پوشهٔ `tests/` است.

---

## مثال برنامه و خروجی

```text
FUNCTION add(a: NUMBER, b: NUMBER) {
    RETURN a + b;
}

TEST "Addition Test" {
    INPUT first = 10;
    INPUT second = 20;
    EXPECT add(first, second) == 30;
}

RUN "Addition Test";
```

خروجی با `--run`:

```text
PASS: Addition Test
```

خروجی نمونهٔ شکست (`python src/main.py --run examples/fail.mini`):

```text
FAIL: addition fails
  EXPECT at line 4, column 12: expected TRUE, actual FALSE
```

---

## تصمیم‌های طراحی زبان

- کلمات کلیدی به حروف بزرگ و کوچک حساس هستند (`FUNCTION` کلمه کلیدی است، `function` شناسه است).
- مقادیر بولی به‌صورت `TRUE` و `FALSE` نوشته می‌شوند.
- عملگرهای منطقی `AND`، `OR` و `!` پشتیبانی نمی‌شوند.
- مقایسه‌ها و برابری‌های زنجیره‌ای (`1 < 2 < 3`، `1 == 2 == 3`) از نظر نحوی نامعتبرند.
- قواعد Comment تعریف نشده است؛ بنابراین نباید از `#` یا `//` در برنامه‌های QUTest استفاده شود.
- هر بلوک شرط و هر تکرار حلقه محیط محلی جدید دارد؛ `SET` نزدیک‌ترین متغیر هم‌نام را تغییر می‌دهد.
- فراخوانی تابع پیش از تعریف آن مجاز است؛ `RUN` باید پس از تعریف `TEST` بیاید.
- نوع متغیر بدون اعلان از مقدار اولیه استنتاج می‌شود؛ نوع‌های نامشخص (مثل پارامترهای بدون نوع) در زمان اجرا بررسی می‌شوند.
- `RETURN` فقط داخل تابع مجاز است و تابعی که مقدار برمی‌گرداند باید در تمام مسیرها مقدار سازگار برگرداند.

---

## تقسیم کار اعضای گروه

| عضو گروه | بخش‌های اصلی |
|---|---|
| **mhmdjvad** | طراحی گرامر و قرارداد زبان ([docs/language_contract.md](docs/language_contract.md))، Lexer (`tokens.py`، `lexer.py`)، AST (`ast_nodes.py`)، Parser (`parser.py`)، تست‌های `test_parser.py`، برنامه‌های نمونه و مستندات |
| **AliSalsali** | تحلیل‌گر معنایی (`semantic.py`)، مفسر tree-walking (`interpreter.py`)، تست‌های `test_semantic.py` و `test_interpreter.py` و گزینه‌های `--check` و `--run` |
| **porya13** | مدل‌های دامنهٔ تست (`TestCase` و `TestResult` در `domain.py`)، گزارش خط/ستون شکست `EXPECT` در CLI، تست‌های `test_domain.py` و `test_integration.py` و نمونه‌های `pass.mini` و `fail.mini` |

---

## مستندات

- [docs/Final Explaination.md](docs/Final%20Explaination.md) ([نسخه PDF](docs/Final%20Explaination.pdf)): **مرجع اصلی توضیحات پروژه** — تمام توضیحات مربوط به کدهای پروژه (`src/` و `tests/`)، معماری، نحوه اجرا، کدهای خروج، تصمیم‌های طراحی و نمونه خروجی‌های واقعی در این مسیر قرار دارد.
- [docs/Grammers.md](docs/Grammers.md): سند طراحی گرامر زبان (فارسی)
- [docs/language_contract.md](docs/language_contract.md): قرارداد فنی زبان، EBNF، Tokenها، AST، Parser و جزئیات Semantic/Interpreter

---

## استفاده از ابزارهای هوش مصنوعی

در این پروژه، پیاده‌سازی کدها با کمک Agentهای هوش مصنوعی (**Antigravity** و **Codex**) انجام شده است. مدیریت کدها، مدیریت تسک‌ها، طراحی معماری و ساختار پروژه، تصمیم‌گیری‌های فنی و طراحی کلی زبان و مفسر تماماً بر عهدهٔ اعضای تیم بوده است.

با تشکر ویژه از دستیار porya13، **E.D.I.T.H**، که نقش مؤثری در هماهنگی بین اعضای تیم داشت.