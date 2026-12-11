# -*- coding: utf-8 -*-

import os
import re
import json
import secrets
import sqlite3
import logging
from datetime import datetime

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    CopyTextButton,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from telegram.error import TelegramError


# =========================================================
# ⚙️ تنظیمات اصلی
# =========================================================

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_ID = os.getenv(
    "CHANNEL_ID",
    "@Behindthe90Minutes"
).strip()

CHANNEL_LINK = os.getenv(
    "CHANNEL_LINK",
    "https://t.me/Behindthe90Minutes"
).strip()

SAMPLE_SITE = os.getenv(
    "SAMPLE_SITE",
    "https://behindthe90minutes.github.io/Amiri/"
).strip()

BANK_OWNER = os.getenv(
    "BANK_OWNER",
    "امیرپارسا فتحی"
).strip()

BANK_IBAN = os.getenv(
    "BANK_IBAN",
    "IR590560611827016156451201"
).strip()

DB_PATH = os.getenv("DB_PATH", "siteyar.db").strip()

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger("SiteYar")


# =========================================================
# 💰 قیمت پایه طراحی سایت
# این قیمت‌ها فقط برای مدیر نمایش داده می‌شوند.
# =========================================================

SITE_BASE_PRICES = {
    "👤 شخصی و معرفی": 5_000_000,
    "🏢 شرکتی": 8_000_000,
    "🎨 نمونه‌کار": 7_000_000,
    "🎓 آموزشی": 12_000_000,
    "🛍️ فروشگاهی": 18_000_000,
    "⚙️ اختصاصی و پیشرفته": 25_000_000,
    "📰 خبری و مجله‌ای": 7_000_000,
    "🧰 خدماتی": 7_000_000,
    "✨ سایر موارد": 7_000_000,
}


# =========================================================
# 🗃️ دیتابیس
# نام جدول requests برای سازگاری بیشتر با ساختار قبلی حفظ شده.
# =========================================================

def db_connect():
    conn = sqlite3.connect(
        DB_PATH,
        timeout=30
    )
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db_connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT,
                full_name TEXT,
                phone TEXT,
                service TEXT NOT NULL,
                answers TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending_admin',
                edit_reason TEXT,
                quote_amount INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()


def decode_order(row):
    if not row:
        return None

    result = dict(row)

    try:
        result["answers"] = json.loads(result.get("answers") or "{}")
    except (TypeError, json.JSONDecodeError):
        result["answers"] = {}

    return result


def create_order(
    user_id,
    username,
    full_name,
    phone,
    service,
    answers,
):
    alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"

    with db_connect() as conn:
        for _ in range(30):
            code = "".join(
                secrets.choice(alphabet)
                for _ in range(5)
            )

            exists = conn.execute(
                "SELECT id FROM requests WHERE code = ?",
                (code,)
            ).fetchone()

            if not exists:
                break
        else:
            raise RuntimeError("Could not generate unique order code")

        cursor = conn.execute("""
            INSERT INTO requests (
                code,
                user_id,
                username,
                full_name,
                phone,
                service,
                answers,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code,
            user_id,
            username,
            full_name,
            phone,
            service,
            json.dumps(answers, ensure_ascii=False),
            "pending_admin",
        ))

        conn.commit()

        return cursor.lastrowid, code


def get_order(order_id):
    with db_connect() as conn:
        row = conn.execute(
            "SELECT * FROM requests WHERE id = ?",
            (order_id,)
        ).fetchone()

    return decode_order(row)


def get_order_by_code(code, user_id=None):
    with db_connect() as conn:
        if user_id is None:
            row = conn.execute(
                "SELECT * FROM requests WHERE code = ?",
                (code,)
            ).fetchone()
        else:
            row = conn.execute("""
                SELECT * FROM requests
                WHERE code = ? AND user_id = ?
            """, (
                code,
                user_id,
            )).fetchone()

    return decode_order(row)


def get_user_orders(user_id, limit=10):
    with db_connect() as conn:
        rows = conn.execute("""
            SELECT * FROM requests
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (
            user_id,
            limit,
        )).fetchall()

    return [decode_order(row) for row in rows]


def update_order(order_id, **fields):
    allowed_fields = {
        "full_name",
        "phone",
        "answers",
        "status",
        "edit_reason",
        "quote_amount",
        "username",
    }

    updates = {}

    for key, value in fields.items():
        if key not in allowed_fields:
            raise ValueError(f"Invalid order field: {key}")

        if key == "answers":
            value = json.dumps(
                value,
                ensure_ascii=False
            )

        updates[key] = value

    if not updates:
        return

    updates["updated_at"] = datetime.now().isoformat(
        timespec="seconds"
    )

    columns = ", ".join(
        f"{key} = ?" for key in updates
    )

    values = list(updates.values())
    values.append(order_id)

    with db_connect() as conn:
        conn.execute(
            f"UPDATE requests SET {columns} WHERE id = ?",
            values
        )
        conn.commit()


# =========================================================
# 🏷️ وضعیت سفارش‌ها
# =========================================================

STATUS_LABELS = {
    "pending_admin": "⏳ در انتظار بررسی مدیر",
    "needs_edit": "📝 نیازمند اصلاح اطلاعات",
    "quoted": "💰 منتظر پاسخ به مبلغ پیشنهادی",
    "quote_accepted": "🏦 منتظر ارسال رسید پرداخت",
    "receipt_sent": "🧾 رسید ارسال شده و منتظر تأیید",
    "paid": "✅ پرداخت تأیید شده",
    "payment_rejected": "⚠️ رسید پرداخت تأیید نشد",
    "declined": "❌ پیشنهاد قیمت رد شده",
    "cancelled": "🚫 سفارش لغو شده",
}


def status_label(status):
    return STATUS_LABELS.get(
        status,
        "❔ وضعیت نامشخص"
    )


def money(amount):
    return f"{int(amount):,} تومان"


def is_admin(user_id):
    return bool(ADMIN_ID) and user_id == ADMIN_ID


def get_questions(service):
    if service == "site":
        return SITE_QUESTIONS

    return BOT_QUESTIONS


# =========================================================
# 🧾 بانک سؤال‌های طراحی سایت
# =========================================================

