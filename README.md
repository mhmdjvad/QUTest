# QUTest

**QUTest** یک زبان دامنه‌محور (DSL) کوچک برای تعریف، سازمان‌دهی و اجرای تست‌های نرم‌افزاری است. این پروژه برای درس «طراحی زبان‌های برنامه‌نویسی» (موضوع شماره ۸: Software Testing DSL) با **Python 3** پیاده‌سازی شده است.

> **وضعیت فعلی پروژه (شاخهٔ `final-integration`):** تمام مراحل اصلی زبان شامل **Lexer**، **AST**، **Parser**، **Semantic Analyzer**، **Interpreter** (به‌صورت واقعی و بدون `eval`/`exec`) و **Test Runner** (`TestCase` / `TestResult` / گزارش خط و ستون `EXPECT` شکست‌خورده) پیاده‌سازی و یکپارچه شده‌اند. برنامه به‌صورت کامل از طریق CLI قابل تحلیل و اجراست.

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
| `TEST "name" { ... }` | تعریف یک سناریوی تست (`TESTCASE`) در سطح بالای برنامه |
| `INPUT name = expression;` | تعریف ورودی محلی داخل بلوک `TEST` |
| `EXPECT expression;` | بررسی شرط بولی داخل بلوک `TEST` و ثبت نتیجه در `TESTRESULT` |
| `RUN "name";` | اجرای تست تعریف‌شده با محیط محلی مستقل در سطح بالای برنامه |

### مدل‌ها و خطاهای اختصاصی حوزه

- **مدل‌های داخلی (`src/domain.py`):**
  - `TestCase(name, body)` — نمایندهٔ یک تست ثبت‌شده
  - `TestResult(name, passed, failures)` — نمایندهٔ نتیجهٔ اجرای تست (`PASS` / `FAIL`) به‌همراه لیست عبارت‌های `EXPECT` شکست‌خورده
- **خطاهای اختصاصی:**
  - `DuplicateTestError` — تعریف تکراری تستی با نام یکسان
  - `UnknownTestError` — ارجاع به تست تعریف‌نشده در دستور `RUN`

> **نکته فنی:** در وضعیت فعلی ادغام، این دو کلاس خطا هم در `src/semantic.py` (به‌عنوان زیرکلاس `SemanticError` با `line`/`column`) و هم در `src/domain.py` (به‌عنوان زیرکلاس `Exception`) تعریف شده‌اند. در اجرای عادی برنامه از طریق `Interpreter`، تحلیل معنایی پیش از اجرا خطا را پرتاب می‌کند.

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
   Interpreter (src/interpreter.py) <---> DomainAdapter (src/integration.py)
                                                 |
                                                 v
                                            TestDomain (src/domain.py)
