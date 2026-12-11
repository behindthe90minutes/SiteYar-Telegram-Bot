
import os
import re
import json
import sqlite3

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
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)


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


def save_form_request(user_id, kind, contact, answers, request_id=None):
    contact_json = json.dumps(contact, ensure_ascii=False)
    answers_json = json.dumps(answers, ensure_ascii=False)

    with db_connect() as conn:
        if request_id is not None:
            cursor = conn.execute("""
                UPDATE form_requests
                SET kind = ?, contact_json = ?, answers_json = ?,
                    status = 'pending', admin_note = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND user_id = ?
            """, (
                kind, contact_json, answers_json,
                request_id, user_id
            ))

            if cursor.rowcount == 1:
                return request_id

        cursor = conn.execute("""
            INSERT INTO form_requests
                (user_id, kind, contact_json, answers_json, status)
            VALUES (?, ?, ?, ?, 'pending')
        """, (
            user_id, kind, contact_json, answers_json
        ))

        return cursor.lastrowid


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
        f"🧾 شماره درخواست: #{request['id']}",
        "",
        "👤 اطلاعات مشتری",
        f"نام و نام خانوادگی: "
        f"{contact.get('first_name', '')} "
        f"{contact.get('last_name', '')}",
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
        raise RuntimeError(
            "درخواست در پایگاه داده پیدا نشد."
        )

    request["username"] = username

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ تأیید درخواست",
                callback_data=f"request:approve:{request_id}"
            )
        ],
        [
            InlineKeyboardButton(
                "❌ لغو درخواست",
                callback_data=f"request:cancel:{request_id}"
            )
        ],
        [
            InlineKeyboardButton(
                "✏️ نیاز به ویرایش",
                callback_data=f"request:edit:{request_id}"
            )
        ],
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

    if value.count("+") > 1:
        return None

    if "+" in value and not value.startswith("+"):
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
        [
            InlineKeyboardButton(
                "عضویت در کانال",
                url=CHANNEL_LINK
            )
        ],
        [
            InlineKeyboardButton(
                "بررسی عضویت",
                callback_data="membership:check"
            )
        ]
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
        [
            InlineKeyboardButton(
                "🌐 طراحی سایت",
                callback_data="menu:site"
            )
        ],
        [
            InlineKeyboardButton(
                "🤖 ساخت ربات",
                callback_data="menu:bot"
            )
        ],
        [
            InlineKeyboardButton(
                "📝 ثبت سفارش",
                callback_data="menu:empty_order"
            )
        ],
        [
            InlineKeyboardButton(
                "🔎 پیگیری سفارش",
                callback_data="menu:track_order"
            )
        ],
        [
            InlineKeyboardButton(
                "🛠 تکمیل سفارش (به‌زودی)",
                callback_data="menu:complete_order"
            )
        ],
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

async def start(update, context):
    context.user_data.clear()

    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    if await check_member(user_id, context):
        await show_menu(chat_id, context)
    else:
        await show_membership(chat_id, context)


async def cancel(update, context):
    context.user_data.clear()

    if update.message:
        await update.message.reply_text(
            "فرایند فعلی لغو شد."
        )

    if await check_member(update.effective_user.id, context):
        await show_menu(
            update.effective_chat.id,
            context
        )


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
        f"📋 فرم {get_form_title(flow)}\n"
        f"سوال {index + 1} از {len(questions)}\n\n"
        f"{question['text']}"
    )

    keyboard_rows = []

    for i in range(0, len(question["options"]), 2):
        row = []

        for j in range(
            i,
            min(i + 2, len(question["options"]))
        ):
            row.append(
                InlineKeyboardButton(
                    question["options"][j],
                    callback_data=f"a:{index}:{j}"
                )
            )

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
        reply_markup=InlineKeyboardMarkup(
            keyboard_rows
        )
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
        await query.answer(
            "فرم فعالی وجود ندارد.",
            show_alert=True
        )
        return

    questions = get_questions(flow)

    if not 0 <= index < len(questions):
        return

    options = questions[index]["options"]

    if not 0 <= option_index < len(options):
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
        [
            InlineKeyboardButton(
                "📨 ارسال برای بررسی",
                callback_data="review:send"
            )
        ],
        [
            InlineKeyboardButton(
                "✏️ ویرایش اطلاعات",
                callback_data="review:edit"
            )
        ],
    ])

    await context.bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=keyboard
    )


