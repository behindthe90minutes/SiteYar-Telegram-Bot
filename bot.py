import os
import re
import json
import sqlite3
import secrets
import string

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
    raise RuntimeError("BOT_TOKEN در Environment Variables تنظیم نشده است.")

if ADMIN_ID == 0:
    raise RuntimeError("ADMIN_ID در Environment Variables تنظیم نشده است.")


# ==================================================
# سوالات فرم‌ها
# ==================================================

SITE_QUESTIONS = [
    {
        "text": "چه نوع سایتی می‌خواهید؟",
        "options": [
            "فروشگاهی", "شرکتی", "شخصی",
            "آموزشی", "خبری", "خدماتی", "سایر موارد"
        ],
    },
    {
        "text": "زمینه فعالیت سایت شما چیست؟",
        "options": [
            "پوشاک و مد", "غذا و خوراکی",
            "فناوری و کامپیوتر", "آموزش",
            "خدمات فنی", "هنر و سرگرمی", "سایر موارد"
        ],
    },
    {
        "text": "هدف اصلی شما از داشتن سایت چیست؟",
        "options": [
            "فروش محصولات", "معرفی شرکت",
            "معرفی خدمات", "آموزش آنلاین",
            "انتشار اطلاعات", "سایر موارد"
        ],
    },
    {
        "text": "چه بخش‌هایی در سایت نیاز دارید؟",
        "options": [
            "صفحه اصلی و درباره ما", "محصولات و خدمات",
            "تماس با ما", "وبلاگ", "گالری تصاویر",
            "همه موارد", "سایر موارد"
        ],
    },
    {
        "text": "چه امکاناتی برای سایت نیاز دارید؟",
        "options": [
            "سبد خرید و پرداخت", "پنل مدیریت",
            "ثبت‌نام کاربران", "فرم تماس",
            "جستجو", "ترکیبی از موارد بالا"
        ],
    },
    {
        "text": "بودجه تقریبی شما چقدر است؟",
        "options": [
            "اقتصادی", "متوسط", "حرفه‌ای",
            "بالاتر", "هنوز مشخص نیست"
        ],
    },
]

BOT_QUESTIONS = [
    {
        "text": "چه نوع رباتی می‌خواهید؟",
        "options": [
            "ربات فروشگاهی", "ربات پشتیبانی",
            "ربات عضویت اجباری", "ربات مدیریت گروه",
            "ربات ثبت سفارش", "ربات اختصاصی"
        ],
    },
    {
        "text": "هدف اصلی ربات شما چیست؟",
        "options": [
            "فروش محصولات", "پاسخ‌گویی خودکار",
            "ثبت سفارش", "مدیریت کاربران",
            "ارسال اطلاعیه", "سرگرمی و خدمات"
        ],
    },
    {
        "text": "ربات برای چه کسانی استفاده می‌شود؟",
        "options": [
            "مشتریان", "اعضای گروه",
            "اعضای کانال", "کارمندان", "عموم کاربران"
        ],
    },
    {
        "text": "چه امکاناتی برای ربات می‌خواهید؟",
        "options": [
            "دکمه‌های شیشه‌ای", "فرم دریافت اطلاعات",
            "پنل مدیریت", "پیام‌های خودکار",
            "پرداخت آنلاین", "سیستم سفارش‌گیری"
        ],
    },
    {
        "text": "بودجه تقریبی شما چقدر است؟",
        "options": [
            "اقتصادی", "متوسط", "حرفه‌ای",
            "بالاتر", "هنوز مشخص نیست"
        ],
    },
]


# ==================================================
# پایگاه داده
# ==================================================

def db_connect():
    return sqlite3.connect(DB_PATH, timeout=30)


