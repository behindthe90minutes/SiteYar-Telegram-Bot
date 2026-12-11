import os
import re
import json
import sqlite3
import secrets
import string
import logging
from datetime import datetime

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    CopyTextButton,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ============================================================
# SETTINGS
# ============================================================

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_ID = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

SAMPLE_SITE = "https://behindthe90minutes.github.io/Amiri/"

BANK_IBAN = "IR590560611827016156451201"
BANK_OWNER = "امیرپارسا فتحی"

DB_PATH = os.getenv("DB_PATH", "siteyar.db")

# قیمت‌های پایه داخلی طراحی سایت؛ به مشتری نمایش داده نمی‌شوند.
BASE_PRICES = {
    "شخصی و معرفی": 5_000_000,
    "شرکتی": 8_000_000,
    "نمونه‌کار": 7_000_000,
    "آموزشی": 12_000_000,
    "فروشگاهی": 18_000_000,
    "اختصاصی و پیشرفته": 25_000_000,
    "خبری و مجله‌ای": 7_000_000,
    "خدماتی": 7_000_000,
    "سایر موارد": 7_000_000,
}

PRICE_STEP = 500_000
PRICE_CHOICES_COUNT = 5

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("siteyar")


# ============================================================
# QUESTIONS
# ============================================================

QUESTION_BANK = {
    "طراحی سایت": [
        {
            "text": "🌐 ۱. چه نوع سایتی نیاز دارید؟",
            "options": [
                "شخصی و معرفی",
                "شرکتی",
                "نمونه‌کار",
                "فروشگاهی",
                "آموزشی",
                "اختصاصی و پیشرفته",
                "خبری و مجله‌ای",
                "خدماتی",
                "سایر موارد",
            ],
        },
        {
            "text": "🎯 ۲. هدف اصلی شما از ساخت سایت چیست؟",
            "options": [
                "معرفی کسب‌وکار",
                "فروش محصولات",
                "ارائه خدمات",
                "آموزش و انتشار محتوا",
                "ساخت رزومه و نمونه‌کار",
                "سایر موارد",
            ],
        },
        {
            "text": "🎨 ۳. چه سطح و سبکی از طراحی را می‌پسندید؟",
            "options": [
                "ساده",
                "نیمه‌حرفه‌ای",
                "حرفه‌ای",
                "مدرن و اختصاصی",
                "پیشنهاد با شما",
            ],
            "sample": True,
        },
        {
            "text": "🌍 ۴. سایت به چه زبانی باشد؟",
            "options": [
                "فارسی",
                "انگلیسی",
                "فارسی و انگلیسی",
                "زبان‌های دیگر",
            ],
        },
        {
            "text": "📱 ۵. نسخه موبایل سایت هم لازم دارید؟",
            "options": [
                "بله، حتماً",
                "خیر",
                "پیشنهاد شما را می‌خواهم",
            ],
        },
        {
            "text": "🛠️ ۶. آیا پنل مدیریت برای سایت نیاز دارید؟",
            "options": [
                "بله",
                "خیر",
                "هنوز مطمئن نیستم",
            ],
        },
        {
            "text": "✨ ۷. چه امکاناتی در سایت لازم دارید؟",
            "options": [
                "فرم تماس",
                "فروش آنلاین",
                "وبلاگ",
                "گالری تصاویر",
                "حساب کاربری",
                "درگاه پرداخت",
                "سایر امکانات",
            ],
        },
        {
            "text": "⏰ ۸. چه زمانی برای تحویل مدنظر دارید؟",
            "options": [
                "در سریع‌ترین زمان",
                "حدود یک هفته",
                "دو تا سه هفته",
                "حدود یک ماه",
                "زمان مشخصی ندارم",
            ],
        },
        {
            "text": "💰 ۹. درباره بودجه یا هزینه مدنظر توضیحی دارید؟",
            "options": [
                "بودجه مشخصی در نظر نگرفته‌ام",
                "ابتدا می‌خواهم پیشنهاد قیمت دریافت کنم",
                "بودجه را در توضیحات تکمیلی می‌نویسم",
            ],
        },
        {
            "text": "📝 ۱۰. توضیحات تکمیلی دارید؟",
            "options": [
                "✍️ حرفی دارم",
                "✅ حرفی ندارم",
            ],
            "details": True,
        },
    ],

    "ساخت ربات": [
        {
            "text": "🤖 ۱. ربات برای چه کاری ساخته شود؟",
            "options": [
                "مدیریت گروه",
                "فروش و سفارش‌گیری",
                "پشتیبانی مشتریان",
                "ثبت‌نام و دریافت اطلاعات",
                "ربات آموزشی",
                "ربات سرگرمی",
                "سایر موارد",
            ],
        },
        {
            "text": "🧩 ۲. ربات چه امکاناتی لازم دارد؟",
            "options": [
                "دکمه‌های شیشه‌ای",
                "پنل مدیریت",
                "ثبت اطلاعات کاربران",
                "ارسال پیام همگانی",
                "پرداخت آنلاین",
                "سیستم پیگیری سفارش",
                "سایر امکانات",
            ],
        },
        {
            "text": "📢 ۳. آیا کانال یا گروه تلگرام دارید؟",
            "options": ["بله", "خیر", "در حال ساخت هستم"],
        },
        {
            "text": "🔗 ۴. آیا ربات باید به کانال یا گروه متصل شود؟",
            "options": ["بله", "خیر", "هنوز مشخص نیست"],
        },
        {
            "text": "🗂️ ۵. آیا ربات به دیتابیس نیاز دارد؟",
            "options": ["بله", "خیر", "پیشنهاد با شما"],
        },
        {
            "text": "🛠️ ۶. آیا پنل مدیریت اختصاصی لازم دارید؟",
            "options": ["بله", "خیر", "فعلاً خیر"],
        },
        {
            "text": "💳 ۷. آیا ربات باید پرداخت دریافت کند؟",
            "options": ["بله", "خیر", "در آینده"],
        },
        {
            "text": "⏰ ۸. زمان مدنظر برای آماده شدن ربات چیست؟",
            "options": [
                "در سریع‌ترین زمان",
                "حدود یک هفته",
                "دو تا سه هفته",
                "حدود یک ماه",
                "زمان مشخصی ندارم",
            ],
        },
        {
            "text": "📝 ۹. توضیحات تکمیلی درباره ربات دارید؟",
            "options": [
                "✍️ حرفی دارم",
                "✅ حرفی ندارم",
            ],
            "details": True,
        },
    ],
}


