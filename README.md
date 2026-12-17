# QUTest — مرحله ۱: تحلیلگر واژگانی (Lexer)

پروژه درس طراحی زبان‌های برنامه‌نویسی (موضوع: **Software Testing DSL**).  
در این مرحله فقط **Lexer (تحلیلگر واژگانی)** پیاده‌سازی شده است و هنوز بخش‌های Parser و Interpreter اضافه نشده‌اند.

## ساختار فایل‌ها

```text
QUTest/
├── src/
│   ├── tokens.py             # تعریف TokenType، جدول کلمات کلیدی و کلاس Token
│   ├── lexer.py              # پیاده‌سازی شیءگرای Lexer به‌صورت کاراکتر به کاراکتر و LexerError
│   └── main.py               # اجرای Lexer روی فایل نمونه، چاپ Tokenها و اجرای تست‌های خطا
├── examples/
│   └── lexer_test.mini       # فایل نمونه شامل کلمات کلیدی و دستورات اختصاصی QUTest
├── docs/
│   └── Grammers.md           # مستند گرامر زبان QUTest
└── README.md
```

## پیش‌نیاز

- Python 3.10 یا بالاتر (بدون نیاز به هیچ کتابخانه خارجی)

## نحوه اجرا

از داخل پوشه `QUTest` دستورات زیر را اجرا کنید:

```bash
# اجرای پیش‌فرض: تحلیل فایل نمونه examples/lexer_test.mini و اجرای تست‌های Lexer
python src/main.py

# یا به‌صورت ماژول پایتون
python -m src.main

# تحلیل یک فایل دلخواه
python src/main.py examples/lexer_test.mini

# اجرای فقط تست‌های واحد و ورودی‌های نامعتبر Lexer
python src/main.py --tests-only
```
