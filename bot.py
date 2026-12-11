
import os
import re
import json
import sqlite3
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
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
    raise RuntimeError("BOT_TOKEN تنظیم نشده است.")

if ADMIN_ID == 0:
    raise RuntimeError("ADMIN_ID تنظیم نشده است.")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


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
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db_connect() as conn:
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
                username TEXT,
                contact_json TEXT NOT NULL,
                answers_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                admin_note TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def get_order(code):
    with db_connect() as conn:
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


def save_form_request(user_id, kind, username, contact, answers, request_id=None):
    with db_connect() as conn:
        if request_id:
            cursor = conn.execute("""
                UPDATE form_requests
                SET kind=?, username=?, contact_json=?, answers_json=?,
                    status='pending', admin_note=NULL,
                    updated_at=CURRENT_TIMESTAMP
                WHERE id=? AND user_id=?
            """, (
                kind, username,
                json.dumps(contact, ensure_ascii=False),
                json.dumps(answers, ensure_ascii=False),
                request_id, user_id
            ))

            if cursor.rowcount:
                return request_id

        cursor = conn.execute("""
            INSERT INTO form_requests
            (user_id, kind, username, contact_json, answers_json, status)
            VALUES (?, ?, ?, ?, ?, 'pending')
        """, (
            user_id,
            kind,
            username,
            json.dumps(contact, ensure_ascii=False),
            json.dumps(answers, ensure_ascii=False),
        ))
        return cursor.lastrowid


def get_form_request(request_id):
    with db_connect() as conn:
        row = conn.execute(
            "SELECT * FROM form_requests WHERE id=?",
            (request_id,)
        ).fetchone()

    if not row:
        return None

    item = dict(row)
    item["contact"] = json.loads(item.pop("contact_json"))
    raw = json.loads(item.pop("answers_json"))
    item["answers"] = {int(k): v for k, v in raw.items()}
    return item


def set_request_status(request_id, status, note=None):
    with db_connect() as conn:
        conn.execute("""
            UPDATE form_requests
            SET status=?, admin_note=?, updated_at=CURRENT_TIMESTAMP
            WHERE id=?
        """, (status, note, request_id))


# ==================================================
# ابزارها
# ==================================================

def normalize_digits(value):
    table = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
        "01234567890123456789"
    )
    return value.translate(table)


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


def questions_for(kind):
    return SITE_QUESTIONS if kind == "site" else BOT_QUESTIONS


def form_title(kind):
    return "طراحی سایت" if kind == "site" else "ساخت ربات"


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
# عضویت کانال
# ==================================================

async def check_member(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            CHANNEL_ID, user_id
        )
        return member.status in ("member", "administrator", "creator")
    except Exception as error:
        logger.warning("Membership check failed: %s", error)
        return False


async def show_membership(chat_id, context, query=None):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("عضویت در کانال", url=CHANNEL_LINK)],
        [InlineKeyboardButton("بررسی عضویت", callback_data="membership:check")]
    ])

    message = (
        "برای استفاده از ربات ابتدا عضو کانال شوید.\n\n"
        "پس از عضویت، دکمه بررسی عضویت را بزنید."
    )

    if query:
        await query.edit_message_text(message, reply_markup=keyboard)
    else:
        await context.bot.send_message(
            chat_id, message, reply_markup=keyboard
        )


# ==================================================
# منوی اصلی
# ==================================================

async def show_menu(chat_id, context, query=None):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 طراحی سایت", callback_data="menu:site")],
        [InlineKeyboardButton("🤖 ساخت ربات", callback_data="menu:bot")],
        [InlineKeyboardButton("📝 ثبت سفارش", callback_data="menu:empty_order")],
        [InlineKeyboardButton("🔎 پیگیری سفارش", callback_data="menu:track_order")],
        [InlineKeyboardButton("🛠 تکمیل سفارش", callback_data="menu:complete_order")],
    ])

    message = (
        "سلام! به ربات سایت‌یار خوش آمدید 🤖\n\n"
        "یکی از گزینه‌های زیر را انتخاب کنید:"
    )

    if query:
        await query.edit_message_text(message, reply_markup=keyboard)
    else:
        await context.bot.send_message(
            chat_id, message, reply_markup=keyboard
        )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    if await check_member(update.effective_user.id, context):
        await show_menu(update.effective_chat.id, context)
    else:
        await show_membership(update.effective_chat.id, context)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("فرایند فعلی لغو شد.")
    if await check_member(update.effective_user.id, context):
        await show_menu(update.effective_chat.id, context)