async def show_edit_menu(query, context):
    flow = context.user_data.get("form")

    if not flow:
        return

    keyboard = [
        [
            InlineKeyboardButton(
                "ویرایش شماره تماس",
                callback_data="editcontact:phone"
            )
        ],
        [
            InlineKeyboardButton(
                "ویرایش نام",
                callback_data="editcontact:first_name"
            )
        ],
        [
            InlineKeyboardButton(
                "ویرایش نام خانوادگی",
                callback_data="editcontact:last_name"
            )
        ],
    ]

    for index, question in enumerate(get_questions(flow)):
        keyboard.append([
            InlineKeyboardButton(
                f"ویرایش سوال {index + 1}",
                callback_data=f"edit:{index}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "بازگشت به خلاصه",
            callback_data="review:back"
        )
    ])

    await query.edit_message_text(
        "کدام بخش را می‌خواهید ویرایش کنید؟",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def edit_question(query, context, index):
    flow = context.user_data.get("form")

    if not flow:
        return

    questions = get_questions(flow)

    if not 0 <= index < len(questions):
        return

    flow["editing"] = True
    flow["answers"].pop(index, None)

    await query.edit_message_text(
        "این سوال را دوباره پاسخ دهید:"
    )

    await send_question(
        query.message.chat_id,
        context,
        index
    )


async def edit_contact(query, context, field):
    flow = context.user_data.get("form")

    if not flow or field not in (
        "phone",
        "first_name",
        "last_name"
    ):
        return

    flow["editing_contact"] = True
    flow["awaiting"] = field
    flow["editing"] = False

    await query.edit_message_text(
        "اطلاعات جدید را وارد کنید:"
    )

    await ask_contact_field(
        query.message.chat_id,
        context,
        field
    )


async def submit_for_review(query, context):
    flow = context.user_data.get("form")

    if not flow:
        await query.answer(
            "فرم فعالی وجود ندارد.",
            show_alert=True
        )
        return

    user = query.from_user
    contact = flow["contact"]

    request_id = save_form_request(
        user_id=user.id,
        kind=flow["kind"],
        contact=contact,
        answers=flow["answers"],
        request_id=flow.get("request_id")
    )

    flow["request_id"] = request_id

    try:
        await send_form_request_to_admin(
            context,
            request_id,
            user.id,
            user.username
        )

    except Exception as error:
        print("Admin message error:", error)

        await query.answer(
            "ارسال درخواست انجام نشد. دوباره تلاش کنید.",
            show_alert=True
        )
        return

    context.user_data.pop("form", None)

    await query.edit_message_text(
        "✅ درخواست شما برای بررسی ارسال شد.\n\n"
        f"شماره درخواست: #{request_id}\n\n"
        "پس از بررسی مدیر، نتیجه از طریق همین ربات اعلام می‌شود."
    )

# ==================================================
# مدیریت درخواست توسط مدیر
# ==================================================

async def admin_request_action(query, context, action, request_id):
    if query.from_user.id != ADMIN_ID:
        await query.answer(
            "⛔ اجازه انجام این کار را ندارید.",
            show_alert=True
        )
        return

    request = get_form_request(request_id)

    if not request:
        await query.answer(
            "درخواست پیدا نشد.",
            show_alert=True
        )
        return

    if request["status"] != "pending":
        await query.answer(
            "این درخواست قبلاً بررسی شده است.",
            show_alert=True
        )
        return

    user_id = request["user_id"]

    if action == "approve":
        update_form_request_status(
            request_id,
            "approved"
        )

        await context.bot.send_message(
            chat_id=user_id,
            text=(
                f"✅ درخواست شما با شماره #{request_id} تأیید شد.\n\n"
                "درخواست شما توسط مدیر بررسی و تأیید شده است."
            )
        )

        await query.edit_message_text(
            (query.message.text or "")
            + "\n\n✅ وضعیت: تأیید شده توسط مدیر"
        )

        await query.answer("درخواست تأیید شد.")
        return

    if action == "cancel":
        update_form_request_status(
            request_id,
            "cancelled"
        )

        await context.bot.send_message(
            chat_id=user_id,
            text=(
                f"❌ درخواست شما با شماره #{request_id} لغو شد.\n\n"
                "برای ثبت درخواست جدید می‌توانید از منوی ربات استفاده کنید."
            )
        )

        await query.edit_message_text(
            (query.message.text or "")
            + "\n\n❌ وضعیت: لغو شده توسط مدیر"
        )

        await query.answer("درخواست لغو شد.")
        return

    if action == "edit":
        update_form_request_status(
            request_id,
            "needs_edit"
        )

        context.user_data["admin_edit_request"] = request_id

        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                f"✏️ درخواست شماره #{request_id}\n\n"
                "لطفاً توضیحات اصلاحات موردنیاز را در یک پیام ارسال کنید."
            )
        )

        await query.edit_message_text(
            (query.message.text or "")
            + "\n\n✏️ وضعیت: در انتظار توضیح اصلاحات مدیر"
        )

        await query.answer("منتظر توضیحات اصلاحات هستیم.")
        return


