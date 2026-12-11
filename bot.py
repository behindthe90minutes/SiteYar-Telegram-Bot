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
# تنظیمات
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
# سوالات فرم طراحی سایت
# ==================================================

SITE_QUESTIONS = [
    {
        "text": "چه نوع سایتی می‌خواهید؟",
        "options": [
            "فروشگاهی",
            "شرکتی",
            "شخصی",
            "آموزشی",
            "خبری",
            "خدماتی",
            "سایر موارد",
        ],
    },
    {
        "text": "زمینه فعالیت سایت شما چیست؟",
        "options": [
            "پوشاک و مد",
            "غذا و خوراکی",
            "فناوری و کامپیوتر",
            "آموزش",
            "خدمات فنی",
            "هنر و سرگرمی",
            "سایر موارد",
        ],
    },
    {
        "text": "هدف اصلی شما از داشتن سایت چیست؟",
        "options": [
            "فروش محصولات",
            "معرفی شرکت",
            "معرفی خدمات",
            "آموزش آنلاین",
            "انتشار اطلاعات",
            "سایر موارد",
        ],
    },
    {
        "text": "چه بخش‌هایی در سایت نیاز دارید؟",
        "options": [
            "صفحه اصلی و درباره ما",
            "محصولات و خدمات",
            "تماس با ما",
            "وبلاگ",
            "گالری تصاویر",
            "همه موارد",
            "سایر موارد",
        ],
    },
    {
        "text": "چه امکاناتی برای سایت می‌خواهید؟",
        "options": [
            "سبد خرید و پرداخت",
            "پنل مدیریت",
            "ثبت‌نام کاربران",
            "فرم تماس",
            "جستجو",
            "ترکیبی از موارد بالا",
        ],
    },
    {
        "text": "بودجه تقریبی شما چقدر است؟",
        "options": [
            "اقتصادی",
            "متوسط",
            "حرفه‌ای",
            "بالاتر",
            "هنوز مشخص نیست",
        ],
    },
]


# ==================================================
# سوالات فرم ساخت ربات
# ==================================================

BOT_QUESTIONS = [
    {
        "text": "چه نوع رباتی می‌خواهید؟",
        "options": [
            "ربات فروشگاهی",
            "ربات پشتیبانی",
            "ربات عضویت اجباری",
            "ربات مدیریت گروه",
            "ربات ثبت سفارش",
            "ربات اختصاصی",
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
        ],
    },
    {
        "text": "ربات برای چه کسانی استفاده می‌شود؟",
        "options": [
            "مشتریان",
            "اعضای گروه",
            "اعضای کانال",
            "کارمندان",
            "عموم کاربران",
        ],
    },
    {
        "text": "چه امکاناتی برای ربات می‌خواهید؟",
        "options": [
            "دکمه‌های شیشه‌ای",
            "فرم دریافت اطلاعات",
            "پنل مدیریت",
            "پیام‌های خودکار",
            "پرداخت آنلاین",
            "سیستم سفارش‌گیری",
        ],
    },
    {
        "text": "بودجه تقریبی شما چقدر است؟",
        "options": [
            "اقتصادی",
            "متوسط",
            "حرفه‌ای",
            "بالاتر",
            "هنوز مشخص نیست",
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

        # سفارش‌های قدیمی که مدیر با دستور ثبت می‌کند
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                code TEXT PRIMARY KEY,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                service TEXT NOT NULL,
                amount TEXT NOT NULL,
                user_id INTEGER,
                status TEXT NOT NULL DEFAULT 'created'
            )
        """)

        # درخواست‌های فرم طراحی سایت و ساخت ربات
        conn.execute("""
            CREATE TABLE IF NOT EXISTS form_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                kind TEXT NOT NULL,
                contact_json TEXT NOT NULL,
                answers_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                admin_note TEXT,
                tracking_code TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # بررسی ستون‌های دیتابیس قبلی
        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(form_requests)"
            ).fetchall()
        }

        if "tracking_code" not in columns:
            conn.execute("""
                ALTER TABLE form_requests
                ADD COLUMN tracking_code TEXT
            """)

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_form_requests_tracking_code
            ON form_requests(tracking_code)
        """)


# ==================================================
# ساخت کد پیگیری پنج‌کاراکتری
# ==================================================

def generate_tracking_code():
    alphabet = string.ascii_uppercase + string.digits

    return "".join(
        secrets.choice(alphabet)
        for _ in range(5)
    )


# ==================================================
# تبدیل ارقام فارسی و عربی به انگلیسی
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


# ==================================================
# بررسی و اصلاح شماره تماس
# ==================================================

def clean_phone(value):
    value = normalize_digits(value.strip())

    value = re.sub(
        r"[^\d+]",
        "",
        value,
    )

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


# ==================================================
# ذخیره درخواست فرم
# ==================================================

def save_form_request(
    user_id,
    kind,
    contact,
    answers,
    request_id=None,
):
    contact_json = json.dumps(
        contact,
        ensure_ascii=False,
    )

    answers_json = json.dumps(
        answers,
        ensure_ascii=False,
    )

    with db_connect() as conn:

        # اگر مشتری در حال اصلاح درخواست قبلی باشد،
        # همان درخواست به‌روزرسانی می‌شود و کد پیگیری ثابت می‌ماند.
        if request_id is not None:

            cursor = conn.execute("""
                UPDATE form_requests
                SET
                    kind = ?,
                    contact_json = ?,
                    answers_json = ?,
                    status = 'pending',
                    admin_note = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE
                    id = ?
                    AND user_id = ?
                    AND status IN ('needs_edit', 'rejected')
            """, (
                kind,
                contact_json,
                answers_json,
                request_id,
                user_id,
            ))

            if cursor.rowcount == 1:
                return request_id

            raise ValueError(
                "درخواست قبلی قابل ویرایش نیست."
            )

        # درخواست جدید با کد پیگیری یکتا
        for _ in range(30):

            tracking_code = generate_tracking_code()

            try:
                cursor = conn.execute("""
                    INSERT INTO form_requests (
                        user_id,
                        kind,
                        contact_json,
                        answers_json,
                        status,
                        tracking_code
                    )
                    VALUES (?, ?, ?, ?, 'pending', ?)
                """, (
                    user_id,
                    kind,
                    contact_json,
                    answers_json,
                    tracking_code,
                ))

                return cursor.lastrowid

            except sqlite3.IntegrityError:
                continue

        raise RuntimeError(
            "ساخت کد پیگیری یکتا ناموفق بود."
        )


# ==================================================
# دریافت درخواست از دیتابیس با شناسه
# ==================================================

def get_form_request(request_id):
    with db_connect() as conn:

        row = conn.execute("""
            SELECT *
            FROM form_requests
            WHERE id = ?
        """, (request_id,)).fetchone()

    if not row:
        return None

    request = dict(row)

    try:
        request["contact"] = json.loads(
            request.pop("contact_json")
        )

        raw_answers = json.loads(
            request.pop("answers_json")
        )

        request["answers"] = {
            int(key): value
            for key, value in raw_answers.items()
        }

    except (ValueError, TypeError, json.JSONDecodeError):
        logger.exception(
            "خطا در خواندن اطلاعات درخواست"
        )
        return None

    return request


# ==================================================
# جستجوی درخواست با کد پیگیری
# ==================================================

def get_form_request_by_code(code):
    with db_connect() as conn:

        row = conn.execute("""
            SELECT id
            FROM form_requests
            WHERE tracking_code = ?
        """, (code,)).fetchone()

    if not row:
        return None

    return get_form_request(row["id"])


# ==================================================
# تغییر وضعیت درخواست
# ==================================================

def update_form_request_status(
    request_id,
    status,
    admin_note=None,
):
    with db_connect() as conn:

        cursor = conn.execute("""
            UPDATE form_requests
            SET
                status = ?,
                admin_note = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (
            status,
            admin_note,
            request_id,
        ))

        return cursor.rowcount == 1


