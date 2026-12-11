
import os
import re
import json
import sqlite3
import secrets
import string
import logging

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

# ==================================================
# تنظیمات اصلی
# ==================================================

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_ID = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

SAMPLE_SITE = "https://behindthe90minutes.github.io/Amiri/"

DB_PATH = os.getenv("DB_PATH", "siteyar.db")

if not BOT_TOKEN:
    raise RuntimeError("متغیر BOT_TOKEN تنظیم نشده است.")

if ADMIN_ID <= 0:
    raise RuntimeError("متغیر ADMIN_ID معتبر نیست.")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger("SiteYarBot")


# ==================================================
# سوالات طراحی سایت
# ==================================================

SITE_QUESTIONS = [
    {
        "text": "چه نوع وب‌سایتی مدنظر دارید؟",
        "options": [
            "فروشگاهی",
            "شرکتی",
            "شخصی",
            "آموزشی",
            "خبری",
            "خدماتی",
            "سایر",
        ],
        "other_options": [
            "نمونه‌کار و رزومه",
            "معرفی محصول",
            "وب‌سایت پزشکی",
            "وب‌سایت گردشگری",
            "وب‌سایت املاک",
        ],
    },
    {
        "text": "زمینه فعالیت وب‌سایت شما چیست؟",
        "options": [
            "پوشاک و مد",
            "غذا و خوراکی",
            "فناوری و کامپیوتر",
            "آموزش",
            "خدمات فنی",
            "هنر و سرگرمی",
            "سایر",
        ],
        "other_options": [
            "سلامت و پزشکی",
            "املاک و ساختمان",
            "گردشگری",
            "حمل‌ونقل",
            "فعالیت شخصی",
        ],
    },
    {
        "text": "هدف اصلی شما از راه‌اندازی وب‌سایت چیست؟",
        "options": [
            "فروش محصولات",
            "معرفی شرکت",
            "معرفی خدمات",
            "آموزش آنلاین",
            "انتشار اطلاعات",
            "سایر",
        ],
        "other_options": [
            "دریافت درخواست مشتری",
            "معرفی نمونه‌کارها",
            "رزرو آنلاین",
            "ساخت جامعه کاربران",
        ],
    },
    {
        "text": "چه بخش‌هایی در وب‌سایت نیاز دارید؟",
        "options": [
            "صفحه اصلی و درباره ما",
            "محصولات و خدمات",
            "تماس با ما",
            "وبلاگ",
            "گالری تصاویر",
            "همه موارد",
            "سایر",
        ],
        "other_options": [
            "صفحه پرسش‌های متداول",
            "صفحه نظرات مشتریان",
            "پنل کاربران",
            "صفحه رزرو و نوبت‌دهی",
        ],
    },
    {
        "text": "چه امکاناتی برای وب‌سایت نیاز دارید؟",
        "options": [
            "سبد خرید و پرداخت",
            "پنل مدیریت",
            "ثبت‌نام کاربران",
            "فرم تماس",
            "جست‌وجو",
            "ترکیبی از موارد بالا",
            "سایر",
        ],
        "other_options": [
            "چندزبانه بودن",
            "اتصال به شبکه‌های اجتماعی",
            "گزارش‌گیری",
            "اتصال به سامانه‌های دیگر",
        ],
    },
    {
        "text": "بودجه تقریبی شما برای این پروژه چقدر است؟",
        "options": [
            "اقتصادی",
            "متوسط",
            "حرفه‌ای",
            "بالاتر",
            "هنوز مشخص نیست",
            "سایر",
        ],
        "other_options": [
            "لطفاً پس از بررسی نیازها پیشنهاد دهید",
            "نیاز به مشاوره دارم",
        ],
    },
]


# ==================================================
# سوالات ساخت ربات تلگرام
# ==================================================

BOT_QUESTIONS = [
    {
        "text": "چه نوع رباتی مدنظر دارید؟",
        "options": [
            "ربات فروشگاهی",
            "ربات پشتیبانی",
            "ربات عضویت اجباری",
            "ربات مدیریت گروه",
            "ربات ثبت سفارش",
            "ربات اختصاصی",
            "سایر",
        ],
        "other_options": [
            "ربات آموزشی",
            "ربات اطلاع‌رسانی",
            "ربات سرگرمی",
            "ربات مدیریت کانال",
        ],
    },
    {
        "text": "هدف اصلی ربات شما چیست؟",
        "options": [
            "فروش محصولات",
            "پاسخ‌گویی خودکار",
            "ثبت سفارش",
            "مدیریت کاربران",
            "ارسال اطلاعیه",
            "سرگرمی و خدمات",
            "سایر",
        ],
        "other_options": [
            "دریافت اطلاعات کاربران",
            "رزرو و نوبت‌دهی",
            "مدیریت پرداخت‌ها",
            "اتصال به وب‌سایت",
        ],
    },
    {
        "text": "ربات برای چه گروهی از کاربران استفاده می‌شود؟",
        "options": [
            "مشتریان",
            "اعضای گروه",
            "اعضای کانال",
            "کارمندان",
            "عموم کاربران",
            "سایر",
        ],
        "other_options": [
            "دانش‌آموزان و دانشجویان",
            "اعضای یک مجموعه",
            "کاربران ثبت‌نام‌شده",
        ],
    },
    {
        "text": "چه امکاناتی برای ربات نیاز دارید؟",
        "options": [
            "دکمه‌های شیشه‌ای",
            "فرم دریافت اطلاعات",
            "پنل مدیریت",
            "پیام‌های خودکار",
            "پرداخت آنلاین",
            "سیستم سفارش‌گیری",
            "سایر",
        ],
        "other_options": [
            "گزارش‌گیری",
            "ارسال پیام گروهی",
            "اتصال به وب‌سایت",
            "مدیریت چند مدیر",
        ],
    },
    {
        "text": "بودجه تقریبی شما برای ساخت ربات چقدر است؟",
        "options": [
            "اقتصادی",
            "متوسط",
            "حرفه‌ای",
            "بالاتر",
            "هنوز مشخص نیست",
            "سایر",
        ],
        "other_options": [
            "لطفاً پس از بررسی نیازها پیشنهاد دهید",
            "نیاز به مشاوره دارم",
        ],
    },
]