# ==================================================
# فرم مشتری
# ==================================================

async def begin_form(kind, chat_id, context):
    context.user_data.clear()
    context.user_data["form"] = {
        "kind": kind,
        "contact": {},
        "answers": {},
        "awaiting": "phone",
        "editing": False,
        "editing_contact": False,
        "request_id": None,
    }

    await context.bot.send_message(
        chat_id,
        f"فرم {form_title(kind)} شروع شد.\n\n"
        "ابتدا شماره تماس خود را وارد کنید:"
    )


async def send_contact_prompt(update, field):
    prompts = {
        "phone": "📱 شماره تماس خود را وارد کنید:",
        "first_name": "نام خود را وارد کنید:",
        "last_name": "نام خانوادگی خود را وارد کنید:",
    }
    await update.message.reply_text(prompts[field])


async def send_question(chat_id, context, index):
    flow = context.user_data.get("form")
    if not flow:
        return

    questions = questions_for(flow["kind"])

    if index >= len(questions):
        await show_review(chat_id, context)
        return

    flow["current"] = index
    question = questions[index]

    rows = []
    options = question["options"]

    for i in range(0, len(options), 2):
        rows.append([
            InlineKeyboardButton(
                options[j],
                callback_data=f"a:{index}:{j}"
            )
            for j in range(i, min(i + 2, len(options)))
        ])

    if flow["kind"] == "site" and index == 0:
        rows.append([
            InlineKeyboardButton(
                "👁 مشاهده نمونه سایت",
                url=SAMPLE_SITE
            )
        ])

    await context.bot.send_message(
        chat_id,
        f"📋 فرم {form_title(flow['kind'])}\n"
        f"سوال {index + 1} از {len(questions)}\n\n"
        f"{question['text']}",
        reply_markup=InlineKeyboardMarkup(rows)
    )


async def show_review(chat_id, context):
    flow = context.user_data.get("form")
    if not flow:
        return

    contact = flow["contact"]
    questions = questions_for(flow["kind"])
    answers = flow["answers"]

    lines = [
        f"📋 خلاصه درخواست {form_title(flow['kind'])}",
        "",
        f"نام: {contact.get('first_name', '')}",
        f"نام خانوادگی: {contact.get('last_name', '')}",
        f"شماره تماس: {contact.get('phone', '')}",
        "",
        "📝 پاسخ‌ها:",
        "",
    ]

    for i, question in enumerate(questions):
        lines.extend([
            question["text"],
            f"پاسخ: {answers.get(i, 'پاسخی ثبت نشده است.')}",
            ""
        ])

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📨 ارسال برای بررسی", callback_data="review:send")],
        [InlineKeyboardButton("✏️ ویرایش اطلاعات", callback_data="review:edit")],
    ])

    await context.bot.send_message(
        chat_id,
        "\n".join(lines),
        reply_markup=keyboard
    )


async def show_edit_menu(query, context):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی ندارید.", show_alert=True)
        return

    rows = [
        [InlineKeyboardButton("ویرایش شماره تماس", callback_data="editcontact:phone")],
        [InlineKeyboardButton("ویرایش نام", callback_data="editcontact:first_name")],
        [InlineKeyboardButton("ویرایش نام خانوادگی", callback_data="editcontact:last_name")],
    ]

    for i, question in enumerate(questions_for(flow["kind"])):
        rows.append([
            InlineKeyboardButton(
                f"ویرایش سوال {i + 1}",
                callback_data=f"edit:{i}"
            )
        ])

    rows.append([
        InlineKeyboardButton("بازگشت به خلاصه", callback_data="review:back")
    ])

    await query.edit_message_text(
        "کدام بخش را می‌خواهید ویرایش کنید؟",
        reply_markup=InlineKeyboardMarkup(rows)
    )