# ==================================================
# دریافت سفارش قدیمی
# ==================================================

def get_order(code):
    with db_connect() as conn:

        row = conn.execute("""
            SELECT *
            FROM orders
            WHERE code = ?
        """, (code,)).fetchone()

    return dict(row) if row else None


def update_order(
    code,
    user_id=None,
    status=None,
):
    with db_connect() as conn:

        if user_id is not None:
            conn.execute("""
                UPDATE orders
                SET user_id = ?
                WHERE code = ?
            """, (
                user_id,
                code,
            ))

        if status is not None:
            conn.execute("""
                UPDATE orders
                SET status = ?
                WHERE code = ?
            """, (
                status,
                code,
            ))


# ==================================================
# عنوان فرم و سوالات مربوط به آن
# ==================================================

def get_questions(flow):
    if flow["kind"] == "site":
        return SITE_QUESTIONS

    return BOT_QUESTIONS


def get_form_title(flow):
    if flow["kind"] == "site":
        return "طراحی سایت"

    return "ساخت ربات"


# ==================================================
# متن اطلاعات سفارش قدیمی
# ==================================================

def order_text(order):
    return (
        "📋 اطلاعات سفارش\n\n"
        f"🔑 کد سفارش: {order['code']}\n"
        f"👤 نام: {order['first_name']}\n"
        f"👤 نام خانوادگی: {order['last_name']}\n"
        f"📱 شماره تماس: {order['phone']}\n"
        f"🛍 خدمت: {order['service']}\n"
        f"💰 مبلغ کل: {order['amount']} تومان"
    )


# ==================================================
# ساخت متن درخواست برای مدیر
# ==================================================

def form_request_text(request):
    flow = {
        "kind": request["kind"]
    }

    contact = request["contact"]
    answers = request["answers"]

    questions = get_questions(flow)

    username = request.get("username") or "ندارد"

    lines = [
        f"🆕 درخواست {get_form_title(flow)}",
        "",
        f"🔎 کد پیگیری: {request.get('tracking_code', '')}",
        "",
        "👤 اطلاعات مشتری",
        f"نام: {contact.get('first_name', '')}",
        f"نام خانوادگی: {contact.get('last_name', '')}",
        f"شماره تماس: {contact.get('phone', '')}",
        f"آیدی عددی تلگرام: {request['user_id']}",
        f"نام کاربری: {username}",
        "",
        "📝 پاسخ‌های فرم",
        "",
    ]

    for index, question in enumerate(questions):

        lines.append(question["text"])

        lines.append(
            f"پاسخ: {answers.get(index, 'ثبت نشده')}"
        )

        lines.append("")

    lines.append(
        "وضعیت: در انتظار بررسی مدیر"
    )

    return "\n".join(lines)


# ==================================================
# ارسال درخواست برای مدیر
# ==================================================

async def send_form_request_to_admin(
    context,
    request_id,
    username,
):
    request = get_form_request(request_id)

    if not request:
        raise RuntimeError(
            "درخواست در پایگاه داده پیدا نشد."
        )

    request["username"] = username

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ تأیید درخواست",
                callback_data=f"request:approve:{request_id}",
            )
        ],
        [
            InlineKeyboardButton(
                "❌ رد درخواست با ذکر دلیل",
                callback_data=f"request:cancel:{request_id}",
            )
        ],
        [
            InlineKeyboardButton(
                "✏️ درخواست اصلاح اطلاعات",
                callback_data=f"request:edit:{request_id}",
            )
        ],
    ])

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=form_request_text(request),
        reply_markup=keyboard,
    )


# ==================================================
# بررسی عضویت در کانال
# ==================================================

async def check_member(
    user_id,
    context,
):
    if context.user_data.get("member_verified"):
        return True

    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_ID,
            user_id=user_id,
        )

        is_member = (
            member.status in (
                "member",
                "administrator",
                "creator",
            )
            or getattr(member, "is_member", False)
        )

        if is_member:
            context.user_data["member_verified"] = True

        return is_member

    except Exception:
        logger.exception(
            "خطا در بررسی عضویت کانال"
        )
        return False


# ==================================================
# نمایش پیام عضویت کانال
# ==================================================