# ==================================================
# اتصال به پایگاه داده
# ==================================================

def db_connect():
    connection = sqlite3.connect(
        DB_PATH,
        timeout=30,
    )
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with db_connect() as conn:

        conn.execute("PRAGMA journal_mode=WAL")

        # درخواست‌های مشتریان
        conn.execute("""
            CREATE TABLE IF NOT EXISTS form_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                kind TEXT NOT NULL,
                contact_json TEXT NOT NULL,
                answers_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                admin_note TEXT,
                edit_index INTEGER,
                tracking_code TEXT UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # سازگاری با دیتابیس نسخه‌های قبلی
        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(form_requests)"
            ).fetchall()
        }

        migrations = {
            "username": "ALTER TABLE form_requests ADD COLUMN username TEXT",
            "edit_index": "ALTER TABLE form_requests ADD COLUMN edit_index INTEGER",
            "tracking_code": "ALTER TABLE form_requests ADD COLUMN tracking_code TEXT",
        }

        for column, sql in migrations.items():
            if column not in columns:
                conn.execute(sql)

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_form_requests_tracking_code
            ON form_requests(tracking_code)
        """)


# ==================================================
# ابزارهای عمومی
# ==================================================

def normalize_digits(value):
    persian = "۰۱۲۳۴۵۶۷۸۹"
    arabic = "٠١٢٣٤٥٦٧٨٩"
    english = "0123456789"

    for old, new in zip(persian, english):
        value = value.replace(old, new)

    for old, new in zip(arabic, english):
        value = value.replace(old, new)

    return value


def clean_phone(value):
    value = normalize_digits(value.strip())
    value = re.sub(r"[^\d+]", "", value)

    if value.count("+") > 1:
        return None

    if "+" in value and not value.startswith("+"):
        return None

    digits = value.replace("+", "")

    if not digits.isdigit():
        return None

    if not 8 <= len(digits) <= 15:
        return None

    return value


def generate_tracking_code():
    alphabet = string.ascii_uppercase + string.digits

    return "".join(
        secrets.choice(alphabet)
        for _ in range(5)
    )


def is_admin(user_id):
    return user_id == ADMIN_ID


def get_questions(kind):
    return SITE_QUESTIONS if kind == "site" else BOT_QUESTIONS


def get_form_title(kind):
    return "طراحی وب‌سایت" if kind == "site" else "ساخت ربات تلگرام"

# ==================================================
# ذخیره و بازیابی درخواست‌ها
# ==================================================

def save_request(user_id, username, kind, contact, answers, request_id=None):
    contact_json = json.dumps(contact, ensure_ascii=False)
    answers_json = json.dumps(answers, ensure_ascii=False)

    with db_connect() as conn:
        if request_id:
            cursor = conn.execute("""
                UPDATE form_requests
                SET
                    username = ?,
                    kind = ?,
                    contact_json = ?,
                    answers_json = ?,
                    status = 'pending',
                    admin_note = NULL,
                    edit_index = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                  AND user_id = ?
                  AND status = 'needs_edit'
            """, (
                username,
                kind,
                contact_json,
                answers_json,
                request_id,
                user_id,
            ))

            if cursor.rowcount != 1:
                raise ValueError("این درخواست در حال حاضر قابل ویرایش نیست.")

            return request_id

        for _ in range(30):
            code = generate_tracking_code()

            try:
                cursor = conn.execute("""
                    INSERT INTO form_requests (
                        user_id,
                        username,
                        kind,
                        contact_json,
                        answers_json,
                        status,
                        tracking_code
                    )
                    VALUES (?, ?, ?, ?, ?, 'pending', ?)
                """, (
                    user_id,
                    username,
                    kind,
                    contact_json,
                    answers_json,
                    code,
                ))

                return cursor.lastrowid

            except sqlite3.IntegrityError:
                continue

        raise RuntimeError("ساخت کد پیگیری ناموفق بود.")


def get_request(request_id):
    with db_connect() as conn:
        row = conn.execute(
            "SELECT * FROM form_requests WHERE id = ?",
            (request_id,),
        ).fetchone()

    if not row:
        return None

    result = dict(row)
    result["contact"] = json.loads(result.pop("contact_json"))

    raw_answers = json.loads(result.pop("answers_json"))
    result["answers"] = {
        int(key): value
        for key, value in raw_answers.items()
    }

    return result


def get_request_by_code(code):
    with db_connect() as conn:
        row = conn.execute("""
            SELECT id
            FROM form_requests
            WHERE tracking_code = ?
        """, (code,)).fetchone()

    return get_request(row["id"]) if row else None


