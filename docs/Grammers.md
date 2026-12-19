# سند طراحی گرامر و دستورات زبان QUTest
**درس:** طراحی زبان‌های برنامه‌نویسی  
**موضوع شماره ۸:** Software Testing DSL  
**نام زبان:** QUTest  
**زبان پیاده‌سازی مفسر:** Python  
**نسخه سند:** 1.1

---

## ۱. معرفی زبان

QUTest یک زبان دامنه‌محور (Domain-Specific Language) ساده برای تعریف و اجرای تست‌های نرم‌افزاری است.

هدف این زبان فراهم کردن امکان تعریف تست، تعیین ورودی‌ها، مشخص کردن خروجی مورد انتظار و بررسی صحت نتیجه اجرای تست است.

مفسر زبان QUTest با استفاده از Python پیاده‌سازی می‌شود و وظیفه تحلیل و اجرای برنامه‌های نوشته‌شده با این زبان را بر عهده دارد.

## ۲. انواع داده

زبان QUTest از سه نوع داده پایه مطابق گرامر مشترک پروژه پشتیبانی می‌کند:

| نوع داده | توضیح | نمونه |
|---|---|---|
| NUMBER | اعداد صحیح و اعشاری | `25` |
| STRING | رشته‌های متنی | `"Hello"` |
| BOOLEAN | مقادیر منطقی | `TRUE` و `FALSE` |

علاوه بر انواع داده پایه، دو مفهوم اختصاصی در حوزه تست نرم‌افزار تعریف می‌شوند:

- **TESTCASE:** نماینده یک مورد آزمایش شامل نام تست و دستورات مربوط به آن.
- **TESTRESULT:** نماینده نتیجه اجرای یک تست که وضعیت موفقیت یا شکست آن را نگهداری می‌کند.

این دو مفهوم به‌عنوان ساختارهای داخلی مفسر پیاده‌سازی می‌شوند و نیازی به تعریف نوع داده جدید در Syntax زبان ندارند.

## ۳. گرامر پایه مشترک

تمام قواعد زیر مطابق گرامر پایه تعیین‌شده توسط استاد هستند و باید در زبان QUTest پیاده‌سازی شوند.

### ۳.۱. ساختار کلی برنامه

```ebnf
program ::= declaration*

declaration ::= function_decl | statement
```

### ۳.۲. تعریف تابع

```ebnf
function_decl ::= "FUNCTION" IDENTIFIER
                  "(" parameters? ")"
                  block

parameters ::= parameter ("," parameter)*

parameter ::= IDENTIFIER (":" type)?
```

### ۳.۳. انواع داده

```ebnf
type ::= "NUMBER"
       | "STRING"
       | "BOOLEAN"
```

### ۳.۴. بلوک دستورات

```ebnf
block ::= "{"
          statement*
          "}"
```

### ۳.۵. دستورات پایه

```ebnf
statement ::= variable_decl
            | assignment
            | if_statement
            | while_statement
            | repeat_statement
            | print_statement
            | return_statement
            | expression_statement
            | domain_statement
```

### ۳.۶. تعریف متغیر

```ebnf
variable_decl ::= "LET" IDENTIFIER
                  (":" type)?
                  "=" expression
                  ";"
```

### ۳.۷. تغییر مقدار متغیر

```ebnf
assignment ::= "SET" IDENTIFIER
               "=" expression
               ";"
```

### ۳.۸. دستور شرطی

```ebnf
if_statement ::= "IF" "(" expression ")"
                 block
                 ("ELSE" block)?
```

### ۳.۹. حلقه WHILE

```ebnf
while_statement ::= "WHILE" "(" expression ")"
                    block
```

### ۳.۱۰. حلقه REPEAT

```ebnf
repeat_statement ::= "REPEAT" "(" expression ")"
                     block
```

### ۳.۱۱. چاپ خروجی

```ebnf
print_statement ::= "PRINT" "(" expression ")" ";"
```

### ۳.۱۲. دستور RETURN

```ebnf
return_statement ::= "RETURN" expression? ";"
```

### ۳.۱۳. فراخوانی تابع