async def show_membership(
    chat_id,
    context,
    query=None,
):
    text = (
        "برای استفاده از ربات ابتدا عضو کانال ما شوید.\n\n"
        "پس از عضویت، دکمه بررسی عضویت را انتخاب کنید."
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
# نمایش منوی اصلی
# ==================================================

async def show_menu(
    chat_id,
    context,
    query=None,
):
    text = (
        "سلام! به ربات سایت‌یار خوش آمدید 🤖\n\n"
        "یکی از گزینه‌های زیر را انتخاب کنید:"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🌐 طراحی سایت",
                callback_data="menu:site",
            )
        ],
        [
            InlineKeyboardButton(
                "🤖 ساخت ربات",
                callback_data="menu:bot",
            )
        ],
        [
            InlineKeyboardButton(
                "📝 ثبت سفارش (به‌زودی)",
                callback_data="menu:empty_order",
            )
        ],
        [
            InlineKeyboardButton(
                "🔎 پیگیری سفارش",
                callback_data="menu:track_order",
            )
        ],
        [
            InlineKeyboardButton(
                "🛠 تکمیل سفارش (به‌زودی)",
                callback_data="menu:complete_order",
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
# شروع ربات
# ==================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    context.user_data.clear()

    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    if await check_member(user_id, context):
        await show_menu(chat_id, context)
    else:
        await show_membership(chat_id, context)


# ==================================================
# لغو فرایند فعلی
# ==================================================

async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    context.user_data.clear()

    await update.message.reply_text(
        "فرایند فعلی لغو شد."
    )

    if await check_member(
        update.effective_user.id,
        context,
    ):
        await show_menu(
            update.effective_chat.id,
            context,
        )


# ==================================================
# شروع فرم طراحی سایت یا ساخت ربات
# ==================================================

async def begin_form(
    kind,
    chat_id,
    context,
):
    # پاک‌کردن وضعیت‌های قبلی
    context.user_data.pop("waiting_for_code", None)
    context.user_data.pop("waiting_for_receipt", None)
    context.user_data.pop("waiting_for_support", None)

    context.user_data["form"] = {
        "kind": kind,
        "contact": {},
        "answers": {},
        "current": 0,
        "awaiting": "phone",
        "editing": False,
        "editing_contact": False,
        "request_id": None,
    }

    title = get_form_title(
        context.user_data["form"]
    )

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            f"فرم {title} شروع شد.\n\n"
            "ابتدا شماره تماس خود را وارد کنید:"
        ),
    )


# ==================================================
# درخواست اطلاعات تماس
# ==================================================

async def ask_contact_field(
    chat_id,
    context,
    field,
):
    prompts = {
        "phone": "📱 شماره تماس خود را وارد کنید:",
        "first_name": "نام خود را وارد کنید:",
        "last_name": "نام خانوادگی خود را وارد کنید:",
    }

    await context.bot.send_message(
        chat_id=chat_id,
        text=prompts[field],
    )


# ==================================================
# دریافت اطلاعات تماس مشتری
# ==================================================

async def handle_contact_text(
    update,
    context,
    flow,
    text,
):
    field = flow.get("awaiting")

    if field == "phone":

        phone = clean_phone(text)

        if not phone:
            await update.message.reply_text(
                "شماره تماس معتبر نیست. لطفاً دوباره وارد کنید."
            )
            return

        flow["contact"]["phone"] = phone

    elif field in ("first_name", "last_name"):

        value = text.strip()

        if not value or len(value) > 50:
            await update.message.reply_text(
                "اطلاعات واردشده معتبر نیست. دوباره تلاش کنید."
            )
            return

        flow["contact"][field] = value

    else:
        return

    # اگر مشتری در حال ویرایش اطلاعات تماس باشد
    if flow.get("editing_contact"):

        flow["awaiting"] = None
        flow["editing_contact"] = False

        await show_review(
            update.effective_chat.id,
            context,
        )
        return

    if field == "phone":

        flow["awaiting"] = "first_name"

        await ask_contact_field(
            update.effective_chat.id,
            context,
            "first_name",
        )

    elif field == "first_name":

        flow["awaiting"] = "last_name"

        await ask_contact_field(
            update.effective_chat.id,
            context,
            "last_name",
        )

    elif field == "last_name":

        flow["awaiting"] = None

        await send_question(
            update.effective_chat.id,
            context,
            0,
)# ==================================================
# نمایش سوال‌های فرم
# ==================================================

async def send_question(chat_id, context, index):
    flow = context.user_data.get("form")

    if not flow:
        return

    questions = get_questions(flow)

    if index >= len(questions):
        await show_review(chat_id, context)
        return

    flow["current"] = index
    flow["awaiting"] = None

    question = questions[index]

    # عمداً شماره سؤال یا تعداد کل سؤال‌ها نمایش داده نمی‌شود.
    text = (
        f"📋 فرم {get_form_title(flow)}\n\n"
        f"{question['text']}"
    )

    keyboard_rows = []

    for i in range(0, len(question["options"]), 2):
        row = []

        for j in range(i, min(i + 2, len(question["options"]))):
            row.append(
                InlineKeyboardButton(
                    question["options"][j],
                    callback_data=f"a:{index}:{j}",
                )
            )

        keyboard_rows.append(row)

    if flow["kind"] == "site" and index == 0:
        keyboard_rows.append([
            InlineKeyboardButton(
                "👁 مشاهده نمونه سایت",
                url=SAMPLE_SITE,
            )
        ])

    await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=InlineKeyboardMarkup(keyboard_rows),
    )


# ==================================================
# رفتن به سوال بعدی یا نمایش خلاصه
# ==================================================

async def advance_after_answer(chat_id, context, index):
    flow = context.user_data.get("form")

    if not flow:
        return

    if flow.get("editing"):
        flow["editing"] = False

        await show_review(
            chat_id,
            context,
        )
    else:
        await send_question(
            chat_id,
            context,
            index + 1,
        )


# ==================================================
# دریافت پاسخ مشتری
# ==================================================

async def handle_answer(query, context, index, option_index):
    flow = context.user_data.get("form")

    if not flow:
        await query.message.reply_text(
            "فرم فعالی وجود ندارد. برای شروع دوباره از منوی اصلی استفاده کنید."
        )
        return

    questions = get_questions(flow)

    if not 0 <= index < len(questions):
        await query.message.reply_text(
            "این سؤال معتبر نیست."
        )
        return

    options = questions[index]["options"]

    if not 0 <= option_index < len(options):
        await query.message.reply_text(
            "این گزینه معتبر نیست."
        )
        return

    selected = options[option_index]

    flow["answers"][index] = selected

    try:
        await query.edit_message_text(
            f"{questions[index]['text']}\n\n"
            f"✅ انتخاب شما: {selected}"
        )
    except Exception:
        pass

    await advance_after_answer(
        query.message.chat_id,
        context,
        index,
    )


