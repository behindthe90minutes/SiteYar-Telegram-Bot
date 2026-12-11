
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

# ==================================================
# ⚙️ تنظیمات
# ==================================================

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_ID = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"
SAMPLE_SITE = "https://behindthe90minutes.github.io/Amiri/"

DB_PATH = os.getenv("DB_PATH", "siteyar.db")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN تنظیم نشده است.")

if ADMIN_ID <= 0:
    raise RuntimeError("ADMIN_ID معتبر نیست.")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("SiteYar")


# ==================================================
# 🌐 سؤال‌های طراحی وب‌سایت
# ==================================================

SITE_QUESTIONS = [
    {
        "text": "🌐 چه نوع وب‌سایتی مدنظر دارید؟",
        "options": [
            "🛍 فروشگاهی", "🏢 شرکتی", "👤 شخصی",
            "🎓 آموزشی", "📰 خبری", "🧰 خدماتی", "سایر",
        ],
        "other": [
            "📁 نمونه‌کار و رزومه", "📦 معرفی محصول",
            "🏥 پزشکی و سلامت", "✈️ گردشگری", "🏠 املاک",
        ],
    },
    {
        "text": "💼 زمینه فعالیت وب‌سایت شما چیست؟",
        "options": [
            "👗 پوشاک و مد", "🍔 غذا و خوراکی",
            "💻 فناوری", "📚 آموزش", "🔧 خدمات فنی",
            "🎨 هنر و سرگرمی", "سایر",
        ],
        "other": [
            "🏥 سلامت و پزشکی", "🏗 ساختمان و املاک",
            "🌍 گردشگری", "🚚 حمل‌ونقل", "👤 فعالیت شخصی",
        ],
    },
    {
        "text": "🎯 هدف اصلی شما از راه‌اندازی وب‌سایت چیست؟",
        "options": [
            "🛒 فروش محصولات", "🏢 معرفی شرکت",
            "🧰 معرفی خدمات", "🎓 آموزش آنلاین",
            "📰 انتشار اطلاعات", "سایر",
        ],
        "other": [
            "📩 دریافت درخواست مشتری", "🖼 معرفی نمونه‌کار",
            "📅 رزرو آنلاین", "👥 ساخت جامعه کاربران",
        ],
    },
    {
        "text": "🧩 چه بخش‌هایی در وب‌سایت نیاز دارید؟",
        "options": [
            "🏠 صفحه اصلی و درباره ما", "🛍 محصولات و خدمات",
            "☎️ تماس با ما", "📝 وبلاگ", "🖼 گالری تصاویر",
            "✨ همه موارد", "سایر",
        ],
        "other": [
            "❓ پرسش‌های متداول", "⭐ نظرات مشتریان",
            "👤 پنل کاربران", "📅 رزرو و نوبت‌دهی",
        ],
    },
    {
        "text": "⚙️ چه امکاناتی برای وب‌سایت نیاز دارید؟",
        "options": [
            "💳 پرداخت آنلاین", "🛠 پنل مدیریت",
            "🔐 ثبت‌نام کاربران", "📨 فرم تماس",
            "🔎 جست‌وجو", "✨ ترکیبی از موارد", "سایر",
        ],
        "other": [
            "🌍 چندزبانه", "📱 اتصال به شبکه‌های اجتماعی",
            "📊 گزارش‌گیری", "🔗 اتصال به سامانه‌های دیگر",
        ],
    },
    {
        "text": "💰 بودجه تقریبی شما چقدر است؟",
        "options": [
            "💵 اقتصادی", "💳 متوسط", "💎 حرفه‌ای",
            "🏆 بالاتر", "❔ هنوز مشخص نیست", "سایر",
        ],
        "other": [
            "📝 پس از بررسی نیازها پیشنهاد دهید",
            "💬 نیاز به مشاوره دارم",
        ],
    },
]


# ==================================================
# 🤖 سؤال‌های ساخت ربات تلگرام
# ==================================================

BOT_QUESTIONS = [
    {
        "text": "🤖 چه نوع رباتی مدنظر دارید؟",
        "options": [
            "🛍 فروشگاهی", "🎧 پشتیبانی",
            "📢 عضویت اجباری", "👥 مدیریت گروه",
            "📦 ثبت سفارش", "⚙️ اختصاصی", "سایر",
        ],
        "other": [
            "🎓 آموزشی", "📨 اطلاع‌رسانی",
            "🎮 سرگرمی", "📣 مدیریت کانال",
        ],
    },
    {
        "text": "🎯 هدف اصلی ربات شما چیست؟",
        "options": [
            "🛒 فروش محصولات", "💬 پاسخ‌گویی خودکار",
            "📦 ثبت سفارش", "👤 مدیریت کاربران",
            "📢 ارسال اطلاعیه", "🎮 سرگرمی", "سایر",
        ],
        "other": [
            "📝 دریافت اطلاعات کاربران",
            "📅 رزرو و نوبت‌دهی",
            "💳 مدیریت پرداخت‌ها",
            "🌐 اتصال به وب‌سایت",
        ],
    },
    {
        "text": "👥 ربات برای چه گروهی از کاربران است؟",
        "options": [
            "🛍 مشتریان", "👥 اعضای گروه",
            "📢 اعضای کانال", "🏢 کارمندان",
            "🌍 عموم کاربران", "سایر",
        ],
        "other": [
            "🎓 دانش‌آموزان و دانشجویان",
            "🏢 اعضای یک مجموعه",
            "🔐 کاربران ثبت‌نام‌شده",
        ],
    },
    {
        "text": "⚙️ چه امکاناتی برای ربات نیاز دارید؟",
        "options": [
            "🔘 دکمه‌های شیشه‌ای", "📝 فرم اطلاعات",
            "🛠 پنل مدیریت", "⏰ پیام خودکار",
            "💳 پرداخت آنلاین", "📦 سفارش‌گیری", "سایر",
        ],
        "other": [
            "📊 گزارش‌گیری", "📨 پیام گروهی",
            "🌐 اتصال به وب‌سایت", "👥 چند مدیر",
        ],
    },
    {
        "text": "💰 بودجه تقریبی شما چقدر است؟",
        "options": [
            "💵 اقتصادی", "💳 متوسط", "💎 حرفه‌ای",
            "🏆 بالاتر", "❔ هنوز مشخص نیست", "سایر",
        ],
        "other": [
            "📝 پس از بررسی نیازها پیشنهاد دهید",
            "💬 نیاز به مشاوره دارم",
        ],
    },
]


# ==================================================
# 🗄️ پایگاه داده
# ==================================================