def set_request_status(request_id, status, note=None, edit_index=None):
    with db_connect() as conn:
        cursor = conn.execute("""
            UPDATE form_requests
            SET
                status = ?,
                admin_note = ?,
                edit_index = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (
            status,
            note,
            edit_index,
            request_id,
        ))

        return cursor.rowcount == 1


# ==================================================
# بررسی عضویت در کانال
# ==================================================

async def check_member(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_ID,
            user_id=user_id,
        )

        return member.status in (
            "member",
            "administrator",
            "creator",
        ) or getattr(member, "is_member", False)

    except Exception:
        logger.exception("بررسی عضویت ناموفق بود.")
        return False


async def show_membership(chat_id, context, query=None):
    text = (
        "برای استفاده از امکانات سایت‌یار، لطفاً ابتدا عضو کانال ما شوید.\n\n"
        "پس از عضویت، گزینه «بررسی عضویت» را انتخاب کنید."
    )

    keyboard = InlineKeyboardMarkup([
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
    ])

    if query:
        await query.edit_message_text(
            text,
            reply_markup=keyboard,
        )
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=keyboard,
        )


# ==================================================
# منوی اصلی
# ==================================================

async def show_menu(chat_id, context, query=None):
    text = (
        "به ربات سایت‌یار خوش آمدید.\n\n"
        "لطفاً خدمت موردنظر خود را انتخاب کنید:"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🌐 درخواست طراحی وب‌سایت",
                callback_data="menu:site",
            )
        ],
        [
            InlineKeyboardButton(
                "🤖 درخواست ساخت ربات تلگرام",
                callback_data="menu:bot",
            )
        ],
        [
            InlineKeyboardButton(
                "🔎 پیگیری سفارش",
                callback_data="menu:track",
            )
        ],
        [
            InlineKeyboardButton(
                "🛠 تکمیل سفارش",
                callback_data="menu:complete",
            )
        ],
    ])

    if query:
        await query.edit_message_text(
            text,
            reply_markup=keyboard,
        )
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=keyboard,
        )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    if await check_member(update.effective_user.id, context):
        await show_menu(update.effective_chat.id, context)
    else:
        await show_membership(update.effective_chat.id, context)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await update.message.reply_text(
        "فرایند فعلی لغو شد."
    )

    if await check_member(update.effective_user.id, context):
        await show_menu(update.effective_chat.id, context)


# ==================================================
# شروع فرم
# ==================================================

async def begin_form(kind, chat_id, context):
    context.user_data.clear()

    user = context._user_id

    context.user_data["form"] = {
        "kind": kind,
        "contact": {},
        "answers": {},
        "current": 0,
        "awaiting": "full_name",
        "request_id": None,
        "editing": False,
        "editing_contact": False,
        "other_question": None,
        "other_mode": None,
    }

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            f"فرم {get_form_title(kind)} آغاز شد.\n\n"
            "لطفاً نام و نام خانوادگی خود را در یک پیام وارد کنید:"
        ),
    )


# ==================================================
# دریافت نام کامل و شماره تماس
# ==================================================

async def handle_contact_text(update, context, text):
    flow = context.user_data.get("form")

    if not flow:
        return False

    field = flow.get("awaiting")

    if field == "full_name":
        full_name = " ".join(text.strip().split())

        if len(full_name.split()) < 2 or len(full_name) > 100:
            await update.message.reply_text(
                "لطفاً نام و نام خانوادگی خود را با هم وارد کنید."
            )
            return True

        flow["contact"]["full_name"] = full_name
        flow["awaiting"] = "phone"

        await update.message.reply_text(
            "سپاسگزاریم.\n"
            "لطفاً شماره تماس خود را وارد کنید:"
        )
        return True

    if field == "phone":
        phone = clean_phone(text)

        if not phone:
            await update.message.reply_text(
                "شماره تماس واردشده معتبر نیست. لطفاً دوباره بررسی کنید."
            )
            return True

        flow["contact"]["phone"] = phone
        flow["awaiting"] = None

        if flow.get("editing_contact"):
            flow["editing_contact"] = False
            await show_review(update.effective_chat.id, context)
        else:
            await send_question(update.effective_chat.id, context, 0)

        return True

    return False


# ==================================================
# ساخت دکمه‌های گزینه‌های سؤال
# ==================================================

def question_keyboard(index, question, expanded=False):
    options = question.get("other_options", []) if expanded else question["options"]

    rows = []

    for i in range(0, len(options), 2):
        row = []

        for j in range(i, min(i + 2, len(options))):
            row.append(
                InlineKeyboardButton(
                    options[j],
                    callback_data=f"answer:{index}:{j}:{'extra' if expanded else 'main'}",
                )
            )

        rows.append(row)

    if not expanded and "سایر" in question["options"]:
        rows.append([
            InlineKeyboardButton(
                "➕ مشاهده گزینه‌های بیشتر",
                callback_data=f"other:show:{index}",
            )
        ])

    if expanded:
        rows.append([
            InlineKeyboardButton(
                "✍️ توضیح دلخواه خود را وارد می‌کنم",
                callback_data=f"other:custom:{index}",
            )
        ])

        rows.append([
            InlineKeyboardButton(
                "↩️ بازگشت به فهرست قبلی",
                callback_data=f"other:back:{index}",
            )
        ])

    return InlineKeyboardMarkup(rows)


# ==================================================
# نمایش سؤال
# ==================================================

async def send_question(chat_id, context, index):
    flow = context.user_data.get("form")

    if not flow:
        return

    questions = get_questions(flow["kind"])

    if index >= len(questions):
        await show_review(chat_id, context)
        return

    flow["current"] = index
    flow["awaiting"] = None
    flow["other_question"] = None
    flow["other_mode"] = None

    question = questions[index]

    text = (
        f"فرم {get_form_title(flow['kind'])}\n\n"
        f"{question['text']}"
    )

    keyboard = question_keyboard(index, question)

    if flow["kind"] == "site" and index == 0:
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                "مشاهده نمونه وب‌سایت",
                url=SAMPLE_SITE,
            )
        ])

    await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=keyboard,
    )


# ==================================================
# نمایش گزینه‌های بیشتر
# ==================================================

async def show_other_options(query, context, index):
    flow = context.user_data.get("form")

    if not flow:
        await query.answer(
            "فرم فعالی وجود ندارد.",
            show_alert=True,
        )
        return

    questions = get_questions(flow["kind"])

    if not 0 <= index < len(questions):
        await query.answer(
            "این بخش معتبر نیست.",
            show_alert=True,
        )
        return

    question = questions[index]

    if not question.get("other_options"):
        await query.answer(
            "گزینه تکمیلی برای این سؤال تعریف نشده است.",
            show_alert=True,
        )
        return

    flow["other_question"] = index
    flow["other_mode"] = "extra"

    await query.answer()

    await query.edit_message_text(
        "لطفاً یکی از گزینه‌های تکمیلی را انتخاب کنید:",
        reply_markup=question_keyboard(
            index,
            question,
            expanded=True,
        ),
    )


async def back_to_question_options(query, context, index):
    flow = context.user_data.get("form")

    if not flow:
        await query.answer(
            "فرم فعالی وجود ندارد.",
            show_alert=True,
        )
        return

    questions = get_questions(flow["kind"])

    if not 0 <= index < len(questions):
        await query.answer(
            "این بخش معتبر نیست.",
            show_alert=True,
        )
        return

    flow["other_question"] = None
    flow["other_mode"] = None

    await query.answer()

    await query.edit_message_text(
        questions[index]["text"],
        reply_markup=question_keyboard(
            index,
            questions[index],
        ),
    )


# ==================================================
# دریافت پاسخ متنی «توضیح دلخواه»
# ==================================================

async def handle_custom_answer(update, context, text):
    flow = context.user_data.get("form")

    if not flow or flow.get("awaiting") != "custom_answer":
        return False

    index = flow.get("other_question")

    if index is None:
        return False

    value = text.strip()

    if not value or len(value) > 500:
        await update.message.reply_text(
            "لطفاً توضیحی کوتاه و معتبر وارد کنید."
        )
        return True

    flow["answers"][index] = f"سایر: {value}"
    flow["awaiting"] = None
    flow["other_question"] = None
    flow["other_mode"] = None

    await send_question(
        update.effective_chat.id,
        context,
        index + 1,
    )

    return True


# ==================================================
# ثبت پاسخ انتخابی
# ==================================================

async def save_answer(query, context, index, option_index, source):
    flow = context.user_data.get("form")

    if not flow:
        await query.answer(
            "فرم فعالی وجود ندارد.",
            show_alert=True,
        )
        return

    questions = get_questions(flow["kind"])

    if not 0 <= index < len(questions):
        await query.answer(
            "این سؤال معتبر نیست.",
            show_alert=True,
        )
        return

    question = questions[index]

    options = (
        question.get("other_options", [])
        if source == "extra"
        else question["options"]
    )

    if not 0 <= option_index < len(options):
        await query.answer(
            "این گزینه معتبر نیست.",
            show_alert=True,
        )
        return

    selected = options[option_index]

    # گزینه «سایر» فقط فهرست گزینه‌های تکمیلی را باز می‌کند.
    if source == "main" and selected == "سایر":
        await show_other_options(query, context, index)
        return

    await query.answer()

    flow["answers"][index] = selected
    flow["other_question"] = None
    flow["other_mode"] = None

    try:
        await query.edit_message_text(
            f"{question['text']}\n\n"
            f"پاسخ ثبت‌شده: {selected}"
        )
    except Exception:
        pass

    if flow.get("editing"):
        flow["editing"] = False
        await show_review(query.message.chat_id, context)
    else:
        await send_question(
            query.message.chat_id,
            context,
            index + 1,
        )

# ==================================================
# نمایش خلاصه اطلاعات مشتری
# ==================================================

async def show_review(chat_id, context):
    flow = context.user_data.get("form")

    if not flow:
        return

    contact = flow["contact"]
    questions = get_questions(flow["kind"])

    lines = [
        f"خلاصه درخواست {get_form_title(flow['kind'])}",
        "",
        "اطلاعات تماس:",
        f"نام و نام خانوادگی: {contact.get('full_name', '')}",
        f"شماره تماس: {contact.get('phone', '')}",
        "",
        f"شناسه عددی تلگرام: {flow.get('user_id', '')}",
        "",
        "پاسخ‌های شما:",
        "",
    ]

    for index, question in enumerate(questions):
        lines.append(question["text"])
        lines.append(
            f"پاسخ: {flow['answers'].get(index, 'ثبت نشده')}"
        )
        lines.append("")

    lines.append(
        "لطفاً اطلاعات را بررسی کنید. در صورت تأیید، درخواست را برای بررسی ارسال کنید."
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "ارسال درخواست",
                callback_data="review:send",
            )
        ],
        [
            InlineKeyboardButton(
                "ویرایش اطلاعات",
                callback_data="review:edit",
            )
        ],
        [
            InlineKeyboardButton(
                "لغو فرم",
                callback_data="form:cancel",
            )
        ],
    ])

    await context.bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=keyboard,
    )


# ==================================================
# نمایش بخش‌های قابل ویرایش برای مشتری
# ==================================================

async def show_customer_edit_menu(query, context):
    flow = context.user_data.get("form")

    if not flow:
        await query.answer(
            "فرم فعالی برای ویرایش وجود ندارد.",
            show_alert=True,
        )
        return

    keyboard = [
        [
            InlineKeyboardButton(
                "ویرایش نام و نام خانوادگی",
                callback_data="edit:full_name",
            )
        ],
        [
            InlineKeyboardButton(
                "ویرایش شماره تماس",
                callback_data="edit:phone",
            )
        ],
    ]

    for index, question in enumerate(get_questions(flow["kind"])):
        keyboard.append([
            InlineKeyboardButton(
                f"ویرایش: {question['text'][:35]}",
                callback_data=f"edit:answer:{index}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "بازگشت به خلاصه",
            callback_data="review:back",
        )
    ])

    await query.answer()

    await query.edit_message_text(
        "لطفاً بخشی را که قصد اصلاح آن را دارید انتخاب کنید:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ==================================================
# شروع ویرایش اطلاعات مشتری
# ==================================================

async def start_customer_edit(query, context, request_id):
    request = get_request(request_id)

    if not request:
        await query.answer(
            "درخواست موردنظر پیدا نشد.",
            show_alert=True,
        )
        return

    if request["user_id"] != query.from_user.id:
        await query.answer(
            "این درخواست متعلق به حساب شما نیست.",
            show_alert=True,
        )
        return

    if request["status"] != "needs_edit":
        await query.answer(
            "این درخواست در حال حاضر نیاز به ویرایش ندارد.",
            show_alert=True,
        )
        return

    context.user_data.clear()

    flow = {
        "kind": request["kind"],
        "contact": request["contact"],
        "answers": request["answers"],
        "request_id": request_id,
        "user_id": query.from_user.id,
        "awaiting": None,
        "editing": False,
        "editing_contact": False,
        "other_question": None,
        "other_mode": None,
    }

    context.user_data["form"] = flow

    edit_index = request.get("edit_index")

    await query.answer()

    if edit_index == -1:
        flow["awaiting"] = "full_name"
        flow["editing_contact"] = True

        await query.edit_message_text(
            "مدیر درخواست اصلاح نام و نام خانوادگی را ثبت کرده است.\n\n"
            "لطفاً نام و نام خانوادگی صحیح خود را در یک پیام وارد کنید."
        )
        return

    if edit_index == -2:
        flow["awaiting"] = "phone"
        flow["editing_contact"] = True

        await query.edit_message_text(
            "مدیر درخواست اصلاح شماره تماس را ثبت کرده است.\n\n"
            "لطفاً شماره تماس صحیح خود را وارد کنید."
        )
        return

    if edit_index is None or not 0 <= edit_index < len(get_questions(flow["kind"])):
        await query.edit_message_text(
            "بخش موردنظر برای اصلاح مشخص نشده است. لطفاً با پشتیبانی تماس بگیرید."
        )
        return

    flow["editing"] = True
    flow["answers"].pop(edit_index, None)

    await query.edit_message_text(
        "مدیر درخواست اصلاح بخش زیر را ثبت کرده است:\n\n"
        f"{get_questions(flow['kind'])[edit_index]['text']}\n\n"
        "لطفاً پاسخ جدید را انتخاب کنید."
    )

    await send_question(
        query.message.chat_id,
        context,
        edit_index,
    )


# ==================================================
# تولید متن درخواست برای مدیر
# ==================================================

def build_admin_request_text(request):
    contact = request["contact"]
    questions = get_questions(request["kind"])

    user_id = request["user_id"]
    username = request.get("username") or "ثبت نشده"

    lines = [
        f"درخواست جدید {get_form_title(request['kind'])}",
        "",
        f"کد پیگیری: {request['tracking_code']}",
        f"شناسه درخواست: {request['id']}",
        "",
        "اطلاعات مشتری:",
        f"نام و نام خانوادگی: {contact.get('full_name', '')}",
        f"شماره تماس: {contact.get('phone', '')}",
        f"شناسه عددی تلگرام: {user_id}",
        f"نام کاربری تلگرام: {username}",
        "",
        "پاسخ‌های فرم:",
        "",
    ]

    for index, question in enumerate(questions):
        lines.append(question["text"])
        lines.append(
            f"پاسخ: {request['answers'].get(index, 'ثبت نشده')}"
        )
        lines.append("")

    lines.append("وضعیت: در انتظار بررسی مدیر")

    return "\n".join(lines)


# ==================================================
# ارسال درخواست برای مدیر
# ==================================================

async def send_request_to_admin(context, request_id):
    request = get_request(request_id)

    if not request:
        raise RuntimeError("درخواست پیدا نشد.")

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "تأیید درخواست",
                callback_data=f"admin:approve:{request_id}",
            )
        ],
        [
            InlineKeyboardButton(
                "رد درخواست",
                callback_data=f"admin:reject:{request_id}",
            )
        ],
        [
            InlineKeyboardButton(
                "درخواست ویرایش",
                callback_data=f"admin:edit:{request_id}",
            )
        ],
    ])

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=build_admin_request_text(request),
        reply_markup=keyboard,
    )


# ==================================================
# ارسال نتیجه بررسی برای مشتری
# ==================================================

async def notify_customer(context, request, message, show_edit=False):
    keyboard = []

    if show_edit:
        keyboard.append([
            InlineKeyboardButton(
                "اصلاح اطلاعات درخواست",
                callback_data=f"customer:edit:{request['id']}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "بازگشت به منوی اصلی",
            callback_data="menu:home",
        )
    ])

    await context.bot.send_message(
        chat_id=request["user_id"],
        text=message,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ==================================================
# ارسال نهایی فرم توسط مشتری
# ==================================================

async def submit_request(query, context):
    flow = context.user_data.get("form")

    if not flow:
        await query.answer(
            "فرم فعالی وجود ندارد.",
            show_alert=True,
        )
        return

    questions = get_questions(flow["kind"])

    if not flow["contact"].get("full_name") or not flow["contact"].get("phone"):
        await query.answer(
            "اطلاعات تماس کامل نیست.",
            show_alert=True,
        )
        return

    for index in range(len(questions)):
        if not flow["answers"].get(index):
            await query.answer(
                "لطفاً به همه سؤال‌ها پاسخ دهید.",
                show_alert=True,
            )
            return

    user = query.from_user

    username = (
        f"@{user.username}"
        if user.username
        else None
    )

    await query.answer("در حال ارسال درخواست...")

    try:
        # در صورت ویرایش، همان درخواست قبلی به‌روزرسانی می‌شود.
        request_id = save_request(
            user_id=user.id,
            username=username,
            kind=flow["kind"],
            contact=flow["contact"],
            answers=flow["answers"],
            request_id=flow.get("request_id"),
        )

        flow["request_id"] = request_id

        await send_request_to_admin(
            context,
            request_id,
        )

        request = get_request(request_id)

    except Exception:
        logger.exception("ارسال درخواست ناموفق بود.")

        await query.message.reply_text(
            "متأسفانه ارسال درخواست انجام نشد. لطفاً کمی بعد دوباره تلاش کنید."
        )
        return

    context.user_data.pop("form", None)

    try:
        await query.edit_message_text(
            "درخواست شما با موفقیت برای بررسی ارسال شد.\n\n"
            f"کد پیگیری: {request['tracking_code']}\n\n"
            "لطفاً کد پیگیری را نگهداری کنید. نتیجه بررسی از طریق همین ربات اطلاع‌رسانی خواهد شد."
        )
    except Exception:
        await query.message.reply_text(
            "درخواست شما ارسال شد.\n"
            f"کد پیگیری: {request['tracking_code']}"
        )


# ==================================================
# تأیید درخواست توسط مدیر
# ==================================================

async def admin_approve(query, context, request_id):
    if not is_admin(query.from_user.id):
        await query.answer(
            "دسترسی مجاز نیست.",
            show_alert=True,
        )
        return

    request = get_request(request_id)

    if not request or request["status"] != "pending":
        await query.answer(
            "این درخواست قبلاً بررسی شده یا وجود ندارد.",
            show_alert=True,
        )
        return

    set_request_status(
        request_id,
        "approved",
    )

    await query.answer("درخواست تأیید شد.")

    await query.edit_message_text(
        f"درخواست {request_id} تأیید شد."
    )

    try:
        await notify_customer(
            context,
            request,
            "درخواست شما توسط مدیر بررسی و تأیید شد.\n\n"
            f"کد پیگیری: {request['tracking_code']}\n\n"
            "از اعتماد شما به سایت‌یار سپاسگزاریم.",
        )
    except Exception:
        logger.exception("اطلاع‌رسانی تأیید به مشتری ناموفق بود.")


# ==================================================
# درخواست رد با ذکر دلیل
# ==================================================

async def admin_reject_start(query, context, request_id):
    if not is_admin(query.from_user.id):
        await query.answer(
            "دسترسی مجاز نیست.",
            show_alert=True,
        )
        return

    request = get_request(request_id)

    if not request or request["status"] != "pending":
        await query.answer(
            "این درخواست قابل بررسی نیست.",
            show_alert=True,
        )
        return

    context.user_data["reject_request_id"] = request_id

    await query.answer()

    await query.message.reply_text(
        "لطفاً دلیل رد درخواست را به‌صورت محترمانه و روشن در یک پیام بنویسید.\n\n"
        "این توضیح برای مشتری ارسال خواهد شد."
    )


async def handle_admin_reject_reason(update, context, text):
    request_id = context.user_data.get("reject_request_id")

    if not request_id:
        return False

    if not is_admin(update.effective_user.id):
        return False

    reason = text.strip()

    if len(reason) < 5 or len(reason) > 1000:
        await update.message.reply_text(
            "لطفاً دلیل را با حداقل ۵ و حداکثر ۱۰۰۰ نویسه وارد کنید."
        )
        return True

    request = get_request(request_id)

    context.user_data.pop("reject_request_id", None)

    if not request or request["status"] != "pending":
        await update.message.reply_text(
            "این درخواست دیگر در وضعیت قابل بررسی نیست."
        )
        return True

    set_request_status(
        request_id,
        "rejected",
        note=reason,
    )

    await update.message.reply_text(
        "دلیل رد ثبت شد و درخواست به مشتری اطلاع‌رسانی می‌شود."
    )

    try:
        await notify_customer(
            context,
            request,
            "درخواست شما پس از بررسی مدیر تأیید نشد.\n\n"
            f"دلیل اعلام‌شده:\n{reason}\n\n"
            "در صورت نیاز می‌توانید با پشتیبانی سایت‌یار تماس بگیرید.",
        )
    except Exception:
        logger.exception("اطلاع‌رسانی رد درخواست ناموفق بود.")

    return True


# ==================================================
# انتخاب بخش موردنظر برای ویرایش توسط مدیر
# ==================================================

async def admin_edit_menu(query, context, request_id):
    if not is_admin(query.from_user.id):
        await query.answer(
            "دسترسی مجاز نیست.",
            show_alert=True,
        )
        return

    request = get_request(request_id)

    if not request or request["status"] != "pending":
        await query.answer(
            "این درخواست در وضعیت قابل ویرایش نیست.",
            show_alert=True,
        )
        return

    keyboard = [
        [
            InlineKeyboardButton(
                "نام و نام خانوادگی",
                callback_data=f"adminfield:{request_id}:-1",
            )
        ],
        [
            InlineKeyboardButton(
                "شماره تماس",
                callback_data=f"adminfield:{request_id}:-2",
            )
        ],
    ]

    for index, question in enumerate(get_questions(request["kind"])):
        keyboard.append([
            InlineKeyboardButton(
                question["text"][:45],
                callback_data=f"adminfield:{request_id}:{index}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "بازگشت",
            callback_data=f"admin:back:{request_id}",
        )
    ])

    await query.answer()

    await query.edit_message_text(
        "لطفاً مشخص کنید کدام بخش باید توسط مشتری اصلاح شود:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ==================================================
# ثبت بخش انتخاب‌شده توسط مدیر
# ==================================================

async def admin_select_edit_field(query, context, request_id, edit_index):
    if not is_admin(query.from_user.id):
        await query.answer(
            "دسترسی مجاز نیست.",
            show_alert=True,
        )
        return

    request = get_request(request_id)

    if not request or request["status"] != "pending":
        await query.answer(
            "این درخواست دیگر قابل ویرایش نیست.",
            show_alert=True,
        )
        return

    if edit_index < 0 and edit_index not in (-1, -2):
        await query.answer(
            "بخش انتخاب‌شده معتبر نیست.",
            show_alert=True,
        )
        return

    if edit_index >= len(get_questions(request["kind"])):
        await query.answer(
            "بخش انتخاب‌شده معتبر نیست.",
            show_alert=True,
        )
        return

    set_request_status(
        request_id,
        "needs_edit",
        note="مدیر درخواست اصلاح یک بخش را ثبت کرده است.",
        edit_index=edit_index,
    )

    await query.answer("بخش ویرایش ثبت شد.")

    await query.edit_message_text(
        "بخش موردنظر برای اصلاح ثبت شد.\n"
        "درخواست اصلاح برای مشتری ارسال می‌شود."
    )

    if edit_index == -1:
        field_title = "نام و نام خانوادگی"
    elif edit_index == -2:
        field_title = "شماره تماس"
    else:
        field_title = get_questions(request["kind"])[edit_index]["text"]

    try:
        await notify_customer(
            context,
            request,
            "مدیر درخواست شما را بررسی کرده است و اصلاح یک بخش لازم است.\n\n"
            f"بخش موردنیاز برای اصلاح:\n{field_title}\n\n"
            "لطفاً دکمه زیر را انتخاب کنید و اطلاعات همان بخش را اصلاح کنید.",
            show_edit=True,
        )
    except Exception:
        logger.exception("ارسال درخواست اصلاح به مشتری ناموفق بود.")


# ==================================================
# نمایش وضعیت درخواست
# ==================================================

def request_status_text(request):
    statuses = {
        "pending": "در انتظار بررسی مدیر",
        "approved": "تأیید شده",
        "rejected": "رد شده",
        "needs_edit": "در انتظار اصلاح اطلاعات توسط شما",
        "cancelled": "لغو شده",
    }

    status = statuses.get(
        request["status"],
        "نامشخص",
    )

    text = (
        "وضعیت درخواست شما\n\n"
        f"کد پیگیری: {request['tracking_code']}\n"
        f"نوع درخواست: {get_form_title(request['kind'])}\n"
        f"وضعیت: {status}"
    )

    if request.get("admin_note"):
        text += (
            "\n\nتوضیحات مدیر:\n"
            f"{request['admin_note']}"
        )

    return text


# ==================================================
# پیگیری سفارش با کد پنج‌کاراکتری
# ==================================================

async def track_request(update, context, code):
    code = normalize_digits(code.strip().upper())

    if not re.fullmatch(r"[A-Z0-9]{5}", code):
        await update.message.reply_text(
            "کد پیگیری باید دقیقاً پنج کاراکتر انگلیسی یا عدد باشد."
        )
        return

    request = get_request_by_code(code)

    if not request:
        await update.message.reply_text(
            "درخواستی با این کد پیدا نشد. لطفاً کد را بررسی کنید."
        )
        return

    if request["user_id"] != update.effective_user.id:
        await update.message.reply_text(
            "این کد پیگیری متعلق به حساب تلگرام دیگری است."
        )
        return

    await update.message.reply_text(
        request_status_text(request)
    )

# ==================================================
# مدیریت پیام‌های متنی
# ==================================================

async def handle_text(update, context):
    if not update.message:
        return

    text = update.message.text.strip()

    if not text:
        return

    # ابتدا دریافت دلیل رد درخواست توسط مدیر
    if is_admin(update.effective_user.id):
        handled = await handle_admin_reject_reason(
            update,
            context,
            text,
        )

        if handled:
            return

    # دریافت توضیح دلخواه برای گزینه سایر
    handled = await handle_custom_answer(
        update,
        context,
        text,
    )

    if handled:
        return

    # دریافت نام کامل یا شماره تماس
    handled = await handle_contact_text(
        update,
        context,
        text,
    )

    if handled:
        return

    # دریافت کد پیگیری
    if context.user_data.get("waiting_for_code"):
        context.user_data["waiting_for_code"] = False

        await track_request(
            update,
            context,
            text,
        )
        return

    await update.message.reply_text(
        "برای استفاده از امکانات، لطفاً از منوی اصلی گزینه موردنظر را انتخاب کنید.\n\n"
        "برای نمایش منو دستور /start را ارسال کنید."
    )


# ==================================================
# مدیریت دکمه‌ها
# ==================================================

async def buttons(update, context):
    query = update.callback_query
    data = query.data or ""

    # ------------------------------------------------
    # دکمه‌های مدیر: تأیید
    # ------------------------------------------------

    if data.startswith("admin:approve:"):
        try:
            request_id = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )
            return

        await admin_approve(
            query,
            context,
            request_id,
        )
        return

    # ------------------------------------------------
    # دکمه مدیر: رد درخواست
    # ------------------------------------------------

    if data.startswith("admin:reject:"):
        try:
            request_id = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )
            return

        await admin_reject_start(
            query,
            context,
            request_id,
        )
        return

    # ------------------------------------------------
    # دکمه مدیر: انتخاب بخش برای ویرایش
    # ------------------------------------------------

    if data.startswith("admin:edit:"):
        try:
            request_id = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )
            return

        await admin_edit_menu(
            query,
            context,
            request_id,
        )
        return

    # ------------------------------------------------
    # انتخاب بخش موردنظر برای ویرایش توسط مدیر
    # ------------------------------------------------

    if data.startswith("adminfield:"):
        parts = data.split(":")

        try:
            request_id = int(parts[1])
            edit_index = int(parts[2])
        except (ValueError, IndexError):
            await query.answer(
                "اطلاعات انتخاب‌شده معتبر نیست.",
                show_alert=True,
            )
            return

        await admin_select_edit_field(
            query,
            context,
            request_id,
            edit_index,
        )
        return

    # ------------------------------------------------
    # بازگشت مدیر به درخواست
    # ------------------------------------------------

    if data.startswith("admin:back:"):
        if not is_admin(query.from_user.id):
            await query.answer(
                "دسترسی مجاز نیست.",
                show_alert=True,
            )
            return

        try:
            request_id = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )
            return

        request = get_request(request_id)

        if not request or request["status"] != "pending":
            await query.answer(
                "این درخواست دیگر در انتظار بررسی نیست.",
                show_alert=True,
            )
            return

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "تأیید درخواست",
                    callback_data=f"admin:approve:{request_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "رد درخواست",
                    callback_data=f"admin:reject:{request_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "درخواست ویرایش",
                    callback_data=f"admin:edit:{request_id}",
                )
            ],
        ])

        await query.answer()

        await query.edit_message_text(
            build_admin_request_text(request),
            reply_markup=keyboard,
        )
        return

    # ------------------------------------------------
    # ویرایش درخواست توسط مشتری
    # ------------------------------------------------

    if data.startswith("customer:edit:"):
        try:
            request_id = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "شناسه درخواست معتبر نیست.",
                show_alert=True,
            )
            return

        await start_customer_edit(
            query,
            context,
            request_id,
        )
        return

    # ------------------------------------------------
    # بررسی عضویت کانال
    # ------------------------------------------------

    if data == "membership:check":
        await query.answer()

        if await check_member(
            query.from_user.id,
            context,
        ):
            await show_menu(
                query.message.chat_id,
                context,
                query=query,
            )
        else:
            await show_membership(
                query.message.chat_id,
                context,
                query=query,
            )

        return

    # ------------------------------------------------
    # بررسی عضویت برای سایر دکمه‌ها
    # ------------------------------------------------

    if not await check_member(
        query.from_user.id,
        context,
    ):
        await query.answer(
            "لطفاً ابتدا عضو کانال شوید.",
            show_alert=True,
        )

        await show_membership(
            query.message.chat_id,
            context,
            query=query,
        )
        return

    # ------------------------------------------------
    # منوی اصلی
    # ------------------------------------------------

    if data == "menu:home":
        await query.answer()

        context.user_data.clear()

        await show_menu(
            query.message.chat_id,
            context,
            query=query,
        )
        return

    # ------------------------------------------------
    # شروع فرم طراحی سایت
    # ------------------------------------------------

    if data == "menu:site":
        await query.answer()

        context.user_data.clear()

        await begin_form(
            "site",
            query.message.chat_id,
            context,
        )
        return

    # ------------------------------------------------
    # شروع فرم ساخت ربات
    # ------------------------------------------------

    if data == "menu:bot":
        await query.answer()

        context.user_data.clear()

        await begin_form(
            "bot",
            query.message.chat_id,
            context,
        )
        return

    # ------------------------------------------------
    # پیگیری سفارش
    # ------------------------------------------------

    if data == "menu:track":
        context.user_data.clear()
        context.user_data["waiting_for_code"] = True

        await query.answer()

        await query.edit_message_text(
            "بخش پیگیری سفارش\n\n"
            "لطفاً کد پنج‌کاراکتری پیگیری خود را وارد کنید:"
        )
        return

    # ------------------------------------------------
    # تکمیل سفارش
    # ------------------------------------------------

    if data == "menu:complete":
        await query.answer(
            "این بخش در به‌روزرسانی‌های بعدی فعال می‌شود.",
            show_alert=True,
        )
        return

    # ------------------------------------------------
    # گزینه‌های بیشتر برای «سایر»
    # ------------------------------------------------

    if data.startswith("other:show:"):
        try:
            index = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "سؤال معتبر نیست.",
                show_alert=True,
            )
            return

        await show_other_options(
            query,
            context,
            index,
        )
        return

    # ------------------------------------------------
    # بازگشت از گزینه‌های بیشتر
    # ------------------------------------------------

    if data.startswith("other:back:"):
        try:
            index = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "سؤال معتبر نیست.",
                show_alert=True,
            )
            return

        await back_to_question_options(
            query,
            context,
            index,
        )
        return

    # ------------------------------------------------
    # ورود توضیح دلخواه برای گزینه سایر
    # ------------------------------------------------

    if data.startswith("other:custom:"):
        try:
            index = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "سؤال معتبر نیست.",
                show_alert=True,
            )
            return

        flow = context.user_data.get("form")

        if not flow:
            await query.answer(
                "فرم فعالی وجود ندارد.",
                show_alert=True,
            )
            return

        flow["other_question"] = index
        flow["awaiting"] = "custom_answer"

        await query.answer()

        await query.edit_message_text(
            "لطفاً توضیح دلخواه خود را وارد کنید.\n\n"
            "توضیح شما باید حداکثر ۵۰۰ نویسه باشد."
        )
        return

    # ------------------------------------------------
    # ثبت پاسخ سؤال
    # ------------------------------------------------

    if data.startswith("answer:"):
        parts = data.split(":")

        if len(parts) != 4:
            await query.answer(
                "گزینه معتبر نیست.",
                show_alert=True,
            )
            return

        try:
            index = int(parts[1])
            option_index = int(parts[2])
        except ValueError:
            await query.answer(
                "گزینه معتبر نیست.",
                show_alert=True,
            )
            return

        source = parts[3]

        if source not in ("main", "extra"):
            await query.answer(
                "گزینه معتبر نیست.",
                show_alert=True,
            )
            return

        await save_answer(
            query,
            context,
            index,
            option_index,
            source,
        )
        return

    # ------------------------------------------------
    # نمایش منوی ویرایش مشتری
    # ------------------------------------------------

    if data == "review:edit":
        await show_customer_edit_menu(
            query,
            context,
        )
        return

    # ------------------------------------------------
    # بازگشت به خلاصه فرم
    # ------------------------------------------------

    if data == "review:back":
        await query.answer()

        await show_review(
            query.message.chat_id,
            context,
        )
        return

    # ------------------------------------------------
    # ارسال درخواست برای مدیر
    # ------------------------------------------------

    if data == "review:send":
        await submit_request(
            query,
            context,
        )
        return

    # ------------------------------------------------
    # ویرایش نام کامل
    # ------------------------------------------------

    if data == "edit:full_name":
        flow = context.user_data.get("form")

        if not flow:
            await query.answer(
                "فرم فعالی وجود ندارد.",
                show_alert=True,
            )
            return

        flow["awaiting"] = "full_name"
        flow["editing_contact"] = True

        await query.answer()

        await query.edit_message_text(
            "لطفاً نام و نام خانوادگی صحیح خود را در یک پیام وارد کنید:"
        )
        return

    # ------------------------------------------------
    # ویرایش شماره تماس
    # ------------------------------------------------

    if data == "edit:phone":
        flow = context.user_data.get("form")

        if not flow:
            await query.answer(
                "فرم فعالی وجود ندارد.",
                show_alert=True,
            )
            return

        flow["awaiting"] = "phone"
        flow["editing_contact"] = True

        await query.answer()

        await query.edit_message_text(
            "لطفاً شماره تماس جدید خود را وارد کنید:"
        )
        return

    # ------------------------------------------------
    # ویرایش پاسخ سؤال
    # ------------------------------------------------

    if data.startswith("edit:answer:"):
        try:
            index = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "بخش انتخاب‌شده معتبر نیست.",
                show_alert=True,
            )
            return

        flow = context.user_data.get("form")

        if not flow:
            await query.answer(
                "فرم فعالی وجود ندارد.",
                show_alert=True,
            )
            return

        questions = get_questions(flow["kind"])

        if not 0 <= index < len(questions):
            await query.answer(
                "بخش انتخاب‌شده معتبر نیست.",
                show_alert=True,
            )
            return

        flow["editing"] = True
        flow["answers"].pop(index, None)

        await query.answer()

        await query.edit_message_text(
            "لطفاً پاسخ جدید این بخش را انتخاب کنید:"
        )

        await send_question(
            query.message.chat_id,
            context,
            index,
        )
        return

    # ------------------------------------------------
    # لغو فرم
    # ------------------------------------------------

    if data == "form:cancel":
        context.user_data.clear()

        await query.answer()

        await show_menu(
            query.message.chat_id,
            context,
            query=query,
        )
        return

    await query.answer(
        "این گزینه معتبر نیست.",
        show_alert=True,
    )


# ==================================================
# مدیریت خطاها
# ==================================================

async def error_handler(update, context):
    logger.error(
        "خطای ربات:",
        exc_info=context.error,
    )


# ==================================================
# اجرای ربات
# ==================================================

def main():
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
        CallbackQueryHandler(buttons)
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text,
        )
    )

    application.add_error_handler(
        error_handler
    )

    logger.info("SiteYar Bot is starting...")

    application.run_polling(
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