async def handle_contact_text(update, context, flow, text):
    field = flow.get("awaiting")

    if field == "phone":
        value = clean_phone(text)
        if not value:
            await update.message.reply_text(
                "شماره تماس معتبر نیست. دوباره وارد کنید."
            )
            return
    else:
        value = text.strip()
        if not value or len(value) > 50:
            await update.message.reply_text("مقدار واردشده معتبر نیست.")
            return

    flow["contact"][field] = value

    if flow.get("editing_contact"):
        flow["editing_contact"] = False
        flow["awaiting"] = None
        await show_review(update.effective_chat.id, context)
        return

    if field == "phone":
        flow["awaiting"] = "first_name"
        await send_contact_prompt(update, "first_name")
    elif field == "first_name":
        flow["awaiting"] = "last_name"
        await send_contact_prompt(update, "last_name")
    else:
        flow["awaiting"] = None
        await send_question(update.effective_chat.id, context, 0)


async def edit_contact(query, context, field):
    flow = context.user_data.get("form")
    if not flow or field not in ("phone", "first_name", "last_name"):
        await query.answer("فرم معتبر نیست.", show_alert=True)
        return

    flow["editing_contact"] = True
    flow["awaiting"] = field
    await query.edit_message_text("اطلاعات جدید را وارد کنید:")


async def edit_question(query, context, index):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی ندارید.", show_alert=True)
        return

    questions = questions_for(flow["kind"])
    if not 0 <= index < len(questions):
        await query.answer("سوال معتبر نیست.", show_alert=True)
        return

    flow["editing"] = True
    flow["answers"].pop(index, None)

    await query.edit_message_text("لطفاً پاسخ جدید را انتخاب کنید.")
    await send_question(query.message.chat_id, context, index)


async def handle_answer(query, context, index, option_index):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
        return

    questions = questions_for(flow["kind"])
    if not 0 <= index < len(questions):
        await query.answer("سوال معتبر نیست.", show_alert=True)
        return

    options = questions[index]["options"]
    if not 0 <= option_index < len(options):
        await query.answer("گزینه معتبر نیست.", show_alert=True)
        return

    flow["answers"][index] = options[option_index]
    await query.answer("پاسخ ثبت شد.")

    try:
        await query.edit_message_text(
            f"{questions[index]['text']}\n\n"
            f"✅ انتخاب شما: {options[option_index]}"
        )
    except Exception:
        pass

    if flow.get("editing"):
        flow["editing"] = False
        await show_review(query.message.chat_id, context)
    else:
        await send_question(query.message.chat_id, context, index + 1)


# ==================================================
# ارسال درخواست برای مدیر
# ==================================================

def make_request_text(request):
    kind = request["kind"]
    questions = questions_for(kind)
    contact = request["contact"]
    answers = request["answers"]

    lines = [
        f"🆕 درخواست جدید: {form_title(kind)}",
        f"🧾 شماره درخواست: #{request['id']}",
        "",
        "👤 اطلاعات مشتری",
        f"نام: {contact.get('first_name', '')} {contact.get('last_name', '')}",
        f"شماره تماس: {contact.get('phone', '')}",
        f"آیدی تلگرام: {request['user_id']}",
        f"نام کاربری: @{request['username']}" if request.get("username") else "نام کاربری: ندارد",
        "",
        "📝 پاسخ‌های فرم",
        "",
    ]

    for i, question in enumerate(questions):
        lines.extend([
            question["text"],
            f"پاسخ: {answers.get(i, 'پاسخی ثبت نشده است.')}",
            ""
        ])

    lines.append("وضعیت: در انتظار بررسی مدیر")
    return "\n".join(lines)


