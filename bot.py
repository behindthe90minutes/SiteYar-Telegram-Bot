
# ============================================================
# SITEYAR TELEGRAM BOT
# PART 1 OF 4
# Settings, questions, database, and basic helpers
# ============================================================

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
BANK_OWNER = "امیر پارسا فتحی"

DB_PATH = os.getenv("DB_PATH", "siteyar.db")


# ============================================================
# LOGGING
# ============================================================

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
            "text": "۱. چه نوع سایتی نیاز دارید؟",
            "options": [
                "شخصی و معرفی",
                "شرکتی",
                "نمونه‌کار",
                "فروشگاهی",
                "آموزشی",
                "خبری و مجله‌ای",
                "سایت خدماتی",
                "سایر موارد",
            ],
        },

        {
            "text": "۲. هدف اصلی شما از ساخت سایت چیست؟",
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
            "text": "۳. آیا دامنه دارید؟",
            "options": [
                "بله، دامنه دارم",
                "خیر، دامنه ندارم",
                "هنوز تصمیم نگرفته‌ام",
            ],
        },

        {
            "text": "۴. آیا هاست دارید؟",
            "options": [
                "بله",
                "خیر",
                "اطلاعی ندارم",
            ],
        },

        {
            "text": "۵. چه سبکی برای ظاهر سایت می‌پسندید؟",
            "options": [
                "ساده و مینیمال",
                "مدرن و حرفه‌ای",
                "رسمی و شرکتی",
                "رنگی و خلاقانه",
                "مشابه یک سایت خاص",
                "پیشنهاد با شما",
            ],
        },

        {
            "text": "۶. سایت به چه زبان‌هایی باشد؟",
            "options": [
                "فارسی",
                "انگلیسی",
                "فارسی و انگلیسی",
                "زبان‌های دیگر",
            ],
        },

        {
            "text": "۷. آیا نسخه موبایل سایت هم لازم دارید؟",
            "options": [
                "بله، حتماً",
                "خیر",
                "پیشنهاد شما را می‌خواهم",
            ],
        },

        {
            "text": "۸. آیا پنل مدیریت برای سایت نیاز دارید؟",
            "options": [
                "بله",
                "خیر",
                "هنوز مطمئن نیستم",
            ],
        },

        {
            "text": "۹. چه امکاناتی در سایت لازم دارید؟",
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
            "text": "۱۰. چه زمانی برای تحویل مدنظر دارید؟",
            "options": [
                "فوری",
                "یک هفته",
                "دو تا سه هفته",
                "یک ماه",
                "زمان مشخصی ندارم",
            ],
        },

        {
            "text": "۱۱. توضیحات تکمیلی یا لینک نمونه دلخواه را بنویسید.",
            "options": [],
        },

    ],


    "ساخت ربات": [

        {
            "text": "۱. ربات برای چه کاری ساخته شود؟",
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
            "text": "۲. ربات چه امکاناتی لازم دارد؟",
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
            "text": "۳. آیا کانال یا گروه تلگرام دارید؟",
            "options": [
                "بله",
                "خیر",
                "در حال ساخت هستم",
            ],
        },

        {
            "text": "۴. آیا ربات باید به کانال یا گروه متصل شود؟",
            "options": [
                "بله",
                "خیر",
                "هنوز مشخص نیست",
            ],
        },

        {
            "text": "۵. آیا ربات به دیتابیس نیاز دارد؟",
            "options": [
                "بله",
                "خیر",
                "پیشنهاد با شما",
            ],
        },

        {
            "text": "۶. آیا پنل مدیریت اختصاصی لازم دارید؟",
            "options": [
                "بله",
                "خیر",
                "فعلاً خیر",
            ],
        },

        {
            "text": "۷. آیا ربات باید پرداخت دریافت کند؟",
            "options": [
                "بله",
                "خیر",
                "در آینده",
            ],
        },

        {
            "text": "۸. زمان مدنظر برای آماده شدن ربات چیست؟",
            "options": [
                "فوری",
                "یک هفته",
                "دو تا سه هفته",
                "یک ماه",
                "زمان مشخصی ندارم",
            ],
        },

        {
            "text": "۹. توضیحات تکمیلی درباره ربات را بنویسید.",
            "options": [],
        },

    ],

}


# ============================================================
# DATABASE CONNECTION
# ============================================================

def db_connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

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
                admin_note TEXT,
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


def normalize_digits(value: str) -> str:

    persian = "۰۱۲۳۴۵۶۷۸۹"
    arabic = "٠١٢٣٤٥٦٧٨٩"

    for index, digit in enumerate(persian):
        value = value.replace(digit, str(index))

    for index, digit in enumerate(arabic):
        value = value.replace(digit, str(index))

    return value


def clean_phone(value: str) -> str:

    value = normalize_digits(value.strip())
    value = re.sub(r"[^\d+]", "", value)

    return value


def valid_phone(value: str) -> bool:

    phone = clean_phone(value)

    if phone.startswith("+"):
        phone = phone[1:]

    return phone.isdigit() and 10 <= len(phone) <= 15


def generate_tracking_code() -> str:

    alphabet = string.ascii_uppercase + string.digits

    while True:

        code = "".join(
            secrets.choice(alphabet)
            for _ in range(5)
        )

        with db_connect() as db:
            exists = db.execute(
                "SELECT id FROM requests WHERE code = ?",
                (code,)
            ).fetchone()

        if not exists:
            return code


def parse_answers(request_row) -> dict:

    if not request_row:
        return {}

    try:
        return json.loads(request_row["answers"] or "{}")
    except (TypeError, json.JSONDecodeError):
        return {}


# ============================================================
# REQUEST DATABASE FUNCTIONS
# ============================================================