SITE_QUESTIONS = [
    {
        "text": "🌐 چه نوع سایتی نیاز دارید؟",
        "options": [
            "👤 شخصی و معرفی",
            "🏢 شرکتی",
            "🎨 نمونه‌کار",
            "🎓 آموزشی",
            "🛍️ فروشگاهی",
            "⚙️ اختصاصی و پیشرفته",
            "📰 خبری و مجله‌ای",
            "🧰 خدماتی",
            "✨ سایر موارد",
        ],
    },
    {
        "text": "🎯 هدف اصلی شما از ساخت سایت چیست؟",
        "options": [
            "📢 معرفی شخص یا مجموعه",
            "🛒 فروش محصولات",
            "📚 آموزش و انتشار محتوا",
            "🧾 معرفی خدمات",
            "🖼️ نمایش نمونه‌کارها",
            "🌟 ترکیبی از چند مورد",
        ],
    },
    {
        "text": "📄 چه صفحاتی برای سایت نیاز دارید؟",
        "options": [
            "🏠 صفحه اصلی و درباره ما",
            "📞 تماس با ما و خدمات",
            "🛍️ محصولات و دسته‌بندی‌ها",
            "📰 مقالات و اخبار",
            "📚 صفحات آموزشی",
            "✨ هنوز مطمئن نیستم",
        ],
    },
    {
        "text": "🧩 چه امکاناتی برای سایت می‌خواهید؟",
        "options": [
            "📩 فرم تماس",
            "👤 پنل کاربری",
            "🛒 سبد خرید و فروش آنلاین",
            "💳 پرداخت آنلاین",
            "🔎 جست‌وجو و فیلتر",
            "📅 رزرو یا نوبت‌دهی",
            "⚙️ امکانات اختصاصی",
        ],
    },
    {
        "text": "🎨 چه سبکی برای ظاهر سایت می‌پسندید؟",
        "options": [
            "✨ ساده و مینیمال",
            "💎 مدرن و حرفه‌ای",
            "🎨 رنگارنگ و خلاقانه",
            "🏢 رسمی و شرکتی",
            "🌙 تیره و مدرن",
            "🤝 انتخاب با پیشنهاد طراح",
        ],
    },
    {
        "text": "📝 محتوای سایت را در اختیار دارید؟",
        "options": [
            "✅ بله، متن و تصاویر آماده است",
            "📸 تصاویر آماده است",
            "✍️ فقط متن آماده است",
            "🧑‍💻 نیاز به راهنمایی دارم",
            "🆕 هنوز آماده نکرده‌ام",
        ],
    },
    {
        "text": "🌍 دامنه و هاست دارید؟",
        "options": [
            "✅ هر دو را دارم",
            "🌐 فقط دامنه دارم",
            "💾 فقط هاست دارم",
            "🆕 هیچ‌کدام را ندارم",
            "🤔 نمی‌دانم",
        ],
    },
    {
        "text": "⏰ چه زمانی برای تحویل مدنظر دارید؟",
        "options": [
            "⚡ در اولین فرصت ممکن",
            "📅 تا یک هفته",
            "🗓️ تا دو هفته",
            "📆 زمان مشخصی ندارم",
            "🤝 با پیشنهاد طراح",
        ],
    },
]


# =========================================================
# 🤖 بانک سؤال‌های ساخت ربات
# =========================================================

BOT_QUESTIONS = [
    {
        "text": "🤖 ربات را برای چه کاری می‌خواهید؟",
        "options": [
            "🛍️ فروش و ثبت سفارش",
            "📚 آموزش و محتوای آموزشی",
            "💬 پشتیبانی کاربران",
            "📢 اطلاع‌رسانی و ارسال پیام",
            "🧾 مدیریت درخواست‌ها",
            "⚙️ کاربرد اختصاصی",
        ],
    },
    {
        "text": "📱 ربات در چه بستری ساخته شود؟",
        "options": [
            "✈️ تلگرام",
            "💬 دیسکورد",
            "🌐 وب‌سایت",
            "🤝 چند بستر مختلف",
            "🤔 نیاز به مشاوره دارم",
        ],
    },
    {
        "text": "🧩 چه امکاناتی نیاز دارید؟",
        "options": [
            "📝 فرم و دریافت اطلاعات",
            "👤 پنل مدیریت کاربران",
            "💳 پرداخت و ثبت تراکنش",
            "📦 ثبت و پیگیری سفارش",
            "📨 ارسال پیام خودکار",
            "🗄️ ذخیره اطلاعات در دیتابیس",
            "⚙️ امکانات اختصاصی",
        ],
    },
    {
        "text": "👥 چه کسانی از ربات استفاده می‌کنند؟",
        "options": [
            "👤 کاربران عمومی",
            "🏢 اعضای یک مجموعه",
            "🎓 دانش‌آموزان یا دانشجویان",
            "🛒 مشتریان فروشگاه",
            "🔒 فقط افراد مشخص‌شده",
        ],
    },
    {
        "text": "🔗 آیا ربات باید به سرویس دیگری متصل شود؟",
        "options": [
            "🌐 اتصال به وب‌سایت",
            "🗄️ اتصال به دیتابیس",
            "💳 اتصال به درگاه پرداخت",
            "📊 اتصال به پنل یا API",
            "❌ خیر",
            "🤔 هنوز مشخص نیست",
        ],
    },
    {
        "text": "🛠️ آیا پنل مدیریت نیاز دارید؟",
        "options": [
            "✅ بله، پنل کامل",
            "📋 فقط دستورات مدیریتی",
            "❌ نیازی ندارم",
            "🤝 پیشنهاد شما را می‌خواهم",
        ],
    },
    {
        "text": "⏰ چه زمانی برای آماده شدن ربات مدنظر دارید؟",
        "options": [
            "⚡ در اولین فرصت ممکن",
            "📅 تا یک هفته",
            "🗓️ تا دو هفته",
            "📆 زمان مشخصی ندارم",
        ],
    },
]


# =========================================================
# 🧭 منوی اصلی
# =========================================================

def main_menu():
    keyboard = [
        [
            InlineKeyboardButton(
                "🌐 طراحی سایت",
                callback_data="menu:site"
            ),
            InlineKeyboardButton(
                "🤖 ساخت ربات",
                callback_data="menu:bot"
            ),
        ],
        [
            InlineKeyboardButton(
                "📦 مشاهده سفارش‌های من",
                callback_data="menu:myorders"
            ),
        ],
        [
            InlineKeyboardButton(
                "💬 پشتیبانی",
                callback_data="menu:support"
            ),
        ],
    ]

    return InlineKeyboardMarkup(keyboard)


async def show_main_menu(chat_id, context, text=None):
    if text is None:
        text = (
            "🌟 به سایت‌یار خوش آمدید!\n\n"
            "🛠️ از منوی زیر خدمات موردنظرتان را انتخاب کنید."
        )

    await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=main_menu()
    )


# =========================================================
# 🔐 عضویت اجباری در کانال
# =========================================================

async def is_member(context, user_id):
    if is_admin(user_id):
        return True

    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_ID,
            user_id=user_id
        )

        return member.status in (
            "creator",
            "administrator",
            "member",
        )

    except TelegramError:
        logger.exception("Membership check failed")
        return False


async def ask_to_join(chat_id, context):
    keyboard = [
        [
            InlineKeyboardButton(
                "📢 عضویت در کانال",
                url=CHANNEL_LINK
            )
        ],
        [
            InlineKeyboardButton(
                "✅ بررسی عضویت",
                callback_data="check_join"
            )
        ],
    ]

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "🔒 برای استفاده از امکانات سایت‌یار، "
            "ابتدا در کانال ما عضو شوید.\n\n"
            "📢 پس از عضویت، دکمه بررسی عضویت را بزنید."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def require_membership(update, context):
    user = update.effective_user

    if not user:
        return False

    if await is_member(context, user.id):
        return True

    message = update.effective_message

    if message:
        await ask_to_join(
            message.chat_id,
            context
        )

    return False


# =========================================================
# 🚀 دستور شروع
# =========================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if not await require_membership(update, context):
        return

    context.user_data.clear()

    await show_main_menu(
        user.id,
        context,
        (
            f"سلام {user.first_name} عزیز! 👋\n\n"
            "🌟 به ربات سایت‌یار خوش آمدی.\n"
            "🛠️ برای شروع یکی از گزینه‌های زیر را انتخاب کن."
        )
    )


# =========================================================
# 🆕 ثبت سفارش جدید
# =========================================================