def db_connect():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db_connect() as conn:
        conn.execute("PRAGMA journal_mode=WAL")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                kind TEXT NOT NULL,
                contact TEXT NOT NULL,
                answers TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                tracking_code TEXT UNIQUE,
                admin_note TEXT,
                edit_index INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER NOT NULL,
                sender_id INTEGER NOT NULL,
                sender_role TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


# ==================================================
# 🧰 توابع عمومی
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

    digits = value.replace("+", "")
    if not digits.isdigit() or not 8 <= len(digits) <= 15:
        return None

    return value


def make_code():
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(5))


def get_questions(kind):
    return SITE_QUESTIONS if kind == "site" else BOT_QUESTIONS


def form_title(kind):
    return "طراحی وب‌سایت 🌐" if kind == "site" else "ساخت ربات تلگرام 🤖"


def is_admin(user_id):
    return user_id == ADMIN_ID


def get_request(request_id):
    with db_connect() as conn:
        row = conn.execute(
            "SELECT * FROM requests WHERE id = ?",
            (request_id,),
        ).fetchone()

    if not row:
        return None

    result = dict(row)
    result["contact"] = json.loads(result["contact"])
    result["answers"] = json.loads(result["answers"])
    return result


def get_request_by_code(code):
    with db_connect() as conn:
        row = conn.execute(
            "SELECT id FROM requests WHERE tracking_code = ?",
            (code,),
        ).fetchone()

    return get_request(row["id"]) if row else None