# ============================================================
# DATABASE
# ============================================================

def db_connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db_connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT,
                full_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                service TEXT NOT NULL,
                answers TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL DEFAULT 'pending_admin',
                edit_reason TEXT,
                quote_amount INTEGER,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_requests_user
            ON requests(user_id)
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_requests_code
            ON requests(code)
        """)
        db.commit()


# ============================================================
# GENERAL HELPERS
# ============================================================

def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def normalize_digits(value):
    for i, digit in enumerate("۰۱۲۳۴۵۶۷۸۹"):
        value = value.replace(digit, str(i))
    for i, digit in enumerate("٠١٢٣٤٥٦٧٨٩"):
        value = value.replace(digit, str(i))
    return value


def clean_phone(value):
    return re.sub(r"[^\d+]", "", normalize_digits(value.strip()))


def valid_phone(value):
    phone = clean_phone(value).lstrip("+")
    return phone.isdigit() and 10 <= len(phone) <= 15


def admin_only(user_id):
    return ADMIN_ID != 0 and user_id == ADMIN_ID


def new_code():
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(5))
        with db_connect() as db:
            found = db.execute(
                "SELECT 1 FROM requests WHERE code=?",
                (code,),
            ).fetchone()
        if not found:
            return code


# ============================================================
# REQUEST DATABASE FUNCTIONS
# ============================================================

def create_request(form, user):
    code = new_code()
    stamp = now_text()

    with db_connect() as db:
        cursor = db.execute(
            """
            INSERT INTO requests
            (
                code, user_id, username, full_name, phone,
                service, answers, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code,
                user.id,
                user.username or "",
                form["full_name"],
                form["phone"],
                form["service"],
                json.dumps(form["answers"], ensure_ascii=False),
                "pending_admin",
                stamp,
                stamp,
            ),
        )
        db.commit()
        return cursor.lastrowid


def get_request(request_id):
    with db_connect() as db:
        return db.execute(
            "SELECT * FROM requests WHERE id=?",
            (request_id,),
        ).fetchone()


def get_request_by_code(code):
    with db_connect() as db:
        return db.execute(
            "SELECT * FROM requests WHERE code=?",
            (code.upper(),),
        ).fetchone()


def update_request(request_id, **fields):
    allowed = {
        "full_name",
        "phone",
        "username",
        "answers",
        "status",
        "edit_reason",
        "quote_amount",
    }
    values = {k: v for k, v in fields.items() if k in allowed}
    if not values:
        return

    values["updated_at"] = now_text()
    clause = ", ".join(f"{key}=?" for key in values)
    params = list(values.values()) + [request_id]

    with db_connect() as db:
        db.execute(
            f"UPDATE requests SET {clause} WHERE id=?",
            params,
        )
        db.commit()


def answers_from(row):
    try:
        return json.loads(row["answers"] or "{}")
    except (TypeError, json.JSONDecodeError):
        return {}


def status_label(status):
    labels = {
        "pending_admin": "در انتظار بررسی مدیر",
        "needs_customer_edit": "نیازمند اصلاح اطلاعات مشتری",
        "cancelled": "لغو شده",
        "quoted": "قیمت پیشنهادی ارسال شده",
        "quote_accepted": "قیمت پیشنهادی تأیید شده",
        "receipt_received": "رسید دریافت شده؛ در انتظار بررسی",
        "paid": "پرداخت تأیید شده",
        "customer_cancelled": "لغو شده توسط مشتری",
    }
    return labels.get(status, status)


# ============================================================
# MEMBERSHIP AND MENUS
# ============================================================

async def is_member(user_id, context):
    try:
        member = await context.bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception as exc:
        logger.warning("Membership check failed: %s", exc)
        return False


def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 طراحی سایت", callback_data="menu:site")],
        [InlineKeyboardButton("🤖 ساخت ربات تلگرام", callback_data="menu:bot")],
        [InlineKeyboardButton("🔎 پیگیری سفارش", callback_data="menu:track")],
        [InlineKeyboardButton("📦 تکمیل سفارش", callback_data="menu:complete")],
        [InlineKeyboardButton("💬 پشتیبانی", callback_data="menu:support")],
    ])