# ==================================================
# نمایش خلاصه فرم برای مشتری
# ==================================================

async def show_review(chat_id, context):
    flow = context.user_data.get("form")

    if not flow:
        return

    flow["awaiting"] = None

    contact = flow["contact"]
    questions = get_questions(flow)
    answers = flow["answers"]

    lines = [
        f"📋 خلاصه درخواست {get_form_title(flow)}",
        "",
        "👤 اطلاعات تماس",
        f"نام: {contact.get('first_name', '')}",
        f"نام خانوادگی: {contact.get('last_name', '')}",
        f"شماره تماس: {contact.get('phone', '')}",
        "",
        "📝 پاسخ‌ها",
        "",
    ]

    for index, question in enumerate(questions):
        lines.append(question["text"])

        lines.append(
            f"✅ پاسخ: {answers.get(index, 'پاسخی ثبت نشده است.')}"
        )

        lines.append("")

    lines.append(
        "لطفاً اطلاعات را بررسی کنید و در صورت درست بودن، درخواست را ارسال کنید."
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📨 ارسال برای بررسی مدیر",
                callback_data="review:send",
            )
        ],
        [
            InlineKeyboardButton(
                "✏️ ویرایش اطلاعات",
                callback_data="review:edit",
            )
        ],
    ])

    await context.bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=keyboard,
    )


# ==================================================
# نمایش منوی ویرایش
# ==================================================