async def neworder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_membership(update, context):
        return

    keyboard = [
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
    ]

    await update.effective_message.reply_text(
        "🆕 چه خدمتی می‌خواهید سفارش دهید؟",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def begin_form(
    chat_id,
    user,
    context,
    service
):
    context.user_data.clear()

    context.user_data["form"] = {
        "service": service,
        "name": "",
        "phone": "",
        "answers": {},
        "index": 0,
        "step": "name",
    }

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "📝 فرم ثبت سفارش شروع شد.\n\n"
            "👤 لطفاً نام و نام خانوادگی خود را وارد کنید:"
        ),
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "🚫 لغو سفارش",
                    callback_data="form:cancel"
                )
            ]
        ])
    )


# =========================================================
# 📋 نمایش سؤال‌های فرم
# =========================================================

async def show_question(chat_id, context):
    form = context.user_data.get("form")

    if not form:
        return

    questions = get_questions(form["service"])
    index = form["index"]

    if index >= len(questions):
        await ask_details(chat_id, context)
        return

    question = questions[index]

    keyboard = []

    for option_index, option in enumerate(question["options"]):
        keyboard.append([
            InlineKeyboardButton(
                option,
                callback_data=f"ans:{index}:{option_index}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "🚫 لغو سفارش",
            callback_data="form:cancel"
        )
    ])

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            f"📝 سؤال {index + 1} از {len(questions)}\n\n"
            f"{question['text']}"
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =========================================================
# 📝 توضیحات تکمیلی
# هر دو انتخاب در نهایت نیازمند یک توضیح واقعی هستند.
# =========================================================

async def ask_details(chat_id, context):
    form = context.user_data.get("form")

    if not form:
        return

    form["step"] = "detail_choice"

    keyboard = [
        [
            InlineKeyboardButton(
                "✍️ حرفی دارم",
                callback_data="detail:yes"
            )
        ],
        [
            InlineKeyboardButton(
                "✅ حرفی ندارم",
                callback_data="detail:no"
            )
        ],
    ]

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "📝 آیا توضیحات تکمیلی درباره سفارش خود دارید؟\n\n"
            "🔎 برای ثبت نهایی سفارش، در هر دو حالت لازم است "
            "یک توضیح واقعی و مرتبط بنویسید."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def ask_detail_text(chat_id, context):
    form = context.user_data.get("form")

    if not form:
        return

    form["step"] = "detail"

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "✍️ لطفاً حداقل یک توضیح واقعی درباره سفارش خود بنویسید.\n\n"
            "💡 مثلاً امکانات، جزئیات، سلیقه یا نیازهای خاص خود را توضیح دهید.\n\n"
            "⚠️ نوشتن عباراتی مثل «ندارم» یا ارسال پیام خالی قابل قبول نیست."
        )
    )


# =========================================================
# 🔍 پیش‌نمایش سفارش
# =========================================================

def build_form_summary(form):
    service_title = (
        "🌐 طراحی سایت"
        if form["service"] == "site"
        else "🤖 ساخت ربات"
    )

    lines = [
        "📋 پیش‌نمایش سفارش",
        "",
        f"🛠️ خدمت: {service_title}",
        f"👤 نام: {form['name']}",
        f"📱 تلفن: {form['phone']}",
        "",
        "📝 پاسخ‌ها:",
    ]

    for question in get_questions(form["service"]):
        answer = form["answers"].get(
            question["text"],
            "❔ بدون پاسخ"
        )

        lines.append(f"\n{question['text']}")
        lines.append(f"➡️ {answer}")

    lines.append("\n📝 توضیحات تکمیلی:")
    lines.append(
        form["answers"].get(
            "📝 توضیحات تکمیلی",
            "❔ بدون پاسخ"
        )
    )

    return "\n".join(lines)


async def show_review(chat_id, context):
    form = context.user_data.get("form")

    if not form:
        return

    form["step"] = "review"

    keyboard = [
        [
            InlineKeyboardButton(
                "✅ تأیید و ثبت سفارش",
                callback_data="form:submit"
            )
        ],
        [
            InlineKeyboardButton(
                "🚫 لغو سفارش",
                callback_data="form:cancel"
            )
        ],
    ]

    await context.bot.send_message(
        chat_id=chat_id,
        text=build_form_summary(form),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =========================================================
# 📦 ثبت نهایی سفارش
# =========================================================

async def submit_form(update, context):
    query = update.callback_query
    user = query.from_user

    form = context.user_data.get("form")

    if not form or form.get("step") != "review":
        await query.answer(
            "⚠️ فرم فعالی پیدا نشد.",
            show_alert=True
        )
        return

    if not form.get("name") or not form.get("phone"):
        await query.answer(
            "⚠️ اطلاعات تماس کامل نیست.",
            show_alert=True
        )
        return

    if not form["answers"].get("📝 توضیحات تکمیلی"):
        await query.answer(
            "⚠️ توضیحات تکمیلی الزامی است.",
            show_alert=True
        )
        return

    try:
        order_id, code = create_order(
            user_id=user.id,
            username=user.username,
            full_name=form["name"],
            phone=form["phone"],
            service=form["service"],
            answers=form["answers"],
        )

        await send_admin_order(
            context,
            order_id
        )

        await query.answer("✅ سفارش ثبت شد.")

        await query.message.reply_text(
            "🎉 سفارش شما با موفقیت ثبت شد!\n\n"
            f"🔐 کد پیگیری شما: {code}\n\n"
            "📦 برای مشاهده سفارش‌ها از دکمه «مشاهده سفارش‌های من» "
            "در منوی اصلی استفاده کنید.\n\n"
            "⏳ سفارش شما برای بررسی به مدیر ارسال شد.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "📋 منوی اصلی",
                        callback_data="menu:home"
                    )
                ]
            ])
        )

        context.user_data.pop("form", None)

    except Exception:
        logger.exception("Order submission failed")

        await query.answer(
            "❌ ثبت سفارش با خطا مواجه شد.",
            show_alert=True
        )


# =========================================================
# 🚫 لغو عملیات جاری
# =========================================================

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await update.effective_message.reply_text(
        "🚫 عملیات جاری لغو شد."
    )

    if await require_membership(update, context):
        await show_main_menu(
            update.effective_user.id,
            context
        )


# =========================================================
# 🔎 پیگیری سفارش با دستور /track
# دکمه پیگیری در منوی اصلی وجود ندارد.
# =========================================================

async def track(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_membership(update, context):
        return

    context.user_data["tracking_wait"] = True

    await update.effective_message.reply_text(
        "🔎 لطفاً کد پیگیری ۵ کاراکتری سفارش خود را ارسال کنید:"
    )


# =========================================================
# 💬 پشتیبانی
# =========================================================

async def support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_membership(update, context):
        return

    context.user_data["support_wait"] = True

    await update.effective_message.reply_text(
        "💬 لطفاً پیام خود را برای پشتیبانی ارسال کنید.\n\n"
        "📨 پیام شما برای مدیر ارسال خواهد شد."
    )


# =========================================================
# 📚 راهنمای ربات
# =========================================================

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📚 راهنمای استفاده از سایت‌یار\n\n"
        "🌐 /neworder — ثبت سفارش طراحی سایت یا ساخت ربات\n"
        "🔎 /track — پیگیری سفارش با کد ۵ کاراکتری\n"
        "💬 /support — ارسال پیام به پشتیبانی\n"
        "🚫 /cancel — لغو عملیات جاری\n"
        "📦 مشاهده سفارش‌های من — از دکمه منوی اصلی\n\n"
        "📝 پس از ثبت سفارش، درخواست شما بررسی می‌شود.\n"
        "💰 در صورت تأیید، مبلغ پیشنهادی برای شما ارسال خواهد شد.\n"
        "🏦 پس از پذیرش مبلغ، می‌توانید رسید پرداخت را ارسال کنید."
    )

    await update.effective_message.reply_text(text)# =========================================================