def init_db():
    with db_connect() as conn:
        conn.execute("PRAGMA journal_mode=WAL")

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

        columns = {
            row[1] for row in conn.execute(
                "PRAGMA table_info(form_requests)"
            )
        }

        if "tracking_code" not in columns:
            conn.execute(
                "ALTER TABLE form_requests ADD COLUMN tracking_code TEXT"
            )

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_form_requests_tracking_code
            ON form_requests(tracking_code)
        """)


def generate_tracking_code():
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(5))


def get_form_request_by_code(code):
    with db_connect() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT id FROM form_requests WHERE tracking_code = ?",
            (code,)
        ).fetchone()

    return get_form_request(row["id"]) if row else None


def get_order(code):
    with db_connect() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM orders WHERE code = ?",
            (code,)
        ).fetchone()

        return dict(row) if row else None


def update_order(code, user_id=None, status=None):
    with db_connect() as conn:
        if user_id is not None:
            conn.execute(
                "UPDATE orders SET user_id = ? WHERE code = ?",
                (user_id, code)
            )

        if status is not None:
            conn.execute(
                "UPDATE orders SET status = ? WHERE code = ?",
                (status, code)
            )


def save_form_request(
    user_id,
    kind,
    contact,
    answers,
    request_id=None
):
    contact_json = json.dumps(contact, ensure_ascii=False)
    answers_json = json.dumps(answers, ensure_ascii=False)

    with db_connect() as conn:
        if request_id is not None:
            cursor = conn.execute("""
                UPDATE form_requests
                SET kind = ?,
                    contact_json = ?,
                    answers_json = ?,
                    status = 'pending',
                    admin_note = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND user_id = ?
            """, (
                kind,
                contact_json,
                answers_json,
                request_id,
                user_id
            ))

            if cursor.rowcount == 1:
                return request_id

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
                    tracking_code
                ))

                return cursor.lastrowid

            except sqlite3.IntegrityError:
                continue

        raise RuntimeError("ساخت کد پیگیری یکتا ممکن نشد.")


def get_form_request(request_id):
    with db_connect() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM form_requests WHERE id = ?",
            (request_id,)
        ).fetchone()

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
        return None

    return request


def update_form_request_status(
    request_id,
    status,
    admin_note=None
):
    with db_connect() as conn:
        conn.execute("""
            UPDATE form_requests
            SET status = ?,
                admin_note = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (
            status,
            admin_note,
            request_id
        ))


# ==================================================
# متن سفارش‌ها و درخواست‌ها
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


def get_questions(flow):
    return (
        SITE_QUESTIONS
        if flow["kind"] == "site"
        else BOT_QUESTIONS
    )


def get_form_title(flow):
    return (
        "طراحی سایت"
        if flow["kind"] == "site"
        else "ساخت ربات"
    )


def form_request_text(request):
    flow = {"kind": request["kind"]}
    contact = request["contact"]
    answers = request["answers"]
    questions = get_questions(flow)

    user_id = request["user_id"]
    username = request.get("username") or "در دسترس نیست"

    lines = [
        f"🆕 درخواست جدید: {get_form_title(flow)}",
        f"🔎 کد پیگیری: {request.get('tracking_code') or 'در حال ساخت'}",
        "",
        "👤 اطلاعات مشتری",
        f"نام و نام خانوادگی: {contact.get('first_name', '')} {contact.get('last_name', '')}",
        f"شماره تماس: {contact.get('phone', '')}",
        f"آیدی عددی تلگرام: {user_id}",
        f"نام کاربری: {username}",
        "",
        "📝 پاسخ‌های فرم",
        "",
    ]

    for index, question in enumerate(questions):
        lines.append(question["text"])
        lines.append(
            f"پاسخ: {answers.get(index, 'پاسخی ثبت نشده است.')}"
        )
        lines.append("")

    lines.append("وضعیت: در انتظار بررسی مدیر")
    return "\n".join(lines)


async def send_form_request_to_admin(
    context,
    request_id,
    user_id,
    username
):
    request = get_form_request(request_id)

    if not request:
        raise RuntimeError("درخواست در پایگاه داده پیدا نشد.")

    request["username"] = username

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "✅ تأیید درخواست",
            callback_data=f"request:approve:{request_id}"
        )],
        [InlineKeyboardButton(
            "❌ لغو درخواست",
            callback_data=f"request:cancel:{request_id}"
        )],
        [InlineKeyboardButton(
            "✏️ نیاز به ویرایش",
            callback_data=f"request:edit:{request_id}"
        )],
    ])

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=form_request_text(request),
        reply_markup=keyboard
    )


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

    if value.count("+") > 1 or (
        "+" in value and not value.startswith("+")
    ):
        return None

    digits = value.replace("+", "")

    if not digits.isdigit() or not 8 <= len(digits) <= 15:
        return None

    return value


# ==================================================
# عضویت کانال
# ==================================================

async def check_member(user_id, context):
    if context.user_data.get("member_verified"):
        return True

    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_ID,
            user_id=user_id
        )

        is_member = member.status in (
            "member",
            "administrator",
            "creator"
        ) or getattr(member, "is_member", False)

        if is_member:
            context.user_data["member_verified"] = True

        return is_member

    except Exception as error:
        print("Membership check error:", error)
        return False


async def show_membership(chat_id, context, query=None):
    text = (
        "برای استفاده از ربات ابتدا عضو کانال ما شوید.\n\n"
        "بعد از عضویت، روی دکمه بررسی عضویت بزنید."
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "عضویت در کانال",
            url=CHANNEL_LINK
        )],
        [InlineKeyboardButton(
            "بررسی عضویت",
            callback_data="membership:check"
        )]
    ])

    if query:
        await query.edit_message_text(
            text,
            reply_markup=keyboard
        )
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=keyboard
        )