def save_request(flow):
    contact = json.dumps(flow["contact"], ensure_ascii=False)
    answers = json.dumps(flow["answers"], ensure_ascii=False)

    request_id = flow.get("request_id")

    with db_connect() as conn:
        if request_id:
            cursor = conn.execute("""
                UPDATE requests
                SET contact = ?, answers = ?, status = 'pending',
                    admin_note = NULL, edit_index = NULL
                WHERE id = ? AND user_id = ? AND status = 'needs_edit'
            """, (
                contact, answers, request_id, flow["user_id"],
            ))

            if cursor.rowcount != 1:
                raise ValueError("درخواست برای ویرایش آماده نیست.")

            return request_id

        for _ in range(30):
            code = make_code()
            try:
                cursor = conn.execute("""
                    INSERT INTO requests
                    (user_id, username, kind, contact, answers, tracking_code)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    flow["user_id"],
                    flow.get("username"),
                    flow["kind"],
                    contact,
                    answers,
                    code,
                ))
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                continue

    raise RuntimeError("ساخت کد پیگیری ناموفق بود.")


def update_status(request_id, status, note=None, edit_index=None):
    with db_connect() as conn:
        conn.execute("""
            UPDATE requests
            SET status = ?, admin_note = ?, edit_index = ?
            WHERE id = ?
        """, (status, note, edit_index, request_id))


def save_chat_message(request_id, sender_id, role, message):
    with db_connect() as conn:
        conn.execute("""
            INSERT INTO chat_messages
            (request_id, sender_id, sender_role, message)
            VALUES (?, ?, ?, ?)
        """, (request_id, sender_id, role, message))


def get_chat_history(request_id):
    with db_connect() as conn:
        rows = conn.execute("""
            SELECT sender_role, message, created_at
            FROM chat_messages
            WHERE request_id = ?
            ORDER BY id DESC LIMIT 10
        """, (request_id,)).fetchall()

    return list(reversed(rows))

# ==================================================
# ➕ تکمیل فهرست سؤال‌ها
# ==================================================

SITE_QUESTIONS.extend([
    {
        "text": "🎨 چه سبک طراحی را ترجیح می‌دهید؟",
        "options": [
            "✨ ساده و مینیمال", "💎 مدرن و حرفه‌ای",
            "🎨 رنگارنگ و خلاقانه", "🏢 رسمی و شرکتی", "سایر",
        ],
        "other": ["🌙 تیره", "☀️ روشن", "📌 مشابه یک نمونه خاص"],
    },
    {
        "text": "📱 نمایش وب‌سایت روی موبایل چقدر اهمیت دارد؟",
        "options": [
            "⭐ بسیار مهم", "👍 مهم",
            "🤔 تفاوتی ندارد", "سایر",
        ],
        "other": ["📱 اولویت اصلی موبایل است", "💻 اولویت اصلی دسکتاپ است"],
    },
    {
        "text": "🌍 آیا دامنه و هاست دارید؟",
        "options": [
            "✅ هر دو را دارم", "🌐 فقط دامنه دارم",
            "🖥 فقط هاست دارم", "❌ هیچ‌کدام را ندارم", "سایر",
        ],
        "other": ["💬 برای تهیه آن‌ها راهنمایی می‌خواهم"],
    },
    {
        "text": "📝 توضیح یا درخواست تکمیلی شما چیست؟",
        "options": [
            "💬 توضیح خاصی ندارم", "📞 نیاز به مشاوره دارم", "سایر",
        ],
        "other": ["📎 جزئیات را بعداً ارسال می‌کنم"],
    },
])

BOT_QUESTIONS.extend([
    {
        "text": "👨‍💻 آیا ربات به پنل مدیریت نیاز دارد؟",
        "options": [
            "✅ بله، پنل کامل", "🔹 امکانات مدیریتی ساده",
            "❌ خیر", "🤔 هنوز مشخص نیست", "سایر",
        ],
        "other": ["👥 چند مدیر با سطح دسترسی متفاوت"],
    },
    {
        "text": "🔗 آیا ربات باید به سرویس دیگری متصل شود؟",
        "options": [
            "🌐 وب‌سایت", "💳 درگاه پرداخت",
            "📊 فایل یا صفحه گسترده", "❌ خیر", "سایر",
        ],
        "other": ["🔌 API اختصاصی", "🗄️ پایگاه داده دیگر"],
    },
    {
        "text": "📨 ربات به چه شیوه‌ای باید با کاربران ارتباط داشته باشد؟",
        "options": [
            "💬 گفت‌وگوی مستقیم", "🔘 دکمه و منو",
            "📢 پیام اطلاع‌رسانی", "🤖 پاسخ خودکار", "سایر",
        ],
        "other": ["🎫 سیستم تیکت پشتیبانی", "👨‍💼 ارتباط با اپراتور"],
    },
    {
        "text": "📝 توضیح تکمیلی درباره ربات دارید؟",
        "options": [
            "💬 توضیح دیگری ندارم", "📞 نیاز به مشاوره دارم", "سایر",
        ],
        "other": ["📎 جزئیات را بعداً ارسال می‌کنم"],
    },
])


# ==================================================
# 📢 بررسی عضویت کانال
# ==================================================

async def check_member(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            CHANNEL_ID,
            user_id,
        )
        return member.status in (
            "member", "administrator", "creator"
        )
    except Exception:
        logger.exception("خطا در بررسی عضویت کانال")
        return False


async def show_membership(chat_id, context, query=None):
    text = (
        "🌷 برای استفاده از امکانات سایت‌یار، "
        "ابتدا در کانال ما عضو شوید.\n\n"
        "پس از عضویت، دکمه بررسی عضویت را انتخاب کنید."
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 عضویت در کانال", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ بررسی عضویت", callback_data="membership:check")],
    ])

    if query:
        await query.edit_message_text(text, reply_markup=keyboard)
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=keyboard,
        )


# ==================================================
# 🏠 منوی اصلی
# ==================================================

async def show_menu(chat_id, context, query=None):
    text = (
        "🌟 به ربات سایت‌یار خوش آمدید!\n\n"
        "در کنار شما هستیم تا ایده‌تان را به یک وب‌سایت "
        "یا ربات کاربردی تبدیل کنیم. 🌱\n\n"
        "لطفاً خدمت موردنظر خود را انتخاب کنید:"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 طراحی وب‌سایت", callback_data="menu:site")],
        [InlineKeyboardButton("🤖 ساخت ربات تلگرام", callback_data="menu:bot")],
        [InlineKeyboardButton("🔎 پیگیری سفارش", callback_data="menu:track")],
        [InlineKeyboardButton("🛠 تکمیل سفارش", callback_data="menu:complete")],
    ])

    if query:
        await query.edit_message_text(text, reply_markup=keyboard)
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=keyboard,
        )


async def start(update, context):
    context.user_data.clear()

    if await check_member(update.effective_user.id, context):
        await show_menu(update.effective_chat.id, context)
    else:
        await show_membership(update.effective_chat.id, context)


async def cancel(update, context):
    context.user_data.clear()
    await update.message.reply_text("فرایند فعلی لغو شد. 🌷")
    await show_menu(update.effective_chat.id, context)


# ==================================================
# 📝 شروع فرم
# ==================================================

async def begin_form(kind, query, context):
    user = query.from_user
    context.user_data.clear()

    context.user_data["form"] = {
        "kind": kind,
        "user_id": user.id,
        "username": user.username,
        "contact": {},
        "answers": {},
        "current": 0,
        "awaiting": "full_name",
        "request_id": None,
        "editing": False,
        "editing_contact": False,
        "other_question": None,
    }

    await query.answer()

    await query.edit_message_text(
        f"🌷 فرم {form_title(kind)} آغاز شد.\n\n"
        "از اعتماد شما به سایت‌یار سپاسگزاریم.\n\n"
        "لطفاً نام و نام خانوادگی خود را با هم در یک پیام بنویسید:"
    )


# ==================================================
# 👤 دریافت اطلاعات تماس
# ==================================================

async def handle_contact_text(update, context, text):
    flow = context.user_data.get("form")
    if not flow:
        return False

    field = flow.get("awaiting")

    if field == "full_name":
        name = " ".join(text.strip().split())

        if len(name.split()) < 2 or len(name) > 100:
            await update.message.reply_text(
                "لطفاً نام و نام خانوادگی را با هم وارد کنید. 🌷"
            )
            return True

        flow["contact"]["full_name"] = name

        if flow.get("editing_contact"):
            flow["awaiting"] = None
            flow["editing_contact"] = False
            await update.message.reply_text("✅ نام شما اصلاح شد.")
            await show_review(update.effective_chat.id, context)
        else:
            flow["awaiting"] = "phone"
            await update.message.reply_text(
                "سپاسگزاریم. 🙏\n\n"
                "لطفاً شماره تماس خود را وارد کنید:"
            )
        return True

    if field == "phone":
        phone = clean_phone(text)
        if not phone:
            await update.message.reply_text(
                "📱 شماره تماس معتبر نیست. لطفاً دوباره بررسی کنید."
            )
            return True

        flow["contact"]["phone"] = phone
        flow["awaiting"] = None

        if flow.get("editing_contact"):
            flow["editing_contact"] = False
            await update.message.reply_text("✅ شماره تماس اصلاح شد.")
            await show_review(update.effective_chat.id, context)
        else:
            await send_question(update.effective_chat.id, context, 0)
        return True

    return False


# ==================================================
# 🔘 ساخت دکمه‌های پاسخ
# ==================================================

def make_question_keyboard(index, question, extra=False):
    options = question["other"] if extra else question["options"]
    rows = []

    for pos in range(0, len(options), 2):
        row = []
        for j in range(pos, min(pos + 2, len(options))):
            row.append(
                InlineKeyboardButton(
                    options[j],
                    callback_data=f"answer:{index}:{j}:{'extra' if extra else 'main'}",
                )
            )
        rows.append(row)

    if not extra and "سایر" in question["options"]:
        rows.append([
            InlineKeyboardButton(
                "➕ گزینه‌های بیشتر",
                callback_data=f"other:show:{index}",
            )
        ])

    if extra:
        rows.extend([
            [InlineKeyboardButton(
                "✍️ نوشتن توضیح دلخواه",
                callback_data=f"other:custom:{index}",
            )],
            [InlineKeyboardButton(
                "↩️ بازگشت به فهرست قبلی",
                callback_data=f"other:back:{index}",
            )],
        ])

    return InlineKeyboardMarkup(rows)


# ==================================================
# ❔ نمایش سؤال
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

    question = questions[index]

    keyboard = make_question_keyboard(index, question)

    if flow["kind"] == "site" and index == 0:
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                "👀 مشاهده نمونه وب‌سایت",
                url=SAMPLE_SITE,
            )
        ])

    await context.bot.send_message(
        chat_id,
        f"✨ {form_title(flow['kind'])}\n\n"
        f"{question['text']}\n\n"
        "لطفاً گزینه مناسب را انتخاب کنید:",
        reply_markup=keyboard,
    )


# ==================================================
# ➕ گزینه‌های بیشتر و بازگشت
# ==================================================

async def show_other_options(query, context, index):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
        return

    questions = get_questions(flow["kind"])
    if not 0 <= index < len(questions):
        await query.answer("سؤال معتبر نیست.", show_alert=True)
        return

    flow["other_question"] = index
    await query.answer()

    await query.edit_message_text(
        "🌟 گزینه‌های بیشتری برای انتخاب وجود دارد:",
        reply_markup=make_question_keyboard(
            index,
            questions[index],
            extra=True,
        ),
    )


async def back_to_options(query, context, index):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
        return

    questions = get_questions(flow["kind"])
    if not 0 <= index < len(questions):
        await query.answer("سؤال معتبر نیست.", show_alert=True)
        return

    flow["other_question"] = None
    await query.answer()

    await query.edit_message_text(
        questions[index]["text"],
        reply_markup=make_question_keyboard(
            index,
            questions[index],
        ),
    )


# ==================================================
# ✍️ پاسخ دلخواه گزینه سایر
# ==================================================

async def handle_custom_answer(update, context, text):
    flow = context.user_data.get("form")
    if not flow or flow.get("awaiting") != "custom_answer":
        return False

    index = flow.get("other_question")
    if index is None:
        return False

    if not text.strip() or len(text) > 500:
        await update.message.reply_text(
            "لطفاً توضیحی کوتاه و حداکثر ۵۰۰ نویسه‌ای وارد کنید."
        )
        return True

    flow["answers"][index] = "سایر: " + text.strip()
    flow["awaiting"] = None
    flow["other_question"] = None

    await update.message.reply_text("✅ توضیح شما ثبت شد.")
    await send_question(update.effective_chat.id, context, index + 1)
    return True


# ==================================================
# 💡 ثبت پاسخ انتخابی
# ==================================================

async def save_answer(query, context, index, option_index, source):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
        return

    questions = get_questions(flow["kind"])
    if not 0 <= index < len(questions):
        await query.answer("سؤال معتبر نیست.", show_alert=True)
        return

    question = questions[index]
    options = question["other"] if source == "extra" else question["options"]

    if not 0 <= option_index < len(options):
        await query.answer("گزینه معتبر نیست.", show_alert=True)
        return

    selected = options[option_index]

    if source == "main" and selected == "سایر":
        await show_other_options(query, context, index)
        return

    await query.answer()
    flow["answers"][index] = selected
    flow["other_question"] = None

    try:
        await query.edit_message_text(
            f"✅ پاسخ ثبت شد:\n{question['text']}\n{selected}"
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
# 📋 خلاصه اطلاعات برای مشتری
# ==================================================

async def show_review(chat_id, context):
    flow = context.user_data.get("form")
    if not flow:
        return

    questions = get_questions(flow["kind"])
    contact = flow["contact"]

    lines = [
        f"📋 خلاصه درخواست {form_title(flow['kind'])}",
        "",
        "👤 اطلاعات تماس:",
        f"نام و نام خانوادگی: {contact.get('full_name', '')}",
        f"شماره تماس: {contact.get('phone', '')}",
        "",
        "🆔 اطلاعات تلگرام:",
        f"شناسه عددی: {flow['user_id']}",
        f"نام کاربری: @{flow['username']}" if flow.get("username") else "نام کاربری: ثبت نشده",
        "",
        "📝 پاسخ‌های شما:",
        "",
    ]

    for i, question in enumerate(questions):
        lines.extend([
            question["text"],
            f"پاسخ: {flow['answers'].get(str(i), flow['answers'].get(i, 'ثبت نشده'))}",
            "",
        ])

    lines.append("🌷 لطفاً اطلاعات را بررسی و سپس ارسال کنید.")

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📨 ارسال درخواست", callback_data="review:send")],
        [InlineKeyboardButton("✏️ ویرایش اطلاعات", callback_data="review:edit")],
        [InlineKeyboardButton("❌ لغو فرم", callback_data="form:cancel")],
    ])

    await context.bot.send_message(
        chat_id,
        "\n".join(lines),
        reply_markup=keyboard,
    )


# ==================================================
# ✏️ منوی ویرایش مشتری
# ==================================================

async def show_edit_menu(query, context):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
        return

    keyboard = [
        [InlineKeyboardButton("👤 نام و نام خانوادگی", callback_data="edit:name")],
        [InlineKeyboardButton("📱 شماره تماس", callback_data="edit:phone")],
    ]

    for i, question in enumerate(get_questions(flow["kind"])):
        keyboard.append([
            InlineKeyboardButton(
                f"✏️ {question['text'][:40]}",
                callback_data=f"edit:answer:{i}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton("↩️ بازگشت به خلاصه", callback_data="review:back")
    ])

    await query.answer()
    await query.edit_message_text(
        "✏️ کدام بخش را می‌خواهید اصلاح کنید؟",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def edit_contact(query, context, field):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
        return

    await query.answer()
    flow["awaiting"] = "full_name" if field == "name" else "phone"
    flow["editing_contact"] = True

    prompt = (
        "👤 لطفاً نام و نام خانوادگی جدید را با هم وارد کنید:"
        if field == "name"
        else "📱 لطفاً شماره تماس جدید را وارد کنید:"
    )

    await query.message.reply_text(prompt)


async def edit_answer(query, context, index):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
        return

    questions = get_questions(flow["kind"])
    if not 0 <= index < len(questions):
        await query.answer("بخش معتبر نیست.", show_alert=True)
        return

    await query.answer()
    flow["editing"] = True
    flow["answers"].pop(str(index), None)
    flow["answers"].pop(index, None)

    await query.message.reply_text(
        "✏️ لطفاً پاسخ جدید این بخش را انتخاب کنید:\n\n"
        + questions[index]["text"]
    )
    await send_question(
        query.message.chat_id,
        context,
        index,
    )


# ==================================================
# 📩 متن درخواست برای مدیر
# ==================================================

def admin_request_text(request):
    contact = request["contact"]
    questions = get_questions(request["kind"])

    username = (
        "@" + request["username"]
        if request.get("username")
        else "ثبت نشده"
    )

    lines = [
        "📥 درخواست جدید سایت‌یار",
        "",
        f"🆔 شماره درخواست: {request['id']}",
        f"🔖 کد پیگیری: {request['tracking_code']}",
        f"📌 نوع: {form_title(request['kind'])}",
        "",
        "👤 مشخصات مشتری:",
        f"نام: {contact.get('full_name', '')}",
        f"تلفن: {contact.get('phone', '')}",
        f"شناسه تلگرام: {request['user_id']}",
        f"نام کاربری: {username}",
        "",
        "📝 پاسخ‌ها:",
        "",
    ]

    for i, question in enumerate(questions):
        answer = request["answers"].get(str(i), "ثبت نشده")
        lines.extend([question["text"], f"پاسخ: {answer}", ""])

    return "\n".join(lines)


# ==================================================
# 📨 ارسال درخواست برای مدیر با چهار دکمه
# ==================================================

async def send_request_to_admin(context, request_id):
    request = get_request(request_id)
    if not request:
        raise ValueError("درخواست پیدا نشد.")

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ تأیید",
                callback_data=f"admin:approve:{request_id}",
            ),
            InlineKeyboardButton(
                "❌ رد",
                callback_data=f"admin:reject:{request_id}",
            ),
        ],
        [
            InlineKeyboardButton(
                "✏️ ویرایش",
                callback_data=f"admin:edit:{request_id}",
            ),
            InlineKeyboardButton(
                "💬 صحبت با مشتری",
                callback_data=f"admin:chat:{request_id}",
            ),
        ],
    ])

    await context.bot.send_message(
        ADMIN_ID,
        admin_request_text(request),
        reply_markup=keyboard,
    )


# ==================================================
# 📤 ارسال پیام وضعیت به مشتری
# ==================================================

async def notify_customer(context, request, text, edit_button=False):
    rows = []

    if edit_button:
        rows.append([
            InlineKeyboardButton(
                "✏️ اصلاح اطلاعات درخواست",
                callback_data=f"customer:edit:{request['id']}",
            )
        ])

    rows.append([
        InlineKeyboardButton(
            "🏠 منوی اصلی",
            callback_data="menu:home",
        )
    ])

    await context.bot.send_message(
        request["user_id"],
        text,
        reply_markup=InlineKeyboardMarkup(rows),
    )


# ==================================================
# 📋 ثبت نهایی و نمایش کد قابل کپی
# ==================================================

async def submit_request(query, context):
    flow = context.user_data.get("form")
    if not flow:
        await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
        return

    questions = get_questions(flow["kind"])

    if not flow["contact"].get("full_name") or not flow["contact"].get("phone"):
        await query.answer("اطلاعات تماس کامل نیست.", show_alert=True)
        return

    for i in range(len(questions)):
        if str(i) not in flow["answers"] and i not in flow["answers"]:
            await query.answer("لطفاً به همه بخش‌ها پاسخ دهید.", show_alert=True)
            return

    await query.answer("در حال ارسال درخواست...")

    try:
        request_id = flow.get("request_id")
        existing = get_request(request_id) if request_id else None

        if existing and existing["status"] == "pending":
            request_id = existing["id"]
        else:
            request_id = save_request(flow)

        flow["request_id"] = request_id
        await send_request_to_admin(context, request_id)

        request = get_request(request_id)
        if not request:
            raise RuntimeError("درخواست ذخیره‌شده پیدا نشد.")

    except Exception:
        logger.exception("ثبت درخواست ناموفق بود.")
        await query.message.reply_text(
            "⚠️ ارسال درخواست با مشکل روبه‌رو شد.\n"
            "اطلاعات فرم پاک نشده است؛ لطفاً کمی بعد دوباره تلاش کنید."
        )
        return

    context.user_data.pop("form", None)

    code = request["tracking_code"]

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📋 کپی کد پیگیری",
                copy_text=CopyTextButton(text=code),
            )
        ],
        [
            InlineKeyboardButton(
                "🔎 پیگیری درخواست",
                callback_data="menu:track",
            )
        ],
        [
            InlineKeyboardButton(
                "🏠 منوی اصلی",
                callback_data="menu:home",
            )
        ],
    ])

    await query.message.reply_text(
        "🎉 درخواست شما با موفقیت ثبت شد!\n\n"
        "از اعتماد شما به سایت‌یار سپاسگزاریم. 🌷\n\n"
        "🔖 کد پیگیری اختصاصی شما:\n"
        f"<code>{code}</code>\n\n"
        "برای کپی کردن کد، دکمه «کپی کد پیگیری» را لمس کنید.\n"
        "نتیجه بررسی از طریق همین ربات به شما اطلاع داده می‌شود.",
        parse_mode="HTML",
        reply_markup=keyboard,
    )


# ==================================================
# 💬 شروع گفت‌وگوی مدیر با مشتری
# ==================================================

async def admin_start_chat(query, context, request_id):
    if not is_admin(query.from_user.id):
        await query.answer("دسترسی مجاز نیست.", show_alert=True)
        return

    request = get_request(request_id)
    if not request:
        await query.answer("درخواست پیدا نشد.", show_alert=True)
        return

    context.user_data["admin_chat_request"] = request_id

    await query.answer()

    await query.message.reply_text(
        "💬 حالت گفت‌وگو با مشتری فعال شد.\n\n"
        f"👤 مشتری: {request['contact'].get('full_name', '')}\n"
        f"🔖 کد پیگیری: {request['tracking_code']}\n\n"
        "پیام خود را در همین گفت‌وگو بنویسید تا برای مشتری ارسال شود.\n"
        "برای خروج از حالت گفت‌وگو دستور /endchat را بفرستید."
    )


# ==================================================
# 💬 ارسال پیام مدیر به مشتری
# ==================================================

async def send_admin_message_to_customer(update, context, text):
    request_id = context.user_data.get("admin_chat_request")
    if not request_id or not is_admin(update.effective_user.id):
        return False

    request = get_request(request_id)
    if not request:
        context.user_data.pop("admin_chat_request", None)
        await update.message.reply_text("درخواست پیدا نشد.")
        return True

    try:
        await context.bot.send_message(
            request["user_id"],
            "💬 پیام جدید از مدیریت سایت‌یار:\n\n"
            + text
            + "\n\n🌷 می‌توانید پاسخ خود را همین‌جا ارسال کنید.",
        )

        save_chat_message(
            request_id,
            ADMIN_ID,
            "admin",
            text,
        )

        await update.message.reply_text(
            "✅ پیام شما برای مشتری ارسال شد."
        )

    except Exception:
        logger.exception("ارسال پیام مدیر به مشتری ناموفق بود.")
        await update.message.reply_text(
            "⚠️ ارسال پیام انجام نشد. ممکن است مشتری ربات را مسدود کرده باشد."
        )

    return True


# ==================================================
# 💬 پاسخ مشتری به گفت‌وگوی فعال
# ==================================================

async def send_customer_message_to_admin(update, context, text):
    request_id = context.user_data.get("customer_chat_request")
    if not request_id:
        return False

    request = get_request(request_id)
    if not request or request["user_id"] != update.effective_user.id:
        context.user_data.pop("customer_chat_request", None)
        return False

    try:
        await context.bot.send_message(
            ADMIN_ID,
            "💬 پاسخ مشتری به گفت‌وگو:\n\n"
            f"👤 {request['contact'].get('full_name', '')}\n"
            f"🔖 کد پیگیری: {request['tracking_code']}\n\n"
            f"پیام مشتری:\n{text}",
        )

        save_chat_message(
            request_id,
            update.effective_user.id,
            "customer",
            text,
        )

        await update.message.reply_text(
            "📨 پیام شما برای مدیریت ارسال شد. سپاس از همراهی شما."
        )

    except Exception:
        logger.exception("ارسال پاسخ مشتری ناموفق بود.")
        await update.message.reply_text(
            "⚠️ ارسال پیام انجام نشد. لطفاً کمی بعد تلاش کنید."
        )

    return True

# ==================================================
# 🗄️ جدول نشست‌های گفت‌وگو
# ==================================================

def init_chat_sessions():
    with db_connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_sessions (
                user_id INTEGER PRIMARY KEY,
                request_id INTEGER NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            )
        """)