# ==================================================
# ارسال توضیحات ویرایش از مدیر به مشتری
# ==================================================

async def handle_admin_edit_text(update, context):
    if update.effective_user.id != ADMIN_ID:
        return False

    request_id = context.user_data.get(
        "admin_edit_request"
    )

    if not request_id:
        return False

    request = get_form_request(request_id)

    if not request:
        context.user_data.pop(
            "admin_edit_request",
            None
        )

        await update.message.reply_text(
            "درخواست پیدا نشد."
        )
        return True

    if request["status"] != "needs_edit":
        context.user_data.pop(
            "admin_edit_request",
            None
        )

        await update.message.reply_text(
            "این درخواست دیگر منتظر ویرایش نیست."
        )
        return True

    note = update.message.text.strip()

    if not note:
        await update.message.reply_text(
            "لطفاً توضیحات را به‌صورت متن ارسال کنید."
        )
        return True

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✏️ ویرایش و ارسال دوباره درخواست",
                callback_data=f"customeredit:{request_id}"
            )
        ]
    ])

    try:
        await context.bot.send_message(
            chat_id=request["user_id"],
            text=(
                f"✏️ درخواست شما با شماره #{request_id} نیاز به اصلاح دارد.\n\n"
                "توضیحات مدیر:\n"
                f"{note}\n\n"
                "پس از اصلاح، درخواست خود را دوباره ارسال کنید."
            ),
            reply_markup=keyboard
        )

    except Exception as error:
        print("Send edit request error:", error)

        await update.message.reply_text(
            "ارسال پیام برای مشتری انجام نشد."
        )
        return True

    update_form_request_status(
        request_id,
        "edit_sent",
        note
    )

    context.user_data.pop(
        "admin_edit_request",
        None
    )

    await update.message.reply_text(
        "✅ توضیحات اصلاحات برای مشتری ارسال شد."
    )

    return True


# ==================================================
# شروع ویرایش درخواست توسط مشتری
# ==================================================

async def customer_start_edit(query, context, request_id):
    request = get_form_request(request_id)

    if not request:
        await query.answer(
            "درخواست پیدا نشد.",
            show_alert=True
        )
        return

    if request["user_id"] != query.from_user.id:
        await query.answer(
            "این درخواست متعلق به شما نیست.",
            show_alert=True
        )
        return

    if request["status"] != "edit_sent":
        await query.answer(
            "این درخواست در وضعیت ویرایش نیست.",
            show_alert=True
        )
        return

    context.user_data["form"] = {
        "kind": request["kind"],
        "contact": request["contact"],
        "answers": request["answers"],
        "current": 0,
        "awaiting": None,
        "editing": False,
        "editing_contact": False,
        "request_id": request_id,
    }

    await query.edit_message_text(
        "✏️ ویرایش درخواست آغاز شد.\n\n"
        "اطلاعات قبلی شما نمایش داده می‌شود. "
        "از بخش ویرایش اطلاعات، موارد لازم را اصلاح کنید."
    )

    await show_review(
        query.message.chat_id,
        context
    )


# ==================================================
# ثبت سفارش توسط مدیر
# ==================================================