async def send_request_to_admin(context, request_id):
    request = get_form_request(request_id)
    if not request:
        raise RuntimeError("درخواست پیدا نشد.")

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ تأیید درخواست", callback_data=f"request:approve:{request_id}")],
        [InlineKeyboardButton("❌ لغو درخواست", callback_data=f"request:cancel:{request_id}")],
        [InlineKeyboardButton("✏️ نیاز به ویرایش", callback_data=f"request:edit:{request_id}")],
    ])

    await context.bot.send_message(
        ADMIN_ID,
        make_request_text(request),
        reply_markup=keyboard
    )


async def submit_for_review(query, context):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
        return

    questions = questions_for(flow["kind"])
    if len(flow["answers"]) != len(questions):
        await query.answer(
            "لطفاً به همه سوال‌ها پاسخ دهید.",
            show_alert=True
        )
        return

    contact = flow["contact"]
    if not all(contact.get(k) for k in ("phone", "first_name", "last_name")):
        await query.answer("اطلاعات تماس ناقص است.", show_alert=True)
        return

    user = query.from_user
    request_id = save_form_request(
        user.id,
        flow["kind"],
        user.username,
        contact,
        flow["answers"],
        flow.get("request_id")
    )

    try:
        await send_request_to_admin(context, request_id)
    except Exception:
        logger.exception("Could not send request to admin")
        await query.answer(
            "ارسال درخواست انجام نشد. دوباره تلاش کنید.",
            show_alert=True
        )
        return

    context.user_data.pop("form", None)
    await query.answer("درخواست ارسال شد.")
    await query.edit_message_text(
        "✅ درخواست شما برای بررسی مدیر ارسال شد.\n\n"
        f"شماره درخواست: #{request_id}\n\n"
        "نتیجه بررسی از طریق همین ربات اعلام می‌شود."
    )


# ==================================================
# مدیریت درخواست توسط مدیر
# ==================================================

async def admin_request_action(query, context, action, request_id):
    if query.from_user.id != ADMIN_ID:
        await query.answer("اجازه دسترسی ندارید.", show_alert=True)
        return

    request = get_form_request(request_id)
    if not request:
        await query.answer("درخواست پیدا نشد.", show_alert=True)
        return

    if request["status"] != "pending":
        await query.answer("این درخواست قبلاً بررسی شده است.", show_alert=True)
        return

    if action == "approve":
        set_request_status(request_id, "approved")

        await context.bot.send_message(
            request["user_id"],
            f"✅ درخواست شما با شماره #{request_id} تأیید شد."
        )
        await query.answer("درخواست تأیید شد.")
        await query.edit_message_text(
            (query.message.text or "") + "\n\n✅ وضعیت: تأیید شده"
        )
        return

    if action == "cancel":
        set_request_status(request_id, "cancelled")

        await context.bot.send_message(
            request["user_id"],
            f"❌ درخواست شما با شماره #{request_id} لغو شد."
        )
        await query.answer("درخواست لغو شد.")
        await query.edit_message_text(
            (query.message.text or "") + "\n\n❌ وضعیت: لغو شده"
        )
        return

    if action == "edit":
        set_request_status(request_id, "needs_edit")
        context.user_data["admin_edit_request"] = request_id

        await query.answer("منتظر توضیحات مدیر هستیم.")
        await query.edit_message_text(
            (query.message.text or "") +
            "\n\n✏️ وضعیت: در انتظار توضیح اصلاحات مدیر"
        )

        await context.bot.send_message(
            ADMIN_ID,
            f"برای درخواست #{request_id} توضیحات اصلاحات را در یک پیام متنی ارسال کنید."
        )
        return

    await query.answer("عملیات نامعتبر است.", show_alert=True)