async def show_edit_menu(query, context):
    flow = context.user_data.get("form")

    if not flow:
        await query.message.reply_text(
            "فرم فعالی برای ویرایش وجود ندارد."
        )
        return

    keyboard = [
        [
            InlineKeyboardButton(
                "ویرایش شماره تماس",
                callback_data="editcontact:phone",
            )
        ],
        [
            InlineKeyboardButton(
                "ویرایش نام",
                callback_data="editcontact:first_name",
            )
        ],
        [
            InlineKeyboardButton(
                "ویرایش نام خانوادگی",
                callback_data="editcontact:last_name",
            )
        ],
    ]

    for index, question in enumerate(get_questions(flow)):
        keyboard.append([
            InlineKeyboardButton(
                f"ویرایش پاسخ: {question['text'][:35]}",
                callback_data=f"edit:{index}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "بازگشت به خلاصه",
            callback_data="review:back",
        )
    ])

    await query.edit_message_text(
        "کدام بخش را می‌خواهید ویرایش کنید؟",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ==================================================
# ویرایش یکی از پاسخ‌های فرم
# ==================================================

async def edit_question(query, context, index):
    flow = context.user_data.get("form")

    if not flow:
        await query.message.reply_text(
            "فرم فعالی برای ویرایش وجود ندارد."
        )
        return

    questions = get_questions(flow)

    if not 0 <= index < len(questions):
        await query.message.reply_text(
            "این بخش معتبر نیست."
        )
        return

    flow["editing"] = True

    # پاسخ قبلی حذف می‌شود تا پاسخ جدید ثبت شود.
    flow["answers"].pop(index, None)

    await query.edit_message_text(
        "لطفاً پاسخ جدید را انتخاب کنید:"
    )

    await send_question(
        query.message.chat_id,
        context,
        index,
    )


# ==================================================
# ویرایش اطلاعات تماس
# ==================================================

async def edit_contact(query, context, field):
    flow = context.user_data.get("form")

    if not flow:
        await query.message.reply_text(
            "فرم فعالی برای ویرایش وجود ندارد."
        )
        return

    if field not in (
        "phone",
        "first_name",
        "last_name",
    ):
        return

    flow["editing_contact"] = True
    flow["awaiting"] = field
    flow["editing"] = False

    await query.edit_message_text(
        "لطفاً اطلاعات جدید را وارد کنید:"
    )

    await ask_contact_field(
        query.message.chat_id,
        context,
        field,
    )


# ==================================================
# ارسال نهایی درخواست برای مدیر
# ==================================================

async def submit_for_review(query, context):
    flow = context.user_data.get("form")

    if not flow:
        await query.answer(
            "فرم فعالی وجود ندارد.",
            show_alert=True,
        )
        return

    contact = flow.get("contact", {})
    answers = flow.get("answers", {})
    questions = get_questions(flow)

    # بررسی کامل بودن اطلاعات تماس
    required_contact = (
        "phone",
        "first_name",
        "last_name",
    )

    for field in required_contact:
        if not contact.get(field):
            await query.answer(
                "اطلاعات تماس کامل نیست.",
                show_alert=True,
            )
            return

    # بررسی پاسخ همه سوال‌ها
    for index in range(len(questions)):
        if index not in answers or not answers[index]:
            await query.answer(
                "لطفاً ابتدا همه سوال‌ها را پاسخ دهید.",
                show_alert=True,
            )
            return

    user = query.from_user

    username = (
        f"@{user.username}"
        if user.username
        else "ندارد"
    )

    await query.answer(
        "در حال ارسال درخواست..."
    )

    try:
        request_id = save_form_request(
            user_id=user.id,
            kind=flow["kind"],
            contact=contact,
            answers=answers,
            request_id=flow.get("request_id"),
        )

        flow["request_id"] = request_id

        await send_form_request_to_admin(
            context,
            request_id,
            username,
        )

        request = get_form_request(request_id)

        if not request:
            raise RuntimeError(
                "درخواست پس از ذخیره پیدا نشد."
            )

    except Exception:
        logger.exception(
            "خطا هنگام ارسال درخواست برای مدیر"
        )

        await query.message.reply_text(
            "❌ ارسال درخواست انجام نشد.\n\n"
            "لطفاً کمی بعد دوباره تلاش کنید."
        )
        return

    # فقط پس از ارسال موفق برای مدیر، فرم از وضعیت کاربر پاک می‌شود.
    context.user_data.pop("form", None)

    try:
        await query.edit_message_text(
            "✅ درخواست شما با موفقیت برای مدیر ارسال شد.\n\n"
            f"🔎 کد پیگیری شما: {request['tracking_code']}\n\n"
            "این کد را نگه دارید.\n"
            "برای مشاهده وضعیت درخواست، وارد بخش «پیگیری سفارش» شوید.\n\n"
            "پس از بررسی مدیر، نتیجه از طریق همین ربات به شما اطلاع داده می‌شود."
        )

    except Exception:
        await query.message.reply_text(
            "✅ درخواست شما برای مدیر ارسال شد.\n\n"
            f"🔎 کد پیگیری: {request['tracking_code']}\n\n"
            "برای مشاهده وضعیت، از بخش پیگیری سفارش استفاده کنید."
)# ==================================================
# بررسی دسترسی مدیر
# ==================================================

def is_admin(user_id):
    return user_id == ADMIN_ID


# ==================================================
# نمایش نتیجه بررسی مدیر به مشتری
# ==================================================

async def notify_customer_about_request(
    context,
    request,
    message,
    allow_edit=False,
):
    user_id = request["user_id"]

    keyboard = [
        [
            InlineKeyboardButton(
                "❌ لغو درخواست",
                callback_data=f"customer:cancel:{request['id']}",
            )
        ]
    ]

    if allow_edit:
        keyboard.append([
            InlineKeyboardButton(
                "✏️ اصلاح اطلاعات",
                callback_data=f"customer:edit:{request['id']}",
            )
        ])

    await context.bot.send_message(
        chat_id=user_id,
        text=message,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ==================================================
# تأیید درخواست توسط مدیر
# ==================================================

async def approve_request(
    query,
    context,
    request_id,
):
    request = get_form_request(request_id)

    if not request:
        await query.answer(
            "درخواست پیدا نشد.",
            show_alert=True,
        )
        return

    if request["status"] != "pending":
        await query.answer(
            "این درخواست قبلاً بررسی شده است.",
            show_alert=True,
        )
        return

    updated = update_form_request_status(
        request_id,
        "approved",
        "درخواست توسط مدیر تأیید شد.",
    )

    if not updated:
        await query.answer(
            "تغییر وضعیت انجام نشد.",
            show_alert=True,
        )
        return

    await query.answer(
        "درخواست تأیید شد."
    )

    try:
        await query.edit_message_text(
            query.message.text
            + "\n\n"
            + "✅ وضعیت: تأیید شد"
        )
    except Exception:
        pass

    try:
        await context.bot.send_message(
            chat_id=request["user_id"],
            text=(
                "🎉 درخواست شما تأیید شد.\n\n"
                f"🔎 کد پیگیری: {request['tracking_code']}\n\n"
                "درخواست شما توسط مدیر بررسی و تأیید شده است.\n"
                "برای اطلاع از مراحل بعدی، از همین ربات پیام‌های بعدی را دنبال کنید."
            ),
        )

    except Exception:
        logger.exception(
            "ارسال پیام تأیید به مشتری ناموفق بود."
        )


# ==================================================
# درخواست توضیح از مدیر برای رد یا اصلاح
# ==================================================

async def ask_admin_for_reason(
    query,
    context,
    request_id,
    action,
):
    request = get_form_request(request_id)

    if not request:
        await query.answer(
            "درخواست پیدا نشد.",
            show_alert=True,
        )
        return

    if request["status"] != "pending":
        await query.answer(
            "این درخواست قبلاً بررسی شده است.",
            show_alert=True,
        )
        return

    context.user_data["admin_request_action"] = {
        "request_id": request_id,
        "action": action,
    }

    await query.answer()

    if action == "reject":
        prompt = (
            "❌ دلیل رد درخواست را بنویسید.\n\n"
            "مثلاً: نام واردشده با اطلاعات موردنیاز مطابقت ندارد."
        )
    else:
        prompt = (
            "✏️ توضیح دهید مشتری چه اطلاعاتی را باید اصلاح کند.\n\n"
            "مثلاً: لطفاً نام و نام خانوادگی را اصلاح کنید."
        )

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=prompt,
    )


# ==================================================
# ثبت دلیل رد یا درخواست اصلاح از طرف مدیر
# ==================================================

async def handle_admin_reason_text(
    update,
    context,
    text,
):
    action_data = context.user_data.get(
        "admin_request_action"
    )

    if not action_data:
        return False

    if not is_admin(update.effective_user.id):
        return False

    request_id = action_data["request_id"]
    action = action_data["action"]

    reason = text.strip()

    if len(reason) < 3:
        await update.message.reply_text(
            "توضیح خیلی کوتاه است. لطفاً دلیل را کامل‌تر بنویسید."
        )
        return True

    if len(reason) > 1000:
        await update.message.reply_text(
            "توضیح بیش از حد طولانی است. حداکثر ۱۰۰۰ کاراکتر وارد کنید."
        )
        return True

    request = get_form_request(request_id)

    if not request:
        context.user_data.pop(
            "admin_request_action",
            None,
        )

        await update.message.reply_text(
            "درخواست موردنظر پیدا نشد."
        )
        return True

    if request["status"] != "pending":
        context.user_data.pop(
            "admin_request_action",
            None,
        )

        await update.message.reply_text(
            "این درخواست قبلاً بررسی شده است."
        )
        return True

    if action == "reject":
        new_status = "rejected"
        customer_title = "❌ درخواست شما رد شد."
    else:
        new_status = "needs_edit"
        customer_title = "✏️ درخواست اصلاح اطلاعات شما ثبت شد."

    updated = update_form_request_status(
        request_id,
        new_status,
        reason,
    )

    if not updated:
        await update.message.reply_text(
            "ثبت تغییرات انجام نشد."
        )
        return True

    context.user_data.pop(
        "admin_request_action",
        None,
    )

    await update.message.reply_text(
        "✅ توضیحات ثبت شد و برای مشتری ارسال می‌شود."
    )

    customer_message = (
        f"{customer_title}\n\n"
        f"🔎 کد پیگیری: {request['tracking_code']}\n\n"
        f"📝 توضیح مدیر:\n{reason}\n\n"
        "لطفاً یکی از گزینه‌های زیر را انتخاب کنید."
    )

    try:
        await notify_customer_about_request(
            context,
            request,
            customer_message,
            allow_edit=True,
        )

    except Exception:
        logger.exception(
            "ارسال نتیجه بررسی به مشتری ناموفق بود."
        )

        await update.message.reply_text(
            "وضعیت درخواست ذخیره شد، اما ارسال پیام به مشتری انجام نشد."
        )

    return True


# ==================================================
# اصلاح درخواست توسط مشتری
# ==================================================

async def customer_start_edit(
    query,
    context,
    request_id,
):
    request = get_form_request(request_id)

    if not request:
        await query.answer(
            "درخواست پیدا نشد.",
            show_alert=True,
        )
        return

    if request["user_id"] != query.from_user.id:
        await query.answer(
            "این درخواست متعلق به شما نیست.",
            show_alert=True,
        )
        return

    if request["status"] not in (
        "needs_edit",
        "rejected",
    ):
        await query.answer(
            "این درخواست در حال حاضر قابل اصلاح نیست.",
            show_alert=True,
        )
        return

    await query.answer()

    # اطلاعات قبلی برای اصلاح حفظ می‌شوند.
    context.user_data["form"] = {
        "kind": request["kind"],
        "contact": dict(request["contact"]),
        "answers": dict(request["answers"]),
        "current": 0,
        "awaiting": None,
        "editing": False,
        "editing_contact": False,
        "request_id": request_id,
    }

    await query.edit_message_text(
        "✏️ بخش ویرایش درخواست باز شد.\n\n"
        "اطلاعات قبلی شما حفظ شده است.\n"
        "می‌توانید فقط قسمت موردنظر را اصلاح کنید."
    )

    await show_edit_menu(
        query,
        context,
    )


# ==================================================
# لغو درخواست توسط مشتری
# ==================================================

async def customer_cancel_request(
    query,
    context,
    request_id,
):
    request = get_form_request(request_id)

    if not request:
        await query.answer(
            "درخواست پیدا نشد.",
            show_alert=True,
        )
        return

    if request["user_id"] != query.from_user.id:
        await query.answer(
            "این درخواست متعلق به شما نیست.",
            show_alert=True,
        )
        return

    if request["status"] not in (
        "needs_edit",
        "rejected",
    ):
        await query.answer(
            "درخواست در این وضعیت قابل لغو نیست.",
            show_alert=True,
        )
        return

    update_form_request_status(
        request_id,
        "cancelled",
        "درخواست توسط مشتری لغو شد.",
    )

    await query.answer(
        "درخواست لغو شد."
    )

    try:
        await query.edit_message_text(
            "❌ درخواست شما لغو شد.\n\n"
            f"کد پیگیری: {request['tracking_code']}"
        )
    except Exception:
        pass

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                "اطلاع‌رسانی:\n"
                "مشتری درخواست خود را لغو کرد.\n\n"
                f"کد پیگیری: {request['tracking_code']}\n"
                f"شناسه درخواست: {request_id}"
            ),
        )
    except Exception:
        logger.exception(
            "اطلاع‌رسانی لغو درخواست به مدیر ناموفق بود."
        )