async def addorder_command(update, context):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text(
            "⛔ دسترسی ندارید."
        )
        return

    raw = update.message.text.partition(" ")[2]
    parts = [x.strip() for x in raw.split("|")]

    if len(parts) != 6:
        await update.message.reply_text(
            "فرمت ثبت سفارش:\n\n"
            "/addorder A1B2C | نام | نام خانوادگی | شماره | خدمت | مبلغ"
        )
        return

    code, first_name, last_name, phone, service, amount = parts

    code = normalize_digits(code).upper()
    phone = clean_phone(phone)

    amount = (
        normalize_digits(amount)
        .replace(",", "")
        .replace("٬", "")
    )

    if not re.fullmatch(r"[A-Z0-9]{5}", code):
        await update.message.reply_text(
            "کد باید دقیقاً ۵ کاراکتر باشد."
        )
        return

    if not phone or not amount.isdigit():
        await update.message.reply_text(
            "شماره تماس یا مبلغ معتبر نیست."
        )
        return

    try:
        with db_connect() as conn:
            conn.execute("""
                INSERT INTO orders
                (code, first_name, last_name, phone, service, amount)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                code,
                first_name,
                last_name,
                phone,
                service,
                amount
            ))

    except sqlite3.IntegrityError:
        await update.message.reply_text(
            "این کد قبلاً ثبت شده است."
        )
        return

    await update.message.reply_text(
        f"✅ سفارش {code} با موفقیت ثبت شد."
    )


# ==================================================
# پیگیری سفارش
# ==================================================

async def receive_order_code(update, context, text):
    code = normalize_digits(
        text.strip()
    ).upper()

    if not re.fullmatch(r"[A-Z0-9]{5}", code):
        await update.message.reply_text(
            "❌ کد باید دقیقاً ۵ کاراکتر باشد."
        )
        return

    order = get_order(code)

    if not order:
        await update.message.reply_text(
            "❌ این کد در سامانه ثبت نشده است."
        )
        return

    user_id = update.effective_user.id

    if order["user_id"] and order["user_id"] != user_id:
        await update.message.reply_text(
            "⛔ این سفارش به حساب تلگرام دیگری متصل است."
        )
        return

    context.user_data["waiting_for_code"] = False

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ بله، این سفارش متعلق به من است",
                callback_data=f"order:confirm:{code}"
            )
        ],
        [
            InlineKeyboardButton(
                "❌ خیر",
                callback_data=f"order:cancel:{code}"
            )
        ],
    ])

    await update.message.reply_text(
        order_text(order)
        + "\n\nآیا اطلاعات بالا متعلق به شماست؟",
        reply_markup=keyboard
    )


# ==================================================
# تأیید و رد رسید توسط مدیر
# ==================================================

async def admin_receipt_action(query, context, action, code):
    if query.from_user.id != ADMIN_ID:
        await query.answer(
            "اجازه انجام این کار را ندارید.",
            show_alert=True
        )
        return

    order = get_order(code)

    if not order:
        await query.answer(
            "سفارش پیدا نشد.",
            show_alert=True
        )
        return

    if order["status"] != "receipt_received":
        await query.answer(
            "این رسید قبلاً بررسی شده است.",
            show_alert=True
        )
        return

    if action == "approve":
        status = "payment_approved"

        message = (
            "✅ رسید پرداخت شما تأیید شد.\n\n"
            "سفارش شما در حال پیگیری است."
        )

        admin_text = "✅ پرداخت تأیید شد."

    elif action == "reject":
        status = "payment_rejected"

        message = (
            "❌ رسید پرداخت شما تأیید نشد.\n\n"
            "لطفاً با پشتیبانی ارتباط بگیرید."
        )

        admin_text = "❌ رسید رد شد."

    else:
        await query.answer(
            "عملیات نامعتبر است.",
            show_alert=True
        )
        return

    try:
        await context.bot.send_message(
            chat_id=order["user_id"],
            text=message
        )

    except Exception as error:
        print("Notify customer error:", error)

        await query.answer(
            "ارسال پیام به مشتری انجام نشد.",
            show_alert=True
        )
        return

    update_order(
        code,
        status=status
    )

    await query.edit_message_caption(
        caption=(
            (query.message.caption or "")
            + "\n\n"
            + admin_text
        )
    )

    await query.answer("عملیات انجام شد.")


# ==================================================
# دریافت رسید پرداخت
# ==================================================

async def handle_receipt(update, context):
    code = context.user_data.get(
        "waiting_for_receipt"
    )

    if not code:
        return

    order = get_order(code)

    if (
        not order
        or order["user_id"] != update.effective_user.id
    ):
        await update.message.reply_text(
            "سفارش معتبر پیدا نشد."
        )
        return

    if order["status"] != "identity_confirmed":
        await update.message.reply_text(
            "این سفارش هنوز آماده دریافت رسید نیست."
        )
        return

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ تأیید پرداخت",
                callback_data=f"receipt:approve:{code}"
            ),
            InlineKeyboardButton(
                "❌ رد رسید",
                callback_data=f"receipt:reject:{code}"
            )
        ]
    ])

    caption = (
        "🧾 رسید پرداخت جدید\n\n"
        + order_text(order)
        + f"\n\nآیدی مشتری: {update.effective_user.id}"
    )

    try:
        if update.message.photo:
            await context.bot.send_photo(
                chat_id=ADMIN_ID,
                photo=update.message.photo[-1].file_id,
                caption=caption,
                reply_markup=keyboard
            )

        elif update.message.document:
            await context.bot.send_document(
                chat_id=ADMIN_ID,
                document=update.message.document.file_id,
                caption=caption,
                reply_markup=keyboard
            )

        else:
            await update.message.reply_text(
                "لطفاً رسید را به‌صورت عکس یا فایل ارسال کنید."
            )
            return

    except Exception as error:
        print("Receipt error:", error)

        await update.message.reply_text(
            "ارسال رسید انجام نشد."
        )
        return

    update_order(
        code,
        status="receipt_received"
    )

    context.user_data.pop(
        "waiting_for_receipt",
        None
    )

    await update.message.reply_text(
        "✅ رسید شما برای مدیر ارسال شد.\n"
        "پس از بررسی، نتیجه از طریق همین ربات اعلام می‌شود."
    )


# ==================================================
# پشتیبانی
# ==================================================

async def reply_command(update, context):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text(
            "⛔ دسترسی ندارید."
        )
        return

    parts = update.message.text.split(
        maxsplit=2
    )

    if len(parts) < 3:
        await update.message.reply_text(
            "فرمت پاسخ:\n\n"
            "/reply آیدی_عددی_مشتری متن پیام"
        )
        return

    try:
        user_id = int(parts[1])

    except ValueError:
        await update.message.reply_text(
            "آیدی مشتری معتبر نیست."
        )
        return

    try:
        await context.bot.send_message(
            chat_id=user_id,
            text="💬 پیام پشتیبانی سایت‌یار:\n\n" + parts[2]
        )

        await update.message.reply_text(
            "✅ پیام برای مشتری ارسال شد."
        )

    except Exception as error:
        print("Support reply error:", error)

        await update.message.reply_text(
            "ارسال پیام انجام نشد."
        )


async def handle_support_text(update, context):
    code = context.user_data.get(
        "waiting_for_support"
    )

    if not code:
        return False

    order = get_order(code)

    if (
        not order
        or order["user_id"] != update.effective_user.id
    ):
        context.user_data.pop(
            "waiting_for_support",
            None
        )

        await update.message.reply_text(
            "سفارش معتبر پیدا نشد."
        )
        return True

    report = (
        "💬 پیام جدید پشتیبانی\n\n"
        + order_text(order)
        + f"\n\nآیدی مشتری: {update.effective_user.id}\n"
        + f"پیام:\n{update.message.text}"
    )

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=report
    )

    await update.message.reply_text(
        "✅ پیام شما برای پشتیبانی ارسال شد."
    )

    context.user_data.pop(
        "waiting_for_support",
        None
    )

    return True

# ==================================================
# دریافت پیام‌های مشتری
# ==================================================

async def handle_text(update, context):
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()

    # ابتدا بررسی پیام اصلاحات مدیر
    if update.effective_user.id == ADMIN_ID:
        handled = await handle_admin_edit_text(
            update,
            context
        )

        if handled:
            return

    # پشتیبانی مشتری
    if context.user_data.get("waiting_for_support"):
        await handle_support_text(update, context)
        return

    # فرم طراحی سایت و ساخت ربات
    flow = context.user_data.get("form")

    if flow:
        awaiting = flow.get("awaiting")

        if awaiting in (
            "phone",
            "first_name",
            "last_name"
        ):
            await handle_contact_text(
                update,
                context,
                flow,
                text
            )
            return

        await update.message.reply_text(
            "لطفاً از دکمه‌های زیر سوال استفاده کنید."
        )
        return

    # کد فقط برای پیگیری سفارش
    if context.user_data.get("waiting_for_code"):
        await receive_order_code(
            update,
            context,
            text
        )
        return

    await update.message.reply_text(
        "برای شروع از دستور /start استفاده کنید."
    )


# ==================================================
# مدیریت دکمه‌ها
# ==================================================

async def buttons(update, context):
    query = update.callback_query

    # پاسخ اولیه به کلیک
    await query.answer()

    data = query.data or ""

    # --------------------------------------------------
    # بررسی درخواست‌های مدیر
    # --------------------------------------------------

    if data.startswith("request:"):
        parts = data.split(":")

        if len(parts) != 3:
            return

        action = parts[1]

        try:
            request_id = int(parts[2])
        except ValueError:
            return

        await admin_request_action(
            query,
            context,
            action,
            request_id
        )
        return

    # --------------------------------------------------
    # ویرایش درخواست توسط مشتری
    # --------------------------------------------------

    if data.startswith("customeredit:"):
        try:
            request_id = int(
                data.split(":")[1]
            )
        except (ValueError, IndexError):
            return

        await customer_start_edit(
            query,
            context,
            request_id
        )
        return

    # --------------------------------------------------
    # تأیید و رد رسید توسط مدیر
    # --------------------------------------------------

    if data.startswith("receipt:"):
        parts = data.split(":")

        if len(parts) == 3:
            await admin_receipt_action(
                query,
                context,
                parts[1],
                parts[2]
            )

        return

    # --------------------------------------------------
    # مدیریت سفارش
    # --------------------------------------------------

    if data.startswith("order:"):
        parts = data.split(":")

        if len(parts) != 3:
            return

        action = parts[1]
        code = parts[2]

        order = get_order(code)

        if not order:
            await query.message.reply_text(
                "سفارش پیدا نشد."
            )
            return

        user_id = query.from_user.id

        # تأیید مالکیت سفارش
        if action == "confirm":
            if order["user_id"] and order["user_id"] != user_id:
                await query.message.reply_text(
                    "این سفارش متعلق به حساب دیگری است."
                )
                return

            if order["status"] not in (
                "created",
                "identity_confirmed"
            ):
                await query.message.reply_text(
                    "این سفارش در وضعیت قابل تأیید نیست."
                )
                return

            update_order(
                code,
                user_id=user_id,
                status="identity_confirmed"
            )

            try:
                await context.bot.send_message(
                    chat_id=ADMIN_ID,
                    text=(
                        "✅ مشتری اطلاعات سفارش را تأیید کرد.\n\n"
                        + order_text(order)
                        + f"\n\nآیدی تلگرام مشتری: {user_id}"
                    )
                )

            except Exception as error:
                print("Admin notification error:", error)

                await query.message.reply_text(
                    "ارسال اطلاعات برای مدیر انجام نشد."
                )
                return

            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "📤 ارسال رسید پرداخت",
                        callback_data=f"order:receipt:{code}"
                    )
                ],
                [
                    InlineKeyboardButton(
                        "💬 ارتباط با پشتیبانی",
                        callback_data=f"order:support:{code}"
                    )
                ],
            ])

            await query.message.reply_text(
                "✅ اطلاعات سفارش تأیید شد.\n\n"
                "مرحله بعدی را انتخاب کنید:",
                reply_markup=keyboard
            )
            return

        # رد مالکیت سفارش
        if action == "cancel":
            if order["user_id"] and order["user_id"] != user_id:
                await query.message.reply_text(
                    "این سفارش متعلق به حساب دیگری است."
                )
                return

            await query.message.reply_text(
                "❌ سفارش تأیید نشد.\n\n"
                "اگر اطلاعات اشتباه است، با پشتیبانی ارتباط بگیرید."
            )
            return

        # سایر عملیات فقط برای مالک سفارش
        if order["user_id"] != user_id:
            await query.message.reply_text(
                "ابتدا مالکیت سفارش را تأیید کنید."
            )
            return

        # ارسال رسید
        if action == "receipt":
            if order["status"] != "identity_confirmed":
                await query.message.reply_text(
                    "این سفارش هنوز آماده دریافت رسید نیست."
                )
                return

            context.user_data["waiting_for_receipt"] = code

            await query.message.reply_text(
                "🧾 لطفاً تصویر یا فایل رسید پرداخت را ارسال کنید."
            )
            return

        # پشتیبانی
        if action == "support":
            context.user_data["waiting_for_support"] = code

            await query.message.reply_text(
                "💬 پیام خود را برای پشتیبانی بنویسید."
            )
            return

    # --------------------------------------------------
    # بررسی عضویت کانال
    # --------------------------------------------------

    if data == "membership:check":
        if await check_member(
            query.from_user.id,
            context
        ):
            await query.edit_message_text(
                "✅ عضویت شما تأیید شد."
            )

            await show_menu(
                query.message.chat_id,
                context
            )

        else:
            await show_membership(
                query.message.chat_id,
                context,
                query
            )

        return

    # --------------------------------------------------
    # عضویت اجباری
    # --------------------------------------------------

    if not await check_member(
        query.from_user.id,
        context
    ):
        await show_membership(
            query.message.chat_id,
            context,
            query
        )
        return

    # --------------------------------------------------
    # منوی اصلی
    # --------------------------------------------------

    if data == "menu:site":
        await begin_form(
            "site",
            query.message.chat_id,
            context
        )
        return

    if data == "menu:bot":
        await begin_form(
            "bot",
            query.message.chat_id,
            context
        )
        return

    if data == "menu:empty_order":
        await query.edit_message_text(
            "برای ثبت درخواست، یکی از گزینه‌های طراحی سایت "
            "یا ساخت ربات را انتخاب کنید."
        )
        return

    # --------------------------------------------------
    # پیگیری سفارش
    # --------------------------------------------------

    if data == "menu:track_order":
        context.user_data.pop("form", None)

        context.user_data["waiting_for_code"] = True

        await query.edit_message_text(
            "🔎 لطفاً کد پنج‌کاراکتری سفارش خود را وارد کنید:"
        )
        return

    # --------------------------------------------------
    # تکمیل سفارش: فعلاً غیرفعال
    # --------------------------------------------------

    if data == "menu:complete_order":
        context.user_data.pop(
            "waiting_for_code",
            None
        )

        await query.edit_message_text(
            "⏳ بخش تکمیل سفارش در به‌روزرسانی‌های بعدی فعال می‌شود.\n\n"
            "فعلاً برای بررسی وضعیت سفارش از بخش پیگیری سفارش استفاده کنید."
        )
        return

    # --------------------------------------------------
    # پاسخ به سوالات فرم
    # --------------------------------------------------

    if data.startswith("a:"):
        try:
            _, index, option_index = data.split(":")

            await handle_answer(
                query,
                context,
                int(index),
                int(option_index)
            )

        except (ValueError, IndexError):
            await query.answer(
                "این گزینه معتبر نیست.",
                show_alert=True
            )

        return

    # --------------------------------------------------
    # خلاصه فرم و ویرایش
    # --------------------------------------------------

    if data == "review:edit":
        await show_edit_menu(
            query,
            context
        )
        return

    if data == "review:back":
        await show_review(
            query.message.chat_id,
            context
        )
        return

    if data == "review:send":
        await submit_for_review(
            query,
            context
        )
        return

    if data.startswith("edit:"):
        try:
            index = int(
                data.split(":")[1]
            )

            await edit_question(
                query,
                context,
                index
            )

        except (ValueError, IndexError):
            await query.answer(
                "این گزینه معتبر نیست.",
                show_alert=True
            )

        return

    if data.startswith("editcontact:"):
        try:
            field = data.split(":")[1]

            await edit_contact(
                query,
                context,
                field
            )

        except IndexError:
            pass

        return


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
        CommandHandler("addorder", addorder_command)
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
            handle_receipt
        )
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text
        )
    )

    print("SiteYar Bot is running...")

    application.run_polling(
        drop_pending_updates=True,
        timeout=10,
        bootstrap_retries=5
    )


if __name__ == "__main__":
    main()