def create_request(
    user_id: int,
    username: str,
    full_name: str,
    phone: str,
    service: str,
    answers: dict,
) -> int:

    code = generate_tracking_code()
    timestamp = now_text()

    with db_connect() as db:

        cursor = db.execute(
            """
            INSERT INTO requests (
                code,
                user_id,
                username,
                full_name,
                phone,
                service,
                answers,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code,
                user_id,
                username,
                full_name,
                phone,
                service,
                json.dumps(answers, ensure_ascii=False),
                "pending_admin",
                timestamp,
                timestamp,
            )
        )

        db.commit()

        return cursor.lastrowid


def get_request(request_id: int):

    with db_connect() as db:

        row = db.execute(
            "SELECT * FROM requests WHERE id = ?",
            (request_id,)
        ).fetchone()

    return row


def get_request_by_code(code: str):

    with db_connect() as db:

        row = db.execute(
            "SELECT * FROM requests WHERE code = ?",
            (code.upper(),)
        ).fetchone()

    return row


def update_request(request_id: int, **fields):

    allowed_fields = {
        "full_name",
        "phone",
        "service",
        "answers",
        "status",
        "edit_reason",
        "quote_amount",
        "admin_note",
        "username",
    }

    updates = {
        key: value
        for key, value in fields.items()
        if key in allowed_fields
    }

    if not updates:
        return

    updates["updated_at"] = now_text()

    columns = ", ".join(
        f"{key} = ?"
        for key in updates
    )

    values = list(updates.values())
    values.append(request_id)

    with db_connect() as db:

        db.execute(
            f"UPDATE requests SET {columns} WHERE id = ?",
            values
        )

        db.commit()


# ============================================================
# REQUEST DISPLAY HELPERS
# ============================================================

def format_request(request_row) -> str:

    answers = parse_answers(request_row)

    lines = [
        "📩 درخواست جدید سایت‌یار",
        "",
        f"🆔 شماره درخواست: {request_row['id']}",
        f"🔑 کد پیگیری: {request_row['code']}",
        f"👤 نام: {request_row['full_name']}",
        f"📞 تلفن: {request_row['phone']}",
        f"🧩 نوع درخواست: {request_row['service']}",
        "",
        "📝 پاسخ‌های مشتری:",
    ]

    for question, answer in answers.items():

        lines.append(f"\n{question}")
        lines.append(str(answer))

    if request_row["edit_reason"]:

        lines.extend([
            "",
            "📌 توضیح اصلاح مدیر:",
            request_row["edit_reason"],
        ])

    return "\n".join(lines)


def get_status_text(status: str) -> str:

    labels = {
        "pending_admin": "در انتظار بررسی مدیر",
        "needs_customer_edit": "نیازمند اصلاح اطلاعات توسط مشتری",
        "cancelled": "لغو شده",
        "quoted": "قیمت اعلام شده",
        "quote_accepted": "قیمت تأیید شده",
        "receipt_received": "رسید پرداخت دریافت شده",
        "paid": "پرداخت تأیید شده",
        "in_progress": "در حال انجام",
        "completed": "تکمیل شده",
        "customer_cancelled": "لغو شده توسط مشتری",
    }

    return labels.get(status, status)


# ============================================================
# END OF PART 1
# PART 2 CONTINUES BELOW THIS CODE
# ============================================================

# ============================================================
# PART 2 OF 4
# Membership, menu, form flow, and customer review
# ============================================================


# ============================================================
# CHANNEL MEMBERSHIP
# ============================================================

async def is_member(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:

    try:

        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_ID,
            user_id=user_id,
        )

        return member.status in (
            "member",
            "administrator",
            "creator",
        )

    except Exception as error:

        logger.warning("Membership check failed: %s", error)
        return False


async def show_join_message(chat_id: int, context: ContextTypes.DEFAULT_TYPE):

    keyboard = [
        [
            InlineKeyboardButton(
                "عضویت در کانال",
                url=CHANNEL_LINK,
            )
        ],
        [
            InlineKeyboardButton(
                "بررسی عضویت",
                callback_data="membership:check",
            )
        ],
    ]

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "سلام! به ربات سایت‌یار خوش آمدید. 🌐\n\n"
            "برای استفاده از امکانات ربات، ابتدا در کانال ما عضو شوید "
            "و سپس روی «بررسی عضویت» بزنید."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ============================================================
# MAIN MENU
# ============================================================

def main_menu_keyboard():

    return InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "طراحی سایت 🌐",
                callback_data="menu:site",
            )
        ],

        [
            InlineKeyboardButton(
                "ساخت ربات تلگرام 🤖",
                callback_data="menu:bot",
            )
        ],

        [
            InlineKeyboardButton(
                "پیگیری سفارش 🔎",
                callback_data="menu:track",
            )
        ],

        [
            InlineKeyboardButton(
                "تکمیل سفارش",
                callback_data="menu:complete",
            )
        ],

        [
            InlineKeyboardButton(
                "پشتیبانی 💬",
                callback_data="menu:support",
            )
        ],

    ])


async def show_main_menu(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
):

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "به سایت‌یار خوش آمدید. 🌐\n\n"
            "از منوی زیر یکی از خدمات را انتخاب کنید:"
        ),
        reply_markup=main_menu_keyboard(),
    )


# ============================================================
# START COMMAND
# ============================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    user = update.effective_user

    if not user:
        return

    context.user_data.clear()

    if not await is_member(user.id, context):

        await show_join_message(
            update.effective_chat.id,
            context,
        )

        return

    await show_main_menu(
        update.effective_chat.id,
        context,
    )


# ============================================================
# CANCEL COMMAND
# ============================================================

async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    context.user_data.clear()

    await update.effective_message.reply_text(
        "عملیات فعلی لغو شد.\n\n"
        "برای شروع دوباره، دستور /start را بفرستید."
    )


# ============================================================
# START A NEW FORM
# ============================================================

async def begin_form(
    chat_id: int,
    user_id: int,
    username: str,
    service: str,
    context: ContextTypes.DEFAULT_TYPE,
):

    if service not in QUESTION_BANK:
        await context.bot.send_message(
            chat_id=chat_id,
            text="نوع درخواست معتبر نیست.",
        )
        return

    context.user_data.pop("waiting_track", None)
    context.user_data.pop("waiting_support", None)

    context.user_data["form"] = {
        "mode": "new",
        "request_id": None,
        "user_id": user_id,
        "username": username or "",
        "service": service,
        "full_name": "",
        "phone": "",
        "answers": {},
        "index": 0,
        "awaiting": "name",
        "editing": False,
        "return_to_review": False,
    }

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            f"📝 ثبت درخواست {service}\n\n"
            "ابتدا نام و نام خانوادگی خود را وارد کنید:"
        ),
    )


# ============================================================
# FORM QUESTION SENDER
# ============================================================

async def send_question(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
):

    form = context.user_data.get("form")

    if not form:
        return

    questions = QUESTION_BANK[form["service"]]
    index = form["index"]

    if index >= len(questions):

        form["awaiting"] = None

        await show_review(chat_id, context)
        return

    question = questions[index]

    options = question["options"]

    if not options:

        form["awaiting"] = "answer"

        await context.bot.send_message(
            chat_id=chat_id,
            text=(
                f"{question['text']}\n\n"
                "پاسخ خود را به‌صورت پیام متنی ارسال کنید:"
            ),
        )

        return

    form["awaiting"] = None

    keyboard = []

    for option_index, option in enumerate(options):

        keyboard.append([
            InlineKeyboardButton(
                option,
                callback_data=f"ans:{index}:{option_index}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "✍️ گزینه من در فهرست نیست",
            callback_data=f"ansother:{index}",
        )
    ])

    await context.bot.send_message(
        chat_id=chat_id,
        text=question["text"],
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ============================================================
# SAVE AN ANSWER
# ============================================================

async def save_answer(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
    question_index: int,
    answer: str,
):

    form = context.user_data.get("form")

    if not form:
        await context.bot.send_message(
            chat_id=chat_id,
            text="فرم فعالی پیدا نشد. برای شروع دوباره /start را بزنید.",
        )
        return

    questions = QUESTION_BANK[form["service"]]

    if question_index < 0 or question_index >= len(questions):
        await context.bot.send_message(
            chat_id=chat_id,
            text="شماره سؤال معتبر نیست.",
        )
        return

    question_text = questions[question_index]["text"]

    form["answers"][question_text] = answer
    form["awaiting"] = None

    if form.get("editing"):

        form["editing"] = False
        form["return_to_review"] = False

        await show_review(chat_id, context)
        return

    form["index"] = question_index + 1

    await send_question(chat_id, context)


# ============================================================
# SHOW FORM REVIEW
# ============================================================

async def show_review(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
):

    form = context.user_data.get("form")

    if not form:
        await context.bot.send_message(
            chat_id=chat_id,
            text="فرم فعالی وجود ندارد.",
        )
        return

    lines = [
        "📋 بررسی اطلاعات درخواست",
        "",
        f"🧩 نوع درخواست: {form['service']}",
        f"👤 نام: {form['full_name'] or 'ثبت نشده'}",
        f"📞 تلفن: {form['phone'] or 'ثبت نشده'}",
        "",
        "📝 پاسخ‌ها:",
    ]

    answers = form["answers"]

    for question in QUESTION_BANK[form["service"]]:

        question_text = question["text"]
        answer = answers.get(question_text, "پاسخ ثبت نشده")

        lines.append("")
        lines.append(question_text)
        lines.append(str(answer))

    keyboard = [

        [
            InlineKeyboardButton(
                "ویرایش نام",
                callback_data="form:field:name",
            ),
            InlineKeyboardButton(
                "ویرایش تلفن",
                callback_data="form:field:phone",
            ),
        ],

    ]

    for index, question in enumerate(QUESTION_BANK[form["service"]]):

        keyboard.append([
            InlineKeyboardButton(
                f"ویرایش سؤال {index + 1}",
                callback_data=f"form:field:q:{index}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "✅ ثبت نهایی درخواست",
            callback_data="form:submit",
        )
    ])

    keyboard.append([
        InlineKeyboardButton(
            "لغو فرم",
            callback_data="form:cancel",
        )
    ])

    await context.bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ============================================================
# EDIT FORM FIELD
# ============================================================

async def edit_form_field(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
    field: str,
):

    form = context.user_data.get("form")

    if not form:
        await context.bot.send_message(
            chat_id=chat_id,
            text="فرمی برای ویرایش پیدا نشد.",
        )
        return

    if field == "name":

        form["awaiting"] = "name"
        form["return_to_review"] = True

        await context.bot.send_message(
            chat_id=chat_id,
            text="نام و نام خانوادگی جدید را وارد کنید:",
        )

        return

    if field == "phone":

        form["awaiting"] = "phone"
        form["return_to_review"] = True

        await context.bot.send_message(
            chat_id=chat_id,
            text="شماره تلفن جدید را وارد کنید:",
        )

        return

    if field.startswith("q:"):

        try:
            index = int(field.split(":", 1)[1])
        except ValueError:
            return

        if index < 0 or index >= len(QUESTION_BANK[form["service"]]):
            return

        form["index"] = index
        form["editing"] = True
        form["awaiting"] = None

        await send_question(chat_id, context)


# ============================================================
# FORM TEXT HANDLER
# ============================================================

async def handle_form_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> bool:

    form = context.user_data.get("form")

    if not form:
        return False

    message = update.effective_message

    if not message or not message.text:
        return False

    text = message.text.strip()
    awaiting = form.get("awaiting")

    if awaiting == "name":

        if len(text) < 3:

            await message.reply_text(
                "لطفاً نام و نام خانوادگی معتبر وارد کنید."
            )

            return True

        form["full_name"] = text
        form["awaiting"] = "phone"

        await message.reply_text(
            "شماره تلفن خود را وارد کنید:"
        )

        return True

    if awaiting == "phone":

        phone = clean_phone(text)

        if not valid_phone(phone):

            await message.reply_text(
                "شماره تلفن معتبر نیست. لطفاً دوباره وارد کنید."
            )

            return True

        form["phone"] = phone
        form["awaiting"] = None

        if form.get("return_to_review"):

            form["return_to_review"] = False

            await show_review(
                update.effective_chat.id,
                context,
            )

        else:

            form["index"] = 0

            await message.reply_text(
                "اطلاعات تماس ثبت شد. حالا به سؤال‌های درخواست پاسخ دهید."
            )

            await send_question(
                update.effective_chat.id,
                context,
            )

        return True

    if awaiting == "answer":

        if len(text) < 1:

            await message.reply_text(
                "لطفاً پاسخ سؤال را وارد کنید."
            )

            return True

        index = form["index"]

        await save_answer(
            update.effective_chat.id,
            context,
            index,
            text,
        )

        return True

    if awaiting == "other":

        if len(text) < 1:

            await message.reply_text(
                "لطفاً پاسخ خود را وارد کنید."
            )

            return True

        index = form["index"]

        await save_answer(
            update.effective_chat.id,
            context,
            index,
            text,
        )

        return True

    return False


# ============================================================
# END OF PART 2
# PART 3 CONTINUES BELOW THIS CODE
# ============================================================

# ============================================================
# PART 3 OF 4
# Request submission, admin controls, editing, pricing,
# tracking, and customer support
# ============================================================


# ============================================================
# ADMIN CHECK
# ============================================================

def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID and ADMIN_ID != 0


# ============================================================
# ADMIN REQUEST KEYBOARD
# ============================================================

def admin_request_keyboard(request_id: int):

    return InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "✅ تأیید اطلاعات",
                callback_data=f"admin:approve:{request_id}",
            )
        ],

        [
            InlineKeyboardButton(
                "✏️ درخواست اصلاح",
                callback_data=f"admin:edit:{request_id}",
            )
        ],

        [
            InlineKeyboardButton(
                "❌ لغو درخواست",
                callback_data=f"admin:cancel:{request_id}",
            )
        ],

    ])


# ============================================================
# SEND REQUEST TO ADMIN
# ============================================================

async def send_admin_request(
    context: ContextTypes.DEFAULT_TYPE,
    request_id: int,
):

    request_row = get_request(request_id)

    if not request_row:
        return

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=format_request(request_row),
        reply_markup=admin_request_keyboard(request_id),
    )


# ============================================================
# SUBMIT FORM
# ============================================================

async def submit_form(
    query,
    context: ContextTypes.DEFAULT_TYPE,
):

    user = query.from_user
    form = context.user_data.get("form")

    if not form:

        await query.answer(
            "فرم فعالی پیدا نشد.",
            show_alert=True,
        )

        return

    if not form.get("full_name") or not form.get("phone"):

        await query.answer(
            "نام و شماره تلفن باید تکمیل شوند.",
            show_alert=True,
        )

        return

    questions = QUESTION_BANK.get(form["service"], [])

    missing = []

    for question in questions:

        if not form["answers"].get(question["text"]):
            missing.append(question["text"])

    if missing:

        await query.answer(
            "لطفاً به همه سؤال‌ها پاسخ دهید.",
            show_alert=True,
        )

        return

    request_id = form.get("request_id")
    username = user.username or form.get("username", "")

    if form.get("mode") == "edit":

        old_request = get_request(request_id)

        if not old_request or old_request["user_id"] != user.id:

            await query.answer(
                "درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        if old_request["status"] != "needs_customer_edit":

            await query.answer(
                "این درخواست در وضعیت اصلاح نیست.",
                show_alert=True,
            )

            return

        update_request(
            request_id,
            username=username,
            full_name=form["full_name"],
            phone=form["phone"],
            service=form["service"],
            answers=json.dumps(
                form["answers"],
                ensure_ascii=False,
            ),
            status="pending_admin",
            edit_reason=None,
        )

        request_id = int(request_id)

    else:

        request_id = create_request(
            user_id=user.id,
            username=username,
            full_name=form["full_name"],
            phone=form["phone"],
            service=form["service"],
            answers=form["answers"],
        )

    context.user_data.pop("form", None)

    request_row = get_request(request_id)

    await query.answer("درخواست شما ثبت شد.")

    await query.message.reply_text(
        "✅ درخواست شما با موفقیت ثبت شد.\n\n"
        f"🔑 کد پیگیری شما: {request_row['code']}\n\n"
        "درخواست برای بررسی به مدیر ارسال شد. "
        "برای پیگیری، از گزینه «پیگیری سفارش» استفاده کنید."
    )

    try:

        await send_admin_request(
            context,
            request_id,
        )

    except Exception as error:

        logger.exception("Could not send request to admin: %s", error)

        await query.message.reply_text(
            "درخواست در سیستم ذخیره شده است، "
            "اما ارسال پیام به مدیر با مشکل روبه‌رو شد. "
            "لطفاً کمی بعد کد پیگیری خود را بررسی کنید."
        )


# ============================================================
# NOTIFY CUSTOMER
# ============================================================

async def notify_customer(
    context: ContextTypes.DEFAULT_TYPE,
    request_row,
    message: str,
    reply_markup=None,
):

    try:

        await context.bot.send_message(
            chat_id=request_row["user_id"],
            text=message,
            reply_markup=reply_markup,
        )

    except Exception as error:

        logger.warning(
            "Could not message customer %s: %s",
            request_row["user_id"],
            error,
        )


# ============================================================
# ADMIN REQUEST ACTIONS
# ============================================================

async def admin_request_action(
    query,
    context: ContextTypes.DEFAULT_TYPE,
    action: str,
    request_id: int,
):

    if not is_admin(query.from_user.id):

        await query.answer(
            "شما اجازه انجام این عملیات را ندارید.",
            show_alert=True,
        )

        return

    request_row = get_request(request_id)

    if not request_row:

        await query.answer(
            "درخواست پیدا نشد.",
            show_alert=True,
        )

        return

    if request_row["status"] != "pending_admin":

        await query.answer(
            "این درخواست قبلاً بررسی شده یا وضعیت آن تغییر کرده است.",
            show_alert=True,
        )

        return

    if action == "approve":

        context.user_data.pop("admin_waiting_reason", None)

        context.user_data["admin_waiting_price"] = request_id

        await query.answer("درخواست برای اعلام قیمت آماده شد.")

        await query.message.reply_text(
            f"درخواست شماره {request_id} انتخاب شد.\n\n"
            "مبلغ پیشنهادی را فقط به‌صورت عدد وارد کنید.\n"
            "مثال: 2500000"
        )

        return

    if action == "edit":

        context.user_data.pop("admin_waiting_price", None)

        context.user_data["admin_waiting_reason"] = request_id

        await query.answer("منتظر توضیح اصلاح هستیم.")

        await query.message.reply_text(
            f"برای درخواست شماره {request_id}، "
            "دلیل یا توضیح اصلاح را بنویسید.\n\n"
            "این توضیح برای مشتری ارسال می‌شود."
        )

        return

    if action == "cancel":

        update_request(
            request_id,
            status="cancelled",
        )

        await query.answer("درخواست لغو شد.")

        await notify_customer(
            context,
            request_row,
            (
                "❌ درخواست شما توسط مدیر لغو شد.\n\n"
                f"کد پیگیری: {request_row['code']}\n"
                "برای اطلاعات بیشتر با پشتیبانی تماس بگیرید."
            ),
        )

        await query.message.reply_text(
            f"درخواست شماره {request_id} لغو شد."
        )

        return


# ============================================================
# CUSTOMER EDIT KEYBOARD
# ============================================================

def customer_edit_keyboard(request_id: int):

    return InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "✏️ ویرایش اطلاعات",
                callback_data=f"customer:edit:{request_id}",
            )
        ],

        [
            InlineKeyboardButton(
                "لغو درخواست",
                callback_data=f"customer:cancel:{request_id}",
            )
        ],

    ])


# ============================================================
# CUSTOMER EDIT START
# ============================================================

async def customer_start_edit(
    query,
    context: ContextTypes.DEFAULT_TYPE,
    request_id: int,
):

    user = query.from_user
    request_row = get_request(request_id)

    if not request_row or request_row["user_id"] != user.id:

        await query.answer(
            "این درخواست متعلق به شما نیست.",
            show_alert=True,
        )

        return

    if request_row["status"] != "needs_customer_edit":

        await query.answer(
            "این درخواست در حال حاضر نیاز به اصلاح ندارد.",
            show_alert=True,
        )

        return

    context.user_data.pop("waiting_track", None)

    context.user_data["form"] = {

        "mode": "edit",
        "request_id": request_id,
        "user_id": user.id,
        "username": user.username or "",
        "service": request_row["service"],
        "full_name": request_row["full_name"],
        "phone": request_row["phone"],
        "answers": parse_answers(request_row),
        "index": 0,
        "awaiting": None,
        "editing": False,
        "return_to_review": False,

    }

    await query.answer("فرم ویرایش باز شد.")

    await query.message.reply_text(
        "✏️ امکان اصلاح اطلاعات درخواست شما فعال شد.\n\n"
        "از فهرست زیر، بخش موردنظر را ویرایش کنید. "
        "پس از پایان، روی «ثبت نهایی درخواست» بزنید."
    )

    await show_review(
        query.message.chat_id,
        context,
    )


# ============================================================
# CUSTOMER CANCEL REQUEST
# ============================================================

async def customer_cancel_request(
    query,
    context: ContextTypes.DEFAULT_TYPE,
    request_id: int,
):

    user = query.from_user
    request_row = get_request(request_id)

    if not request_row or request_row["user_id"] != user.id:

        await query.answer(
            "این درخواست متعلق به شما نیست.",
            show_alert=True,
        )

        return

    allowed_statuses = {
        "needs_customer_edit",
        "quoted",
        "quote_accepted",
    }

    if request_row["status"] not in allowed_statuses:

        await query.answer(
            "در این مرحله امکان لغو درخواست وجود ندارد.",
            show_alert=True,
        )

        return

    update_request(
        request_id,
        status="customer_cancelled",
    )

    await query.answer("درخواست لغو شد.")

    await query.message.reply_text(
        "درخواست شما لغو شد."
    )

    try:

        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                "⚠️ مشتری درخواست خود را لغو کرد.\n\n"
                f"شماره درخواست: {request_id}\n"
                f"کد پیگیری: {request_row['code']}"
            ),
        )

    except Exception as error:

        logger.warning("Cancel notification failed: %s", error)


# ============================================================
# ADMIN PRICE MESSAGE
# ============================================================

async def send_quote_to_customer(
    context: ContextTypes.DEFAULT_TYPE,
    request_id: int,
):

    request_row = get_request(request_id)

    if not request_row:
        return

    amount = request_row["quote_amount"]

    keyboard = InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "✅ تأیید قیمت",
                callback_data=f"quote:accept:{request_id}",
            )
        ],

        [
            InlineKeyboardButton(
                "💬 درخواست بررسی مجدد قیمت",
                callback_data=f"quote:reprice:{request_id}",
            )
        ],

        [
            InlineKeyboardButton(
                "لغو درخواست",
                callback_data=f"quote:cancel:{request_id}",
            )
        ],

    ])

    await notify_customer(
        context,
        request_row,
        (
            "✅ اطلاعات درخواست شما بررسی شد.\n\n"
            f"💰 مبلغ پیشنهادی: {amount:,} تومان\n\n"
            "لطفاً یکی از گزینه‌های زیر را انتخاب کنید."
        ),
        keyboard,
    )


# ============================================================
# ADMIN TEXT HANDLER
# ============================================================

async def handle_admin_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> bool:

    user = update.effective_user
    message = update.effective_message

    if not user or not message or not message.text:
        return False

    if not is_admin(user.id):
        return False

    text = normalize_digits(message.text.strip())

    # --------------------------------------------------------
    # ADMIN ENTERS A PRICE
    # --------------------------------------------------------

    request_id = context.user_data.get("admin_waiting_price")

    if request_id:

        if not text.isdigit():

            await message.reply_text(
                "مبلغ باید فقط عدد باشد. دوباره وارد کنید:"
            )

            return True

        amount = int(text)

        if amount <= 0 or amount > 10_000_000_000:

            await message.reply_text(
                "مبلغ واردشده معتبر نیست. دوباره تلاش کنید:"
            )

            return True

        request_row = get_request(request_id)

        if not request_row or request_row["status"] not in (
            "pending_admin",
            "quoted",
        ):

            context.user_data.pop("admin_waiting_price", None)

            await message.reply_text(
                "این درخواست دیگر در وضعیت اعلام قیمت نیست."
            )

            return True

        update_request(
            request_id,
            status="quoted",
            quote_amount=amount,
        )

        context.user_data.pop("admin_waiting_price", None)

        await send_quote_to_customer(
            context,
            request_id,
        )

        await message.reply_text(
            f"✅ مبلغ {amount:,} تومان برای درخواست {request_id} ارسال شد."
        )

        return True

    # --------------------------------------------------------
    # ADMIN ENTERS AN EDIT REASON
    # --------------------------------------------------------

    request_id = context.user_data.get("admin_waiting_reason")

    if request_id:

        if len(text) < 3:

            await message.reply_text(
                "لطفاً توضیح کامل‌تری برای اصلاح بنویسید:"
            )

            return True

        request_row = get_request(request_id)

        if not request_row or request_row["status"] != "pending_admin":

            context.user_data.pop("admin_waiting_reason", None)

            await message.reply_text(
                "این درخواست دیگر در انتظار بررسی نیست."
            )

            return True

        update_request(
            request_id,
            status="needs_customer_edit",
            edit_reason=text,
        )

        context.user_data.pop("admin_waiting_reason", None)

        request_row = get_request(request_id)

        await notify_customer(
            context,
            request_row,
            (
                "✏️ مدیر درخواست شما را برای اصلاح اطلاعات برگردانده است.\n\n"
                f"توضیح مدیر:\n{text}\n\n"
                "پس از اصلاح، اطلاعات را دوباره ثبت کنید."
            ),
            customer_edit_keyboard(request_id),
        )

        await message.reply_text(
            f"✅ توضیح اصلاح برای مشتری درخواست {request_id} ارسال شد."
        )

        return True

    # --------------------------------------------------------
    # CUSTOMER REQUESTS A PRICE REVIEW
    # --------------------------------------------------------

    request_id = context.user_data.get("admin_waiting_reprice_note")

    if request_id:

        if len(text) < 2:

            await message.reply_text(
                "توضیح کوتاه‌تر یا کامل‌تری وارد کنید."
            )

            return True

        request_row = get_request(request_id)

        if not request_row or request_row["status"] != "quoted":

            context.user_data.pop("admin_waiting_reprice_note", None)

            await message.reply_text(
                "این درخواست دیگر در وضعیت بررسی قیمت نیست."
            )

            return True

        update_request(
            request_id,
            admin_note=text,
            status="pending_admin",
        )

        context.user_data.pop("admin_waiting_reprice_note", None)

        await message.reply_text(
            "درخواست بررسی مجدد قیمت ثبت شد."
        )

        await send_admin_request(
            context,
            request_id,
        )

        return True

    return False


# ============================================================
# CUSTOMER QUOTE ACTIONS
# ============================================================

async def customer_quote_action(
    query,
    context: ContextTypes.DEFAULT_TYPE,
    action: str,
    request_id: int,
):

    user = query.from_user
    request_row = get_request(request_id)

    if not request_row or request_row["user_id"] != user.id:

        await query.answer(
            "این درخواست متعلق به شما نیست.",
            show_alert=True,
        )

        return

    if action == "accept":

        if request_row["status"] != "quoted":

            await query.answer(
                "این قیمت دیگر در وضعیت تأیید نیست.",
                show_alert=True,
            )

            return

        update_request(
            request_id,
            status="quote_accepted",
        )

        await query.answer("قیمت تأیید شد.")

        await query.message.reply_text(
            "✅ قیمت تأیید شد.\n\n"
            f"👤 صاحب حساب: {BANK_OWNER}\n"
            f"💳 شماره شبا: {BANK_IBAN}\n"
            f"💰 مبلغ: {request_row['quote_amount']:,} تومان\n\n"
            "پس از پرداخت، تصویر رسید را همین‌جا ارسال کنید."
        )

        return

    if action == "reprice":

        if request_row["status"] != "quoted":

            await query.answer(
                "درخواست در وضعیت بررسی قیمت نیست.",
                show_alert=True,
            )

            return

        context.user_data["customer_waiting_reprice_note"] = request_id

        await query.answer("")

        await query.message.reply_text(
            "توضیح دهید چرا درخواست بررسی مجدد قیمت دارید:"
        )

        return

    if action == "cancel":

        await customer_cancel_request(
            query,
            context,
            request_id,
        )

        return


# ============================================================
# CUSTOMER TRACKING
# ============================================================

async def track_request(
    update: Update,
    code: str,
    context: ContextTypes.DEFAULT_TYPE,
):

    code = code.strip().upper()

    if not re.fullmatch(r"[A-Z0-9]{5}", code):

        await update.effective_message.reply_text(
            "کد پیگیری باید دقیقاً ۵ کاراکتر انگلیسی یا عدد باشد. "
            "دوباره وارد کنید:"
        )

        return

    request_row = get_request_by_code(code)

    if not request_row:

        await update.effective_message.reply_text(
            "❌ سفارشی با این کد پیدا نشد. کد را بررسی کنید و دوباره بفرستید:"
        )

        return

    if request_row["user_id"] != update.effective_user.id:

        await update.effective_message.reply_text(
            "این کد متعلق به حساب کاربری شما نیست."
        )

        return

    await update.effective_message.reply_text(
        "🔎 وضعیت درخواست شما\n\n"
        f"کد پیگیری: {request_row['code']}\n"
        f"نوع درخواست: {request_row['service']}\n"
        f"وضعیت: {get_status_text(request_row['status'])}\n"
        f"تاریخ ثبت: {request_row['created_at']}"
    )


# ============================================================
# SUPPORT
# ============================================================

async def handle_support_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> bool:

    if not context.user_data.get("waiting_support"):
        return False

    message = update.effective_message
    user = update.effective_user

    if not message or not message.text or not user:
        return False

    text = message.text.strip()

    if len(text) < 2:

        await message.reply_text(
            "لطفاً پیام خود را کامل‌تر بنویسید."
        )

        return True

    context.user_data.pop("waiting_support", None)

    try:

        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                "💬 پیام جدید پشتیبانی\n\n"
                f"نام: {user.full_name}\n"
                f"شناسه کاربر: {user.id}\n"
                f"نام کاربری: @{user.username or 'ندارد'}\n\n"
                f"پیام:\n{text}\n\n"
                "برای پاسخ از دستور زیر استفاده کنید:\n"
                f"/reply {user.id} متن پاسخ"
            ),
        )

        await message.reply_text(
            "✅ پیام شما برای پشتیبانی ارسال شد."
        )

    except Exception as error:

        logger.exception("Support message failed: %s", error)

        await message.reply_text(
            "ارسال پیام انجام نشد. لطفاً کمی بعد دوباره تلاش کنید."
        )

    return True


# ============================================================
# ADMIN REPLY COMMAND
# ============================================================

async def reply_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    user = update.effective_user

    if not user or not is_admin(user.id):

        await update.effective_message.reply_text(
            "شما اجازه استفاده از این دستور را ندارید."
        )

        return

    if len(context.args) < 2:

        await update.effective_message.reply_text(
            "روش استفاده:\n"
            "/reply USER_ID متن پاسخ"
        )

        return

    try:
        customer_id = int(context.args[0])
    except ValueError:

        await update.effective_message.reply_text(
            "شناسه کاربر معتبر نیست."
        )

        return

    answer = " ".join(context.args[1:]).strip()

    try:

        await context.bot.send_message(
            chat_id=customer_id,
            text=f"💬 پاسخ پشتیبانی:\n\n{answer}",
        )

        await update.effective_message.reply_text(
            "✅ پاسخ برای مشتری ارسال شد."
        )

    except Exception as error:

        logger.exception("Admin reply failed: %s", error)

        await update.effective_message.reply_text(
            "ارسال پاسخ انجام نشد."
        )


# ============================================================
# CUSTOMER TEXT ROUTER
# ============================================================

async def handle_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    message = update.effective_message

    if not message or not message.text:
        return

    user = update.effective_user

    if not user:
        return

    # Admin's pending text actions
    if await handle_admin_text(update, context):
        return

    # Customer's form
    if await handle_form_text(update, context):
        return

    # Customer's price review explanation
    request_id = context.user_data.get("customer_waiting_reprice_note")

    if request_id:

        text = message.text.strip()

        if len(text) < 2:

            await message.reply_text(
                "لطفاً توضیح خود را کامل‌تر بنویسید:"
            )

            return

        request_row = get_request(request_id)

        if not request_row or request_row["user_id"] != user.id:

            context.user_data.pop(
                "customer_waiting_reprice_note",
                None,
            )

            await message.reply_text(
                "درخواست معتبر نیست."
            )

            return

        if request_row["status"] != "quoted":

            context.user_data.pop(
                "customer_waiting_reprice_note",
                None,
            )

            await message.reply_text(
                "این درخواست دیگر در وضعیت بررسی قیمت نیست."
            )

            return

        context.user_data.pop(
            "customer_waiting_reprice_note",
            None,
        )

        update_request(
            request_id,
            status="pending_admin",
            admin_note=text,
        )

        await message.reply_text(
            "✅ درخواست بررسی مجدد قیمت برای مدیر ارسال شد."
        )

        try:

            keyboard = InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "💰 بررسی مجدد قیمت",
                        callback_data=f"admin:reprice:{request_id}",
                    )
                ],

            ])

            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=(
                    "💬 مشتری درخواست بررسی مجدد قیمت دارد.\n\n"
                    f"شماره درخواست: {request_id}\n"
                    f"کد پیگیری: {request_row['code']}\n\n"
                    f"توضیح مشتری:\n{text}"
                ),
                reply_markup=keyboard,
            )

        except Exception as error:

            logger.exception(
                "Could not send price review request: %s",
                error,
            )

        return

    # Tracking code is accepted only after pressing Track Order
    if context.user_data.get("waiting_track"):

        code = message.text.strip()

        await track_request(
            update,
            code,
            context,
        )

        if re.fullmatch(r"[A-Z0-9]{5}", code.upper()):

            context.user_data.pop("waiting_track", None)

        return

    # Customer support
    if await handle_support_text(update, context):
        return

    await message.reply_text(
        "برای استفاده از ربات، یکی از گزینه‌های منو را انتخاب کنید. "
        "برای نمایش منو /start را بزنید."
    )


# ============================================================
# END OF PART 3
# PART 4 CONTINUES BELOW THIS CODE
# ============================================================

# ============================================================
# PART 4 OF 4
# Payment receipt, callback router, and bot startup
# ============================================================


# ============================================================
# RECEIVE PAYMENT RECEIPT
# ============================================================

async def receive_receipt(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    user = update.effective_user
    message = update.effective_message

    if not user or not message:
        return

    if not message.photo and not message.document:
        return

    # Find the most recent request belonging to this user
    with db_connect() as db:

        request_row = db.execute(
            """
            SELECT *
            FROM requests
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (user.id,)
        ).fetchone()

    if not request_row:

        await message.reply_text(
            "درخواستی برای شما پیدا نشد."
        )

        return

    if request_row["status"] != "quote_accepted":

        await message.reply_text(
            "درخواست شما در وضعیت ارسال رسید پرداخت نیست.\n"
            "ابتدا باید قیمت پیشنهادی را تأیید کنید."
        )

        return

    request_id = request_row["id"]

    try:

        # Forward the original receipt to the admin
        await context.bot.forward_message(
            chat_id=ADMIN_ID,
            from_chat_id=message.chat_id,
            message_id=message.message_id,
        )

        receipt_keyboard = InlineKeyboardMarkup([

            [
                InlineKeyboardButton(
                    "✅ تأیید رسید",
                    callback_data=f"receipt:approve:{request_id}",
                )
            ],

            [
                InlineKeyboardButton(
                    "❌ رد رسید",
                    callback_data=f"receipt:reject:{request_id}",
                )
            ],

        ])

        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                "🧾 رسید پرداخت جدید دریافت شد.\n\n"
                f"شماره درخواست: {request_id}\n"
                f"کد پیگیری: {request_row['code']}\n"
                f"نام مشتری: {request_row['full_name']}\n"
                f"مبلغ اعلام‌شده: {request_row['quote_amount']:,} تومان"
            ),
            reply_markup=receipt_keyboard,
        )

        update_request(
            request_id,
            status="receipt_received",
        )

        await message.reply_text(
            "✅ رسید شما دریافت و برای بررسی به مدیر ارسال شد.\n"
            "پس از بررسی، نتیجه از طریق همین ربات به شما اطلاع داده می‌شود."
        )

    except Exception as error:

        logger.exception("Receipt forwarding failed: %s", error)

        await message.reply_text(
            "ارسال رسید با مشکل روبه‌رو شد. لطفاً دوباره تلاش کنید."
        )