async def ask_to_join(chat_id, context):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 عضویت در کانال", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ بررسی عضویت", callback_data="membership:check")],
    ])
    await context.bot.send_message(
        chat_id,
        "سلام، به ربات سایت‌یار خوش آمدید. 🌐\n\n"
        "برای استفاده از خدمات، ابتدا عضو کانال شوید "
        "و سپس عضویت خود را بررسی کنید.",
        reply_markup=keyboard,
    )


async def show_menu(chat_id, context):
    await context.bot.send_message(
        chat_id,
        "به سایت‌یار خوش آمدید. 🌟\nلطفاً خدمت موردنظر خود را انتخاب کنید:",
        reply_markup=main_menu(),
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    user = update.effective_user
    if not user:
        return

    if not admin_only(user.id) and not await is_member(user.id, context):
        await ask_to_join(update.effective_chat.id, context)
        return

    await show_menu(update.effective_chat.id, context)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.effective_message.reply_text(
        "عملیات لغو شد. برای شروع دوباره /start را بزنید."
    )


# ============================================================
# FORM FLOW
# ============================================================

async def begin_form(chat_id, user, service, context):
    context.user_data.clear()
    context.user_data["form"] = {
        "mode": "new",
        "request_id": None,
        "service": service,
        "full_name": "",
        "phone": "",
        "answers": {},
        "index": 0,
        "step": "name",
        "editing": False,
    }
    await context.bot.send_message(
        chat_id,
        f"📝 ثبت درخواست {service}\n\n"
        "لطفاً نام و نام خانوادگی خود را وارد کنید:",
    )


async def show_question(chat_id, context):
    form = context.user_data.get("form")
    if not form:
        return

    questions = QUESTION_BANK[form["service"]]
    index = form["index"]

    if index >= len(questions):
        await show_review(chat_id, context)
        return

    question = questions[index]
    keyboard = [
        [InlineKeyboardButton(
            option,
            callback_data=f"answer:{index}:{option_index}",
        )]
        for option_index, option in enumerate(question["options"])
    ]

    if question.get("sample"):
        keyboard.append([
            InlineKeyboardButton(
                "🔎 مشاهده سایت نمونه نیمه‌حرفه‌ای",
                url=SAMPLE_SITE,
            )
        ])

    form["step"] = "question"
    await context.bot.send_message(
        chat_id,
        question["text"],
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def save_choice(chat_id, context, index, answer):
    form = context.user_data.get("form")
    if not form:
        return

    questions = QUESTION_BANK[form["service"]]
    if not 0 <= index < len(questions):
        return

    question = questions[index]

    if question.get("details") and answer == "✍️ حرفی دارم":
        form["step"] = "extra_text"
        form["extra_index"] = index
        await context.bot.send_message(
            chat_id,
            "✍️ لطفاً توضیحات خود را در یک پیام بنویسید:",
        )
        return

    if question.get("details") and answer == "✅ حرفی ندارم":
        answer = "توضیحی ندارم"

    form["answers"][question["text"]] = answer

    if form.get("editing"):
        form["editing"] = False
        form["step"] = "review"
        await show_review(chat_id, context)
    else:
        form["index"] = index + 1
        await show_question(chat_id, context)


async def show_review(chat_id, context):
    form = context.user_data.get("form")
    if not form:
        return

    lines = [
        "📋 بررسی اطلاعات درخواست",
        "",
        f"🧩 نوع درخواست: {form['service']}",
        f"👤 نام: {form['full_name']}",
        f"📞 تلفن: {form['phone']}",
        "",
        "📝 پاسخ‌ها:",
    ]

    for question in QUESTION_BANK[form["service"]]:
        lines.extend([
            "",
            question["text"],
            form["answers"].get(question["text"], "ثبت نشده"),
        ])

    keyboard = [
        [
            InlineKeyboardButton("👤 ویرایش نام", callback_data="edit:name"),
            InlineKeyboardButton("📞 ویرایش تلفن", callback_data="edit:phone"),
        ]
    ]

    for index, question in enumerate(QUESTION_BANK[form["service"]]):
        keyboard.append([
            InlineKeyboardButton(
                f"✏️ ویرایش سؤال {index + 1}",
                callback_data=f"edit:q:{index}",
            )
        ])

    keyboard.extend([
        [InlineKeyboardButton("✅ ثبت نهایی درخواست", callback_data="form:submit")],
        [InlineKeyboardButton("❌ لغو فرم", callback_data="form:cancel")],
    ])

    form["step"] = "review"
    await context.bot.send_message(
        chat_id,
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def submit_form(query, context):
    form = context.user_data.get("form")
    user = query.from_user

    if not form:
        await query.answer("فرمی برای ثبت پیدا نشد.", show_alert=True)
        return

    if not form["full_name"] or not form["phone"]:
        await query.answer("نام و شماره تماس کامل نیست.", show_alert=True)
        return

    missing = [
        q["text"]
        for q in QUESTION_BANK[form["service"]]
        if not form["answers"].get(q["text"])
    ]
    if missing:
        await query.answer("لطفاً به همه سؤال‌ها پاسخ دهید.", show_alert=True)
        return

    if form["mode"] == "edit":
        request_id = form["request_id"]
        old = get_request(request_id)

        if (
            not old
            or old["user_id"] != user.id
            or old["status"] != "needs_customer_edit"
        ):
            await query.answer("این درخواست در وضعیت اصلاح نیست.", show_alert=True)
            return

        update_request(
            request_id,
            full_name=form["full_name"],
            phone=form["phone"],
            username=user.username or "",
            answers=json.dumps(form["answers"], ensure_ascii=False),
            status="pending_admin",
            edit_reason=None,
        )
    else:
        request_id = create_request(form, user)

    context.user_data.pop("form", None)
    row = get_request(request_id)

    await query.answer("درخواست ثبت شد.")
    await query.message.reply_text(
        "✅ درخواست شما ثبت شد و برای بررسی به مدیر ارسال شد.\n\n"
        f"🔑 کد پیگیری: {row['code']}\n"
        "برای کپی کد از دکمه زیر استفاده کنید.",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "📋 کپی کد پیگیری",
                copy_text=CopyTextButton(text=row["code"]),
            )
        ]]),
    )

    try:
        await send_admin_request(context, request_id)
    except Exception:
        logger.exception("Admin notification failed")
        await query.message.reply_text(
            "درخواست ذخیره شد، اما ارسال پیام به مدیر ناموفق بود. "
            "لطفاً بعداً پیگیری کنید."
        )