def set_chat_session(user_id, request_id):
    with db_connect() as conn:
        conn.execute("""
            INSERT INTO chat_sessions (user_id, request_id, active)
            VALUES (?, ?, 1)
            ON CONFLICT(user_id)
            DO UPDATE SET request_id = excluded.request_id, active = 1
        """, (user_id, request_id))


def get_chat_session(user_id):
    with db_connect() as conn:
        row = conn.execute("""
            SELECT request_id FROM chat_sessions
            WHERE user_id = ? AND active = 1
        """, (user_id,)).fetchone()

    return row["request_id"] if row else None


def close_chat_session(user_id):
    with db_connect() as conn:
        conn.execute("""
            UPDATE chat_sessions
            SET active = 0
            WHERE user_id = ?
        """, (user_id,))


# ==================================================
# 🔁 نسخه تکمیل‌شده شروع گفت‌وگو
# ==================================================

async def admin_start_chat(query, context, request_id):
    if not is_admin(query.from_user.id):
        await query.answer("دسترسی مجاز نیست.", show_alert=True)
        return

    request = get_request(request_id)
    if not request:
        await query.answer("درخواست پیدا نشد.", show_alert=True)
        return

    context.user_data["admin_chat_request"] = request_id

    set_chat_session(
        request["user_id"],
        request_id,
    )

    await query.answer()

    await query.message.reply_text(
        "💬 گفت‌وگو با مشتری فعال شد.\n\n"
        f"👤 مشتری: {request['contact'].get('full_name', '')}\n"
        f"🔖 کد پیگیری: {request['tracking_code']}\n\n"
        "پیام خود را ارسال کنید تا برای مشتری فرستاده شود.\n\n"
        "برای پایان گفت‌وگو دستور /endchat را بفرستید."
    )