# 💰 محاسبه قیمت پایه سایت
# =========================================================

def site_base_for_order(order):
    answers = order.get("answers", {})

    site_type = answers.get(
        SITE_QUESTIONS[0]["text"],
        ""
    )

    return SITE_BASE_PRICES.get(site_type, 7_000_000)


# =========================================================
# 👨‍💼 ارسال سفارش برای مدیر
# =========================================================

def admin_order_text(order):
    service_title = (
        "🌐 طراحی سایت"
        if order["service"] == "site"
        else "🤖 ساخت ربات"
    )

    username = (
        f"@{order['username']}"
        if order.get("username")
        else "❔ ثبت نشده"
    )

    lines = [
        "📥 سفارش جدید سایت‌یار",
        "",
        f"🆔 شناسه سفارش: {order['id']}",
        f"🔐 کد پیگیری: {order['code']}",
        f"👤 نام مشتری: {order['full_name']}",
        f"📱 تلفن: {order['phone']}",
        f"🆔 آیدی عددی: {order['user_id']}",
        f"🔗 نام کاربری: {username}",
        f"🛠️ نوع سفارش: {service_title}",
        "",
        "📝 پاسخ‌های مشتری:",
    ]

    for question, answer in order.get("answers", {}).items():
        lines.append(f"\n{question}")
        lines.append(f"➡️ {answer}")

    if order["service"] == "site":
        base = site_base_for_order(order)
        lines.extend([
            "",
            f"💰 قیمت پایه مخصوص مدیر: {money(base)}",
            "📌 قیمت‌های پیشنهادی قابل انتخاب:",
            f"1️⃣ {money(base)}",
            f"2️⃣ {money(base + 500_000)}",
            f"3️⃣ {money(base + 1_000_000)}",
        ])
    else:
        lines.extend([
            "",
            "💰 قیمت ساخت ربات باید توسط مدیر تعیین شود.",
        ])

    return "\n".join(lines)


async def send_admin_order(context, order_id):
    order = get_order(order_id)

    if not order:
        return

    keyboard = [
        [
            InlineKeyboardButton(
                "✅ تأیید سفارش",
                callback_data=f"admin:approve:{order_id}"
            )
        ],
        [
            InlineKeyboardButton(
                "📝 درخواست اصلاح",
                callback_data=f"admin:edit:{order_id}"
            ),
            InlineKeyboardButton(
                "🚫 لغو سفارش",
                callback_data=f"admin:cancel:{order_id}"
            ),
        ],
    ]

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=admin_order_text(order),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =========================================================
# 📦 مشاهده سفارش‌های من
# این قابلیت فقط از منوی اصلی قابل استفاده است.
# =========================================================

async def show_my_orders(chat_id, user_id, context):
    orders = get_user_orders(user_id)

    if not orders:
        await context.bot.send_message(
            chat_id=chat_id,
            text=(
                "📦 هنوز هیچ سفارشی ثبت نکرده‌اید.\n\n"
                "🌐 برای ثبت سفارش از منوی اصلی استفاده کنید."
            ),
            reply_markup=main_menu()
        )
        return

    lines = [
        "📦 فهرست سفارش‌های شما",
        "",
    ]

    keyboard = []

    for order in orders:
        service_title = (
            "🌐 طراحی سایت"
            if order["service"] == "site"
            else "🤖 ساخت ربات"
        )

        lines.extend([
            f"🔐 کد سفارش: {order['code']}",
            f"🛠️ نوع: {service_title}",
            f"📌 وضعیت: {status_label(order['status'])}",
            "",
        ])

        keyboard.append([
            InlineKeyboardButton(
                f"🔎 جزئیات سفارش {order['code']}",
                callback_data=f"myorder:{order['id']}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "🏠 منوی اصلی",
            callback_data="menu:home"
        )
    ])

    await context.bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_order_details(query, order):
    service_title = (
        "🌐 طراحی سایت"
        if order["service"] == "site"
        else "🤖 ساخت ربات"
    )

    lines = [
        "📦 جزئیات سفارش",
        "",
        f"🔐 کد پیگیری: {order['code']}",
        f"🛠️ نوع سفارش: {service_title}",
        f"👤 نام: {order['full_name']}",
        f"📱 تلفن: {order['phone']}",
        f"📌 وضعیت: {status_label(order['status'])}",
        "",
        "📝 پاسخ‌ها:",
    ]

    for question, answer in order["answers"].items():
        lines.append(f"\n{question}")
        lines.append(f"➡️ {answer}")

    if order.get("quote_amount"):
        lines.extend([
            "",
            f"💰 مبلغ پیشنهادی: {money(order['quote_amount'])}",
        ])

    if order.get("edit_reason"):
        lines.extend([
            "",
            f"📝 توضیح اصلاح مدیر: {order['edit_reason']}",
        ])

    await query.message.reply_text(
        "\n".join(lines)
    )


# =========================================================
# 💳 ارسال مبلغ پیشنهادی به مشتری
# =========================================================