async def send_admin_request(context, request_id):
    row = get_request(request_id)
    if not row:
        return

    lines = [
        "📩 درخواست سایت‌یار",
        "",
        f"🆔 شماره درخواست: {row['id']}",
        f"🔑 کد پیگیری: {row['code']}",
        f"👤 نام: {row['full_name']}",
        f"📞 تلفن: {row['phone']}",
        f"🧩 خدمت: {row['service']}",
        "",
        "📝 پاسخ‌ها:",
    ]

    for question, answer in answers_from(row).items():
        lines.extend(["", question, str(answer)])

    if row["edit_reason"]:
        lines.extend(["", "📌 توضیح اصلاح قبلی:", row["edit_reason"]])

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "✅ تأیید و انتخاب مبلغ",
            callback_data=f"admin:approve:{request_id}",
        )],
        [InlineKeyboardButton(
            "✏️ درخواست اصلاح",
            callback_data=f"admin:edit:{request_id}",
        )],
        [InlineKeyboardButton(
            "❌ لغو درخواست",
            callback_data=f"admin:cancel:{request_id}",
        )],
    ])

    await context.bot.send_message(
        ADMIN_ID,
        "\n".join(lines),
        reply_markup=keyboard,
)# ============================================================
# CUSTOMER EDIT AND TRACKING
# ============================================================

async def start_customer_edit(query, context, request_id):
    row = get_request(request_id)

    if not row or row["user_id"] != query.from_user.id:
        await query.answer("این درخواست متعلق به شما نیست.", show_alert=True)
        return

    if row["status"] != "needs_customer_edit":
        await query.answer("این درخواست نیازمند اصلاح نیست.", show_alert=True)
        return

    context.user_data["form"] = {
        "mode": "edit",
        "request_id": request_id,
        "service": row["service"],
        "full_name": row["full_name"],
        "phone": row["phone"],
        "answers": answers_from(row),
        "index": 0,
        "step": "review",
        "editing": False,
    }

    await query.answer("فرم ویرایش باز شد.")
    await show_review(query.message.chat_id, context)


async def track_code(message, context, code):
    code = normalize_digits(code.strip()).upper()

    if not re.fullmatch(r"[A-Z0-9]{5}", code):
        await message.reply_text(
            "کد پیگیری باید دقیقاً ۵ حرف یا عدد انگلیسی باشد. دوباره وارد کنید:"
        )
        return False

    row = get_request_by_code(code)

    if not row:
        await message.reply_text(
            "❌ سفارشی با این کد پیدا نشد. دوباره تلاش کنید:"
        )
        return False

    if row["user_id"] != message.from_user.id:
        await message.reply_text("این کد متعلق به حساب کاربری شما نیست.")
        return True

    await message.reply_text(
        "🔎 وضعیت درخواست شما\n\n"
        f"🔑 کد: {row['code']}\n"
        f"🧩 خدمت: {row['service']}\n"
        f"📌 وضعیت: {status_label(row['status'])}\n"
        f"📅 تاریخ ثبت: {row['created_at']}",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "📋 کپی کد پیگیری",
                copy_text=CopyTextButton(text=row["code"]),
            )
        ]]),
    )
    return True


# ============================================================
# ADMIN PRICE MANAGEMENT
# ============================================================

def get_site_type(row):
    for question, answer in answers_from(row).items():
        if "چه نوع سایتی نیاز دارید؟" in question:
            return str(answer).strip()
    return ""


def get_admin_price_options(row):
    # برای طراحی سایت، قیمت پایه از جدول داخلی خوانده می‌شود.
    if row["service"] == "طراحی سایت":
        site_type = get_site_type(row)
        base_price = BASE_PRICES.get(site_type, 7_000_000)

        return [
            base_price + (index * PRICE_STEP)
            for index in range(PRICE_CHOICES_COUNT)
        ]

    # برای ساخت ربات قیمت پایه مشخص نشده است؛
    # بنابراین فقط قیمت دلخواه مدیر ارائه می‌شود.
    return []