# ==================================================
# ✏️ انتخاب بخش برای ویرایش توسط مدیر
# ==================================================

async def admin_edit_menu(query, context, request_id):
    if not is_admin(query.from_user.id):
        await query.answer("دسترسی مجاز نیست.", show_alert=True)
        return

    request = get_request(request_id)

    if not request or request["status"] != "pending":
        await query.answer(
            "این درخواست در وضعیت قابل ویرایش نیست.",
            show_alert=True,
        )
        return

    keyboard = [
        [InlineKeyboardButton(
            "👤 نام و نام خانوادگی",
            callback_data=f"adminfield:{request_id}:-1",
        )],
        [InlineKeyboardButton(
            "📱 شماره تماس",
            callback_data=f"adminfield:{request_id}:-2",
        )],
    ]

    for i, question in enumerate(get_questions(request["kind"])):
        keyboard.append([
            InlineKeyboardButton(
                question["text"][:45],
                callback_data=f"adminfield:{request_id}:{i}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "↩️ بازگشت",
            callback_data=f"admin:back:{request_id}",
        )
    ])

    await query.answer()
    await query.edit_message_text(
        "✏️ لطفاً بخشی را که مشتری باید اصلاح کند انتخاب کنید:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def admin_select_edit_field(query, context, request_id, index):
    if not is_admin(query.from_user.id):
        await query.answer("دسترسی مجاز نیست.", show_alert=True)
        return

    request = get_request(request_id)
    if not request or request["status"] != "pending":
        await query.answer("درخواست قابل ویرایش نیست.", show_alert=True)
        return

    questions = get_questions(request["kind"])

    if index not in (-1, -2) and not 0 <= index < len(questions):
        await query.answer("بخش انتخاب‌شده معتبر نیست.", show_alert=True)
        return

    field_name = (
        "نام و نام خانوادگی" if index == -1
        else "شماره تماس" if index == -2
        else questions[index]["text"]
    )

    update_status(
        request_id,
        "needs_edit",
        note=f"نیاز به اصلاح: {field_name}",
        edit_index=index,
    )

    await query.answer("درخواست ویرایش ثبت شد.")
    await query.edit_message_text(
        "✅ بخش موردنظر ثبت شد و پیام اصلاح برای مشتری ارسال می‌شود."
    )

    try:
        await context.bot.send_message(
            request["user_id"],
            "با سلام و احترام 🌷\n\n"
            "درخواست شما بررسی شد و لازم است بخش زیر را اصلاح کنید:\n\n"
            f"✏️ {field_name}\n\n"
            "لطفاً برای اصلاح اطلاعات، دکمه زیر را انتخاب کنید.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "✏️ اصلاح اطلاعات",
                    callback_data=f"customer:edit:{request_id}",
                )
            ]]),
        )
    except Exception:
        logger.exception("ارسال پیام اصلاح ناموفق بود.")