# ==================================================
# مدیریت دکمه‌های بررسی درخواست توسط مدیر
# ==================================================

async def admin_request_action(
    query,
    context,
    action,
    request_id,
):
    if not is_admin(query.from_user.id):
        await query.answer(
            "شما اجازه انجام این کار را ندارید.",
            show_alert=True,
        )
        return

    if action == "approve":
        await approve_request(
            query,
            context,
            request_id,
        )

    elif action == "cancel":
        await ask_admin_for_reason(
            query,
            context,
            request_id,
            "reject",
        )

    elif action == "edit":
        await ask_admin_for_reason(
            query,
            context,
            request_id,
            "edit",
        )

    else:
        await query.answer(
            "عملیات نامعتبر است.",
            show_alert=True,
        )


# ==================================================
# نمایش وضعیت درخواست به مشتری
# ==================================================

def request_status_text(request):
    statuses = {
        "pending": "⏳ در انتظار بررسی مدیر",
        "approved": "✅ تأیید شده",
        "rejected": "❌ رد شده",
        "needs_edit": "✏️ نیازمند اصلاح اطلاعات",
        "cancelled": "🚫 لغو شده توسط مشتری",
    }

    status = statuses.get(
        request["status"],
        "وضعیت نامشخص",
    )

    contact = request["contact"]

    lines = [
        "🔎 اطلاعات درخواست شما",
        "",
        f"کد پیگیری: {request['tracking_code']}",
        f"نوع درخواست: {get_form_title({'kind': request['kind']})}",
        f"نام: {contact.get('first_name', '')}",
        f"نام خانوادگی: {contact.get('last_name', '')}",
        f"شماره تماس: {contact.get('phone', '')}",
        "",
        f"وضعیت: {status}",
    ]

    if request.get("admin_note"):
        lines.extend([
            "",
            "📝 توضیح مدیر:",
            request["admin_note"],
        ])

    return "\n".join(lines)


# ==================================================
# پیگیری درخواست با کد پنج‌کاراکتری
# ==================================================

async def track_form_request(
    update,
    context,
    code,
):
    code = normalize_digits(
        code.strip().upper()
    )

    if not re.fullmatch(
        r"[A-Z0-9]{5}",
        code,
    ):
        await update.message.reply_text(
            "کد پیگیری باید دقیقاً ۵ کاراکتر انگلیسی یا عدد باشد."
        )
        return

    request = get_form_request_by_code(code)

    if not request:
        await update.message.reply_text(
            "❌ درخواست با این کد پیدا نشد."
        )
        return

    if request["user_id"] != update.effective_user.id:
        await update.message.reply_text(
            "❌ این کد پیگیری متعلق به حساب تلگرام شما نیست."
        )
        return

    await update.message.reply_text(
        request_status_text(request)
    )


# ==================================================
# دستور ثبت سفارش قدیمی توسط مدیر
# ==================================================

async def addorder_command(
    update,
    context,
):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text(
            "شما اجازه انجام این دستور را ندارید."
        )
        return

    if len(context.args) < 6:
        await update.message.reply_text(
            "فرمت دستور:\n\n"
            "/addorder CODE FIRST_NAME LAST_NAME PHONE SERVICE AMOUNT"
        )
        return

    code = context.args[0].strip().upper()

    if not re.fullmatch(
        r"[A-Z0-9]{5}",
        code,
    ):
        await update.message.reply_text(
            "کد سفارش باید دقیقاً ۵ کاراکتر باشد."
        )
        return

    first_name = context.args[1]
    last_name = context.args[2]
    phone = context.args[3]
    service = context.args[4]
    amount = " ".join(context.args[5:])

    try:
        with db_connect() as conn:
            conn.execute("""
                INSERT INTO orders (
                    code,
                    first_name,
                    last_name,
                    phone,
                    service,
                    amount,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, 'created')
            """, (
                code,
                first_name,
                last_name,
                phone,
                service,
                amount,
            ))

        await update.message.reply_text(
            "✅ سفارش با موفقیت ثبت شد."
        )

    except sqlite3.IntegrityError:
        await update.message.reply_text(
            "این کد سفارش قبلاً ثبت شده است."
        )

    except Exception:
        logger.exception(
            "خطا در ثبت سفارش"
        )

        await update.message.reply_text(
            "ثبت سفارش انجام نشد."
        )# ==================================================