async def admin_action(query, context, action, request_id):
    if not admin_only(query.from_user.id):
        await query.answer("دسترسی ندارید.", show_alert=True)
        return

    row = get_request(request_id)

    if not row:
        await query.answer("درخواست پیدا نشد.", show_alert=True)
        return

    if row["status"] != "pending_admin":
        await query.answer(
            "این درخواست دیگر در انتظار بررسی نیست.",
            show_alert=True,
        )
        return

    if action == "approve":
        prices = get_admin_price_options(row)
        keyboard = []

        for amount in prices:
            keyboard.append([
                InlineKeyboardButton(
                    f"{amount:,} تومان",
                    callback_data=f"admin:price:{request_id}:{amount}",
                )
            ])

        keyboard.append([
            InlineKeyboardButton(
                "✍️ وارد کردن قیمت دلخواه",
                callback_data=f"admin:custom:{request_id}",
            )
        ])

        site_type = get_site_type(row)

        if row["service"] == "طراحی سایت":
            base = BASE_PRICES.get(site_type, 7_000_000)
            description = (
                f"نوع سایت: {site_type or 'مشخص نشده'}\n"
                f"قیمت پایه داخلی: {base:,} تومان\n\n"
                "گزینه‌های زیر با فاصله ۵۰۰ هزار تومان افزایش دارند."
            )
        else:
            description = (
                "برای این درخواست قیمت پایه از پیش تعیین نشده است.\n"
                "مبلغ دلخواه خود را وارد کنید."
            )

        await query.answer("درخواست برای قیمت‌گذاری آماده شد.")
        await query.message.reply_text(
            "💰 تعیین قیمت پیشنهادی مدیریت\n\n"
            f"{description}\n\n"
            "⚠️ این اطلاعات فقط برای مدیر نمایش داده می‌شود.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return

    if action == "edit":
        context.user_data["admin_wait_reason"] = request_id
        await query.answer("منتظر توضیح مدیر هستیم.")
        await query.message.reply_text(
            "✏️ توضیحی را که مشتری باید برای اصلاح ببیند، بنویسید:"
        )
        return

    if action == "cancel":
        update_request(request_id, status="cancelled")
        await query.answer("درخواست لغو شد.")

        await context.bot.send_message(
            row["user_id"],
            "❌ درخواست شما لغو شد.\n"
            f"کد پیگیری: {row['code']}",
        )
        await query.message.reply_text("درخواست لغو شد.")


async def admin_select_price(query, context, request_id, amount):
    if not admin_only(query.from_user.id):
        await query.answer("دسترسی ندارید.", show_alert=True)
        return

    row = get_request(request_id)

    if not row or row["status"] != "pending_admin":
        await query.answer(
            "این درخواست دیگر در انتظار بررسی نیست.",
            show_alert=True,
        )
        return

    if amount <= 0:
        await query.answer("مبلغ معتبر نیست.", show_alert=True)
        return

    # گزینه‌های ثابت فقط باید مطابق قیمت‌های محاسبه‌شده باشند.
    allowed_prices = get_admin_price_options(row)

    if amount not in allowed_prices:
        await query.answer(
            "این مبلغ در گزینه‌های قیمت‌گذاری این درخواست نیست.",
            show_alert=True,
        )
        return

    update_request(
        request_id,
        quote_amount=amount,
        status="quoted",
    )

    updated_row = get_request(request_id)

    await query.answer("مبلغ انتخاب شد.")
    await send_customer_quote(context, updated_row)

    await query.message.reply_text(
        f"✅ قیمت پیشنهادی {amount:,} تومان برای مشتری ارسال شد."
    )


async def admin_custom_price(query, context, request_id):
    if not admin_only(query.from_user.id):
        await query.answer("دسترسی ندارید.", show_alert=True)
        return

    row = get_request(request_id)

    if not row or row["status"] != "pending_admin":
        await query.answer(
            "این درخواست دیگر در انتظار قیمت‌گذاری نیست.",
            show_alert=True,
        )
        return

    context.user_data["admin_wait_custom_price"] = request_id

    await query.answer()
    await query.message.reply_text(
        "✍️ مبلغ دلخواه را فقط با عدد وارد کنید.\n\n"
        "مثال: ۹۵۰۰۰۰۰\n"
        "مبلغ به تومان محاسبه می‌شود."
    )


async def send_customer_quote(context, row):
    amount = int(row["quote_amount"])

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📋 کپی مبلغ",
                copy_text=CopyTextButton(text=str(amount)),
            )
        ],
        [
            InlineKeyboardButton(
                "✅ تأیید قیمت پیشنهادی",
                callback_data=f"quote:accept:{row['id']}",
            )
        ],
        [
            InlineKeyboardButton(
                "❌ لغو درخواست",
                callback_data=f"quote:cancel:{row['id']}",
            )
        ],
    ])

    await context.bot.send_message(
        row["user_id"],
        "🌐 نتیجه بررسی درخواست شما در سایت‌یار\n\n"
        f"💰 قیمت پیشنهادی: {amount:,} تومان\n\n"
        "⚠️ توجه: این مبلغ، قیمت پیشنهادی اولیه است و قیمت اصلی و قطعی "
        "پس از بررسی نهایی جزئیات پروژه مشخص می‌شود.\n\n"
        "برای کپی مبلغ از دکمه زیر استفاده کنید.\n"
        "در صورت تمایل، قیمت پیشنهادی را تأیید کنید.",
        reply_markup=keyboard,
    )


