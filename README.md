# دستیار فارسی لینوکس | LibreChat

پروژهٔ **LibreChat** یک دستیار فارسی برای پاسخ به پرسش‌های مربوط به لینوکس، نرم‌افزار آزاد و فرمان‌های ترمینال است. این دستیار با روش بازیابی و تولید پاسخ (`RAG`)، بخش‌های مرتبط اسناد را با مدل `multilingual-e5-small` از نمایهٔ `SQLite` پیدا می‌کند و با استفاده از `Groq` پاسخ مستند می‌سازد. پاسخ می‌تواند شامل توضیح فارسی، فرمان پیشنهادی و منابع باشد.

بک‌اند با `Python` و `FastAPI` پیاده‌سازی شده و با `Uvicorn` اجرا می‌شود. رابط وب نیز با `HTML`، `CSS` و `JavaScript` ساخته شده است.

</div>

## اجرای پروژه پس از دریافت مخزن

### ۱. نصب وابستگی‌ها

به Python 3.10 یا جدیدتر نیاز دارید. بعد از `git clone`، وارد پوشهٔ پروژه شوید و دستورها را از همان جایی اجرا کنید که `pyproject.toml` در آن است. نصب وابستگی‌ها، دریافت منابع آنلاین و استفاده از Groq به اینترنت نیاز دارند.

**ویندوز، در PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

اگر از قبل محیط Conda دارید، در یک PowerShell تازه فقط همان محیط را فعال کنید. برای مثال، برای محیط `test`، به‌جای دو دستور اول `conda activate test` را بزنید و دو دستور بعدی را اجرا کنید. در صورت مشکل با فعال‌سازی `.venv`، در دستورهای ویندوز به‌جای `python` از `.\.venv\Scripts\python.exe` استفاده کنید.