async def send_quote_to_customer(context, order_id, amount):
    order = get_order(order_id)

    if not order:
        return

    update_order(
        order_id,
        quote_amount=amount,
        status="quoted"
    )

    keyboard = [
        [
            InlineKeyboardButton(
                "✅ پذیرش مبلغ و ادامه پرداخت",
                callback_data=f"quote:accept:{order_id}"
            )
        ],
        [
            InlineKeyboardButton(
                "❌ رد پیشنهاد",
                callback_data=f"quote:decline:{order_id}"
            )
        ],
    ]

    await context.bot.send_message(
        chat_id=order["user_id"],
        text=(
            "💰 پیشنهاد قیمت سفارش شما آماده است.\n\n"
            f"🔐 کد سفارش: {order['code']}\n"
            f"💵 مبلغ پیشنهادی: {money(amount)}\n\n"
            "📌 در صورت موافقت، گزینه پذیرش مبلغ را انتخاب کنید."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =========================================================
# 🏦 اطلاعات پرداخت
# شماره شبا فقط در دکمه کپی قرار می‌گیرد و در متن دیده نمی‌شود.
# =========================================================

async def send_payment_info(chat_id, context, order):
    if not order.get("quote_amount"):
        await context.bot.send_message(
            chat_id=chat_id,
            text="⚠️ مبلغ سفارش هنوز مشخص نشده است."
        )
        return

    keyboard = [
        [
            InlineKeyboardButton(
                "📋 کپی مبلغ",
                copy_text=CopyTextButton(
                    text=str(order["quote_amount"])
                )
            )
        ],
        [
            InlineKeyboardButton(
                "🏦 کپی شماره شبا",
                copy_text=CopyTextButton(
                    text=BANK_IBAN
                )
            )
        ],
    ]

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "🏦 اطلاعات پرداخت سفارش شما\n\n"
            f"👤 صاحب حساب: {BANK_OWNER}\n"
            f"💰 مبلغ قابل پرداخت: {money(order['quote_amount'])}\n\n"
            "📋 برای کپی مبلغ و شماره شبا، دکمه‌های زیر را بزنید.\n\n"
            "🧾 پس از پرداخت، تصویر یا فایل رسید را همین‌جا ارسال کنید."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =========================================================
# 📝 منوی اصلاح سفارش توسط مشتری
# =========================================================

def get_owned_order(order_id, user_id):
    order = get_order(order_id)

    if not order:
        return None

    if order["user_id"] != user_id:
        return None

    return order


async def show_customer_edit_menu(chat_id, context, order):
    keyboard = [
        [
            InlineKeyboardButton(
                "👤 اصلاح نام",
                callback_data=f"cedit:{order['id']}:name"
            ),
            InlineKeyboardButton(
                "📱 اصلاح تلفن",
                callback_data=f"cedit:{order['id']}:phone"
            ),
        ],
        [
            InlineKeyboardButton(
                "📝 اصلاح توضیحات تکمیلی",
                callback_data=f"cedit:{order['id']}:details"
            )
        ],
    ]

    questions = get_questions(order["service"])

    for index, question in enumerate(questions):
        keyboard.append([
            InlineKeyboardButton(
                f"✏️ اصلاح سؤال {index + 1}",
                callback_data=f"cedit:{order['id']}:q:{index}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "✅ پایان اصلاح و ارسال برای مدیر",
            callback_data=f"cedit:{order['id']}:done"
        )
    ])

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "📝 بخش اصلاح سفارش\n\n"
            f"🔐 کد سفارش: {order['code']}\n\n"
            f"📌 توضیح مدیر: {order.get('edit_reason') or 'اصلاح اطلاعات'}\n\n"
            "✏️ بخشی را که می‌خواهید تغییر دهید انتخاب کنید.\n"
            "✅ پس از پایان تغییرات، دکمه نهایی را بزنید."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =========================================================
# 🧾 دریافت رسید پرداخت
# =========================================================

async def receive_receipt(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    message = update.effective_message
    user = update.effective_user

    if not user:
        return

    order = None

    orders = get_user_orders(user.id, limit=20)

    for item in orders:
        if item["status"] == "quote_accepted":
            order = item
            break

    if not order:
        await message.reply_text(
            "⚠️ سفارش فعالی که منتظر رسید پرداخت باشد پیدا نشد."
        )
        return

    keyboard = [
        [
            InlineKeyboardButton(
                "✅ تأیید رسید",
                callback_data=f"admin:receipt_ok:{order['id']}"
            )
        ],
        [
            InlineKeyboardButton(
                "❌ رد رسید",
                callback_data=f"admin:receipt_no:{order['id']}"
            )
        ],
    ]

    caption = (
        "🧾 رسید پرداخت جدید\n\n"
        f"🔐 کد سفارش: {order['code']}\n"
        f"👤 نام مشتری: {order['full_name']}\n"
        f"🆔 آیدی کاربر: {order['user_id']}\n"
        f"💰 مبلغ سفارش: {money(order['quote_amount'])}"
    )

    try:
        await context.bot.copy_message(
            chat_id=ADMIN_ID,
            from_chat_id=message.chat_id,
            message_id=message.message_id,
            caption=caption,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

        update_order(
            order["id"],
            status="receipt_sent"
        )

        await message.reply_text(
            "✅ رسید شما برای مدیر ارسال شد.\n\n"
            "⏳ پس از بررسی، نتیجه برایتان ارسال می‌شود."
        )

    except TelegramError:
        logger.exception("Receipt forwarding failed")

        await message.reply_text(
            "❌ ارسال رسید با مشکل مواجه شد. لطفاً دوباره تلاش کنید."
        )


# =========================================================
# 💬 پاسخ مدیر به پیام پشتیبانی
# دستور: /reply USER_ID متن پیام
# =========================================================

async def reply_command(update, context):
    if not is_admin(update.effective_user.id):
        await update.effective_message.reply_text(
            "⛔️ شما اجازه استفاده از این دستور را ندارید."
        )
        return

    if len(context.args) < 2:
        await update.effective_message.reply_text(
            "📌 قالب دستور:\n"
            "/reply USER_ID متن پیام"
        )
        return

    try:
        user_id = int(context.args[0])
    except ValueError:
        await update.effective_message.reply_text(
            "⚠️ شناسه کاربر معتبر نیست."
        )
        return

    text = " ".join(context.args[1:]).strip()

    if not text:
        await update.effective_message.reply_text(
            "⚠️ متن پاسخ خالی است."
        )
        return

    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=f"💬 پاسخ پشتیبانی:\n\n{text}"
        )

        await update.effective_message.reply_text(
            "✅ پاسخ با موفقیت ارسال شد."
        )

    except TelegramError:
        logger.exception("Support reply failed")

        await update.effective_message.reply_text(
            "❌ ارسال پاسخ انجام نشد."
        )


# =========================================================
# 🔢 تبدیل مبلغ واردشده توسط مدیر
# =========================================================

def parse_amount(text):
    text = str(text).strip()

    digit_map = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
        "01234567890123456789"
    )

    text = text.translate(digit_map)

    text = text.replace(",", "")
    text = text.replace("٬", "")
    text = text.replace("تومان", "")
    text = text.replace("ریال", "")
    text = text.replace(" ", "")

    if not text.isdigit():
        return None

    amount = int(text)

    if amount <= 0:
        return None

    return amount


# =========================================================
# ✍️ مدیریت پیام‌های متنی
# =========================================================

async def handle_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    message = update.effective_message
    user = update.effective_user
    text = message.text.strip()

    if not user:
        return

    # -----------------------------------------------------
    # 👨‍💼 دریافت ورودی مدیر
    # -----------------------------------------------------

    admin_wait = context.user_data.get("admin_wait")

    if is_admin(user.id) and admin_wait:
        order_id = admin_wait["order_id"]
        wait_type = admin_wait["type"]

        if wait_type == "bot_price":
            amount = parse_amount(text)

            if amount is None:
                await message.reply_text(
                    "⚠️ مبلغ معتبر نیست. لطفاً فقط عدد مثبت وارد کنید."
                )
                return

            order = get_order(order_id)

            if not order:
                context.user_data.pop("admin_wait", None)

                await message.reply_text(
                    "❌ سفارش پیدا نشد."
                )
                return

            if order["service"] != "bot":
                await message.reply_text(
                    "⚠️ این سفارش مربوط به ساخت ربات نیست."
                )
                return

            context.user_data.pop("admin_wait", None)

            await send_quote_to_customer(
                context,
                order_id,
                amount
            )

            await message.reply_text(
                "✅ مبلغ پیشنهادی برای مشتری ارسال شد."
            )
            return

        if wait_type == "edit_reason":
            if len(text) < 5:
                await message.reply_text(
                    "⚠️ لطفاً دلیل اصلاح را واضح‌تر بنویسید."
                )
                return

            order = get_order(order_id)

            context.user_data.pop("admin_wait", None)

            if not order:
                await message.reply_text(
                    "❌ سفارش پیدا نشد."
                )
                return

            update_order(
                order_id,
                status="needs_edit",
                edit_reason=text
            )

            keyboard = [
                [
                    InlineKeyboardButton(
                        "📝 ویرایش سفارش",
                        callback_data=f"customer:edit:{order_id}"
                    )
                ]
            ]

            await context.bot.send_message(
                chat_id=order["user_id"],
                text=(
                    "📝 مدیر درخواست اصلاح سفارش شما را ثبت کرده است.\n\n"
                    f"📌 دلیل اصلاح:\n{text}\n\n"
                    "✏️ برای اصلاح اطلاعات، دکمه زیر را انتخاب کنید."
                ),
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

            await message.reply_text(
                "✅ درخواست اصلاح برای مشتری ارسال شد."
            )
            return

    # -----------------------------------------------------
    # 📝 دریافت اطلاعات اصلاح سفارش توسط مشتری
    # -----------------------------------------------------

    edit_wait = context.user_data.get("customer_edit_wait")

    if edit_wait:
        order_id = edit_wait["order_id"]
        field = edit_wait["field"]

        order = get_owned_order(
            order_id,
            user.id
        )

        if not order:
            context.user_data.pop("customer_edit_wait", None)

            await message.reply_text(
                "❌ سفارش معتبر نیست."
            )
            return

        if field == "name":
            if len(text) < 3:
                await message.reply_text(
                    "⚠️ نام واردشده کوتاه است. دوباره وارد کنید."
                )
                return

            update_order(
                order_id,
                full_name=text
            )

        elif field == "phone":
            digits = re.sub(r"\D", "", text)

            if not 8 <= len(digits) <= 15:
                await message.reply_text(
                    "⚠️ شماره تلفن معتبر نیست. دوباره وارد کنید."
                )
                return

            update_order(
                order_id,
                phone=text
            )

        elif field == "details":
            if len(text) < 10:
                await message.reply_text(
                    "⚠️ توضیحات باید حداقل ۱۰ نویسه و مرتبط با سفارش باشد."
                )
                return

            answers = order["answers"]
            answers["📝 توضیحات تکمیلی"] = text

            update_order(
                order_id,
                answers=answers
            )

        context.user_data.pop("customer_edit_wait", None)

        updated_order = get_order(order_id)

        await message.reply_text(
            "✅ تغییر شما ذخیره شد."
        )

        await show_customer_edit_menu(
            user.id,
            context,
            updated_order
        )
        return

    # -----------------------------------------------------
    # 📝 فرم ثبت سفارش
    # -----------------------------------------------------

    form = context.user_data.get("form")

    if form:
        step = form.get("step")

        if step == "name":
            if len(text) < 3:
                await message.reply_text(
                    "⚠️ لطفاً نام و نام خانوادگی معتبر وارد کنید."
                )
                return

            form["name"] = text
            form["step"] = "phone"

            await message.reply_text(
                "📱 لطفاً شماره تلفن همراه خود را وارد کنید:"
            )
            return

        if step == "phone":
            digits = re.sub(r"\D", "", text)

            if not 8 <= len(digits) <= 15:
                await message.reply_text(
                    "⚠️ شماره تلفن معتبر نیست. لطفاً دوباره وارد کنید."
                )
                return

            form["phone"] = text
            form["step"] = "question"
            form["index"] = 0

            await show_question(
                user.id,
                context
            )
            return

        if step == "detail":
            if len(text) < 10:
                await message.reply_text(
                    "⚠️ توضیحات باید حداقل ۱۰ نویسه باشد.\n\n"
                    "💡 لطفاً یک جمله واقعی درباره نیاز خود بنویسید."
                )
                return

            normalized = text.replace("‌", " ").strip().lower()

            invalid_details = {
                "ندارم",
                "هیچی",
                "هیچ",
                "خیر",
                "نه",
                "ندارد",
                "چیزی نیست",
            }

            if normalized in invalid_details:
                await message.reply_text(
                    "⚠️ این پاسخ برای توضیحات تکمیلی کافی نیست.\n\n"
                    "✍️ لطفاً جزئیات واقعی سفارش خود را توضیح دهید."
                )
                return

            form["answers"]["📝 توضیحات تکمیلی"] = text
            form["step"] = "review"

            await show_review(
                user.id,
                context
            )
            return

        await message.reply_text(
            "⚠️ لطفاً از دکمه‌های نمایش‌داده‌شده استفاده کنید."
        )
        return

    # -----------------------------------------------------
    # 🔎 پیگیری سفارش
    # -----------------------------------------------------

    if context.user_data.get("tracking_wait"):
        context.user_data.pop("tracking_wait", None)

        code = text.strip().upper()

        if not re.fullmatch(r"[A-Z0-9]{5}", code):
            await message.reply_text(
                "⚠️ کد پیگیری باید دقیقاً ۵ کاراکتر باشد."
            )
            return

        order = get_order_by_code(
            code,
            user.id
        )

        if not order:
            await message.reply_text(
                "❌ سفارشی با این کد برای حساب شما پیدا نشد."
            )
            return

        await message.reply_text(
            "🔎 نتیجه پیگیری سفارش\n\n"
            f"🔐 کد: {order['code']}\n"
            f"📌 وضعیت: {status_label(order['status'])}\n"
            f"🛠️ نوع سفارش: "
            f"{'🌐 طراحی سایت' if order['service'] == 'site' else '🤖 ساخت ربات'}"
        )
        return

    # -----------------------------------------------------
    # 💬 پیام پشتیبانی
    # -----------------------------------------------------

    if context.user_data.get("support_wait"):
        context.user_data.pop("support_wait", None)

        try:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=(
                    "💬 پیام جدید پشتیبانی\n\n"
                    f"👤 نام: {user.full_name}\n"
                    f"🆔 شناسه کاربر: {user.id}\n"
                    f"🔗 نام کاربری: @{user.username or 'ندارد'}\n\n"
                    f"📝 پیام:\n{text}\n\n"
                    "📌 برای پاسخ:\n"
                    f"/reply {user.id} متن پاسخ"
                )
            )

            await message.reply_text(
                "✅ پیام شما برای پشتیبانی ارسال شد."
            )

        except TelegramError:
            logger.exception("Support message failed")

            await message.reply_text(
                "❌ ارسال پیام انجام نشد. لطفاً بعداً دوباره تلاش کنید."
            )

        return

    await message.reply_text(
        "🤔 درخواست شما مشخص نیست.\n\n"
        "📚 برای مشاهده راهنما از /help استفاده کنید."
    )


# =========================================================
# 🧠 مدیریت تمام دکمه‌ها
# =========================================================

async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    user = query.from_user
    data = query.data or ""

    await query.answer()

    # -----------------------------------------------------
    # 🔐 بررسی عضویت
    # -----------------------------------------------------

    if data == "check_join":
        if await is_member(context, user.id):
            await query.message.reply_text(
                "✅ عضویت شما تأیید شد."
            )

            await show_main_menu(
                user.id,
                context
            )
        else:
            await query.message.reply_text(
                "⚠️ هنوز عضویت شما تأیید نشده است."
            )

        return

    # -----------------------------------------------------
    # 👨‍💼 دکمه‌های مخصوص مدیر
    # -----------------------------------------------------

    if data.startswith("admin:"):
        if not is_admin(user.id):
            await query.answer(
                "⛔️ دسترسی مخصوص مدیر است.",
                show_alert=True
            )
            return

        parts = data.split(":")

        if len(parts) < 3:
            return

        action = parts[1]

        try:
            order_id = int(parts[2])
        except ValueError:
            return

        order = get_order(order_id)

        if not order:
            await query.message.reply_text(
                "❌ سفارش پیدا نشد."
            )
            return

        if action == "approve":
            if order["status"] != "pending_admin":
                await query.message.reply_text(
                    "⚠️ این سفارش قبلاً بررسی شده است."
                )
                return

            if order["service"] == "site":
                base = site_base_for_order(order)

                keyboard = [
                    [
                        InlineKeyboardButton(
                            f"💰 قیمت پایه: {money(base)}",
                            callback_data=f"admin:price:{order_id}:0"
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            f"➕ ۵۰۰ هزار: {money(base + 500_000)}",
                            callback_data=f"admin:price:{order_id}:1"
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            f"➕ یک میلیون: {money(base + 1_000_000)}",
                            callback_data=f"admin:price:{order_id}:2"
                        )
                    ],
                ]

                await query.message.reply_text(
                    "💰 یکی از سه مبلغ پیشنهادی را انتخاب کنید.\n\n"
                    f"📌 قیمت پایه: {money(base)}\n"
                    "⚠️ این قیمت‌ها فقط در پنل مدیر نمایش داده می‌شوند.",
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )

            else:
                context.user_data["admin_wait"] = {
                    "type": "bot_price",
                    "order_id": order_id,
                }

                await query.message.reply_text(
                    "🤖 سفارش ساخت ربات انتخاب شد.\n\n"
                    "💰 لطفاً مبلغ دلخواه خود را به تومان وارد کنید:"
                )

            return

        if action == "price":
            if len(parts) != 4:
                return

            try:
                tier = int(parts[3])
            except ValueError:
                return

            if order["service"] != "site":
                await query.message.reply_text(
                    "⚠️ این گزینه فقط برای سفارش طراحی سایت است."
                )
                return

            if order["status"] != "pending_admin":
                await query.message.reply_text(
                    "⚠️ این سفارش قبلاً بررسی شده است."
                )
                return

            base = site_base_for_order(order)

            amounts = [
                base,
                base + 500_000,
                base + 1_000_000,
            ]

            if tier not in (0, 1, 2):
                return

            amount = amounts[tier]

            await send_quote_to_customer(
                context,
                order_id,
                amount
            )

            await query.message.reply_text(
                "✅ مبلغ انتخاب و برای مشتری ارسال شد.\n\n"
                f"💰 مبلغ انتخابی: {money(amount)}"
            )
            return

        if action == "edit":
            if order["status"] != "pending_admin":
                await query.message.reply_text(
                    "⚠️ این سفارش در وضعیت قابل اصلاح نیست."
                )
                return

            context.user_data["admin_wait"] = {
                "type": "edit_reason",
                "order_id": order_id,
            }

            await query.message.reply_text(
                "📝 لطفاً دلیل درخواست اصلاح را بنویسید.\n\n"
                "📨 این توضیح برای مشتری ارسال خواهد شد."
            )
            return

        if action == "cancel":
            if order["status"] in ("paid", "cancelled"):
                await query.message.reply_text(
                    "⚠️ این سفارش قابل لغو نیست."
                )
                return

            update_order(
                order_id,
                status="cancelled"
            )

            await context.bot.send_message(
                chat_id=order["user_id"],
                text=(
                    "🚫 سفارش شما توسط مدیر لغو شد.\n\n"
                    f"🔐 کد سفارش: {order['code']}"
                )
            )

            await query.message.reply_text(
                "✅ سفارش لغو شد و به مشتری اطلاع داده شد."
            )
            return

        if action == "receipt_ok":
            if order["status"] != "receipt_sent":
                await query.message.reply_text(
                    "⚠️ این رسید در وضعیت قابل تأیید نیست."
                )
                return

            update_order(
                order_id,
                status="paid"
            )

            await context.bot.send_message(
                chat_id=order["user_id"],
                text=(
                    "✅ پرداخت سفارش شما تأیید شد.\n\n"
                    f"🔐 کد سفارش: {order['code']}\n"
                    "🎉 سفارش شما وارد مرحله انجام شد."
                )
            )

            await query.message.reply_text(
                "✅ رسید پرداخت تأیید شد و به مشتری اطلاع داده شد."
            )
            return

        if action == "receipt_no":
            if order["status"] != "receipt_sent":
                await query.message.reply_text(
                    "⚠️ این رسید در وضعیت قابل رد نیست."
                )
                return

            update_order(
                order_id,
                status="quote_accepted"
            )

            await context.bot.send_message(
                chat_id=order["user_id"],
                text=(
                    "⚠️ رسید پرداخت شما تأیید نشد.\n\n"
                    "🧾 لطفاً رسید صحیح را دوباره ارسال کنید."
                )
            )

            await query.message.reply_text(
                "⚠️ رسید رد شد و امکان ارسال مجدد برای مشتری فعال است."
            )
            return

    # -----------------------------------------------------
    # 🔐 بررسی دسترسی کاربران
    # -----------------------------------------------------

    if not await is_member(context, user.id):
        await ask_to_join(
            user.id,
            context
        )
        return

    # -----------------------------------------------------
    # 🧭 منوی اصلی
    # -----------------------------------------------------

    if data == "menu:home":
        context.user_data.clear()

        await show_main_menu(
            user.id,
            context
        )
        return

    if data == "menu:site":
        await begin_form(
            user.id,
            user,
            context,
            "site"
        )
        return

    if data == "menu:bot":
        await begin_form(
            user.id,
            user,
            context,
            "bot"
        )
        return

    if data == "menu:myorders":
        await show_my_orders(
            user.id,
            user.id,
            context
        )
        return

    if data == "menu:support":
        context.user_data["support_wait"] = True

        await query.message.reply_text(
            "💬 لطفاً پیام خود را برای پشتیبانی ارسال کنید."
        )
        return

    # -----------------------------------------------------
    # 📦 جزئیات سفارش
    # -----------------------------------------------------

    if data.startswith("myorder:"):
        try:
            order_id = int(data.split(":")[1])
        except (ValueError, IndexError):
            return

        order = get_owned_order(
            order_id,
            user.id
        )

        if not order:
            await query.message.reply_text(
                "❌ این سفارش متعلق به حساب شما نیست یا پیدا نشد."
            )
            return

        await show_order_details(
            query,
            order
        )
        return

    # -----------------------------------------------------
    # 📝 پاسخ به سؤال‌های فرم
    # -----------------------------------------------------

    if data.startswith("ans:"):
        form = context.user_data.get("form")

        if not form or form.get("step") != "question":
            await query.message.reply_text(
                "⚠️ فرم فعالی پیدا نشد."
            )
            return

        parts = data.split(":")

        if len(parts) != 3:
            return

        try:
            question_index = int(parts[1])
            option_index = int(parts[2])
        except ValueError:
            return

        if question_index != form["index"]:
            await query.message.reply_text(
                "⚠️ این سؤال قبلاً پاسخ داده شده یا منقضی شده است."
            )
            return

        questions = get_questions(form["service"])

        if not 0 <= question_index < len(questions):
            return

        question = questions[question_index]

        if not 0 <= option_index < len(question["options"]):
            return

        answer = question["options"][option_index]

        form["answers"][question["text"]] = answer
        form["index"] += 1

        await show_question(
            user.id,
            context
        )
        return

    # -----------------------------------------------------
    # 📝 انتخاب توضیحات تکمیلی
    # -----------------------------------------------------

    if data in ("detail:yes", "detail:no"):
        form = context.user_data.get("form")

        if not form or form.get("step") != "detail_choice":
            return

        form["detail_choice"] = (
            "has_details"
            if data == "detail:yes"
            else "no_details_selected"
        )

        await ask_detail_text(
            user.id,
            context
        )
        return

    # -----------------------------------------------------
    # ✅ ثبت یا لغو فرم
    # -----------------------------------------------------

    if data == "form:submit":
        await submit_form(
            update,
            context
        )
        return

    if data == "form:cancel":
        context.user_data.pop("form", None)

        await query.message.reply_text(
            "🚫 فرم سفارش لغو شد."
        )

        await show_main_menu(
            user.id,
            context
        )
        return

    # -----------------------------------------------------
    # 💰 پاسخ مشتری به مبلغ پیشنهادی
    # -----------------------------------------------------

    if data.startswith("quote:"):
        parts = data.split(":")

        if len(parts) != 3:
            return

        action = parts[1]

        try:
            order_id = int(parts[2])
        except ValueError:
            return

        order = get_owned_order(
            order_id,
            user.id
        )

        if not order or order["status"] != "quoted":
            await query.message.reply_text(
                "⚠️ این پیشنهاد قیمت دیگر فعال نیست."
            )
            return

        if action == "accept":
            update_order(
                order_id,
                status="quote_accepted"
            )

            updated_order = get_order(order_id)

            await send_payment_info(
                user.id,
                context,
                updated_order
            )
            return

        if action == "decline":
            update_order(
                order_id,
                status="declined"
            )

            await query.message.reply_text(
                "❌ پیشنهاد قیمت رد شد.\n\n"
                "💬 برای ادامه کار با پشتیبانی ارتباط بگیرید."
            )

            try:
                await context.bot.send_message(
                    chat_id=ADMIN_ID,
                    text=(
                        "ℹ️ مشتری پیشنهاد قیمت را رد کرد.\n"
                        f"🔐 کد سفارش: {order['code']}\n"
                        f"🆔 شناسه کاربر: {user.id}"
                    )
                )
            except TelegramError:
                logger.exception("Admin notification failed")

            return

    # -----------------------------------------------------
    # 🏦 درخواست نمایش دوباره اطلاعات پرداخت
    # -----------------------------------------------------

    if data.startswith("payment:retry:"):
        try:
            order_id = int(data.split(":")[2])
        except (ValueError, IndexError):
            return

        order = get_owned_order(
            order_id,
            user.id
        )

        if not order or order["status"] != "quote_accepted":
            await query.message.reply_text(
                "⚠️ امکان پرداخت مجدد برای این سفارش وجود ندارد."
            )
            return

        await send_payment_info(
            user.id,
            context,
            order
        )
        return

    # -----------------------------------------------------
    # 📝 شروع اصلاح سفارش توسط مشتری
    # -----------------------------------------------------

    if data.startswith("customer:edit:"):
        try:
            order_id = int(data.split(":")[2])
        except (ValueError, IndexError):
            return

        order = get_owned_order(
            order_id,
            user.id
        )

        if not order or order["status"] != "needs_edit":
            await query.message.reply_text(
                "⚠️ این سفارش در وضعیت قابل اصلاح نیست."
            )
            return

        context.user_data["customer_edit_order"] = order_id

        await show_customer_edit_menu(
            user.id,
            context,
            order
        )
        return

    # -----------------------------------------------------
    # ✏️ انتخاب فیلد برای اصلاح
    # -----------------------------------------------------

    if data.startswith("cedit:"):
        parts = data.split(":")

        if len(parts) < 3:
            return

        try:
            order_id = int(parts[1])
        except ValueError:
            return

        order = get_owned_order(
            order_id,
            user.id
        )

        if not order or order["status"] != "needs_edit":
            await query.message.reply_text(
                "⚠️ سفارش قابل اصلاح نیست."
            )
            return

        field = parts[2]

        if field == "done":
            update_order(
                order_id,
                status="pending_admin",
                edit_reason=None
            )

            context.user_data.pop(
                "customer_edit_order",
                None
            )

            await send_admin_order(
                context,
                order_id
            )

            await query.message.reply_text(
                "✅ اصلاحات ثبت شد و دوباره برای مدیر ارسال شد."
            )
            return

        if field in ("name", "phone", "details"):
            context.user_data["customer_edit_wait"] = {
                "order_id": order_id,
                "field": field,
            }

            prompts = {
                "name": "👤 نام و نام خانوادگی جدید را وارد کنید:",
                "phone": "📱 شماره تلفن جدید را وارد کنید:",
                "details": "📝 توضیحات تکمیلی جدید را وارد کنید:",
            }

            await query.message.reply_text(
                prompts[field]
            )
            return

        if field == "q":
            if len(parts) != 4:
                return

            try:
                question_index = int(parts[3])
            except ValueError:
                return

            questions = get_questions(order["service"])

            if not 0 <= question_index < len(questions):
                return

            question = questions[question_index]

            context.user_data["customer_edit_question"] = {
                "order_id": order_id,
                "question_index": question_index,
            }

            keyboard = []

            for option_index, option in enumerate(question["options"]):
                keyboard.append([
                    InlineKeyboardButton(
                        option,
                        callback_data=f"eans:{option_index}"
                    )
                ])

            await query.message.reply_text(
                f"✏️ {question['text']}",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return

    # -----------------------------------------------------
    # ✏️ ذخیره پاسخ اصلاح‌شده
    # -----------------------------------------------------

    if data.startswith("eans:"):
        edit_question = context.user_data.get(
            "customer_edit_question"
        )

        if not edit_question:
            return

        try:
            option_index = int(data.split(":")[1])
        except (ValueError, IndexError):
            return

        order_id = edit_question["order_id"]

        order = get_owned_order(
            order_id,
            user.id
        )

        if not order or order["status"] != "needs_edit":
            context.user_data.pop(
                "customer_edit_question",
                None
            )
            return

        question_index = edit_question["question_index"]
        questions = get_questions(order["service"])

        if not 0 <= question_index < len(questions):
            return

        question = questions[question_index]

        if not 0 <= option_index < len(question["options"]):
            return

        answers = order["answers"]
        answers[question["text"]] = question["options"][option_index]

        update_order(
            order_id,
            answers=answers
        )

        context.user_data.pop(
            "customer_edit_question",
            None
        )

        updated_order = get_order(order_id)

        await query.message.reply_text(
            "✅ پاسخ جدید ذخیره شد."
        )

        await show_customer_edit_menu(
            user.id,
            context,
            updated_order
        )
        return


# =========================================================
# 🧾 اجرای ربات و ثبت دستورها
# =========================================================

def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "❌ متغیر BOT_TOKEN تنظیم نشده است."
        )

    if not ADMIN_ID:
        raise RuntimeError(
            "❌ متغیر ADMIN_ID تنظیم نشده است."
        )

    init_db()

    application = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .build()
    )

    # 👤 دستورهای کاربران
    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        CommandHandler("cancel", cancel)
    )

    application.add_handler(
        CommandHandler("neworder", neworder)
    )

    application.add_handler(
        CommandHandler("track", track)
    )

    application.add_handler(
        CommandHandler("support", support)
    )

    application.add_handler(
        CommandHandler("help", help_command)
    )

    # 👨‍💼 دستور پاسخ مدیر
    application.add_handler(
        CommandHandler("reply", reply_command)
    )

    # 🧠 دکمه‌های اینلاین
    application.add_handler(
        CallbackQueryHandler(button_handler)
    )

    # 📝 پیام‌های متنی
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text
        )
    )

    # 🧾 دریافت تصویر یا فایل رسید
    application.add_handler(
        MessageHandler(
            filters.PHOTO | filters.Document.ALL,
            receive_receipt
        )
    )

    logger.info("SiteYar bot started successfully.")

    application.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