async def admin_text(update, context):
    user = update.effective_user
    msg = update.effective_message

    if not user or not msg or not msg.text or not admin_only(user.id):
        return False

    text = normalize_digits(msg.text.strip())

    # دریافت قیمت دلخواه مدیر
    custom_request_id = context.user_data.get("admin_wait_custom_price")

    if custom_request_id:
        amount_text = re.sub(r"[^\d]", "", text)

        if not amount_text:
            await msg.reply_text("لطفاً مبلغ را فقط با عدد وارد کنید:")
            return True

        amount = int(amount_text)

        if amount < 100_000:
            await msg.reply_text(
                "مبلغ واردشده خیلی کم است. مبلغ را دوباره وارد کنید:"
            )
            return True

        row = get_request(custom_request_id)

        if not row or row["status"] != "pending_admin":
            context.user_data.pop("admin_wait_custom_price", None)
            await msg.reply_text(
                "این درخواست دیگر در انتظار قیمت‌گذاری نیست."
            )
            return True

        update_request(
            custom_request_id,
            quote_amount=amount,
            status="quoted",
        )

        context.user_data.pop("admin_wait_custom_price", None)

        updated_row = get_request(custom_request_id)
        await send_customer_quote(context, updated_row)

        await msg.reply_text(
            f"✅ قیمت دلخواه {amount:,} تومان برای مشتری ارسال شد."
        )
        return True

    # دریافت توضیح اصلاح از مدیر
    request_id = context.user_data.get("admin_wait_reason")

    if request_id:
        if len(text) < 3:
            await msg.reply_text("لطفاً توضیح کامل‌تری بنویسید:")
            return True

        row = get_request(request_id)

        if not row or row["status"] != "pending_admin":
            context.user_data.pop("admin_wait_reason", None)
            await msg.reply_text(
                "این درخواست دیگر در انتظار بررسی نیست."
            )
            return True

        update_request(
            request_id,
            status="needs_customer_edit",
            edit_reason=text,
        )

        context.user_data.pop("admin_wait_reason", None)

        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "✏️ اصلاح اطلاعات و ارسال دوباره",
                callback_data=f"customer:edit:{request_id}",
            )
        ]])

        await context.bot.send_message(
            row["user_id"],
            "✏️ مدیر درخواست شما را برای اصلاح برگردانده است.\n\n"
            f"توضیح مدیر:\n{text}",
            reply_markup=keyboard,
        )

        await msg.reply_text("✅ درخواست اصلاح برای مشتری ارسال شد.")
        return True

    return False


# ============================================================
# CUSTOMER QUOTE AND PAYMENT
# ============================================================

async def quote_action(query, context, action, request_id):
    row = get_request(request_id)

    if not row or row["user_id"] != query.from_user.id:
        await query.answer("این درخواست متعلق به شما نیست.", show_alert=True)
        return

    if action == "accept":
        if row["status"] != "quoted":
            await query.answer(
                "قیمت در وضعیت تأیید نیست.",
                show_alert=True,
            )
            return

        update_request(request_id, status="quote_accepted")
        amount = int(row["quote_amount"])

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "📋 کپی شماره شبا",
                    copy_text=CopyTextButton(text=BANK_IBAN),
                )
            ],
            [
                InlineKeyboardButton(
                    "📋 کپی مبلغ",
                    copy_text=CopyTextButton(text=str(amount)),
                )
            ],
        ])

        await query.answer("قیمت پیشنهادی تأیید شد.")
        await query.message.reply_text(
            "✅ قیمت پیشنهادی تأیید شد.\n\n"
            f"👤 صاحب حساب: {BANK_OWNER}\n\n"
            f"💰 مبلغ قابل پرداخت: {amount:,} تومان\n\n"
            "شماره شبا در متن نمایش داده نمی‌شود؛ برای کپی آن از دکمه زیر استفاده کنید.\n\n"
            "پس از پرداخت، تصویر رسید را همین‌جا ارسال کنید.",
            reply_markup=keyboard,
        )
        return

    if action == "cancel":
        if row["status"] not in ("quoted", "quote_accepted"):
            await query.answer(
                "در حال حاضر امکان لغو نیست.",
                show_alert=True,
            )
            return

        update_request(request_id, status="customer_cancelled")
        await query.answer("درخواست لغو شد.")
        await query.message.reply_text("درخواست شما لغو شد.")

        await context.bot.send_message(
            ADMIN_ID,
            "⚠️ مشتری درخواست را لغو کرد.\n"
            f"کد پیگیری: {row['code']}",
        )


# ============================================================
# RECEIPTS
# ============================================================

async def receive_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    msg = update.effective_message

    if not user or not msg:
        return

    with db_connect() as db:
        row = db.execute(
            """
            SELECT *
            FROM requests
            WHERE user_id=? AND status='quote_accepted'
            ORDER BY id DESC
            LIMIT 1
            """,
            (user.id,),
        ).fetchone()

    if not row:
        await msg.reply_text(
            "درخواستی برای دریافت رسید در این حساب وجود ندارد. "
            "ابتدا قیمت پیشنهادی را تأیید کنید."
        )
        return

    try:
        await context.bot.forward_message(
            ADMIN_ID,
            msg.chat_id,
            msg.message_id,
        )

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "✅ تأیید رسید",
                    callback_data=f"receipt:approve:{row['id']}",
                )
            ],
            [
                InlineKeyboardButton(
                    "❌ رد رسید",
                    callback_data=f"receipt:reject:{row['id']}",
                )
            ],
        ])

        await context.bot.send_message(
            ADMIN_ID,
            "🧾 رسید پرداخت دریافت شد.\n"
            f"شماره درخواست: {row['id']}\n"
            f"کد پیگیری: {row['code']}\n"
            f"مبلغ: {row['quote_amount']:,} تومان",
            reply_markup=keyboard,
        )

        update_request(row["id"], status="receipt_received")
        await msg.reply_text("✅ رسید شما برای بررسی ارسال شد.")

    except Exception:
        logger.exception("Receipt forwarding failed")
        await msg.reply_text(
            "ارسال رسید ناموفق بود. لطفاً دوباره تلاش کنید."
        )