# ==================================================
# ✏️ شروع ویرایش توسط مشتری
# ==================================================

async def customer_start_edit(query, context, request_id):
    request = get_request(request_id)

    if not request or request["user_id"] != query.from_user.id:
        await query.answer("این درخواست متعلق به شما نیست.", show_alert=True)
        return

    if request["status"] != "needs_edit":
        await query.answer(
            "این درخواست در حال حاضر نیاز به ویرایش ندارد.",
            show_alert=True,
        )
        return

    context.user_data["form"] = {
        "kind": request["kind"],
        "user_id": request["user_id"],
        "username": request["username"],
        "contact": request["contact"],
        "answers": request["answers"],
        "request_id": request_id,
        "awaiting": None,
        "editing": False,
        "editing_contact": False,
        "other_question": None,
    }

    index = request["edit_index"]

    await query.answer()

    if index == -1:
        context.user_data["form"]["awaiting"] = "full_name"
        context.user_data["form"]["editing_contact"] = True
        await query.edit_message_text(
            "👤 لطفاً نام و نام خانوادگی صحیح خود را با هم وارد کنید:"
        )
    elif index == -2:
        context.user_data["form"]["awaiting"] = "phone"
        context.user_data["form"]["editing_contact"] = True
        await query.edit_message_text(
            "📱 لطفاً شماره تماس صحیح خود را وارد کنید:"
        )
    else:
        context.user_data["form"]["editing"] = True
        context.user_data["form"]["answers"].pop(str(index), None)
        context.user_data["form"]["answers"].pop(index, None)

        await query.edit_message_text(
            "✏️ لطفاً پاسخ جدید این بخش را انتخاب کنید."
        )

        await send_question(
            query.message.chat_id,
            context,
            index,
        )