# پیگیری سفارش‌های قدیمی
# ==================================================

async def track_old_order(update, context, code):
    code = normalize_digits(
        code.strip().upper()
    )

    if not re.fullmatch(r"[A-Z0-9]{5}", code):
        await update.message.reply_text(
            "کد سفارش باید دقیقاً ۵ کاراکتر باشد."
        )
        return

    order = get_order(code)

    if not order:
        await update.message.reply_text(
            "❌ سفارشی با این کد پیدا نشد."
        )
        return

    # اگر سفارش قبلاً به حسابی متصل شده باشد،
    # فقط همان حساب اجازه مشاهده آن را دارد.
    if (
        order.get("user_id") is not None
        and order["user_id"] != update.effective_user.id
    ):
        await update.message.reply_text(
            "❌ این سفارش متعلق به حساب تلگرام دیگری است."
        )
        return

    if order.get("user_id") is None:
        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "✅ تأیید تعلق سفارش به من",
                    callback_data=f"order:confirm:{code}",
                )
            ],
            [
                InlineKeyboardButton(
                    "بازگشت",
                    callback_data="menu:home",
                )
            ],
        ])

        await update.message.reply_text(
            "سفارش پیدا شد.\n\n"
            f"{order_text(order)}\n\n"
            "اگر این سفارش متعلق به شماست، آن را تأیید کنید.",
            reply_markup=keyboard,
        )
        return

    await update.message.reply_text(
        order_text(order)
    )


# ==================================================
# دستور پاسخ‌گویی مدیر به مشتری
# ==================================================

async def reply_command(update, context):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text(
            "شما اجازه استفاده از این دستور را ندارید."
        )
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "فرمت دستور:\n"
            "/reply USER_ID متن پیام"
        )
        return

    try:
        user_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text(
            "شناسه کاربر معتبر نیست."
        )
        return

    message_text = " ".join(context.args[1:]).strip()

    if not message_text:
        await update.message.reply_text(
            "متن پیام خالی است."
        )
        return

    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=(
                "📩 پیام از پشتیبانی سایت‌یار:\n\n"
                f"{message_text}"
            ),
        )

        await update.message.reply_text(
            "✅ پیام برای مشتری ارسال شد."
        )

    except Exception:
        logger.exception(
            "ارسال پیام پشتیبانی ناموفق بود."
        )

        await update.message.reply_text(
            "ارسال پیام انجام نشد. ممکن است مشتری ربات را مسدود کرده باشد."
        )


# ==================================================
# دریافت پیام متنی کاربران
# ==================================================

async def handle_text(update, context):
    if not update.message or not update.effective_user:
        return

    text = update.message.text.strip()

    if not text:
        return

    user_id = update.effective_user.id

    # ابتدا بررسی می‌کنیم آیا مدیر باید دلیل رد یا اصلاح را وارد کند.
    if is_admin(user_id):
        handled = await handle_admin_reason_text(
            update,
            context,
            text,
        )

        if handled:
            return

    # دریافت اطلاعات فرم در حال اجرا
    flow = context.user_data.get("form")

    if flow and flow.get("awaiting"):
        await handle_contact_text(
            update,
            context,
            flow,
            text,
        )
        return

    # دریافت کد فقط زمانی مجاز است که کاربر
    # از منوی «پیگیری سفارش» وارد این مرحله شده باشد.
    if context.user_data.get("waiting_for_code"):
        context.user_data["waiting_for_code"] = False

        code = normalize_digits(
            text.strip().upper()
        )

        if not re.fullmatch(r"[A-Z0-9]{5}", code):
            await update.message.reply_text(
                "❌ کد پیگیری باید دقیقاً ۵ کاراکتر انگلیسی یا عدد باشد.\n\n"
                "برای تلاش دوباره، از منوی اصلی وارد پیگیری سفارش شوید."
            )
            return

        request = get_form_request_by_code(code)

        if request:
            if request["user_id"] != user_id:
                await update.message.reply_text(
                    "❌ این کد پیگیری متعلق به حساب تلگرام شما نیست."
                )
                return

            await update.message.reply_text(
                request_status_text(request)
            )
            return

        await track_old_order(
            update,
            context,
            code,
        )
        return

    await update.message.reply_text(
        "برای استفاده از امکانات ربات، از منوی اصلی یک گزینه را انتخاب کنید.\n\n"
        "برای نمایش منو دستور /start را ارسال کنید."
    )


# ==================================================
# مدیریت دکمه‌های ربات
# ==================================================