async def receipt_action(query, context, action, request_id):
    if not admin_only(query.from_user.id):
        await query.answer("دسترسی ندارید.", show_alert=True)
        return

    row = get_request(request_id)

    if not row or row["status"] != "receipt_received":
        await query.answer(
            "این رسید در انتظار بررسی نیست.",
            show_alert=True,
        )
        return

    if action == "approve":
        update_request(request_id, status="paid")
        await query.answer("رسید تأیید شد.")

        await context.bot.send_message(
            row["user_id"],
            "✅ پرداخت شما تأیید شد و درخواست وارد مرحله انجام کار شد.",
        )
        await query.message.reply_text("پرداخت تأیید شد.")

    elif action == "reject":
        update_request(request_id, status="quote_accepted")
        await query.answer("رسید رد شد.")

        await context.bot.send_message(
            row["user_id"],
            "❌ رسید تأیید نشد. لطفاً تصویر واضح و صحیح رسید را دوباره ارسال کنید.",
        )
        await query.message.reply_text("رسید رد شد.")


# ============================================================
# TEXT ROUTER AND SUPPORT
# ============================================================

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    user = update.effective_user

    if not msg or not msg.text or not user:
        return

    if await admin_text(update, context):
        return

    form = context.user_data.get("form")

    if form:
        text = msg.text.strip()
        step = form.get("step")

        if step == "name":
            if len(text) < 3:
                await msg.reply_text(
                    "لطفاً نام و نام خانوادگی معتبر وارد کنید:"
                )
                return

            form["full_name"] = text

            if form.pop("return_to_review", False):
                form["step"] = "review"
                await show_review(msg.chat_id, context)
            else:
                form["step"] = "phone"
                await msg.reply_text("📞 لطفاً شماره تلفن خود را وارد کنید:")
            return

        if step == "phone":
            phone = clean_phone(text)

            if not valid_phone(phone):
                await msg.reply_text(
                    "شماره تلفن معتبر نیست. دوباره وارد کنید:"
                )
                return

            form["phone"] = phone

            if form.pop("return_to_review", False):
                form["step"] = "review"
                await show_review(msg.chat_id, context)
            else:
                form["step"] = "question"
                await show_question(msg.chat_id, context)
            return

        if step == "extra_text":
            index = form["extra_index"]
            question = QUESTION_BANK[form["service"]][index]

            form["answers"][question["text"]] = text
            form["step"] = "review"

            if form.get("editing"):
                form["editing"] = False
                await show_review(msg.chat_id, context)
            else:
                form["index"] = index + 1
                await show_question(msg.chat_id, context)
            return

    if context.user_data.get("waiting_track"):
        done = await track_code(msg, context, msg.text)
        if done:
            context.user_data.pop("waiting_track", None)
        return

    if context.user_data.pop("waiting_support", False):
        try:
            await context.bot.send_message(
                ADMIN_ID,
                "💬 پیام پشتیبانی\n"
                f"نام: {user.full_name}\n"
                f"شناسه: {user.id}\n\n"
                f"{msg.text.strip()}\n\n"
                f"پاسخ: /reply {user.id} متن پاسخ",
            )
            await msg.reply_text("✅ پیام شما برای پشتیبانی ارسال شد.")
        except Exception:
            logger.exception("Support forwarding failed")
            await msg.reply_text(
                "ارسال پیام انجام نشد. لطفاً بعداً دوباره تلاش کنید."
            )
        return

    await msg.reply_text(
        "لطفاً یکی از گزینه‌های منو را انتخاب کنید یا /start را بزنید."
    )


async def reply_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not admin_only(update.effective_user.id):
        await update.effective_message.reply_text("دسترسی ندارید.")
        return

    if len(context.args) < 2:
        await update.effective_message.reply_text(
            "روش استفاده: /reply USER_ID متن پاسخ"
        )
        return

    try:
        customer_id = int(context.args[0])
    except ValueError:
        await update.effective_message.reply_text(
            "شناسه کاربر معتبر نیست."
        )
        return

    reply_text = " ".join(context.args[1:])

    try:
        await context.bot.send_message(
            customer_id,
            f"💬 پاسخ پشتیبانی:\n\n{reply_text}",
        )
        await update.effective_message.reply_text("✅ پاسخ ارسال شد.")
    except Exception:
        logger.exception("Reply failed")
        await update.effective_message.reply_text("ارسال پاسخ انجام نشد.")


