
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