# ==================================================
# ❌ رد درخواست و دریافت دلیل
# ==================================================

async def admin_reject_start(query, context, request_id):
    if not is_admin(query.from_user.id):
        await query.answer("دسترسی مجاز نیست.", show_alert=True)
        return

    request = get_request(request_id)
    if not request or request["status"] != "pending":
        await query.answer("این درخواست قابل بررسی نیست.", show_alert=True)
        return

    context.user_data["reject_request_id"] = request_id

    await query.answer()
    await query.message.reply_text(
        "📝 لطفاً دلیل رد درخواست را بنویسید.\n\n"
        "این توضیح با لحنی که وارد می‌کنید برای مشتری ارسال می‌شود."
    )


async def handle_reject_reason(update, context, text):
    request_id = context.user_data.get("reject_request_id")

    if not request_id or not is_admin(update.effective_user.id):
        return False

    if len(text.strip()) < 5 or len(text) > 1000:
        await update.message.reply_text(
            "لطفاً دلیل را با حداقل ۵ و حداکثر ۱۰۰۰ نویسه وارد کنید."
        )
        return True

    request = get_request(request_id)
    context.user_data.pop("reject_request_id", None)

    if not request or request["status"] != "pending":
        await update.message.reply_text("این درخواست دیگر قابل رد نیست.")
        return True

    update_status(
        request_id,
        "rejected",
        note=text.strip(),
    )

    await update.message.reply_text("✅ دلیل رد ثبت شد.")

    try:
        await context.bot.send_message(
            request["user_id"],
            "با سلام و احترام 🌷\n\n"
            "درخواست شما پس از بررسی مدیر، در وضعیت فعلی تأیید نشد.\n\n"
            f"📝 دلیل اعلام‌شده:\n{text.strip()}\n\n"
            "از اینکه سایت‌یار را انتخاب کردید سپاسگزاریم.",
        )
    except Exception:
        logger.exception("ارسال نتیجه رد به مشتری ناموفق بود.")

    return True


# ==================================================
# 💬 ارسال پیام مدیر به مشتری
# ==================================================

async def send_admin_message_to_customer(update, context, text):
    request_id = context.user_data.get("admin_chat_request")

    if not request_id or not is_admin(update.effective_user.id):
        return False

    request = get_request(request_id)
    if not request:
        context.user_data.pop("admin_chat_request", None)
        await update.message.reply_text("درخواست پیدا نشد.")
        return True

    try:
        await context.bot.send_message(
            request["user_id"],
            "💬 پیام جدید از مدیریت سایت‌یار:\n\n"
            f"{text}\n\n"
            "🌷 می‌توانید پاسخ خود را در همین گفت‌وگو ارسال کنید.",
        )

        save_chat_message(
            request_id,
            ADMIN_ID,
            "admin",
            text,
        )

        await update.message.reply_text("✅ پیام برای مشتری ارسال شد.")

    except Exception:
        logger.exception("ارسال پیام مدیر ناموفق بود.")
        await update.message.reply_text(
            "⚠️ پیام ارسال نشد. ممکن است مشتری ربات را مسدود کرده باشد."
        )

    return True


# ==================================================
# 💬 پاسخ مشتری به مدیر
# ==================================================

async def send_customer_message_to_admin(update, context, text):
    request_id = get_chat_session(update.effective_user.id)

    if not request_id:
        return False

    request = get_request(request_id)

    if not request or request["user_id"] != update.effective_user.id:
        close_chat_session(update.effective_user.id)
        return False

    try:
        await context.bot.send_message(
            ADMIN_ID,
            "💬 پاسخ مشتری:\n\n"
            f"👤 {request['contact'].get('full_name', '')}\n"
            f"🔖 کد پیگیری: {request['tracking_code']}\n\n"
            f"پیام:\n{text}",
        )

        save_chat_message(
            request_id,
            update.effective_user.id,
            "customer",
            text,
        )

        await update.message.reply_text(
            "📨 پیام شما برای مدیریت ارسال شد. سپاس از همراهی شما."
        )

    except Exception:
        logger.exception("ارسال پیام مشتری ناموفق بود.")
        await update.message.reply_text(
            "⚠️ ارسال پیام انجام نشد. لطفاً کمی بعد دوباره تلاش کنید."
        )

    return True


# ==================================================
# 🔎 پیگیری درخواست
# ==================================================

async def track_request(update, context, code):
    code = normalize_digits(code.strip().upper())

    if not re.fullmatch(r"[A-Z0-9]{5}", code):
        await update.message.reply_text(
            "⚠️ کد پیگیری باید دقیقاً پنج حرف یا عدد انگلیسی باشد."
        )
        return

    request = get_request_by_code(code)

    if not request:
        await update.message.reply_text(
            "🔍 درخواستی با این کد پیدا نشد. لطفاً کد را بررسی کنید."
        )
        return

    if request["user_id"] != update.effective_user.id:
        await update.message.reply_text(
            "🔒 این کد متعلق به حساب تلگرام دیگری است."
        )
        return

    statuses = {
        "pending": "⏳ در انتظار بررسی مدیر",
        "approved": "✅ تأیید شده",
        "rejected": "❌ رد شده",
        "needs_edit": "✏️ در انتظار اصلاح اطلاعات شما",
        "cancelled": "🚫 لغو شده",
    }

    message = (
        "🔎 وضعیت درخواست شما\n\n"
        f"🔖 کد پیگیری: {request['tracking_code']}\n"
        f"📌 نوع درخواست: {form_title(request['kind'])}\n"
        f"📍 وضعیت: {statuses.get(request['status'], 'نامشخص')}"
    )

    if request.get("admin_note"):
        message += "\n\n📝 توضیحات مدیر:\n" + request["admin_note"]

    await update.message.reply_text(message)


# ==================================================
# 🔘 مدیریت دکمه‌ها
# ==================================================