# ============================================================
# CALLBACK ROUTER
# ============================================================

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data or ""
    user = query.from_user

    # عضویت در کانال
    if data == "membership:check":
        if await is_member(user.id, context):
            await query.answer("عضویت تأیید شد.")
            await show_menu(query.message.chat_id, context)
        else:
            await query.answer(
                "هنوز عضو کانال نشده‌اید.",
                show_alert=True,
            )
            await ask_to_join(query.message.chat_id, context)
        return

    # مدیر نیازی به عضویت ندارد.
    if not admin_only(user.id) and not await is_member(user.id, context):
        await query.answer(
            "ابتدا عضو کانال شوید.",
            show_alert=True,
        )
        await ask_to_join(query.message.chat_id, context)
        return

    if data == "menu:site":
        await query.answer()
        await begin_form(
            query.message.chat_id,
            user,
            "طراحی سایت",
            context,
        )
        return

    if data == "menu:bot":
        await query.answer()
        await begin_form(
            query.message.chat_id,
            user,
            "ساخت ربات",
            context,
        )
        return

    if data == "menu:track":
        context.user_data.clear()
        context.user_data["waiting_track"] = True
        await query.answer()
        await query.message.reply_text(
            "🔎 لطفاً کد پنج‌کاراکتری پیگیری سفارش را وارد کنید:"
        )
        return

    if data == "menu:complete":
        await query.answer()
        await query.message.reply_text(
            "🛠️ این بخش در به‌روزرسانی‌های بعدی فعال می‌شود. "
            "برای مشاهده وضعیت، از «پیگیری سفارش» استفاده کنید."
        )
        return

    if data == "menu:support":
        context.user_data.clear()
        context.user_data["waiting_support"] = True
        await query.answer()
        await query.message.reply_text(
            "💬 لطفاً پیام خود را برای پشتیبانی بنویسید:"
        )
        return

    # انتخاب قیمت دلخواه مدیر
    if data.startswith("admin:custom:"):
        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:
            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )
            return

        await admin_custom_price(query, context, request_id)
        return

    # انتخاب یکی از پنج قیمت
    if data.startswith("admin:price:"):
        try:
            _, _, request_id_text, amount_text = data.split(":")
            request_id = int(request_id_text)
            amount = int(amount_text)
        except (ValueError, TypeError):
            await query.answer(
                "اطلاعات مبلغ معتبر نیست.",
                show_alert=True,
            )
            return

        await admin_select_price(query, context, request_id, amount)
        return

    # پاسخ به سؤال فرم
    if data.startswith("answer:"):
        form = context.user_data.get("form")

        if not form:
            await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
            return

        try:
            _, index_text, option_text = data.split(":")
            index = int(index_text)
            option_index = int(option_text)

            question = QUESTION_BANK[form["service"]][index]
            answer = question["options"][option_index]
        except (ValueError, IndexError, KeyError):
            await query.answer("گزینه معتبر نیست.", show_alert=True)
            return

        if index != form["index"] and not form.get("editing"):
            await query.answer(
                "این سؤال دیگر فعال نیست.",
                show_alert=True,
            )
            return

        await query.answer()
        await save_choice(
            query.message.chat_id,
            context,
            index,
            answer,
        )
        return

    # ویرایش سؤال
    if data.startswith("edit:q:"):
        form = context.user_data.get("form")

        if not form:
            await query.answer(
                "فرم فعالی وجود ندارد.",
                show_alert=True,
            )
            return

        try:
            index = int(data.rsplit(":", 1)[1])
            if not 0 <= index < len(QUESTION_BANK[form["service"]]):
                raise ValueError
        except ValueError:
            await query.answer(
                "شماره سؤال معتبر نیست.",
                show_alert=True,
            )
            return

        form["index"] = index
        form["editing"] = True

        await query.answer()
        await show_question(query.message.chat_id, context)
        return

    # ویرایش نام و تلفن
    if data in ("edit:name", "edit:phone"):
        form = context.user_data.get("form")

        if not form:
            await query.answer(
                "فرمی برای ویرایش وجود ندارد.",
                show_alert=True,
            )
            return

        form["step"] = "name" if data == "edit:name" else "phone"
        form["return_to_review"] = True

        await query.answer()
        await query.message.reply_text(
            "👤 نام و نام خانوادگی جدید را وارد کنید:"
            if data == "edit:name"
            else "📞 شماره تلفن جدید را وارد کنید:"
        )
        return

    if data == "form:submit":
        await submit_form(query, context)
        return

    if data == "form:cancel":
        context.user_data.pop("form", None)
        await query.answer("فرم لغو شد.")
        await query.message.reply_text(
            "فرم لغو شد. برای شروع مجدد /start را بزنید."
        )
        return

    # اقدامات مدیر
    if (
        data.startswith("admin:approve:")
        or data.startswith("admin:edit:")
        or data.startswith("admin:cancel:")
    ):
        try:
            action = data.split(":")[1]
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:
            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )
            return

        await admin_action(query, context, action, request_id)
        return

    # ویرایش توسط مشتری
    if data.startswith("customer:edit:"):
        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:
            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )
            return

        await start_customer_edit(query, context, request_id)
        return

    # تأیید یا لغو قیمت
    if data.startswith("quote:accept:") or data.startswith("quote:cancel:"):
        try:
            action = data.split(":")[1]
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:
            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )
            return

        await quote_action(query, context, action, request_id)
        return

    # بررسی رسید
    if data.startswith("receipt:approve:") or data.startswith("receipt:reject:"):
        try:
            action = data.split(":")[1]
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:
            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )
            return

        await receipt_action(query, context, action, request_id)
        return

    await query.answer("این گزینه شناخته نشد.", show_alert=True)


# ============================================================
# START BOT
# ============================================================

def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "BOT_TOKEN را در Environment Variables هاست تنظیم کنید."
        )

    if ADMIN_ID == 0:
        raise RuntimeError(
            "ADMIN_ID را در Environment Variables هاست تنظیم کنید."
        )

    init_db()

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CommandHandler("reply", reply_command))

    app.add_handler(CallbackQueryHandler(buttons))

    app.add_handler(
        MessageHandler(
            filters.PHOTO | filters.Document.ALL,
            receive_receipt,
        )
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text,
        )
    )

    logger.info("SiteYar bot is starting...")

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