# ============================================================
# ADMIN RECEIPT ACTION
# ============================================================

async def admin_receipt_action(
    query,
    context: ContextTypes.DEFAULT_TYPE,
    action: str,
    request_id: int,
):

    if not is_admin(query.from_user.id):

        await query.answer(
            "شما اجازه انجام این عملیات را ندارید.",
            show_alert=True,
        )

        return

    request_row = get_request(request_id)

    if not request_row:

        await query.answer(
            "درخواست پیدا نشد.",
            show_alert=True,
        )

        return

    if request_row["status"] != "receipt_received":

        await query.answer(
            "این رسید قبلاً بررسی شده یا وضعیت درخواست تغییر کرده است.",
            show_alert=True,
        )

        return

    if action == "approve":

        update_request(
            request_id,
            status="paid",
        )

        await query.answer("رسید تأیید شد.")

        await notify_customer(
            context,
            request_row,
            (
                "✅ پرداخت شما توسط مدیر تأیید شد.\n\n"
                "درخواست شما وارد مرحله انجام کار شد.\n"
                f"کد پیگیری: {request_row['code']}"
            ),
        )

        await query.message.reply_text(
            f"پرداخت درخواست {request_id} تأیید شد."
        )

        return

    if action == "reject":

        update_request(
            request_id,
            status="quote_accepted",
        )

        await query.answer("رسید رد شد.")

        await notify_customer(
            context,
            request_row,
            (
                "❌ رسید پرداخت شما تأیید نشد.\n\n"
                "لطفاً رسید واضح و صحیح را دوباره ارسال کنید."
            ),
        )

        await query.message.reply_text(
            f"رسید درخواست {request_id} رد شد."
        )

        return