```

اجزای پروژه:

- **Lexer (`src/tokens.py`, `src/lexer.py`):** تبدیل متن برنامه به توکن با موقعیت دقیق (`line`, `column`, `end_line`, `end_column`) و گزارش `LexerError`
- **AST (`src/ast_nodes.py`):** تعریف گره‌های درخت نحوی انتزاعی همراه با `SourceSpan`
- **Parser (`src/parser.py`):** تحلیل نحوی با روش Recursive Descent، ساخت AST، کنترل جایگاه `TEST`/`INPUT`/`EXPECT`/`RUN` و گزارش `ParserError`
- **Semantic Analyzer (`src/semantic.py`):** جدول نمادها، بررسی نام‌ها، Scope، نوع‌ها، فراخوانی‌ها، مسیرهای `RETURN`، نام‌های تکراری/ناموجود تست و گزارش `SemanticError`
- **Interpreter (`src/interpreter.py`):** مفسر واقعی tree-walking (بدون `eval`/`exec`) با محیط محلی مستقل (`ChainMap`)، پشتیبانی از بازگشت و مدیریت خطاهای زمان اجرا (`InterpreterError`)
- **Test Domain & Adapter (`src/domain.py`, `src/integration.py`):** نگهداری `TestCase` و `TestResult`، اجرای تمام `EXPECT`ها، ایزوله‌سازی محیط هر `RUN` و ثبت موقعیت عبارت‌های ناموفق
- **CLI (`src/main.py`):** رابط خط فرمان برای نمایش توکن/AST، بررسی معنایی (`--check`)، اجرای برنامه (`--run`) و اجرای تست‌های پروژه (`--tests-only`)

---

## ساختار پوشه‌ها

```text
QUTest/
├── src/
│   ├── tokens.py           # تعریف TokenType، کلمات کلیدی و کلاس Token
│   ├── lexer.py            # تحلیل‌گر واژگانی (Lexer)
│   ├── ast_nodes.py        # تعریف گره‌های AST و SourceSpan
│   ├── parser.py           # تحلیل‌گر نحوی (Recursive Descent Parser)
│   ├── semantic.py         # تحلیل‌گر معنایی و بررسی نوع‌ها
│   ├── interpreter.py      # مفسر tree-walking زبان
│   ├── domain.py           # TestCase، TestResult و TestDomain
│   ├── integration.py      # DomainAdapter (پل بین AST و TestDomain)
│   └── main.py             # CLI و اجرای تست‌های داخلی Lexer و unittest
├── tests/
│   ├── test_parser.py      # تست‌های Parser (۲۳ تست)
│   ├── test_semantic.py    # تست‌های Semantic Analyzer (۵ تست)
│   ├── test_interpreter.py # تست‌های Interpreter (۸ تست)
│   ├── test_domain.py      # تست‌های TestDomain (۳ تست)
│   ├── test_integration.py # تست‌های یکپارچه‌سازی CLI (۲ تست)
│   └── contract_runtime.py # Runtime آزمایشی حداقلی برای تست قرارداد integration
├── examples/
│   ├── lexer_test.mini     # برنامهٔ دودآزمای کامل شامل چاپ، شرط، حلقه و تست
│   ├── example_1.qut       # نمونهٔ ۱: محاسبه قیمت کل با تابع و تست
│   ├── example_2.qut       # نمونهٔ ۲: محاسبه مجموع با WHILE، IF/ELSE و چند تست
│   ├── pass.mini           # نمونهٔ تست موفق
│   └── fail.mini           # نمونهٔ تست ناموفق (نمایش خط/ستون EXPECT)
├── docs/
│   ├── Grammers.md             # سند اولیهٔ طراحی گرامر (فارسی)
│   ├── language_contract.md    # قرارداد کامل زبان، EBNF، Tokenها، AST و Parser
│   └── domain-integration.md   # قرارداد اولیهٔ اتصال دامنه به Runtime
└── README.md
```

---

## پیش‌نیازها

- **Python 3.10** یا بالاتر (آزمایش‌شده روی Python 3.12)
- بدون نیاز به نصب هیچ کتابخانهٔ خارجی

---

## راه‌اندازی و اجرا

تمام دستورها را از پوشهٔ اصلی `QUTest` اجرا کنید.

### ۱. اجرای پیش‌فرض (تحلیل نمونهٔ پیش‌فرض + اجرای تمام تست‌ها)

```bash
python src/main.py
```

فایل `examples/lexer_test.mini` را توکن‌سازی و Parse می‌کند، توکن‌ها و AST را چاپ می‌کند و سپس تست‌های Lexer و Unit Testها را اجرا می‌کند.

### ۲. نمایش توکن‌ها و AST یک فایل دلخواه

```bash
python src/main.py examples/example_1.qut
python src/main.py examples/example_2.qut
```

### ۳. بررسی معنایی بدون اجرا (`--check`)

```bash
python src/main.py --check examples/example_2.qut
```

در صورت نبود خطا، پیام `Semantic analysis passed` با کد خروج `0` نمایش داده می‌شود.

### ۴. اجرای واقعی برنامه (`--run`)

```bash
python src/main.py --run examples/example_1.qut
python src/main.py --run examples/example_2.qut
python src/main.py --run examples/pass.mini
python src/main.py --run examples/fail.mini
```

اگر مسیری داده نشود، فایل پیش‌فرض `examples/lexer_test.mini` اجرا می‌شود. برای تست یک Runtime دلخواه سازگار با `create_runtime()` نیز می‌توان از `--runtime MODULE` همراه با `--run` استفاده کرد.

**کدهای خروج در حالت `--run`:**
- `0`: تمام تست‌های اجراشده `PASS` شدند
- `1`: حداقل یک تست `FAIL` شد
- `2`: خطای اجرا/ورودی/تحلیل (واژگانی، نحوی، معنایی یا زمان اجرا)

### ۵. اجرای تست‌های پروژه

```bash
python src/main.py --tests-only
```

یا اجرای مستقیم unittestها:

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

## وضعیت تست‌ها

- **Lexer (`run_lexer_tests` در `src/main.py`):** **۱۷/۱۷ PASS**
- **Parser (`tests/test_parser.py`):** **۲۳/۲۳ PASS**
- **Semantic Analyzer (`tests/test_semantic.py`):** **۵/۵ PASS**
- **Interpreter (`tests/test_interpreter.py`):** **۸/۸ PASS**
- **TestDomain (`tests/test_domain.py`):** **۳/۳ PASS**
- **CLI Integration (`tests/test_integration.py`):** **۱/۲ PASS**
  - تست `test_runtime_is_required_and_errors_are_distinct` (خط ۲۷) به‌دلیل قدیمی‌بودن assertion مربوط به عدم وجود مفسر پیش‌فرض در نسخهٔ قبلی FAIL می‌شود و نیاز به به‌روزرسانی دارد.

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

## تقسیم کار اعضای گروه (بر اساس تاریخچهٔ Git)

| عضو گروه | بخش‌های پیاده‌سازی‌شده |
|---|---|
| **محمدجواد (`mhmdjvad`)** | طراحی اولیهٔ گرامر، قرارداد زبان ([language_contract.md](docs/language_contract.md))، `tokens.py`، `lexer.py`، `ast_nodes.py`، `parser.py`، `tests/test_parser.py`، برنامه‌های نمونه (`example_1.qut`، `example_2.qut`، `lexer_test.mini`) و مستندات |
| **علی (`ali`)** | پیاده‌سازی تحلیل‌گر معنایی (`semantic.py`)، مفسر tree-walking (`interpreter.py`)، تست‌های واحد (`test_semantic.py`، `test_interpreter.py`) و افزودن حالت `--check` و `--run` |
| **پوریا (`porya`)** | پیاده‌سازی مدل‌ها و منطق دامنهٔ تست (`domain.py`: `TestCase`، `TestResult`، `TestDomain`)، `integration.py` (`DomainAdapter`)، گزارش خط/ستون شکست `EXPECT` در CLI، تست‌های `test_domain.py` و `test_integration.py` و نمونه‌های `pass.mini` و `fail.mini` |

---

## کارهای باقی‌مانده تا تحویل نهایی

1. **افزودن ۴ فایل نمونهٔ مجزا برای ارزیابی خطاها (بخش ۶ صورت پروژه):**
   - ۱ فایل نمونه برای خطای واژگانی (Lexical)
   - ۱ فایل نمونه برای خطای نحوی (Syntax)
   - ۱ فایل نمونه برای خطای معنایی (Semantic)
   - ۱ فایل نمونه برای خطای زمان اجرا (Runtime)
2. **اصلاح موارد جزئی یکپارچه‌سازی و مستندات:**
   - به‌روزرسانی تست قدیمی `test_runtime_is_required_and_errors_are_distinct` در `tests/test_integration.py`
   - به‌روزرسانی `docs/domain-integration.md` (حذف عبارت قدیمی `no interpreter is bundled`) و بخش وضعیت در `docs/language_contract.md`
   - یکپارچه‌سازی `DuplicateTestError` و `UnknownTestError` در یک ماژول مشترک (و تبدیل `TypeError` داخل `TestDomain.expect` به `InterpreterError` با شماره خط/ستون)
3. **تکمیل اعلام ابزارهای هوش مصنوعی (بخش ۷ صورت پروژه):** درج دقیق ابزارهای استفاده‌شده و بخش‌هایی که در آن‌ها کمک گرفته شده است.

---

## مستندات

- [docs/Grammers.md](docs/Grammers.md): سند اولیهٔ گرامر و طراحی زبان (فارسی)
- [docs/language_contract.md](docs/language_contract.md): قرارداد فنی زبان، EBNF، Tokenها، AST و مشخصات Parser
- [docs/domain-integration.md](docs/domain-integration.md): قرارداد اتصال دامنهٔ تست به Runtime (نیازمند به‌روزرسانی)

---

## ابزارهای هوش مصنوعی

مطابق بخش ۷ صورت پروژه، نام دقیق ابزارهای هوش مصنوعی استفاده‌شده و بخش‌هایی که در آن‌ها کمک گرفته شده باید پیش از تحویل نهایی به‌صورت شفاف توسط اعضای گروه در این بخش ثبت شود. (برای نمونه، نام شاخه‌های `codex/...` در تاریخچهٔ مخزن نشان‌دهندهٔ استفاده از Codex است؛ لطفاً پیش از ارائه، جزئیات دقیق کاربرد ابزارها برای هر بخش را تکمیل کنید.) مسئولیت کامل صحت طراحی، کد و دفاع فنی در جلسهٔ ارائه بر عهدهٔ اعضای گروه است.