# ==================================================
# منوی اصلی
# ==================================================

async def show_menu(chat_id, context, query=None):
    text = (
        "سلام! به ربات سایت‌یار خوش آمدید 🤖\n\n"
        "یکی از گزینه‌های زیر را انتخاب کنید:"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "🌐 طراحی سایت",
            callback_data="menu:site"
        )],
        [InlineKeyboardButton(
            "🤖 ساخت ربات",
            callback_data="menu:bot"
        )],
        [InlineKeyboardButton(
            "📝 ثبت سفارش (به‌زودی)",
            callback_data="menu:empty_order"
        )],
        [InlineKeyboardButton(
            "🔎 پیگیری سفارش",
            callback_data="menu:track_order"
        )],
        [InlineKeyboardButton(
            "🛠 تکمیل سفارش (به‌زودی)",
            callback_data="menu:complete_order"
        )],
    ])

    if query:
        await query.edit_message_text(
            text,
            reply_markup=keyboard
        )
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=keyboard
        )


# ==================================================
# شروع و لغو
# ==================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    if await check_member(user_id, context):
        await show_menu(chat_id, context)
    else:
        await show_membership(chat_id, context)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    if update.message:
        await update.message.reply_text(
            "فرایند فعلی لغو شد."
        )

    if await check_member(update.effective_user.id, context):
        await show_menu(update.effective_chat.id, context)


# ==================================================
# فرم طراحی سایت و ربات
# ==================================================

async def begin_form(kind, chat_id, context):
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
        )
    )


async def ask_contact_field(chat_id, context, field):
    prompts = {
        "phone": "📱 شماره تماس خود را وارد کنید:",
        "first_name": "نام خود را وارد کنید:",
        "last_name": "نام خانوادگی خود را وارد کنید:",
    }

    await context.bot.send_message(
        chat_id=chat_id,
        text=prompts[field]
    )


async def handle_contact_text(update, context, flow, text):
    field = flow.get("awaiting")

    if field == "phone":
        phone = clean_phone(text)

        if not phone:
            await update.message.reply_text(
                "شماره تماس معتبر نیست. دوباره وارد کنید."
            )
            return

        flow["contact"]["phone"] = phone

    elif field in ("first_name", "last_name"):
        value = text.strip()

        if not value or len(value) > 50:
            await update.message.reply_text(
                "اطلاعات واردشده معتبر نیست."
            )
            return

        flow["contact"][field] = value

    if flow.get("editing_contact"):
        flow["awaiting"] = None
        flow["editing_contact"] = False
        await show_review(
            update.effective_chat.id,
            context
        )
        return

    if field == "phone":
        flow["awaiting"] = "first_name"
        await ask_contact_field(
            update.effective_chat.id,
            context,
            "first_name"
        )

    elif field == "first_name":
        flow["awaiting"] = "last_name"
        await ask_contact_field(
            update.effective_chat.id,
            context,
            "last_name"
        )

    elif field == "last_name":
        flow["awaiting"] = None
        await send_question(
            update.effective_chat.id,
            context,
            0
        )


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

    text = (
        f"📋 فرم {get_form_title(flow)}\n\n"
        f"{question['text']}"
    )

    keyboard_rows = []

    for i in range(0, len(question["options"]), 2):
        row = []

        for j in range(i, min(i + 2, len(question["options"]))):
            row.append(InlineKeyboardButton(
                question["options"][j],
                callback_data=f"a:{index}:{j}"
            ))

        keyboard_rows.append(row)

    if flow["kind"] == "site" and index == 0:
        keyboard_rows.append([
            InlineKeyboardButton(
                "👁 مشاهده نمونه سایت",
                url=SAMPLE_SITE
            )
        ])

    await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=InlineKeyboardMarkup(keyboard_rows)
    )


async def advance_after_answer(chat_id, context, index):
    flow = context.user_data.get("form")

    if not flow:
        return

    if flow.get("editing"):
        flow["editing"] = False
        await show_review(chat_id, context)
    else:
        await send_question(
            chat_id,
            context,
            index + 1
        )


async def handle_answer(query, context, index, option_index):
    flow = context.user_data.get("form")

    if not flow:
        await query.message.reply_text(
            "فرم فعالی وجود ندارد."
        )
        return

    questions = get_questions(flow)

    if not 0 <= index < len(questions):
        await query.message.reply_text(
            "این سوال معتبر نیست."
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
        index
    )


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

    lines.append("اطلاعات بالا را بررسی کنید.")

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "📨 ارسال برای بررسی مدیر",
            callback_data="review:send"
        )],
        [InlineKeyboardButton(
            "✏️ ویرایش اطلاعات",
            callback_data="review:edit"
        )],
    ])

    await context.bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=keyboard
        )