```ebnf
expression_statement ::= function_call ";"

function_call ::= IDENTIFIER
                  "(" arguments? ")"

arguments ::= expression
              ("," expression)*
```

### ۳.۱۴. عبارات و مقادیر اولیه

```ebnf
primary ::= function_call
          | NUMBER_LITERAL
          | STRING_LITERAL
          | BOOLEAN_LITERAL
          | IDENTIFIER
          | "(" expression ")"
```

قواعد مربوط به `expression`، تقدم عملگرها و عدم شرکت‌پذیری مقایسه‌ها مطابق تعریف گرامر مشترک و جزئیات کامل در [language_contract.md](language_contract.md) پشتیبانی می‌شود. عملگرهای منطقی (`AND`، `OR`، `!`) در این نسخه وجود ندارند و عملگر `+` برای الحاق دو رشته نیز پشتیبانی می‌شود.

---

## ۴. گرامر اختصاصی QUTest

برای توسعه زبان متناسب با حوزه Software Testing، چهار دستور اختصاصی طراحی می‌شوند:

1. TEST
2. INPUT
3. EXPECT
4. RUN

### ۴.۱. دستور TEST

**کاربرد:** تعریف یک مورد آزمایش جدید.

**ساختار:**

```ebnf
test_decl ::= "TEST" STRING_LITERAL block
```

**نمونه:**

```text
TEST "Addition Test" {
    INPUT a = 10;
    INPUT b = 20;
    EXPECT a + b == 30;
}
```

هر تست دارای یک نام مشخص و یک بلوک شامل دستورات مربوط به آن است.

### ۴.۲. دستور INPUT

**کاربرد:** تعریف ورودی مورد استفاده در یک تست.

**ساختار:**

```ebnf
input_decl ::= "INPUT" IDENTIFIER
               "=" expression
               ";"
```

**نمونه:**

```text
INPUT a = 10;
INPUT b = 20;
INPUT name = "Ali";
```

مقدار ورودی می‌تواند از نوع NUMBER، STRING یا BOOLEAN باشد.

### ۴.۳. دستور EXPECT

**کاربرد:** تعیین نتیجه مورد انتظار و بررسی صحت نتیجه واقعی.

**ساختار:**

```ebnf
expect_stmt ::= "EXPECT" expression ";"
```

**نمونه:**

```text
EXPECT a + b == 30;
EXPECT name == "Ali";
EXPECT TRUE;
```

عبارت پس از EXPECT باید در زمان اجرا به یک مقدار BOOLEAN ارزیابی شود.

در صورت TRUE بودن نتیجه، تست موفق و در صورت FALSE بودن، تست ناموفق خواهد بود.

### ۴.۴. دستور RUN

**کاربرد:** اجرای یک تست تعریف‌شده.

**ساختار:**

```ebnf
run_stmt ::= "RUN" STRING_LITERAL ";"
```

**نمونه:**

```text
RUN "Addition Test";
```

با اجرای این دستور، مفسر تست موردنظر را پیدا کرده و دستورات آن را اجرا می‌کند.

در صورت تعریف نشدن تست، خطای اختصاصی مربوط به تست ناشناخته ایجاد می‌شود.

---

## ۵. گرامر نهایی توسعه‌یافته

با اضافه شدن دستورات اختصاصی، قاعده `domain_statement` به شکل زیر توسعه می‌یابد:

```ebnf
domain_statement ::= test_decl
                   | input_decl
                   | expect_stmt
                   | run_stmt
```

بنابراین ساختار نهایی دستورها به شکل زیر خواهد بود:

```ebnf
statement ::= variable_decl
            | assignment
            | if_statement
            | while_statement
            | repeat_statement
            | print_statement
            | return_statement
            | expression_statement
            | domain_statement
```

سایر قواعد گرامر پایه بدون تغییر باقی می‌مانند.

---

## ۶. قواعد معنایی دستورات اختصاصی

علاوه بر قواعد نحوی، دستورات اختصاصی دارای محدودیت‌های معنایی زیر هستند:

| دستور | قواعد معنایی |
|---|---|
| TEST | نام هر تست باید یکتا باشد. |
| INPUT | فقط داخل بلوک TEST قابل استفاده است. |
| EXPECT | فقط داخل بلوک TEST قابل استفاده است و نتیجه آن باید BOOLEAN باشد. |
| RUN | فقط برای اجرای تستی استفاده می‌شود که قبلاً تعریف شده باشد. |

همچنین:

- هر TEST باید یک نام رشته‌ای داشته باشد.
- هر TEST می‌تواند شامل یک یا چند INPUT و EXPECT باشد.
- تست‌ها هنگام تعریف اجرا نمی‌شوند و فقط با دستور RUN اجرا خواهند شد.
- در صورت شکست یکی از EXPECTها، نتیجه تست FAIL خواهد بود.
- در صورت موفقیت تمام EXPECTهای یک تست، نتیجه آن PASS خواهد بود.
- تست‌ها به ترتیب تعریف و اجرا مستقل هستند.

## ۷. خطاهای اختصاصی زبان

برای مدیریت خطاهای مرتبط با حوزه تست نرم‌افزار، دو خطای اختصاصی زیر تعریف می‌شوند:

### ۷.۱. DuplicateTestError

زمانی رخ می‌دهد که کاربر دو تست با نام یکسان تعریف کند.

مثال:

```text
TEST "Addition" {
    EXPECT 2 + 2 == 4;
}

TEST "Addition" {
    EXPECT 3 + 3 == 6;
}
```

پیام خطای مفسر (همراه با شماره خط و ستون):

```text
DuplicateTestError: Duplicate test 'Addition' at line 5, column 1
```

### ۷.۲. UnknownTestError

زمانی رخ می‌دهد که کاربر قصد اجرای تستی را داشته باشد که قبلاً تعریف نشده است.

مثال:

```text
RUN "Login Test";
```

در حالی که تستی با نام Login Test تعریف نشده باشد.

پیام خطای مفسر (همراه با شماره خط و ستون):

```text
UnknownTestError: Unknown test 'Login Test' at line 1, column 1
```

---

## ۸. نمونه برنامه کامل با زبان QUTest

نمونه زیر نحوه استفاده از دستورات پایه و اختصاصی زبان را نشان می‌دهد:

```text
FUNCTION add(a: NUMBER, b: NUMBER) {
    RETURN a + b;
}

TEST "Addition Test" {
    INPUT x = 10;
    INPUT y = 20;

    EXPECT add(x, y) == 30;
}

TEST "Subtraction Test" {
    INPUT x = 20;
    INPUT y = 10;

    EXPECT x - y == 10;
}

RUN "Addition Test";
RUN "Subtraction Test";
```

خروجی واقعی اجرا با `python src/main.py --run`:

```text
PASS: Addition Test
PASS: Subtraction Test
```

در صورت شکست یک یا چند انتظار در تست، خروجی به‌صورت زیر همراه با موقعیت دقیق خط و ستون نمایش داده می‌شود:

```text
FAIL: addition fails
  EXPECT at line 4, column 12: expected TRUE, actual FALSE
```

---

## ۹. جمع‌بندی مشخصات زبان

| ویژگی | مشخصات نهایی |
|---|---|
| نام زبان | QUTest |
| حوزه کاربرد | Software Testing |
| زبان پیاده‌سازی | Python |
| گرامر پایه | گرامر مشترک استاد |
| تعداد دستورات اختصاصی | ۴ |
| دستورات اختصاصی | TEST, INPUT, EXPECT, RUN |
| انواع داده پایه | NUMBER, STRING, BOOLEAN |
| مفاهیم اختصاصی | `TestCase`, `TestResult` |
| خطاهای اختصاصی | DuplicateTestError, UnknownTestError |
| نوع اجرای برنامه | Interpreter |
| محیط اجرا | Command Line |

**هدف نهایی:** پیاده‌سازی یک مفسر واقعی (بدون `eval`/`exec`) که برنامه‌های نوشته‌شده با QUTest را دریافت، تحلیل و اجرا کند و نتیجهٔ تست‌ها را نمایش دهد. جزئیات دقیق فنی (EBNF کامل، جدول Tokenها، ساختار AST، Parser، Semantic Analyzer و Interpreter) در [language_contract.md](language_contract.md) آمده است.