# ============================================================
# ADMIN REPRICE ACTION
# ============================================================

async def admin_reprice_action(
    query,
    context: ContextTypes.DEFAULT_TYPE,
    request_id: int,
):

    if not is_admin(query.from_user.id):

        await query.answer(
            "شما اجازه انجام این عملیات را ندارید.",
            show_alert=True,
        )

        return

    request_row = get_request(request_id)

    if not request_row:

        await query.answer(
            "درخواست پیدا نشد.",
            show_alert=True,
        )

        return

    if request_row["status"] != "pending_admin":

        await query.answer(
            "این درخواست در وضعیت بررسی مجدد قیمت نیست.",
            show_alert=True,
        )

        return

    context.user_data["admin_waiting_price"] = request_id

    await query.answer("")

    await query.message.reply_text(
        f"مبلغ جدید برای درخواست {request_id} را وارد کنید:"
    )


# ============================================================
# CALLBACK ROUTER
# ============================================================

async def buttons(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    query = update.callback_query

    if not query:
        return

    data = query.data or ""
    user = query.from_user

    # --------------------------------------------------------
    # MEMBERSHIP CHECK BUTTON
    # --------------------------------------------------------

    if data == "membership:check":

        if await is_member(user.id, context):

            await query.answer("عضویت تأیید شد.")

            await query.message.reply_text(
                "✅ عضویت شما تأیید شد."
            )

            await show_main_menu(
                query.message.chat_id,
                context,
            )

        else:

            await query.answer(
                "هنوز عضو کانال نشده‌اید.",
                show_alert=True,
            )

            await show_join_message(
                query.message.chat_id,
                context,
            )

        return

    # --------------------------------------------------------
    # ADMIN USERS DO NOT NEED CUSTOMER MEMBERSHIP CHECK
    # --------------------------------------------------------

    if not is_admin(user.id):

        if not await is_member(user.id, context):

            await query.answer(
                "برای استفاده از ربات باید عضو کانال باشید.",
                show_alert=True,
            )

            await show_join_message(
                query.message.chat_id,
                context,
            )

            return

    # --------------------------------------------------------
    # MAIN MENU
    # --------------------------------------------------------

    if data == "menu:site":

        await query.answer()

        await begin_form(
            chat_id=query.message.chat_id,
            user_id=user.id,
            username=user.username or "",
            service="طراحی سایت",
            context=context,
        )

        return

    if data == "menu:bot":

        await query.answer()

        await begin_form(
            chat_id=query.message.chat_id,
            user_id=user.id,
            username=user.username or "",
            service="ساخت ربات",
            context=context,
        )

        return

    if data == "menu:track":

        context.user_data.pop("form", None)
        context.user_data["waiting_track"] = True

        await query.answer()

        await query.message.reply_text(
            "🔎 کد پنج‌کاراکتری پیگیری سفارش خود را وارد کنید:"
        )

        return

    if data == "menu:complete":

        await query.answer()

        await query.message.reply_text(
            "این بخش در به‌روزرسانی‌های بعدی فعال می‌شود. 🛠️\n\n"
            "برای مشاهده وضعیت درخواست ثبت‌شده، "
            "از گزینه «پیگیری سفارش» استفاده کنید."
        )

        return

    if data == "menu:support":

        context.user_data.pop("form", None)
        context.user_data["waiting_track"] = False
        context.user_data["waiting_support"] = True

        await query.answer()

        await query.message.reply_text(
            "💬 پیام خود را برای پشتیبانی بنویسید:"
        )

        return

    # --------------------------------------------------------
    # FORM ANSWER BUTTONS
    # --------------------------------------------------------

    if data.startswith("ans:"):

        form = context.user_data.get("form")

        if not form:

            await query.answer(
                "فرم فعالی وجود ندارد.",
                show_alert=True,
            )

            return

        try:

            _, index_text, option_text = data.split(":")

            index = int(index_text)
            option_index = int(option_text)

            questions = QUESTION_BANK[form["service"]]

            question = questions[index]
            answer = question["options"][option_index]

        except (ValueError, IndexError, KeyError):

            await query.answer(
                "گزینه معتبر نیست.",
                show_alert=True,
            )

            return

        await query.answer()

        await save_answer(
            query.message.chat_id,
            context,
            index,
            answer,
        )

        return

    if data.startswith("ansother:"):

        form = context.user_data.get("form")

        if not form:

            await query.answer(
                "فرم فعالی وجود ندارد.",
                show_alert=True,
            )

            return

        try:
            index = int(data.split(":")[1])
        except (ValueError, IndexError):

            await query.answer(
                "شماره سؤال معتبر نیست.",
                show_alert=True,
            )

            return

        if index < 0 or index >= len(QUESTION_BANK[form["service"]]):

            await query.answer(
                "شماره سؤال معتبر نیست.",
                show_alert=True,
            )

            return

        form["awaiting"] = "other"

        await query.answer()

        await query.message.reply_text(
            "لطفاً پاسخ موردنظر خود را به‌صورت متن ارسال کنید:"
        )

        return

    # --------------------------------------------------------
    # FORM REVIEW BUTTONS
    # --------------------------------------------------------

    if data == "form:submit":

        await submit_form(
            query,
            context,
        )

        return

    if data == "form:cancel":

        context.user_data.pop("form", None)

        await query.answer("فرم لغو شد.")

        await query.message.reply_text(
            "فرم ثبت درخواست لغو شد.\n"
            "برای شروع دوباره /start را بزنید."
        )

        return

    if data == "form:field:name":

        await query.answer()

        await edit_form_field(
            query.message.chat_id,
            context,
            "name",
        )

        return

    if data == "form:field:phone":

        await query.answer()

        await edit_form_field(
            query.message.chat_id,
            context,
            "phone",
        )

        return

    if data.startswith("form:field:q:"):

        index = data.rsplit(":", 1)[1]

        await query.answer()

        await edit_form_field(
            query.message.chat_id,
            context,
            f"q:{index}",
        )

        return

    # --------------------------------------------------------
    # ADMIN REQUEST BUTTONS
    # --------------------------------------------------------

    if data.startswith("admin:approve:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await admin_request_action(
            query,
            context,
            "approve",
            request_id,
        )

        return

    if data.startswith("admin:edit:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await admin_request_action(
            query,
            context,
            "edit",
            request_id,
        )

        return

    if data.startswith("admin:cancel:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await admin_request_action(
            query,
            context,
            "cancel",
            request_id,
        )

        return

    if data.startswith("admin:reprice:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await admin_reprice_action(
            query,
            context,
            request_id,
        )

        return

    # --------------------------------------------------------
    # CUSTOMER EDIT AND CANCEL BUTTONS
    # --------------------------------------------------------

    if data.startswith("customer:edit:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await customer_start_edit(
            query,
            context,
            request_id,
        )

        return

    if data.startswith("customer:cancel:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await customer_cancel_request(
            query,
            context,
            request_id,
        )

        return

    # --------------------------------------------------------
    # CUSTOMER QUOTE BUTTONS
    # --------------------------------------------------------

    if data.startswith("quote:accept:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await customer_quote_action(
            query,
            context,
            "accept",
            request_id,
        )

        return

    if data.startswith("quote:reprice:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await customer_quote_action(
            query,
            context,
            "reprice",
            request_id,
        )

        return

    if data.startswith("quote:cancel:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await customer_quote_action(
            query,
            context,
            "cancel",
            request_id,
        )

        return

    # --------------------------------------------------------
    # ADMIN RECEIPT BUTTONS
    # --------------------------------------------------------

    if data.startswith("receipt:approve:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await admin_receipt_action(
            query,
            context,
            "approve",
            request_id,
        )

        return

    if data.startswith("receipt:reject:"):

        try:
            request_id = int(data.rsplit(":", 1)[1])
        except ValueError:

            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )

            return

        await admin_receipt_action(
            query,
            context,
            "reject",
            request_id,
        )

        return

    await query.answer(
        "این دکمه شناخته نشد.",
        show_alert=True,
    )


# ============================================================
# BOT STARTUP
# ============================================================

def main():

    if not BOT_TOKEN:

        raise RuntimeError(
            "BOT_TOKEN is missing. Set it in the host environment variables."
        )

    if ADMIN_ID == 0:

        raise RuntimeError(
            "ADMIN_ID is missing. Set the numeric Telegram admin ID."
        )

    init_db()

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        CommandHandler("cancel", cancel)
    )

    application.add_handler(
        CommandHandler("reply", reply_command)
    )

    application.add_handler(
        CallbackQueryHandler(buttons)
    )

    application.add_handler(
        MessageHandler(
            filters.PHOTO | filters.Document.ALL,
            receive_receipt,
        )
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text,
        )
    )

    logger.info("SiteYar bot is starting...")

    application.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()


# ============================================================
# END OF SITEYAR BOT
# ============================================================
