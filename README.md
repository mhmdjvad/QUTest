# QUTest

**QUTest** یک زبان دامنه‌محور (DSL) کوچک برای تعریف، سازمان‌دهی و اجرای تست‌های نرم‌افزاری است. این پروژه برای درس «طراحی زبان‌های برنامه‌نویسی» (موضوع شماره ۸: Software Testing DSL) با **Python 3** پیاده‌سازی شده است.

> **وضعیت فعلی پروژه (شاخهٔ `cleanup/simplify`):** تمام مراحل اصلی زبان شامل **Lexer**، **AST**، **Parser**، **Semantic Analyzer**، **Interpreter** واقعی (بدون `eval`/`exec`) و مدل‌های **TestCase / TestResult** با ساده‌ترین ساختار ممکن پیاده‌سازی و پاک‌سازی شده‌اند.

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
- **خطاهای اختصاصی (`src/semantic.py` — تعریف واحد):**
  - `DuplicateTestError` — تعریف تکراری تستی با نام یکسان
  - `UnknownTestError` — ارجاع به تست تعریف‌نشده در دستور `RUN`

---

## معماری فعلی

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
- **Interpreter (`src/interpreter.py`):** مفسر واقعی tree-walking (بدون `eval`/`exec`) با `ChainMap` برای محیط محلی مستقل، مدیریت `TestCase` / `TestResult` به‌صورت مستقیم و گزارش `InterpreterError` (شامل خط و ستون دقیق برای `EXPECT` غیربولی پویا)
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
│   ├── test_lexer.py       # تست‌های Lexer (تست معتبر و خطاها با موقعیت دقیق)
│   ├── test_parser.py      # تست‌های Parser (۲۳ تست)
│   ├── test_semantic.py    # تست‌های Semantic Analyzer (۵ تست)
│   ├── test_interpreter.py # تست‌های Interpreter (۸ تست)
│   ├── test_domain.py      # تست‌های TestCase، TestResult، خطاها و ایزوله‌سازی (۴ تست)
│   └── test_integration.py # تست‌های یکپارچه‌سازی CLI (۲ تست)
├── examples/
│   ├── lexer_test.mini     # برنامهٔ دودآزمای کامل شامل چاپ، شرط، حلقه و تست
│   ├── example_1.qut       # نمونهٔ ۱: محاسبه قیمت کل با تابع و تست
│   ├── example_2.qut       # نمونهٔ ۲: محاسبه مجموع با WHILE، IF/ELSE و چند تست
│   ├── pass.mini           # نمونهٔ تست موفق
│   └── fail.mini           # نمونهٔ تست ناموفق (نمایش خط/ستون EXPECT)
├── docs/
│   ├── Grammers.md             # سند اولیهٔ طراحی گرامر (فارسی)
│   └── language_contract.md    # قرارداد کامل زبان، EBNF، Tokenها، AST و Parser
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
python src/main.py --run examples/example_1.qut
python src/main.py --run examples/example_2.qut
python src/main.py --run examples/pass.mini
python src/main.py --run examples/fail.mini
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

| عضو گروه | بخش‌های پیاده‌سازی‌شده |
|---|---|
| **محمدجواد (`mhmdjvad`)** | طراحی اولیهٔ گرامر، قرارداد زبان ([language_contract.md](docs/language_contract.md))، `tokens.py`، `lexer.py`، `ast_nodes.py`، `parser.py`، `tests/test_parser.py`، برنامه‌های نمونه (`example_1.qut`، `example_2.qut`، `lexer_test.mini`) و مستندات |
| **علی (`ali`)** | تحلیل‌گر معنایی (`semantic.py`)، مفسر tree-walking (`interpreter.py`)، تست‌های `test_semantic.py` و `test_interpreter.py` و گزینه‌های `--check` و `--run` |
| **پوریا (`porya`)** | مدل‌های دامنهٔ تست (`TestCase`، `TestResult` در `domain.py`)، گزارش خط/ستون شکست `EXPECT` در CLI، تست‌های `test_domain.py` و `test_integration.py` و نمونه‌های `pass.mini` و `fail.mini` |

---

## کارهای باقی‌مانده تا تحویل نهایی

1. **افزودن ۴ فایل نمونهٔ مجزا برای ارزیابی خطاها (بخش ۶ صورت پروژه):** خطای واژگانی، نحوی، معنایی و زمان اجرا.
2. **تکمیل بخش اعلام ابزارهای هوش مصنوعی (بخش ۷ صورت پروژه):** ثبت دقیق ابزارها و بخش‌های کمکی توسط اعضای گروه.
3. **به‌روزرسانی یادداشت‌های وضعیت قدیمی** در [docs/language_contract.md](docs/language_contract.md) و هماهنگ‌سازی فرمت خروجی در [docs/Grammers.md](docs/Grammers.md) در صورت نیاز.

---

## مستندات

- [docs/Grammers.md](docs/Grammers.md): سند اولیهٔ گرامر و طراحی زبان (فارسی)
- [docs/language_contract.md](docs/language_contract.md): قرارداد فنی زبان، EBNF، Tokenها، AST و مشخصات Parser

---

## ابزارهای هوش مصنوعی

مطابق بخش ۷ صورت پروژه، نام دقیق ابزارهای هوش مصنوعی استفاده‌شده و بخش‌هایی که در آن‌ها کمک گرفته شده باید پیش از تحویل نهایی به‌صورت شفاف توسط اعضای گروه در این بخش ثبت شود. (برای نمونه، نام شاخه‌های `codex/...` در تاریخچهٔ مخزن نشان‌دهندهٔ استفاده از Codex است؛ لطفاً پیش از ارائه، جزئیات دقیق کاربرد ابزارها برای هر بخش را تکمیل کنید.) مسئولیت کامل صحت طراحی، کد و دفاع فنی در جلسهٔ ارائه بر عهدهٔ اعضای گروه است.