async def buttons(update, context):
    query = update.callback_query
    data = query.data or ""

    # ------------------------------------------------
    # بررسی درخواست مدیر
    # ------------------------------------------------

    if data.startswith("request:"):
        parts = data.split(":")

        if len(parts) != 3:
            await query.answer(
                "درخواست نامعتبر است.",
                show_alert=True,
            )
            return

        action = parts[1]

        try:
            request_id = int(parts[2])
        except ValueError:
            await query.answer(
                "شناسه درخواست نامعتبر است.",
                show_alert=True,
            )
            return

        await admin_request_action(
            query,
            context,
            action,
            request_id,
        )
        return

    # ------------------------------------------------
    # لغو درخواست توسط مشتری
    # ------------------------------------------------

    if data.startswith("customer:cancel:"):
        try:
            request_id = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "شناسه درخواست نامعتبر است.",
                show_alert=True,
            )
            return

        await customer_cancel_request(
            query,
            context,
            request_id,
        )
        return

    # ------------------------------------------------
    # اصلاح درخواست توسط مشتری
    # ------------------------------------------------

    if data.startswith("customer:edit:"):
        try:
            request_id = int(data.split(":")[2])
        except (ValueError, IndexError):
            await query.answer(
                "شناسه درخواست نامعتبر است.",
                show_alert=True,
            )
            return

        await customer_start_edit(
            query,
            context,
            request_id,
        )
        return

    # ------------------------------------------------
    # تأیید تعلق سفارش قدیمی به مشتری
    # ------------------------------------------------

    if data.startswith("order:confirm:"):
        code = data.split(":")[-1].upper()

        if not is_admin(query.from_user.id):
            order = get_order(code)

            if not order:
                await query.answer(
                    "سفارش پیدا نشد.",
                    show_alert=True,
                )
                return

            if (
                order.get("user_id") is not None
                and order["user_id"] != query.from_user.id
            ):
                await query.answer(
                    "این سفارش قبلاً به حساب دیگری متصل شده است.",
                    show_alert=True,
                )
                return

            update_order(
                code,
                user_id=query.from_user.id,
                status="identity_confirmed",
            )

            await query.answer(
                "سفارش به حساب شما متصل شد."
            )

            try:
                await query.edit_message_text(
                    "✅ سفارش به حساب شما متصل شد.\n\n"
                    f"{order_text(order)}"
                )
            except Exception:
                pass

            try:
                await context.bot.send_message(
                    chat_id=ADMIN_ID,
                    text=(
                        "📌 مشتری تعلق سفارش را تأیید کرد.\n\n"
                        f"کد سفارش: {code}\n"
                        f"شناسه تلگرام مشتری: {query.from_user.id}"
                    ),
                )
            except Exception:
                logger.exception(
                    "ارسال اطلاعیه اتصال سفارش به مدیر ناموفق بود."
                )

            return

        await query.answer(
            "این عملیات برای مشتری طراحی شده است.",
            show_alert=True,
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
    # از اینجا به بعد عضویت کانال بررسی می‌شود
    # ------------------------------------------------

    if not await check_member(
        query.from_user.id,
        context,
    ):
        await query.answer(
            "ابتدا باید عضو کانال شوید.",
            show_alert=True,
        )

        await show_membership(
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

        await query.edit_message_text(
            "🌐 فرم طراحی سایت شروع شد."
        )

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

        await query.edit_message_text(
            "🤖 فرم ساخت ربات شروع شد."
        )

        await begin_form(
            "bot",
            query.message.chat_id,
            context,
        )
        return

    # ------------------------------------------------
    # ثبت سفارش (فعلاً غیرفعال)
    # ------------------------------------------------

    if data == "menu:empty_order":
        await query.answer(
            "این بخش به‌زودی فعال می‌شود.",
            show_alert=True,
        )
        return

    # ------------------------------------------------
    # تکمیل سفارش (فعلاً غیرفعال)
    # ------------------------------------------------

    if data == "menu:complete_order":
        await query.answer(
            "این بخش در به‌روزرسانی‌های بعدی فعال می‌شود.",
            show_alert=True,
        )
        return

    # ------------------------------------------------
    # پیگیری سفارش
    # ------------------------------------------------

    if data == "menu:track_order":
        context.user_data.pop("form", None)

        context.user_data["waiting_for_code"] = True

        await query.answer()

        await query.edit_message_text(
            "🔎 پیگیری سفارش\n\n"
            "کد پنج‌کاراکتری خود را وارد کنید:"
        )
        return

    # ------------------------------------------------
    # بازگشت به منوی اصلی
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
    # دریافت پاسخ سؤال
    # ------------------------------------------------

    if data.startswith("a:"):
        parts = data.split(":")

        if len(parts) != 3:
            await query.answer(
                "گزینه نامعتبر است.",
                show_alert=True,
            )
            return

        try:
            index = int(parts[1])
            option_index = int(parts[2])
        except ValueError:
            await query.answer(
                "گزینه نامعتبر است.",
                show_alert=True,
            )
            return

        if not context.user_data.get("form"):
            await query.answer(
                "فرم فعالی وجود ندارد.",
                show_alert=True,
            )
            return

        await query.answer()

        await handle_answer(
            query,
            context,
            index,
            option_index,
        )
        return

    # ------------------------------------------------
    # ارسال فرم
    # ------------------------------------------------

    if data == "review:send":
        await submit_for_review(
            query,
            context,
        )
        return

    # ------------------------------------------------
    # نمایش منوی ویرایش
    # ------------------------------------------------

    if data == "review:edit":
        await query.answer()

        await show_edit_menu(
            query,
            context,
        )
        return

    # ------------------------------------------------
    # بازگشت به خلاصه
    # ------------------------------------------------

    if data == "review:back":
        await query.answer()

        await query.edit_message_text(
            "خلاصه اطلاعات شما:"
        )

        await show_review(
            query.message.chat_id,
            context,
        )
        return

    # ------------------------------------------------
    # ویرایش پاسخ سؤال
    # ------------------------------------------------

    if data.startswith("edit:"):
        try:
            index = int(data.split(":")[1])
        except (ValueError, IndexError):
            await query.answer(
                "بخش نامعتبر است.",
                show_alert=True,
            )
            return

        await query.answer()

        await edit_question(
            query,
            context,
            index,
        )
        return

    # ------------------------------------------------
    # ویرایش اطلاعات تماس
    # ------------------------------------------------

    if data.startswith("editcontact:"):
        field = data.split(":")[1]

        if field not in (
            "phone",
            "first_name",
            "last_name",
        ):
            await query.answer(
                "بخش نامعتبر است.",
                show_alert=True,
            )
            return

        await query.answer()

        await edit_contact(
            query,
            context,
            field,
        )
        return

    await query.answer(
        "این دکمه معتبر نیست.",
        show_alert=True,
    )


# ==================================================
# مدیریت خطاهای ربات
# ==================================================

async def error_handler(update, context):
    logger.exception(
        "خطای پیش‌بینی‌نشده در ربات:",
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

    # دستورات
    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        CommandHandler("cancel", cancel)
    )

    application.add_handler(
        CommandHandler("addorder", addorder_command)
    )

    application.add_handler(
        CommandHandler("reply", reply_command)
    )

    # دکمه‌ها
    application.add_handler(
        CallbackQueryHandler(buttons)
    )

    # پیام‌های متنی
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text,
        )
    )

    # ثبت خطاها
    application.add_error_handler(
        error_handler
    )

    logger.info(
        "SiteYar Telegram Bot is starting..."
    )

    application.run_polling(
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