async def buttons(update, context):
    query = update.callback_query
    data = query.data or ""

    # دکمه‌های مخصوص مدیر
    if data.startswith("admin:"):
        parts = data.split(":")
        action = parts[1]

        if action == "approve":
            await admin_approve(query, context, int(parts[2]))
            return

        if action == "reject":
            await admin_reject_start(query, context, int(parts[2]))
            return

        if action == "edit":
            await admin_edit_menu(query, context, int(parts[2]))
            return

        if action == "chat":
            await admin_start_chat(query, context, int(parts[2]))
            return

        if action == "back":
            await query.answer()
            await send_request_to_admin(context, int(parts[2]))
            return

    if data.startswith("adminfield:"):
        _, request_id, index = data.split(":")
        await admin_select_edit_field(
            query,
            context,
            int(request_id),
            int(index),
        )
        return

    if data.startswith("customer:edit:"):
        await customer_start_edit(
            query,
            context,
            int(data.split(":")[2]),
        )
        return

    # بررسی عضویت
    if data == "membership:check":
        await query.answer()

        if await check_member(query.from_user.id, context):
            await show_menu(
                query.message.chat_id,
                context,
                query=query,
            )
        else:
            await query.answer(
                "هنوز عضویت شما تأیید نشده است.",
                show_alert=True,
            )
        return

    # سایر دکمه‌ها نیازمند عضویت هستند
    if not await check_member(query.from_user.id, context):
        await query.answer()
        await show_membership(
            query.message.chat_id,
            context,
            query=query,
        )
        return

    if data == "menu:home":
        context.user_data.pop("form", None)
        context.user_data.pop("waiting_for_code", None)
        await query.answer()
        await show_menu(
            query.message.chat_id,
            context,
            query=query,
        )
        return

    if data == "menu:site":
        await begin_form("site", query, context)
        return

    if data == "menu:bot":
        await begin_form("bot", query, context)
        return

    if data == "menu:track":
        context.user_data.pop("form", None)
        context.user_data["waiting_for_code"] = True

        await query.answer()
        await query.edit_message_text(
            "🔎 برای پیگیری درخواست، کد پنج‌کاراکتری خود را ارسال کنید.\n\n"
            "📋 می‌توانید کد را از پیام ثبت درخواست کپی کنید."
        )
        return

    if data == "menu:complete":
        await query.answer()
        await query.edit_message_text(
            "🛠 بخش تکمیل سفارش در به‌روزرسانی‌های بعدی فعال خواهد شد.\n\n"
            "🌷 از همراهی شما سپاسگزاریم.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "🏠 بازگشت به منوی اصلی",
                    callback_data="menu:home",
                )
            ]]),
        )
        return

    if data.startswith("other:show:"):
        await show_other_options(
            query,
            context,
            int(data.split(":")[2]),
        )
        return

    if data.startswith("other:back:"):
        await back_to_options(
            query,
            context,
            int(data.split(":")[2]),
        )
        return

    if data.startswith("other:custom:"):
        index = int(data.split(":")[2])
        flow = context.user_data.get("form")

        if not flow:
            await query.answer("فرم فعالی وجود ندارد.", show_alert=True)
            return

        flow["awaiting"] = "custom_answer"
        flow["other_question"] = index

        await query.answer()
        await query.message.reply_text(
            "✍️ لطفاً توضیح دلخواه خود را برای این بخش بنویسید:"
        )
        return

    if data.startswith("answer:"):
        _, index, option_index, source = data.split(":")
        await save_answer(
            query,
            context,
            int(index),
            int(option_index),
            source,
        )
        return

    if data == "review:edit":
        await show_edit_menu(query, context)
        return

    if data == "review:back":
        await query.answer()
        await show_review(query.message.chat_id, context)
        return

    if data.startswith("edit:"):
        parts = data.split(":")
        if parts[1] == "name":
            await edit_contact(query, context, "name")
        elif parts[1] == "phone":
            await edit_contact(query, context, "phone")
        elif parts[1] == "answer":
            await edit_answer(query, context, int(parts[2]))
        return

    if data == "review:send":
        await submit_request(query, context)
        return

    if data == "form:cancel":
        context.user_data.pop("form", None)
        await query.answer()
        await show_menu(
            query.message.chat_id,
            context,
            query=query,
        )
        return

    await query.answer("این گزینه شناخته نشد.", show_alert=True)


# ==================================================
# 💬 دریافت پیام متنی و هدایت آن
# ==================================================

async def handle_text(update, context):
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()
    if not text:
        return

    # مدیر در حال نوشتن دلیل رد است
    if is_admin(update.effective_user.id):
        handled = await handle_reject_reason(
            update,
            context,
            text,
        )
        if handled:
            return

        # مدیر در حالت گفت‌وگو با مشتری است
        handled = await send_admin_message_to_customer(
            update,
            context,
            text,
        )
        if handled:
            return

    # مشتری در حال پاسخ به مدیر است
    handled = await send_customer_message_to_admin(
        update,
        context,
        text,
    )
    if handled:
        return

    # توضیح دلخواه برای گزینه سایر
    handled = await handle_custom_answer(
        update,
        context,
        text,
    )
    if handled:
        return

    # اطلاعات تماس
    handled = await handle_contact_text(
        update,
        context,
        text,
    )
    if handled:
        return

    # کد پیگیری
    if context.user_data.get("waiting_for_code"):
        context.user_data["waiting_for_code"] = False
        await track_request(update, context, text)
        return

    await update.message.reply_text(
        "🌷 لطفاً از دکمه‌های منوی ربات استفاده کنید.\n"
        "برای مشاهده منوی اصلی /start را ارسال کنید."
    )


# ==================================================
# 🛑 پایان گفت‌وگوی مدیر
# ==================================================

async def endchat(update, context):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("این دستور مخصوص مدیر است.")
        return

    request_id = context.user_data.pop(
        "admin_chat_request",
        None,
    )

    if not request_id:
        await update.message.reply_text(
            "گفت‌وگوی فعالی وجود ندارد."
        )
        return

    request = get_request(request_id)

    if request:
        close_chat_session(request["user_id"])

        try:
            await context.bot.send_message(
                request["user_id"],
                "🌷 گفت‌وگوی فعلی با مدیریت پایان یافت.\n"
                "در صورت نیاز می‌توانید از طریق منوی ربات دوباره پیگیری کنید.",
            )
        except Exception:
            logger.exception("اطلاع پایان گفت‌وگو ناموفق بود.")

    await update.message.reply_text(
        "✅ گفت‌وگو پایان یافت."
    )


# ==================================================
# 🧾 مدیریت خطاها
# ==================================================

async def error_handler(update, context):
    logger.exception(
        "خطای پیش‌بینی‌نشده در ربات",
        exc_info=context.error,
    )


# ==================================================
# 🚀 اجرای ربات
# ==================================================

def main():
    init_db()
    init_chat_sessions()

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CommandHandler("endchat", endchat))

    app.add_handler(
        CallbackQueryHandler(buttons)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text,
        )
    )

    app.add_error_handler(error_handler)

    logger.info("SiteYar bot is starting...")

    app.run_polling()


if __name__ == "__main__":
    main()