async def handle_admin_edit_text(update, context):
    if update.effective_user.id != ADMIN_ID:
        return False

    request_id = context.user_data.get("admin_edit_request")
    if not request_id:
        return False

    note = (update.message.text or "").strip()
    if not note:
        await update.message.reply_text("لطفاً توضیحات را به‌صورت متن ارسال کنید.")
        return True

    request = get_form_request(request_id)
    if not request or request["status"] != "needs_edit":
        context.user_data.pop("admin_edit_request", None)
        await update.message.reply_text("این درخواست دیگر منتظر ویرایش نیست.")
        return True

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "✏️ ویرایش و ارسال دوباره درخواست",
            callback_data=f"customeredit:{request_id}"
        )]
    ])

    try:
        await context.bot.send_message(
            request["user_id"],
            f"✏️ درخواست شما با شماره #{request_id} نیاز به اصلاح دارد.\n\n"
            f"توضیحات مدیر:\n{note}\n\n"
            "پس از اصلاح، درخواست را دوباره ارسال کنید.",
            reply_markup=keyboard
        )
    except Exception:
        logger.exception("Could not notify customer")
        await update.message.reply_text("ارسال پیام برای مشتری انجام نشد.")
        return True

    set_request_status(request_id, "edit_sent", note)
    context.user_data.pop("admin_edit_request", None)
    await update.message.reply_text("✅ توضیحات اصلاحات برای مشتری ارسال شد.")
    return True


async def customer_start_edit(query, context, request_id):
    request = get_form_request(request_id)

    if not request or request["user_id"] != query.from_user.id:
        await query.answer("درخواست معتبر نیست.", show_alert=True)
        return

    if request["status"] != "edit_sent":
        await query.answer("این درخواست در وضعیت ویرایش نیست.", show_alert=True)
        return

    context.user_data["form"] = {
        "kind": request["kind"],
        "contact": request["contact"],
        "answers": request["answers"],
        "awaiting": None,
        "editing": False,
        "editing_contact": False,
        "request_id": request_id,
    }

    await query.answer("فرم ویرایش باز شد.")
    await query.edit_message_text(
        "✏️ ویرایش درخواست آغاز شد.\n"
        "اطلاعات قبلی شما حفظ شده است."
    )
    await show_review(query.message.chat_id, context)


# ==================================================
# ثبت سفارش توسط مدیر و پیگیری
# ==================================================