**لینوکس یا macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
[ -e .env ] || cp .env.example .env
```

### ۲. آماده کردن نمایهٔ داده

**اگر نمایهٔ سازگار دارید**، فایل `vector_index.sqlite` را در `data/` بگذارید و مستقیم به مرحلهٔ ۳ بروید. اگر `data/models/` را هم دارید، آن را کپی کنید تا فایل‌های مدل دوباره دریافت نشوند.

**اگر تازه پروژه را دریافت کرده‌اید**، فایل `raw_data.zip` را از بخش **Assets** در **Releases** مخزن دانلود کنید. این فایل شامل PDF فارسی «فقط برای تفریح» و صفحات HTML آرشیو استالمن است. محتوای ZIP را مستقیم در `data/` استخراج کنید. اگر فایل را در پوشهٔ Downloads ذخیره کرده‌اید، از ریشهٔ پروژه دستور مربوط به سیستم خود را اجرا کنید.

**ویندوز، در PowerShell**

```powershell
python -m zipfile -e "$env:USERPROFILE\Downloads\raw_data.zip" .\data
```

**لینوکس یا macOS**

```bash
python -m zipfile -e "$HOME/Downloads/raw_data.zip" data
```

اگر ZIP را جای دیگری ذخیره کرده‌اید، مسیر ورودی دستور را عوض کنید. پس از استخراج، مسیرها باید به شکل زیر باشند.

| مسیر | محتوا |
| --- | --- |
| `data/justforfun_persian.pdf` | فایل PDF |
| `data/html/` | فایل‌های `.html` آرشیو استالمن |

اگر این منابع را از قبل دارید، می‌توانید آن‌ها را مستقیم در همین مسیرها قرار دهید. مرحلهٔ `load` منابع محلی را می‌خواند و «لینوکس و زندگی»، مقاله‌های منتخب ویکی‌پدیای فارسی و صفحات tldr را از اینترنت دریافت می‌کند. سپس این چهار دستور را به‌ترتیب اجرا کنید.

```bash
python -m librechat load
python -m librechat prepare
python -m librechat chunk
python -m librechat index
```

| مرحله | خروجی در `data/` |
| --- | --- |
| `load` | `documents.jsonl` |
| `prepare` | `clean_documents.jsonl` |
| `chunk` | `chunks.jsonl` |
| `index` | `vector_index.sqlite` |

اگر `chunks.jsonl` را دارید، از `index` شروع کنید. نخستین نمایه‌سازی یا بازیابی در صورت نبود فایل‌های معتبر مدل، آن‌ها را دریافت می‌کند. وزن اصلی مدل حدود ۴۷۱ مگابایت است و روی CPU هم اجرا می‌شود.

برای دیدن اولین خروجی، قبل از تنظیم کلید Groq، یک بازیابی آزمایشی اجرا کنید.

```bash
python -m librechat retrieve "show free disk space" --source tldr --top-k 3
```

ترمینال حداکثر سه قطعهٔ مرتبط را همراه با عنوان، امتیاز و نشانی منبع نمایش می‌دهد.

### ۳. تنظیم کلید Groq

فایل `.env` باید کنار `pyproject.toml` باشد. مقدار نمونه را با کلید واقعی خودتان جایگزین کنید.

```dotenv
GROQ_API_KEY=your_groq_api_key
```

اگر نمایه و مدل را بیرون از `data/` نگه می‌دارید، مسیر پوشهٔ داده را هم در `.env` وارد کنید. مسیرهای نسبی از پوشه‌ای محاسبه می‌شوند که سرور را از آن اجرا می‌کنید. نمونهٔ مسیر ویندوز برای پوشه‌ای با فاصله در نام به این شکل است.

```dotenv
LIBRECHAT_DATA_DIR="D:/Path With Spaces/librechat-data"
```

### ۴. اجرای سرور و باز کردن چت

از ریشهٔ پروژه، در همان محیطی که وابستگی‌ها را نصب کرده‌اید، اجرا کنید.

```bash
python -m uvicorn librechat.api:app --env-file .env --port 8000
```

گزینهٔ `--env-file .env` کلید و مسیر داده را از فایل تنظیمات می‌خواند. در لاگ آغاز به کار، پیام `Loading environment from ...` را بررسی کنید. اگر `.env` را تغییر دادید، سرور را با `Ctrl+C` متوقف و دوباره با همین دستور اجرا کنید. هنگام توسعه می‌توانید `--reload` را به فرمان اضافه کنید تا سرور پس از تغییر کد پایتون دوباره بارگذاری شود.

- [رابط گفت‌وگو](http://127.0.0.1:8000/) را باز کنید و برای نمونه بپرسید «با چه دستوری فضای خالی دیسک را ببینم؟» یک پاسخ نمونه می‌تواند فرمان `df -h` را همراه با پیوند راهنمای `df` در tldr نمایش دهد.
- برای آزمایش مستقیم API، به [مستندات تعاملی](http://127.0.0.1:8000/docs) بروید و در بخش `POST /api/chat` روی **Try it out** بزنید.

### ۵. آزمایش API از PowerShell

```powershell
$body = @{ question = "با چه دستوری فضای خالی دیسک را ببینم؟" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/chat" -Method Post `
  -ContentType "application/json; charset=utf-8" `
  -Body ([System.Text.Encoding]::UTF8.GetBytes($body))
```

در بدنهٔ درخواست `question` باید متن غیرخالی باشد. پاسخ سه فیلد دارد. `answer` متن پاسخ است، `command` فرمان پیشنهادی یا `null` است و `sources` فهرست منابع است. هر منبع `id`، `title`، `url` و `page` دارد. درخواست‌ها جداگانه پردازش می‌شوند و متن پرسش و قطعه‌های بازیابی‌شده برای تولید پاسخ به Groq ارسال می‌شوند.

## اجرا از ترمینال و نوت‌بوک

```bash
python -m librechat retrieve "چقدر فضای خالی روی دیسک دارم؟" --source tldr --top-k 5
python -m librechat --data-dir "/path/to/data" retrieve "فضای خالی دیسک"
python -m librechat.answer "آزادی صفرم نرم‌افزار آزاد یعنی چه؟"
python -m librechat.evaluate
```

`retrieve` بخش‌های مرتبط منابع را چاپ می‌کند و به کلید Groq نیاز ندارد. `librechat.answer` پاسخ نهایی می‌دهد و اگر کلید در محیط ترمینال تنظیم نشده باشد، آن را هنگام اجرا می‌پرسد. `evaluate` کیفیت بازیابی را روی پرسش‌های نمونه با رتبهٔ منبع مورد انتظار و معیارهای `Hit@1` و `Hit@5` گزارش می‌کند. برای تعیین مسیر داده در مراحل `python -m librechat`، گزینهٔ `--data-dir` را قبل از نام مرحله بدهید. برای استفاده از یک مسیر در چند دستور، `LIBRECHAT_DATA_DIR` را در محیط همان ترمینال تنظیم کنید.

برای اجرای نوت‌بوک‌ها، پشتیبانی از کرنل پایتون را نصب کنید و همین محیط را در ویرایشگر به‌عنوان کرنل انتخاب کنید.

```bash
python -m pip install -e ".[notebooks]"
```

نوت‌بوک‌های ۱ تا ۴ نمایه را می‌سازند، نوت‌بوک ۵ بازیابی را نشان می‌دهد و نوت‌بوک ۶ پاسخ‌گویی با Groq را اجرا می‌کند. اگر نمایهٔ آماده دارید، از نوت‌بوک ۵ شروع کنید. برای مسیر سفارشی، مقدار `DATA_DIR` را در نوت‌بوک تنظیم کنید.

## عیب‌یابی

**خطای `503` و پیام «متغیر GROQ_API_KEY تنظیم نشده است»**

سرور را با `--env-file .env` اجرا کنید و مطمئن شوید که نام فایل دقیقاً `.env` است. این دستور فقط بررسی می‌کند که کلید در فایل قابل خواندن و غیرخالی باشد.

```powershell
python -c "from dotenv import dotenv_values; print(bool((dotenv_values('.env').get('GROQ_API_KEY') or '').strip()))"
```

اگر خروجی `False` است، نام فایل و خط `GROQ_API_KEY=...` را بررسی کنید. اگر خروجی `True` است و خطا ادامه دارد، مقدار همنام در نشست PowerShell می‌تواند روی مقدار فایل اولویت بگیرد. برای خواندن کلید از فایل، متغیر همان نشست را با دستور زیر پاک کنید و سرور را دوباره راه بیندازید.

```powershell
Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
```

**خطای `500` هنگام باز کردن صفحهٔ اصلی**

اگر در لاگ مسیر `librechat/index.html` آمده، بررسی کنید که `librechat/web/index.html` وجود دارد و مسیر `GET /` در `librechat/api.py` از `FileResponse(WEB_DIR / "index.html")` استفاده می‌کند. فایل‌های رابط در `librechat/web/` قرار دارند و CSS و JavaScript از مسیر `/static` بارگیری می‌شوند.

| نشانه | راه بررسی |
| --- | --- |
| `503` و پیام پیدا نشدن نمایه | وجود `vector_index.sqlite` را در `data/` یا مسیر `LIBRECHAT_DATA_DIR` بررسی کنید. |
| `422` در `POST /api/chat` | فیلد `question` باید متن غیرخالی باشد و درخواست با قالب JSON فرستاده شود. |
| ناسازگاری نسخهٔ مدل و نمایه | از `chunks.jsonl` با همین نسخهٔ پروژه دوباره مرحلهٔ `index` را اجرا کنید. |
| خطای دریافت مدل | اتصال به Hugging Face یا وجود فایل‌های سالم مدل در `data/models/` را بررسی کنید. |
| پاسخ «منبع کافی برای پاسخ تأیید نشد» | با `retrieve` بررسی کنید که آیا نمایه برای آن سؤال قطعهٔ مرتبط پیدا می‌کند. |

## ساختار پروژه

| مسیر | مسئولیت |
| --- | --- |
| [`librechat/corpus/`](librechat/corpus/) | دریافت، پاک‌سازی و قطعه‌بندی اسناد |
| [`librechat/search/`](librechat/search/) | مدل بردارسازی، نمایهٔ SQLite و جست‌وجوی برداری و ترکیبی |
| [`librechat/generation/`](librechat/generation/) | ارتباط با Groq، تولید پاسخ و بررسی استنادها و گزینه‌های فرمان |
| [`librechat/web/`](librechat/web/) | صفحهٔ فارسی و فایل‌های CSS و JavaScript |
| [`librechat/api.py`](librechat/api.py) و [`librechat/pipeline.py`](librechat/pipeline.py) | مسیرهای وب و API و اتصال مراحل پردازش |
| [`notebooks/`](notebooks/) | اجرای مرحله‌ای و بررسی خروجی‌ها |