async def addorder_command(update, context):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ دسترسی ندارید.")
        return

    raw = update.message.text.partition(" ")[2]
    parts = [x.strip() for x in raw.split("|")]

    if len(parts) != 6:
        await update.message.reply_text(
            "فرمت:\n"
            "/addorder A1B2C | نام | نام خانوادگی | شماره | خدمت | مبلغ"
        )
        return

    code, first, last, phone, service, amount = parts
    code = normalize_digits(code).upper()
    phone = clean_phone(phone)
    amount = normalize_digits(amount).replace(",", "").replace("٬", "")

    if not re.fullmatch(r"[A-Z0-9]{5}", code):
        await update.message.reply_text("کد باید دقیقاً ۵ کاراکتر باشد.")
        return

    if not phone or not amount.isdigit():
        await update.message.reply_text("شماره یا مبلغ معتبر نیست.")
        return

    try:
        with db_connect() as conn:
            conn.execute("""
                INSERT INTO orders
                (code, first_name, last_name, phone, service, amount)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (code, first, last, phone, service, amount))
    except sqlite3.IntegrityError:
        await update.message.reply_text("این کد قبلاً ثبت شده است.")
        return

    await update.message.reply_text(f"✅ سفارش {code} ثبت شد.")


async def receive_order_code(update, context):
    code = normalize_digits(update.message.text.strip()).upper()

    if not re.fullmatch(r"[A-Z0-9]{5}", code):
        await update.message.reply_text("❌ کد باید دقیقاً ۵ کاراکتر باشد.")
        return

    order = get_order(code)
    if not order:
        await update.message.reply_text("❌ این کد در سامانه ثبت نشده است.")
        return

    user_id = update.effective_user.id
    if order["user_id"] and order["user_id"] != user_id:
        await update.message.reply_text("⛔ این سفارش به حساب دیگری متصل است.")
        return

    context.user_data["waiting_for_code"] = False

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ بله، این سفارش متعلق به من است", callback_data=f"order:confirm:{code}")],
        [InlineKeyboardButton("❌ خیر", callback_data=f"order:cancel:{code}")],
    ])

    await update.message.reply_text(
        order_text(order) + "\n\nآیا اطلاعات بالا متعلق به شماست؟",
        reply_markup=keyboard
    )


# ==================================================
# رسید پرداخت
# ==================================================

async def handle_receipt(update, context):
    code = context.user_data.get("waiting_for_receipt")
    if not code:
        return

    order = get_order(code)
    if not order or order["user_id"] != update.effective_user.id:
        await update.message.reply_text("سفارش معتبر پیدا نشد.")
        return

    if order["status"] != "identity_confirmed":
        await update.message.reply_text("این سفارش آماده دریافت رسید نیست.")
        return

    if not update.message.photo and not update.message.document:
        await update.message.reply_text("رسید را به‌صورت عکس یا فایل ارسال کنید.")
        return

    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ تأیید پرداخت", callback_data=f"receipt:approve:{code}"),
        InlineKeyboardButton("❌ رد رسید", callback_data=f"receipt:reject:{code}"),
    ]])

    caption = order_text(order) + f"\n\nآیدی مشتری: {update.effective_user.id}"

    try:
        if update.message.photo:
            await context.bot.send_photo(
                ADMIN_ID,
                update.message.photo[-1].file_id,
                caption=caption,
                reply_markup=keyboard
            )
        else:
            await context.bot.send_document(
                ADMIN_ID,
                update.message.document.file_id,
                caption=caption,
                reply_markup=keyboard
            )
    except Exception:
        logger.exception("Receipt forwarding failed")
        await update.message.reply_text("ارسال رسید انجام نشد.")
        return

    update_order(code, status="receipt_received")
    context.user_data.pop("waiting_for_receipt", None)
    await update.message.reply_text("✅ رسید برای مدیر ارسال شد.")


async def admin_receipt_action(query, context, action, code):
    if query.from_user.id != ADMIN_ID:
        await query.answer("اجازه دسترسی ندارید.", show_alert=True)
        return

    order = get_order(code)
    if not order or order["status"] != "receipt_received":
        await query.answer("رسید پیدا نشد یا قبلاً بررسی شده است.", show_alert=True)
        return

    if action == "approve":
        status = "payment_approved"
        message = "✅ رسید پرداخت شما تأیید شد."
    elif action == "reject":
        status = "payment_rejected"
        message = "❌ رسید پرداخت شما تأیید نشد. با پشتیبانی تماس بگیرید."
    else:
        await query.answer("عملیات نامعتبر است.", show_alert=True)
        return

    try:
        await context.bot.send_message(order["user_id"], message)
    except Exception:
        await query.answer("پیام به مشتری ارسال نشد.", show_alert=True)
        return

    update_order(code, status=status)

    try:
        await query.edit_message_caption(
            caption=(query.message.caption or "") + "\n\n" + message
        )
    except Exception:
        pass

    await query.answer("عملیات انجام شد.")


# ==================================================
# پشتیبانی
# ==================================================

async def reply_command(update, context):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ دسترسی ندارید.")
        return

    parts = update.message.text.split(maxsplit=2)
    if len(parts) < 3:
        await update.message.reply_text(
            "فرمت:\n/reply آیدی_عددی_مشتری متن پیام"
        )
        return

    try:
        user_id = int(parts[1])
    except ValueError:
        await update.message.reply_text("آیدی مشتری معتبر نیست.")
        return

    try:
        await context.bot.send_message(
            user_id,
            "💬 پیام پشتیبانی سایت‌یار:\n\n" + parts[2]
        )
        await update.message.reply_text("✅ پیام ارسال شد.")
    except Exception:
        await update.message.reply_text("ارسال پیام انجام نشد.")


async def handle_support_text(update, context):
    code = context.user_data.get("waiting_for_support")
    if not code:
        return False

    order = get_order(code)
    if not order or order["user_id"] != update.effective_user.id:
        context.user_data.pop("waiting_for_support", None)
        await update.message.reply_text("سفارش معتبر پیدا نشد.")
        return True

    await context.bot.send_message(
        ADMIN_ID,
        "💬 پیام جدید پشتیبانی\n\n"
        + order_text(order)
        + f"\n\nآیدی مشتری: {update.effective_user.id}\n"
        + f"پیام:\n{update.message.text}"
    )

    context.user_data.pop("waiting_for_support", None)
    await update.message.reply_text("✅ پیام شما برای پشتیبانی ارسال شد.")
    return True


# ==================================================
# دریافت متن‌های مشتری و مدیر
# ==================================================

async def handle_text(update, context):
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()

    if update.effective_user.id == ADMIN_ID:
        if await handle_admin_edit_text(update, context):
            return

    if context.user_data.get("waiting_for_support"):
        await handle_support_text(update, context)
        return

    flow = context.user_data.get("form")
    if flow:
        if flow.get("awaiting") in ("phone", "first_name", "last_name"):
            await handle_contact_text(update, context, flow, text)
        else:
            await update.message.reply_text(
                "لطفاً برای پاسخ به سوال‌ها از دکمه‌ها استفاده کنید."
            )
        return

    if context.user_data.get("waiting_for_code"):
        await receive_order_code(update, context)
        return

    await update.message.reply_text(
        "برای شروع از دستور /start استفاده کنید."
    )


# ==================================================
# دکمه‌ها
# ==================================================

async def buttons(update, context):
    query = update.callback_query
    data = query.data or ""

    # دکمه‌های مخصوص مدیر؛ پاسخ را تابع مربوطه می‌دهد.
    if data.startswith("request:"):
        parts = data.split(":")
        if len(parts) == 3:
            try:
                await admin_request_action(
                    query, context, parts[1], int(parts[2])
                )
            except ValueError:
                await query.answer("شناسه نامعتبر است.", show_alert=True)
        return

    if data.startswith("receipt:"):
        parts = data.split(":")
        if len(parts) == 3:
            await admin_receipt_action(
                query, context, parts[1], parts[2]
            )
        return

    if data.startswith("customeredit:"):
        try:
            request_id = int(data.split(":")[1])
        except (ValueError, IndexError):
            await query.answer("شناسه نامعتبر است.", show_alert=True)
            return
        await customer_start_edit(query, context, request_id)
        return

    # بقیه دکمه‌ها ابتدا عضویت را بررسی می‌کنند.
    if data == "membership:check":
        if await check_member(query.from_user.id, context):
            await query.answer("عضویت تأیید شد.")
            await show_menu(query.message.chat_id, context, query)
        else:
            await query.answer("هنوز عضو کانال نشده‌اید.", show_alert=True)
            await show_membership(query.message.chat_id, context, query)
        return

    if not await check_member(query.from_user.id, context):
        await query.answer()
        await show_membership(query.message.chat_id, context, query)
        return

    if data == "menu:site":
        await query.answer()
        await begin_form("site", query.message.chat_id, context)
        return

    if data == "menu:bot":
        await query.answer()
        await begin_form("bot", query.message.chat_id, context)
        return

    if data == "menu:empty_order":
        await query.answer()
        await query.edit_message_text(
            "برای ثبت درخواست، گزینه طراحی سایت یا ساخت ربات را انتخاب کنید."
        )
        return

    if data == "menu:track_order":
        context.user_data.clear()
        context.user_data["waiting_for_code"] = True
        await query.answer()
        await query.edit_message_text(
            "🔎 لطفاً کد پنج‌کاراکتری سفارش خود را وارد کنید:"
        )
        return

    if data == "menu:complete_order":
        context.user_data.pop("waiting_for_code", None)
        await query.answer()
        await query.edit_message_text(
            "⏳ بخش تکمیل سفارش در به‌روزرسانی‌های بعدی فعال می‌شود.\n\n"
            "فعلاً برای بررسی وضعیت سفارش از بخش پیگیری سفارش استفاده کنید."
        )
        return

    if data.startswith("a:"):
        try:
            _, index, option = data.split(":")
            await handle_answer(query, context, int(index), int(option))
        except (ValueError, IndexError):
            await query.answer("گزینه نامعتبر است.", show_alert=True)
        return

    if data == "review:edit":
        await query.answer()
        await show_edit_menu(query, context)
        return

    if data == "review:back":
        await query.answer()
        await query.edit_message_text("برای مشاهده خلاصه، دوباره /start را نزنید؛")
        await show_review(query.message.chat_id, context)
        return

    if data == "review:send":
        await submit_for_review(query, context)
        return

    if data.startswith("edit:"):
        try:
            index = int(data.split(":")[1])
            await query.answer()
            await edit_question(query, context, index)
        except (ValueError, IndexError):
            await query.answer("شماره سوال نامعتبر است.", show_alert=True)
        return

    if data.startswith("editcontact:"):
        field = data.split(":")[1]
        await query.answer()
        await edit_contact(query, context, field)
        return

    if data.startswith("order:"):
        parts = data.split(":")
        if len(parts) != 3:
            await query.answer("درخواست نامعتبر است.", show_alert=True)
            return

        action, code = parts[1], parts[2]
        order = get_order(code)
        user_id = query.from_user.id

        if not order:
            await query.answer("سفارش پیدا نشد.", show_alert=True)
            return

        await query.answer()

        if action == "confirm":
            if order["user_id"] and order["user_id"] != user_id:
                await query.message.reply_text("این سفارش متعلق به حساب دیگری است.")
                return

            if order["status"] not in ("created", "identity_confirmed"):
                await query.message.reply_text("این سفارش قابل تأیید نیست.")
                return

            update_order(code, user_id=user_id, status="identity_confirmed")

            try:
                await context.bot.send_message(
                    ADMIN_ID,
                    "✅ مشتری اطلاعات سفارش را تأیید کرد.\n\n"
                    + order_text(order)
                    + f"\n\nآیدی مشتری: {user_id}"
                )
            except Exception:
                logger.exception("Admin notification failed")
                await query.message.reply_text("ارسال اطلاعات برای مدیر انجام نشد.")
                return

            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("📤 ارسال رسید پرداخت", callback_data=f"order:receipt:{code}")],
                [InlineKeyboardButton("💬 ارتباط با پشتیبانی", callback_data=f"order:support:{code}")],
            ])

            await query.message.reply_text(
                "✅ اطلاعات سفارش تأیید شد.\nمرحله بعدی را انتخاب کنید:",
                reply_markup=keyboard
            )
            return

        if action == "cancel":
            if order["user_id"] and order["user_id"] != user_id:
                await query.message.reply_text("این سفارش متعلق به حساب دیگری است.")
                return
            await query.message.reply_text(
                "❌ سفارش تأیید نشد. در صورت اشتباه بودن اطلاعات با پشتیبانی تماس بگیرید."
            )
            return

        if order["user_id"] != user_id:
            await query.message.reply_text("ابتدا مالکیت سفارش را تأیید کنید.")
            return

        if action == "receipt":
            if order["status"] != "identity_confirmed":
                await query.message.reply_text("سفارش هنوز آماده دریافت رسید نیست.")
                return
            context.user_data["waiting_for_receipt"] = code
            await query.message.reply_text("🧾 لطفاً عکس یا فایل رسید پرداخت را ارسال کنید.")
            return

        if action == "support":
            context.user_data["waiting_for_support"] = code
            await query.message.reply_text("💬 پیام خود را برای پشتیبانی بنویسید.")
            return

    await query.answer("این دکمه معتبر نیست.", show_alert=True)


# ==================================================
# اجرای ربات
# ==================================================

def main():
    init_db()

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("cancel", cancel))
    application.add_handler(CommandHandler("addorder", addorder_command))
    application.add_handler(CommandHandler("reply", reply_command))

    application.add_handler(CallbackQueryHandler(buttons))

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

    logger.info("SiteYar Bot is running...")
    application.run_polling(
        drop_pending_updates=True,
        timeout=10,
        bootstrap_retries=5
    )


if __name__ == "__main__":
    main()
