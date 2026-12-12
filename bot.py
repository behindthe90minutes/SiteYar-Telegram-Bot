# -*- coding: utf-8 -*-

import os
import re
import json
import secrets
import sqlite3
import logging
from datetime import datetime, timedelta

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
# ⚙️ تنظیمات
# =========================================================

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_ID = os.getenv(
    "CHANNEL_ID", "@Behindthe90Minutes"
).strip()

CHANNEL_LINK = os.getenv(
    "CHANNEL_LINK", "https://t.me/Behindthe90Minutes"
).strip()

BANK_OWNER = os.getenv(
    "BANK_OWNER", "امیرپارسا فتحی"
).strip()

BANK_IBAN = os.getenv(
    "BANK_IBAN", "IR590560611827016156451201"
).strip()

DB_PATH = os.getenv("DB_PATH", "siteyar.db").strip()

SAMPLE_STORE_SITE = (
    "https://behindthe90minutes.github.io/siteyar/"
)

SAMPLE_NEWS_SITE = (
    "https://behindthe90minutes.github.io/Amiri/"
)

# محدودیت کلیک
BUTTON_MAX_CLICKS = 2
BUTTON_WINDOW_SECONDS = 30
BUTTON_BAN_MINUTES = 5


# =========================================================
# 📝 گزارش خطا
# =========================================================

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger("SiteYar")


# =========================================================
# 💰 قیمت‌های داخلی مدیر
# =========================================================

NORMAL_SITE_PRICES = [
    7_000_000,
    7_500_000,
    8_000_000,
    8_500_000,
    9_000_000,
    9_500_000,
    10_000_000,
]

ADVANCED_SITE_PRICES = [
    25_000_000,
    25_500_000,
    26_000_000,
    26_500_000,
    27_000_000,
]


# =========================================================
# 🗃️ دیتابیس
# =========================================================

def db_connect():
    conn = sqlite3.connect(DB_PATH, timeout=30)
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
                edit_field TEXT,
                quote_amount INTEGER,
                quote_base INTEGER,
                customer_price INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        existing = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(requests)"
            ).fetchall()
        }

        migrations = {
            "username": "TEXT",
            "full_name": "TEXT",
            "phone": "TEXT",
            "service": "TEXT",
            "answers": "TEXT",
            "status": "TEXT DEFAULT 'pending_admin'",
            "edit_reason": "TEXT",
            "edit_field": "TEXT",
            "quote_amount": "INTEGER",
            "quote_base": "INTEGER",
            "customer_price": "INTEGER",
            "created_at": "TEXT",
            "updated_at": "TEXT",
        }

        for column, column_type in migrations.items():
            if column not in existing:
                conn.execute(
                    f"ALTER TABLE requests "
                    f"ADD COLUMN {column} {column_type}"
                )

        # لیست سیاه کاربران
        conn.execute("""
            CREATE TABLE IF NOT EXISTS banned_users (
                user_id INTEGER PRIMARY KEY,
                reason TEXT NOT NULL,
                banned_by INTEGER NOT NULL,
                banned_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ثبت تعداد کلیک دکمه‌ها و زمان محدودیت
        conn.execute("""
            CREATE TABLE IF NOT EXISTS button_limits (
                user_id INTEGER NOT NULL,
                button_key TEXT NOT NULL,
                click_count INTEGER NOT NULL DEFAULT 0,
                window_started TEXT NOT NULL,
                blocked_until TEXT,
                PRIMARY KEY (user_id, button_key)
            )
        """)

        conn.commit()


# =========================================================
# 🚫 مدیریت مسدودسازی کاربران
# =========================================================

def get_ban(user_id):
    with db_connect() as conn:
        row = conn.execute("""
            SELECT * FROM banned_users
            WHERE user_id = ?
        """, (user_id,)).fetchone()

    return dict(row) if row else None


def ban_user(user_id, reason, admin_id):
    with db_connect() as conn:
        conn.execute("""
            INSERT INTO banned_users (
                user_id, reason, banned_by
            )
            VALUES (?, ?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET
                reason = excluded.reason,
                banned_by = excluded.banned_by,
                banned_at = CURRENT_TIMESTAMP
        """, (user_id, reason, admin_id))

        conn.commit()


def unban_user(user_id):
    with db_connect() as conn:
        conn.execute(
            "DELETE FROM banned_users WHERE user_id = ?",
            (user_id,)
        )
        conn.commit()


async def check_banned(update, context):
    user = update.effective_user

    if not user or is_admin(user.id):
        return False

    ban = get_ban(user.id)

    if not ban:
        return False

    reason = ban["reason"]

    target = update.effective_message

    if target:
        await target.reply_text(
            "🚫 شما اجازه استفاده از این ربات را ندارید.\n\n"
            f"📝 دلیل مسدودی:\n{reason}\n\n"
            "💬 در صورت اعتراض، می‌توانید از راه ارتباطی "
            "پشتیبانی مجموعه پیگیری کنید."
        )

    return True


# =========================================================
# ⏱️ محدودیت کلیک روی دکمه‌ها
# =========================================================

def register_button_click(user_id, button_key):
    """
    دو کلیک در بازه ۳۰ ثانیه مجاز است.
    کلیک سوم باعث محدودیت ۵ دقیقه‌ای همان کاربر می‌شود.
    """

    now = datetime.now()
    now_text = now.isoformat(timespec="seconds")

    with db_connect() as conn:
        row = conn.execute("""
            SELECT * FROM button_limits
            WHERE user_id = ? AND button_key = ?
        """, (user_id, button_key)).fetchone()

        if row and row["blocked_until"]:
            blocked_until = datetime.fromisoformat(
                row["blocked_until"]
            )

            if now < blocked_until:
                remaining = int(
                    (blocked_until - now).total_seconds()
                )
                return False, remaining

        if not row:
            conn.execute("""
                INSERT INTO button_limits (
                    user_id, button_key,
                    click_count, window_started
                )
                VALUES (?, ?, 1, ?)
            """, (user_id, button_key, now_text))

            conn.commit()
            return True, 0

        window_started = datetime.fromisoformat(
            row["window_started"]
        )

        elapsed = (now - window_started).total_seconds()

        if elapsed > BUTTON_WINDOW_SECONDS:
            conn.execute("""
                UPDATE button_limits
                SET click_count = 1,
                    window_started = ?,
                    blocked_until = NULL
                WHERE user_id = ? AND button_key = ?
            """, (now_text, user_id, button_key))

            conn.commit()
            return True, 0

        new_count = row["click_count"] + 1

        if new_count > BUTTON_MAX_CLICKS:
            blocked_until = (
                now + timedelta(minutes=BUTTON_BAN_MINUTES)
            ).isoformat(timespec="seconds")

            conn.execute("""
                UPDATE button_limits
                SET click_count = ?,
                    blocked_until = ?
                WHERE user_id = ? AND button_key = ?
            """, (
                new_count,
                blocked_until,
                user_id,
                button_key,
            ))

            conn.commit()

            return False, BUTTON_BAN_MINUTES * 60

        conn.execute("""
            UPDATE button_limits
            SET click_count = ?
            WHERE user_id = ? AND button_key = ?
        """, (new_count, user_id, button_key))

        conn.commit()

        return True, 0


async def check_button_limit(query):
    user_id = query.from_user.id
    button_key = query.data or "unknown"

    allowed, remaining = register_button_click(
        user_id,
        button_key
    )

    if allowed:
        return True

    minutes = max(1, (remaining + 59) // 60)

    await query.answer(
        "⏳ تعداد دفعات فشردن این دکمه بیش از حد مجاز است. "
        f"لطفاً حدود {minutes} دقیقه دیگر تلاش کنید.",
        show_alert=True
    )

    return False


# =========================================================
# 📦 توابع سفارش
# =========================================================

def decode_order(row):
    if not row:
        return None

    order = dict(row)

    try:
        order["answers"] = json.loads(
            order.get("answers") or "{}"
        )
    except (TypeError, json.JSONDecodeError):
        order["answers"] = {}

    return order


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
        for _ in range(50):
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
            raise RuntimeError(
                "Could not generate unique order code"
            )

        cursor = conn.execute("""
            INSERT INTO requests (
                code, user_id, username, full_name,
                phone, service, answers, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending_admin')
        """, (
            code,
            user_id,
            username,
            full_name,
            phone,
            service,
            json.dumps(answers, ensure_ascii=False),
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


def get_order_by_code(code, user_id):
    with db_connect() as conn:
        row = conn.execute("""
            SELECT * FROM requests
            WHERE code = ? AND user_id = ?
        """, (code, user_id)).fetchone()

    return decode_order(row)


def get_user_orders(user_id, limit=10):
    with db_connect() as conn:
        rows = conn.execute("""
            SELECT * FROM requests
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (user_id, limit)).fetchall()

    return [decode_order(row) for row in rows]


def get_owned_order(order_id, user_id):
    order = get_order(order_id)

    if not order or order["user_id"] != user_id:
        return None

    return order


def update_order(order_id, **fields):
    allowed = {
        "full_name",
        "phone",
        "answers",
        "status",
        "edit_reason",
        "edit_field",
        "quote_amount",
        "quote_base",
        "customer_price",
        "username",
    }

    updates = {}

    for key, value in fields.items():
        if key not in allowed:
            raise ValueError(f"Invalid field: {key}")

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
    "price_sent": "💰 منتظر انتخاب قیمت",
    "quote_accepted": "🏦 منتظر ارسال رسید پرداخت",
    "receipt_sent": "🧾 رسید ارسال شده و منتظر تأیید",
    "paid": "✅ پرداخت تأیید شده",
    "declined": "❌ پیشنهاد قیمت رد شده",
    "rejected": "🚫 سفارش رد شده",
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
    return SITE_QUESTIONS if service == "site" else BOT_QUESTIONS


# =========================================================
# 🌐 فرم طراحی سایت
# =========================================================

SITE_QUESTIONS = [
    {
        "key": "site_type",
        "text": "🌐 چه نوع سایتی نیاز دارید؟",
        "options": [
            "👤 سایت شخصی و معرفی",
            "🏢 سایت شرکتی",
            "🎨 سایت نمونه‌کار",
            "🎓 سایت آموزشی",
            "🛍️ سایت فروشگاهی",
            "⚙️ سایت اختصاصی و پیشرفته",
        ],
    },
    {
        "key": "goal",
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
        "key": "pages",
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
        "key": "features",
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
        "key": "design",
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
        "key": "content",
        "text": "📝 محتوای سایت را در اختیار دارید؟",
        "options": [
            "✅ متن و تصاویر آماده است",
            "📸 تصاویر آماده است",
            "✍️ فقط متن آماده است",
            "🧑‍💻 نیاز به راهنمایی دارم",
            "🆕 هنوز آماده نکرده‌ام",
        ],
    },
    {
        "key": "hosting",
        "text": "🌍 وضعیت دامنه و هاست شما چگونه است؟",
        "options": [
            "✅ دامنه و هاست هر دو را دارم",
            "🌐 فقط دامنه دارم",
            "💾 فقط هاست دارم",
            "🆕 هیچ‌کدام را ندارم",
            "🤔 هنوز نمی‌دانم",
        ],
    },
    {
        "key": "management",
        "text": "⚙️ آیا پنل مدیریت برای سایت نیاز دارید؟",
        "options": [
            "✅ بله، پنل مدیریت کامل",
            "📋 فقط مدیریت محتوا",
            "❌ نیازی به پنل مدیریت ندارم",
            "🤝 با پیشنهاد شما",
        ],
    },
    {
        "key": "deadline",
        "text": "⏰ چه زمانی برای تحویل مدنظر دارید؟",
        "options": [
            "⚡ در اولین فرصت ممکن",
            "📅 تا یک هفته",
            "🗓️ تا دو هفته",
            "📆 زمان مشخصی ندارم",
        ],
    },
]


# =========================================================
# 🤖 فرم ساخت ربات
# =========================================================

BOT_QUESTIONS = [
    {
        "key": "purpose",
        "text": "🤖 ربات را برای چه کاری می‌خواهید؟",
        "options": [
            "🛍️ فروش و ثبت سفارش",
            "📚 آموزش و محتوای آموزشی",
            "💬 پشتیبانی کاربران",
            "📢 اطلاع‌رسانی",
            "🧾 مدیریت درخواست‌ها",
            "⚙️ کاربرد اختصاصی",
        ],
    },
    {
        "key": "platform",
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
        "key": "features",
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
        "key": "users",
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
        "key": "connection",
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
        "key": "management",
        "text": "🛠️ آیا پنل مدیریت نیاز دارید؟",
        "options": [
            "✅ بله، پنل کامل",
            "📋 فقط دستورات مدیریتی",
            "❌ نیازی ندارم",
            "🤝 پیشنهاد شما را می‌خواهم",
        ],
    },
    {
        "key": "deadline",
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
# 🧭 منوی اصلی و عضویت کانال
# =========================================================

def main_menu():
    return InlineKeyboardMarkup([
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
            )
        ],
        [
            InlineKeyboardButton(
                "💬 پشتیبانی",
                callback_data="menu:support"
            )
        ],
    ])


async def show_main_menu(chat_id, context, text=None):
    if text is None:
        text = (
            "🌟 به سایت‌یار خوش آمدید!\n\n"
            "🛠️ لطفاً یکی از خدمات زیر را انتخاب کنید."
        )

    await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=main_menu()
    )


async def is_member(context, user_id):
    if is_admin(user_id):
        return True

    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_ID,
            user_id=user_id
        )

        return member.status in (
            "creator", "administrator", "member"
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
            "📢 پس از عضویت، دکمه بررسی عضویت را انتخاب کنید."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def require_membership(update, context):
    user = update.effective_user

    if not user:
        return False

    if await is_member(context, user.id):
        return True

    await ask_to_join(
        update.effective_chat.id,
        context
    )

    return False


# =========================================================
# 🚀 شروع و دستورات اولیه
# =========================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await check_banned(update, context):
        return

    if not await require_membership(update, context):
        return

    context.user_data.clear()

    await show_main_menu(
        update.effective_chat.id,
        context,
        (
            f"سلام {update.effective_user.first_name} عزیز! 👋\n\n"
            "🌟 به ربات سایت‌یار خوش آمدی.\n"
            "🛠️ از منوی زیر خدمت موردنظرت را انتخاب کن."
        )
    )


async def neworder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await check_banned(update, context):
        return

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


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await check_banned(update, context):
        return

    context.user_data.clear()

    await update.effective_message.reply_text(
        "🚫 عملیات جاری لغو شد."
    )

    if await is_member(
        context,
        update.effective_user.id
    ):
        await show_main_menu(
            update.effective_chat.id,
            context
        )


# =========================================================
# 📝 شروع فرم سفارش
# =========================================================

async def begin_form(chat_id, context, service):
    context.user_data.clear()

    context.user_data["form"] = {
        "service": service,
        "name": "",
        "phone": "",
        "answers": {},
        "index": 0,
        "step": "name",
    }

    if service == "site":
        sample_keyboard = [
            [
                InlineKeyboardButton(
                    "مشاهده نمونه سایت فروشگاهی",
                    url=SAMPLE_STORE_SITE
                )
            ],
            [
                InlineKeyboardButton(
                    "مشاهده نمونه سایت خبری حرفه‌ای و نیمه‌حرفه‌ای",
                    url=SAMPLE_NEWS_SITE
                )
            ],
        ]

        await context.bot.send_message(
            chat_id=chat_id,
            text=(
                "🌐 قبل از ثبت سفارش طراحی سایت، "
                "می‌توانید نمونه‌های زیر را مشاهده کنید:"
            ),
            reply_markup=InlineKeyboardMarkup(sample_keyboard)
        )

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "📝 فرم ثبت سفارش شروع شد.\n\n"
            "👤 لطفاً نام و نام خانوادگی خود را وارد کنید:"
        )
    )


async def show_question(chat_id, context):
    form = context.user_data.get("form")

    if not form:
        return

    questions = get_questions(form["service"])
    index = form["index"]

    if index >= len(questions):
        await ask_details_choice(chat_id, context)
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

    await context.bot.send_message(
        chat_id=chat_id,
        text=question["text"],
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =========================================================
# 📝 توضیحات تکمیلی
# =========================================================

async def ask_details_choice(chat_id, context):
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
            "📝 آیا درباره سفارش خود توضیح تکمیلی دارید؟\n\n"
            "✍️ در صورت داشتن توضیح، گزینه اول را بزنید.\n"
            "✅ اگر توضیح دیگری ندارید، گزینه دوم را بزنید."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def ask_details_text(chat_id, context):
    form = context.user_data.get("form")

    if not form:
        return

    form["step"] = "detail_text"

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "✍️ لطفاً توضیحات تکمیلی خود را بنویسید.\n\n"
            "💡 مثلاً امکانات خاص، سلیقه ظاهری یا جزئیات بیشتری "
            "که درباره سفارش دارید."
        )
    )


async def finish_details(chat_id, context, details):
    form = context.user_data.get("form")

    if not form:
        return

    form["answers"]["details"] = details
    form["step"] = "review"

    await show_review(chat_id, context)


# =========================================================
# 📄 پیش‌نمایش سفارش مشتری
# =========================================================

def build_form_summary(form):
    service_title = (
        "🌐 طراحی سایت"
        if form["service"] == "site"
        else "🤖 ساخت ربات"
    )

    lines = [
        "📋 پیش‌نمایش سفارش شما",
        "",
        f"🛠️ نوع خدمت: {service_title}",
        f"👤 نام: {form['name']}",
        f"📱 تلفن: {form['phone']}",
        "",
        "📝 پاسخ‌های ثبت‌شده:",
    ]

    for question in get_questions(form["service"]):
        answer = form["answers"].get(
            question["key"],
            "❔ بدون پاسخ"
        )

        lines.extend([
            "",
            question["text"],
            f"➡️ {answer}",
        ])

    lines.extend([
        "",
        "📝 توضیحات تکمیلی:",
        form["answers"].get("details", "حرفی ندارم"),
    ])

    return "\n".join(lines)


async def show_review(chat_id, context):
    form = context.user_data.get("form")

    if not form:
        return

    form["step"] = "review"

    keyboard = [
        [
            InlineKeyboardButton(
                "✅ تأیید و ارسال برای بررسی",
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
# 👨‍💼 قالب سفارش مدیر
# =========================================================

def get_admin_site_prices(order):
    site_type = order["answers"].get("site_type", "")

    if "اختصاصی و پیشرفته" in site_type:
        return ADVANCED_SITE_PRICES

    return NORMAL_SITE_PRICES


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

    for question in get_questions(order["service"]):
        answer = order["answers"].get(
            question["key"],
            "❔ بدون پاسخ"
        )

        lines.extend([
            "",
            question["text"],
            f"➡️ {answer}",
        ])

    lines.extend([
        "",
        "📝 توضیحات تکمیلی:",
        order["answers"].get("details", "حرفی ندارم"),
    ])

    if order["service"] == "site":
        prices = get_admin_site_prices(order)

        lines.extend([
            "",
            "━━━━━━━━━━━━━━━━━━",
            "🔒 اطلاعات قیمت مخصوص مدیر",
            "━━━━━━━━━━━━━━━━━━",
            f"💰 قیمت پایه داخلی: {money(prices[0])}",
            "📌 قیمت‌های آماده مدیر:",
        ])

        for index, amount in enumerate(prices, start=1):
            lines.append(
                f"{index}️⃣ {money(amount)}"
            )

        lines.append(
            "✍️ امکان وارد کردن مبلغ دلخواه نیز وجود دارد."
        )

    else:
        lines.extend([
            "",
            "━━━━━━━━━━━━━━━━━━",
            "🔒 اطلاعات قیمت مخصوص مدیر",
            "━━━━━━━━━━━━━━━━━━",
            "🤖 برای ساخت ربات قیمت ثابت تعریف نشده است.",
            "💰 مبلغ دلخواه را خودتان وارد کنید.",
        ])

    return "\n".join(lines)


async def send_admin_order(context, order_id):
    order = get_order(order_id)

    if not order:
        return

    keyboard = [
        [
            InlineKeyboardButton(
                "✅ بررسی و اعلام قیمت",
                callback_data=f"admin:approve:{order_id}"
            )
        ],
        [
            InlineKeyboardButton(
                "📝 درخواست ویرایش یک بخش",
                callback_data=f"admin:edit:{order_id}"
            )
        ],
        [
            InlineKeyboardButton(
                "🚫 رد سفارش با ذکر دلیل",
                callback_data=f"admin:reject:{order_id}"
            )
        ],
    ]

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=admin_order_text(order),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =========================================================
# 📥 ثبت نهایی سفارش
# =========================================================

async def submit_form(update, context):
    query = update.callback_query
    user = query.from_user
    form = context.user_data.get("form")

    if not form or form.get("step") != "review":
        await query.message.reply_text(
            "⚠️ فرم فعالی برای ثبت پیدا نشد."
        )
        return

    if not form.get("name") or not form.get("phone"):
        await query.message.reply_text(
            "⚠️ نام یا شماره تماس کامل نیست."
        )
        return

    if "details" not in form["answers"]:
        await query.message.reply_text(
            "⚠️ بخش توضیحات تکمیلی تکمیل نشده است."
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

        await send_admin_order(context, order_id)

        await query.message.reply_text(
            "🎉 سفارش شما با موفقیت برای بررسی ارسال شد!\n\n"
            f"🔐 کد پیگیری: {code}\n\n"
            "📦 برای مشاهده وضعیت سفارش از دکمه "
            "«مشاهده سفارش‌های من» استفاده کنید.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "🏠 منوی اصلی",
                        callback_data="menu:home"
                    )
                ]
            ])
        )

        context.user_data.pop("form", None)

    except Exception:
        logger.exception("Order submission failed")
        await query.message.reply_text(
            "❌ ثبت سفارش با خطا مواجه شد. لطفاً دوباره تلاش کنید."
        )# =========================================================
# 🔎 پیگیری سفارش
# =========================================================

async def track(update, context):
    if await check_banned(update, context):
        return

    if not await require_membership(update, context):
        return

    context.user_data["tracking_wait"] = True

    await update.effective_message.reply_text(
        "🔎 لطفاً کد پیگیری ۵ کاراکتری سفارش خود را ارسال کنید:"
    )


async def handle_tracking_text(message, user, context, text):
    context.user_data.pop("tracking_wait", None)

    code = text.strip().upper()

    if not re.fullmatch(r"[A-Z0-9]{5}", code):
        await message.reply_text(
            "⚠️ کد پیگیری باید دقیقاً ۵ کاراکتر باشد."
        )
        return

    order = get_order_by_code(code, user.id)

    if not order:
        await message.reply_text(
            "❌ سفارشی با این کد برای حساب شما پیدا نشد."
        )
        return

    service = (
        "🌐 طراحی سایت"
        if order["service"] == "site"
        else "🤖 ساخت ربات"
    )

    await message.reply_text(
        "🔎 نتیجه پیگیری سفارش\n\n"
        f"🔐 کد: {order['code']}\n"
        f"📌 وضعیت: {status_label(order['status'])}\n"
        f"🛠️ نوع: {service}"
    )


# =========================================================
# 💬 پشتیبانی
# =========================================================

async def support(update, context):
    if await check_banned(update, context):
        return

    if not await require_membership(update, context):
        return

    context.user_data["support_wait"] = True

    await update.effective_message.reply_text(
        "💬 لطفاً پیام خود را برای پشتیبانی ارسال کنید."
    )


async def send_support_message(message, user, context, text):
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


async def reply_command(update, context):
    if not is_admin(update.effective_user.id):
        await update.effective_message.reply_text(
            "⛔️ این دستور مخصوص مدیر است."
        )
        return

    if len(context.args) < 2:
        await update.effective_message.reply_text(
            "📌 قالب دستور:\n/reply USER_ID متن پاسخ"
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

    if get_ban(user_id):
        await update.effective_message.reply_text(
            "⚠️ این کاربر در لیست مسدودی است."
        )
        return

    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=f"💬 پاسخ پشتیبانی:\n\n{text}"
        )

        await update.effective_message.reply_text(
            "✅ پاسخ برای مشتری ارسال شد."
        )

    except TelegramError:
        logger.exception("Support reply failed")
        await update.effective_message.reply_text(
            "❌ ارسال پاسخ انجام نشد."
        )


# =========================================================
# 📚 راهنمای ربات
# =========================================================

async def help_command(update, context):
    if await check_banned(update, context):
        return

    await update.effective_message.reply_text(
        "📚 راهنمای استفاده از سایت‌یار\n\n"
        "/start — نمایش منوی اصلی\n"
        "/neworder — ثبت سفارش جدید\n"
        "/track — پیگیری سفارش با کد ۵ کاراکتری\n"
        "/myorders — مشاهده سفارش‌های من\n"
        "/support — ارتباط با پشتیبانی\n"
        "/cancel — لغو عملیات جاری\n"
        "/help — راهنما\n\n"
        "💰 پس از بررسی سفارش، پیشنهاد قیمت برای شما ارسال می‌شود.\n"
        "🏦 پس از انتخاب مبلغ، اطلاعات پرداخت نمایش داده خواهد شد.\n"
        "🧾 برای ارسال رسید، سفارش موردنظر را انتخاب کنید."
    )


# =========================================================
# 📦 مشاهده سفارش‌های مشتری
# =========================================================

async def show_my_orders(chat_id, user_id, context):
    orders = get_user_orders(user_id)

    if not orders:
        await context.bot.send_message(
            chat_id=chat_id,
            text=(
                "📦 هنوز سفارشی ثبت نکرده‌اید.\n\n"
                "🌐 برای ثبت سفارش از منوی اصلی استفاده کنید."
            ),
            reply_markup=main_menu()
        )
        return

    lines = ["📦 سفارش‌های شما", ""]
    keyboard = []

    for order in orders:
        service = (
            "🌐 طراحی سایت"
            if order["service"] == "site"
            else "🤖 ساخت ربات"
        )

        lines.extend([
            f"🔐 کد سفارش: {order['code']}",
            f"🛠️ نوع سفارش: {service}",
            f"📌 وضعیت: {status_label(order['status'])}",
            "",
        ])

        keyboard.append([
            InlineKeyboardButton(
                f"🔎 جزئیات سفارش {order['code']}",
                callback_data=f"myorder:{order['id']}"
            )
        ])

        if order["status"] == "quote_accepted":
            keyboard.append([
                InlineKeyboardButton(
                    f"🧾 ارسال رسید سفارش {order['code']}",
                    callback_data=f"receiptorder:{order['id']}"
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


async def myorders(update, context):
    if await check_banned(update, context):
        return

    if not await require_membership(update, context):
        return

    await show_my_orders(
        update.effective_chat.id,
        update.effective_user.id,
        context
    )


async def show_order_details(query, order):
    service = (
        "🌐 طراحی سایت"
        if order["service"] == "site"
        else "🤖 ساخت ربات"
    )

    lines = [
        "📦 جزئیات سفارش",
        "",
        f"🔐 کد پیگیری: {order['code']}",
        f"🛠️ نوع سفارش: {service}",
        f"👤 نام: {order['full_name']}",
        f"📱 تلفن: {order['phone']}",
        f"📌 وضعیت: {status_label(order['status'])}",
        "",
        "📝 پاسخ‌ها:",
    ]

    for question in get_questions(order["service"]):
        answer = order["answers"].get(
            question["key"],
            "❔ بدون پاسخ"
        )

        lines.extend([
            "",
            question["text"],
            f"➡️ {answer}",
        ])

    lines.extend([
        "",
        "📝 توضیحات تکمیلی:",
        order["answers"].get("details", "حرفی ندارم"),
    ])

    if order.get("customer_price"):
        lines.extend([
            "",
            f"💰 مبلغ انتخاب‌شده: {money(order['customer_price'])}",
        ])

    if order.get("edit_reason"):
        lines.extend([
            "",
            f"📝 توضیح مدیر: {order['edit_reason']}",
        ])

    keyboard = []

    if order["status"] == "quote_accepted":
        keyboard.append([
            InlineKeyboardButton(
                "🧾 انتخاب این سفارش برای ارسال رسید",
                callback_data=f"receiptorder:{order['id']}"
            )
        ])

    await query.message.reply_text(
        "\n".join(lines),
        reply_markup=(
            InlineKeyboardMarkup(keyboard)
            if keyboard else None
        )
    )


# =========================================================
# 💰 ارسال سه گزینه قیمت برای مشتری
# =========================================================

async def send_customer_price_options(context, order_id, base_amount):
    order = get_order(order_id)

    if not order:
        return

    prices = [
        base_amount,
        base_amount + 500_000,
        base_amount + 1_000_000,
    ]

    update_order(
        order_id,
        status="price_sent",
        quote_base=base_amount,
        quote_amount=None,
        customer_price=None
    )

    keyboard = []

    for index, price in enumerate(prices):
        keyboard.append([
            InlineKeyboardButton(
                f"💰 گزینه {index + 1}: {money(price)}",
                callback_data=f"clientprice:{order_id}:{index}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "❌ رد پیشنهاد قیمت",
            callback_data=f"clientprice:{order_id}:no"
        )
    ])

    await context.bot.send_message(
        chat_id=order["user_id"],
        text=(
            "💰 پیشنهاد قیمت سفارش شما آماده است.\n\n"
            f"🔐 کد سفارش: {order['code']}\n\n"
            "📌 لطفاً یکی از سه مبلغ پیشنهادی را انتخاب کنید.\n"
            "🏦 بعد از انتخاب مبلغ، اطلاعات پرداخت برایتان ارسال می‌شود."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =========================================================
# 🏦 اطلاعات پرداخت
# =========================================================

async def send_payment_info(chat_id, context, order):
    amount = order.get("customer_price")

    if not amount:
        await context.bot.send_message(
            chat_id=chat_id,
            text="⚠️ مبلغ سفارش هنوز انتخاب نشده است."
        )
        return

    context.user_data["awaiting_receipt_order"] = order["id"]

    keyboard = [
        [
            InlineKeyboardButton(
                "📋 کپی مبلغ پرداخت",
                copy_text=CopyTextButton(text=str(amount))
            )
        ],
        [
            InlineKeyboardButton(
                "🏦 کپی شماره شبا",
                copy_text=CopyTextButton(text=BANK_IBAN)
            )
        ],
        [
            InlineKeyboardButton(
                "🧾 انتخاب این سفارش برای ارسال رسید",
                callback_data=f"receiptorder:{order['id']}"
            )
        ],
    ]

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "🏦 اطلاعات پرداخت سفارش شما\n\n"
            f"🔐 کد سفارش: {order['code']}\n"
            f"👤 صاحب حساب: {BANK_OWNER}\n"
            f"💰 مبلغ قابل پرداخت: {money(amount)}\n\n"
            "📋 برای کپی مبلغ یا شماره شبا، دکمه مربوطه را بزنید.\n\n"
            "🧾 پس از پرداخت، تصویر یا فایل رسید را همین‌جا ارسال کنید."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# =========================================================
# 👨‍💼 انتخاب قیمت توسط مدیر
# =========================================================

async def show_admin_price_menu(query, order):
    if order["service"] == "site":
        prices = get_admin_site_prices(order)
        keyboard = []

        for index, amount in enumerate(prices):
            keyboard.append([
                InlineKeyboardButton(
                    f"💰 قیمت {index + 1}: {money(amount)}",
                    callback_data=f"admin:price:{order['id']}:{index}"
                )
            ])

        keyboard.append([
            InlineKeyboardButton(
                "✍️ وارد کردن مبلغ دلخواه",
                callback_data=f"admin:custom:{order['id']}"
            )
        ])

        if "اختصاصی و پیشرفته" in order["answers"].get("site_type", ""):
            description = (
                "📌 نوع سایت: اختصاصی و پیشرفته\n"
                "💰 بازه قیمت داخلی: ۲۵ تا ۲۷ میلیون تومان\n"
                "📌 تعداد گزینه‌ها: ۵ مبلغ با فاصله ۵۰۰ هزار تومان"
            )
        else:
            description = (
                "📌 قیمت‌های داخلی سایت‌های معمولی\n"
                "💰 بازه: ۷ تا ۱۰ میلیون تومان\n"
                "📌 تعداد گزینه‌ها: ۷ مبلغ با فاصله ۵۰۰ هزار تومان"
            )

        await query.message.reply_text(
            "👨‍💼 انتخاب قیمت سفارش طراحی سایت\n\n"
            f"{description}\n\n"
            "مشتری فقط سه مبلغ پیشنهادی بر اساس مبلغ انتخابی شما را می‌بیند.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    else:
        await query.message.reply_text(
            "🤖 برای ساخت ربات قیمت ثابت تعریف نشده است.\n\n"
            "✍️ مبلغ دلخواه خود را وارد کنید.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "✍️ وارد کردن مبلغ دلخواه",
                        callback_data=f"admin:custom:{order['id']}"
                    )
                ]
            ])
        )


# =========================================================
# 📝 اصلاح سفارش توسط مدیر
# =========================================================

async def show_admin_edit_sections(query, order):
    keyboard = [
        [
            InlineKeyboardButton(
                "👤 نام مشتری",
                callback_data=f"admin:section:{order['id']}:name"
            ),
            InlineKeyboardButton(
                "📱 شماره تماس",
                callback_data=f"admin:section:{order['id']}:phone"
            ),
        ]
    ]

    for index, question in enumerate(get_questions(order["service"])):
        keyboard.append([
            InlineKeyboardButton(
                f"✏️ {question['text']}",
                callback_data=f"admin:section:{order['id']}:q{index}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "📝 توضیحات تکمیلی",
            callback_data=f"admin:section:{order['id']}:details"
        )
    ])

    await query.message.reply_text(
        "📝 انتخاب بخش برای اصلاح\n\n"
        "👨‍💼 مشخص کنید مشتری کدام قسمت را باید ویرایش کند.\n\n"
        "💡 پس از انتخاب بخش، دلیل اصلاح را بنویسید.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


def edit_field_title(order, field):
    if field == "name":
        return "👤 نام مشتری"

    if field == "phone":
        return "📱 شماره تماس"

    if field == "details":
        return "📝 توضیحات تکمیلی"

    if field.startswith("q"):
        try:
            index = int(field[1:])
            return get_questions(order["service"])[index]["text"]
        except (ValueError, IndexError):
            return "📝 بخش انتخاب‌شده"

    return "📝 بخش انتخاب‌شده"


# =========================================================
# 🔢 تبدیل مبلغ
# =========================================================

def parse_amount(text):
    digit_map = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
        "01234567890123456789"
    )

    value = str(text).strip().translate(digit_map)
    value = value.replace(",", "")
    value = value.replace("٬", "")
    value = value.replace("تومان", "")
    value = value.replace("ریال", "")
    value = value.replace(" ", "")

    if not value.isdigit():
        return None

    amount = int(value)

    if amount <= 0:
        return None

    return amount


# =========================================================
# ✏️ تکمیل اصلاح مشتری
# =========================================================

async def complete_customer_edit(message, context, order_id):
    order = get_order(order_id)

    if not order:
        await message.reply_text("❌ سفارش پیدا نشد.")
        return

    update_order(
        order_id,
        status="pending_admin",
        edit_reason=None,
        edit_field=None
    )

    context.user_data.pop("customer_edit_wait", None)
    context.user_data.pop("customer_edit_order", None)

    await message.reply_text(
        "✅ تغییرات شما ذخیره شد.\n\n"
        "📨 سفارش دوباره برای بررسی مدیر ارسال شد."
    )

    await send_admin_order(context, order_id)


# =========================================================
# 🧠 دریافت پیام‌های متنی
# =========================================================

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    user = update.effective_user
    text = (message.text or "").strip()

    if not user or not text:
        return

    if await check_banned(update, context):
        return

    # پیام‌های در انتظار مدیر
    admin_wait = context.user_data.get("admin_wait")

    if is_admin(user.id) and admin_wait:
        order_id = admin_wait["order_id"]
        wait_type = admin_wait["type"]
        order = get_order(order_id)

        if not order:
            context.user_data.pop("admin_wait", None)
            await message.reply_text("❌ سفارش پیدا نشد.")
            return

        # مبلغ دلخواه
        if wait_type == "custom_price":
            amount = parse_amount(text)

            if amount is None:
                await message.reply_text(
                    "⚠️ مبلغ معتبر نیست. لطفاً مبلغ مثبت را به تومان وارد کنید."
                )
                return

            context.user_data.pop("admin_wait", None)

            await send_customer_price_options(
                context,
                order_id,
                amount
            )

            await message.reply_text(
                "✅ سه گزینه قیمت برای مشتری ارسال شد.\n\n"
                f"💰 مبلغ مبنای انتخابی شما: {money(amount)}"
            )
            return

        # دلیل اصلاح
        if wait_type == "edit_reason":
            if len(text) < 5:
                await message.reply_text(
                    "⚠️ لطفاً دلیل اصلاح را واضح‌تر بنویسید."
                )
                return

            field = admin_wait["field"]
            context.user_data.pop("admin_wait", None)

            update_order(
                order_id,
                status="needs_edit",
                edit_field=field,
                edit_reason=text
            )

            order = get_order(order_id)
            title = edit_field_title(order, field)

            keyboard = [[
                InlineKeyboardButton(
                    "📝 ویرایش بخش انتخاب‌شده",
                    callback_data=f"custedit:{order_id}"
                )
            ]]

            await context.bot.send_message(
                chat_id=order["user_id"],
                text=(
                    "📝 مدیر درخواست اصلاح بخشی از سفارش شما را ثبت کرده است.\n\n"
                    f"📌 بخش موردنیاز برای ویرایش:\n{title}\n\n"
                    f"💬 دلیل مدیر:\n{text}\n\n"
                    "✏️ لطفاً فقط همان بخش را اصلاح کنید."
                ),
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

            await message.reply_text(
                "✅ درخواست اصلاح به مشتری ارسال شد."
            )
            return

        # دلیل رد سفارش
        if wait_type == "reject_reason":
            if len(text) < 5:
                await message.reply_text(
                    "⚠️ لطفاً دلیل رد سفارش را واضح بنویسید."
                )
                return

            context.user_data.pop("admin_wait", None)

            update_order(
                order_id,
                status="rejected",
                edit_reason=text
            )

            await context.bot.send_message(
                chat_id=order["user_id"],
                text=(
                    "🚫 سفارش شما توسط مدیر رد شد.\n\n"
                    f"🔐 کد سفارش: {order['code']}\n"
                    f"📝 دلیل رد:\n{text}\n\n"
                    "💬 برای پیگیری بیشتر می‌توانید با پشتیبانی ارتباط بگیرید."
                )
            )

            await message.reply_text(
                "✅ سفارش رد شد و دلیل برای مشتری ارسال شد."
            )
            return

        # دلیل مسدودسازی کاربر
        if wait_type == "ban_reason":
            if len(text) < 5:
                await message.reply_text(
                    "⚠️ لطفاً دلیل مسدودسازی را واضح و کامل بنویسید."
                )
                return

            target_user_id = admin_wait["target_user_id"]
            context.user_data.pop("admin_wait", None)

            ban_user(
                target_user_id,
                text,
                user.id
            )

            try:
                await context.bot.send_message(
                    chat_id=target_user_id,
                    text=(
                        "🚫 شما اجازه استفاده از این ربات را ندارید.\n\n"
                        f"📝 دلیل مسدودی:\n{text}\n\n"
                        "💬 در صورت اعتراض، می‌توانید از راه ارتباطی "
                        "پشتیبانی مجموعه پیگیری کنید."
                    )
                )
            except TelegramError:
                logger.warning(
                    "Could not notify banned user %s",
                    target_user_id
                )

            await message.reply_text(
                "✅ کاربر با موفقیت مسدود شد.\n\n"
                f"🆔 آیدی عددی: {target_user_id}\n"
                f"📝 دلیل ثبت‌شده:\n{text}"
            )
            return

    # دریافت متن اصلاح‌شده مشتری
    customer_edit_wait = context.user_data.get(
        "customer_edit_wait"
    )

    if customer_edit_wait:
        order_id = customer_edit_wait["order_id"]
        field = customer_edit_wait["field"]

        order = get_owned_order(order_id, user.id)

        if not order or order["status"] != "needs_edit":
            context.user_data.pop("customer_edit_wait", None)
            await message.reply_text(
                "❌ این سفارش در وضعیت قابل ویرایش نیست."
            )
            return

        if field == "name":
            if len(text) < 3:
                await message.reply_text(
                    "⚠️ لطفاً نام معتبر وارد کنید."
                )
                return

            update_order(order_id, full_name=text)

        elif field == "phone":
            digits = re.sub(r"\D", "", text)

            if not 8 <= len(digits) <= 15:
                await message.reply_text(
                    "⚠️ شماره تلفن معتبر نیست. دوباره وارد کنید."
                )
                return

            update_order(order_id, phone=text)

        elif field == "details":
            if len(text) < 3 and text != "حرفی ندارم":
                await message.reply_text(
                    "⚠️ لطفاً توضیح مرتبط وارد کنید."
                )
                return

            answers = order["answers"]
            answers["details"] = text
            update_order(order_id, answers=answers)

        else:
            await message.reply_text(
                "⚠️ این بخش باید از طریق گزینه‌های ربات ویرایش شود."
            )
            return

        await complete_customer_edit(
            message,
            context,
            order_id
        )
        return

    # فرم ثبت سفارش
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

            await show_question(user.id, context)
            return

        if step == "detail_choice":
            if len(text) < 2:
                await message.reply_text(
                    "⚠️ لطفاً توضیح خود را کامل‌تر بنویسید."
                )
                return

            await finish_details(user.id, context, text)
            return

        if step == "detail_text":
            if len(text) < 2:
                await message.reply_text(
                    "⚠️ لطفاً توضیحات خود را کامل‌تر بنویسید."
                )
                return

            await finish_details(user.id, context, text)
            return

    # پیگیری
    if context.user_data.get("tracking_wait"):
        await handle_tracking_text(
            message,
            user,
            context,
            text
        )
        return

    # پشتیبانی
    if context.user_data.get("support_wait"):
        await send_support_message(
            message,
            user,
            context,
            text
        )
        return

    await message.reply_text(
        "🤔 درخواست شما مشخص نیست.\n\n"
        "📚 برای راهنما از /help استفاده کنید."
    )


# =========================================================
# 🧾 دریافت رسید پرداخت
# =========================================================

async def receive_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    user = update.effective_user

    if not user:
        return

    if await check_banned(update, context):
        return

    selected_order_id = context.user_data.get(
        "awaiting_receipt_order"
    )

    order = None

    if selected_order_id:
        order = get_owned_order(
            selected_order_id,
            user.id
        )

        if not order or order["status"] != "quote_accepted":
            order = None

    if not order:
        orders = get_user_orders(user.id, limit=30)

        waiting_orders = [
            item for item in orders
            if item["status"] == "quote_accepted"
        ]

        if len(waiting_orders) == 1:
            order = waiting_orders[0]

        elif len(waiting_orders) > 1:
            await message.reply_text(
                "⚠️ شما چند سفارش منتظر رسید دارید.\n\n"
                "📦 ابتدا از بخش «مشاهده سفارش‌های من» "
                "سفارش موردنظر را انتخاب کنید و سپس رسید را بفرستید."
            )
            return

    if not order:
        await message.reply_text(
            "⚠️ سفارش فعالی که منتظر رسید پرداخت باشد پیدا نشد.\n\n"
            "📦 وضعیت سفارش‌ها را از بخش «مشاهده سفارش‌های من» بررسی کنید."
        )
        return

    # دو دکمه موردنظر مدیر
    keyboard = [
        [
            InlineKeyboardButton(
                "✅ تأیید رسید",
                callback_data=f"admin:receipt_ok:{order['id']}"
            )
        ],
        [
            InlineKeyboardButton(
                "🚫 مسدود کردن کاربر با ذکر دلیل",
                callback_data=f"admin:ban:{order['id']}"
            )
        ],
    ]

    caption = (
        "🧾 رسید پرداخت جدید\n\n"
        f"🔐 کد سفارش: {order['code']}\n"
        f"👤 مشتری: {order['full_name']}\n"
        f"🆔 شناسه کاربر: {order['user_id']}\n"
        f"💰 مبلغ: {money(order['customer_price'])}\n\n"
        "👨‍💼 لطفاً رسید را بررسی کنید."
    )

    try:
        # رسید به صورت یک پیام همراه دکمه برای مدیر ارسال می‌شود.
        if message.photo:
            await context.bot.send_photo(
                chat_id=ADMIN_ID,
                photo=message.photo[-1].file_id,
                caption=caption,
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

        elif message.document:
            await context.bot.send_document(
                chat_id=ADMIN_ID,
                document=message.document.file_id,
                caption=caption,
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

        else:
            await message.reply_text(
                "⚠️ لطفاً تصویر یا فایل رسید را ارسال کنید."
            )
            return

        update_order(
            order["id"],
            status="receipt_sent"
        )

        context.user_data.pop(
            "awaiting_receipt_order",
            None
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
# 🧠 مدیریت دکمه‌های ربات
# =========================================================

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    data = query.data or ""

    # مدیر محدودیت کلیک مشتری را ندارد
    if not is_admin(user.id):

        # کاربر مسدودشده اجازه استفاده از دکمه‌ها را ندارد
        ban = get_ban(user.id)

        if ban:
            await query.answer(
                "🚫 شما اجازه استفاده از این ربات را ندارید.",
                show_alert=True
            )

            try:
                await query.message.reply_text(
                    "🚫 شما اجازه استفاده از این ربات را ندارید.\n\n"
                    f"📝 دلیل مسدودی:\n{ban['reason']}"
                )
            except TelegramError:
                pass

            return

        # محدودیت کلیک روی هر دکمه
        if not await check_button_limit(query):
            return

    await query.answer()

    # -----------------------------------------------------
    # بررسی عضویت کانال
    # -----------------------------------------------------

    if data == "check_join":
        if await is_member(context, user.id):
            await query.message.reply_text(
                "✅ عضویت شما تأیید شد."
            )
            await show_main_menu(user.id, context)
        else:
            await query.message.reply_text(
                "⚠️ هنوز عضویت شما تأیید نشده است."
            )
        return

    # -----------------------------------------------------
    # دکمه‌های مدیر
    # -----------------------------------------------------

    if data.startswith("admin:"):
        if not is_admin(user.id):
            await query.message.reply_text(
                "⛔️ این بخش مخصوص مدیر است."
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

        # اعلام قیمت
        if action == "approve":
            if order["status"] != "pending_admin":
                await query.message.reply_text(
                    "⚠️ این سفارش قبلاً بررسی شده است."
                )
                return

            await show_admin_price_menu(query, order)
            return

        # انتخاب قیمت آماده
        if action == "price":
            if order["service"] != "site":
                await query.message.reply_text(
                    "⚠️ این گزینه فقط برای طراحی سایت است."
                )
                return

            if order["status"] != "pending_admin":
                await query.message.reply_text(
                    "⚠️ این سفارش در وضعیت قابل قیمت‌گذاری نیست."
                )
                return

            if len(parts) != 4:
                return

            try:
                index = int(parts[3])
            except ValueError:
                return

            prices = get_admin_site_prices(order)

            if not 0 <= index < len(prices):
                return

            amount = prices[index]

            await send_customer_price_options(
                context,
                order_id,
                amount
            )

            await query.message.reply_text(
                "✅ سه گزینه قیمت برای مشتری ارسال شد.\n\n"
                f"💰 مبلغ انتخابی شما: {money(amount)}\n"
                f"💰 گزینه دوم مشتری: {money(amount + 500_000)}\n"
                f"💰 گزینه سوم مشتری: {money(amount + 1_000_000)}"
            )
            return

        # قیمت دلخواه
        if action == "custom":
            if order["status"] != "pending_admin":
                await query.message.reply_text(
                    "⚠️ این سفارش در وضعیت قابل قیمت‌گذاری نیست."
                )
                return

            context.user_data["admin_wait"] = {
                "type": "custom_price",
                "order_id": order_id,
            }

            await query.message.reply_text(
                "✍️ لطفاً مبلغ دلخواه را به تومان وارد کنید:\n\n"
                "📌 فقط عدد وارد کنید؛ مثلاً ۸۰۰۰۰۰۰"
            )
            return

        # اصلاح سفارش
        if action == "edit":
            if order["status"] != "pending_admin":
                await query.message.reply_text(
                    "⚠️ این سفارش در وضعیت قابل اصلاح نیست."
                )
                return

            await show_admin_edit_sections(query, order)
            return

        if action == "section":
            if order["status"] != "pending_admin":
                await query.message.reply_text(
                    "⚠️ این سفارش در وضعیت قابل اصلاح نیست."
                )
                return

            if len(parts) != 4:
                return

            field = parts[3]

            valid_fields = {"name", "phone", "details"}

            if field.startswith("q"):
                try:
                    question_index = int(field[1:])
                    questions = get_questions(order["service"])

                    if not 0 <= question_index < len(questions):
                        return
                except ValueError:
                    return

            elif field not in valid_fields:
                return

            context.user_data["admin_wait"] = {
                "type": "edit_reason",
                "order_id": order_id,
                "field": field,
            }

            title = edit_field_title(order, field)

            await query.message.reply_text(
                "📝 بخش موردنظر انتخاب شد:\n"
                f"{title}\n\n"
                "✍️ حالا دلیل درخواست اصلاح را بنویسید.\n"
                "📨 این دلیل برای مشتری ارسال می‌شود."
            )
            return

        # رد سفارش
        if action == "reject":
            if order["status"] != "pending_admin":
                await query.message.reply_text(
                    "⚠️ این سفارش در وضعیت قابل رد نیست."
                )
                return

            context.user_data["admin_wait"] = {
                "type": "reject_reason",
                "order_id": order_id,
            }

            await query.message.reply_text(
                "🚫 برای رد سفارش باید دلیل بنویسید.\n\n"
                "✍️ لطفاً دلیل رد را وارد کنید تا برای مشتری ارسال شود."
            )
            return

        # تأیید رسید
        if action == "receipt_ok":
            if order["status"] != "receipt_sent":
                await query.message.reply_text(
                    "⚠️ این رسید در وضعیت قابل تأیید نیست."
                )
                return

            update_order(order_id, status="paid")

            await context.bot.send_message(
                chat_id=order["user_id"],
                text=(
                    "✅ پرداخت سفارش شما تأیید شد.\n\n"
                    f"🔐 کد سفارش: {order['code']}\n"
                    "🎉 سفارش شما وارد مرحله انجام شد."
                )
            )

            await query.message.reply_text(
                "✅ رسید تأیید شد و به مشتری اطلاع داده شد."
            )
            return

        # شروع مسدودسازی با دلیل
        if action == "ban":
            if order["status"] != "receipt_sent":
                await query.message.reply_text(
                    "⚠️ این رسید در وضعیت قابل بررسی نیست."
                )
                return

            context.user_data["admin_wait"] = {
                "type": "ban_reason",
                "order_id": order_id,
                "target_user_id": order["user_id"],
            }

            await query.message.reply_text(
                "🚫 مسدودسازی کاربر\n\n"
                f"👤 مشتری: {order['full_name']}\n"
                f"🆔 آیدی عددی: {order['user_id']}\n\n"
                "✍️ لطفاً دلیل مسدودسازی را بنویسید.\n"
                "مثلاً: ارسال رسید جعلی"
            )
            return

    # -----------------------------------------------------
    # بررسی عضویت کاربران
    # -----------------------------------------------------

    if not await is_member(context, user.id):
        await ask_to_join(user.id, context)
        return

    # -----------------------------------------------------
    # منوی اصلی
    # -----------------------------------------------------

    if data == "menu:home":
        context.user_data.clear()
        await show_main_menu(user.id, context)
        return

    if data == "menu:site":
        await begin_form(user.id, context, "site")
        return

    if data == "menu:bot":
        await begin_form(user.id, context, "bot")
        return

    if data == "menu:myorders":
        await show_my_orders(user.id, user.id, context)
        return

    if data == "menu:support":
        context.user_data["support_wait"] = True
        await query.message.reply_text(
            "💬 لطفاً پیام خود را برای پشتیبانی ارسال کنید."
        )
        return

    # جزئیات سفارش
    if data.startswith("myorder:"):
        try:
            order_id = int(data.split(":")[1])
        except (ValueError, IndexError):
            return

        order = get_owned_order(order_id, user.id)

        if not order:
            await query.message.reply_text(
                "❌ این سفارش متعلق به حساب شما نیست یا پیدا نشد."
            )
            return

        await show_order_details(query, order)
        return

    # پاسخ به سؤال‌های فرم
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

        form["answers"][question["key"]] = (
            question["options"][option_index]
        )

        form["index"] += 1

        await show_question(user.id, context)
        return

    # توضیحات تکمیلی
    if data == "detail:yes":
        form = context.user_data.get("form")

        if not form or form.get("step") != "detail_choice":
            return

        await ask_details_text(user.id, context)
        return

    if data == "detail:no":
        form = context.user_data.get("form")

        if not form or form.get("step") != "detail_choice":
            return

        await finish_details(
            user.id,
            context,
            "حرفی ندارم"
        )
        return

    # ثبت نهایی یا لغو سفارش
    if data == "form:submit":
        await submit_form(update, context)
        return

    if data == "form:cancel":
        form = context.user_data.get("form")

        if not form or form.get("step") != "review":
            await query.message.reply_text(
                "⚠️ لغو سفارش فقط در مرحله نهایی امکان‌پذیر است."
            )
            return

        context.user_data.pop("form", None)

        await query.message.reply_text(
            "🚫 سفارش شما قبل از ارسال برای بررسی لغو شد."
        )

        await show_main_menu(user.id, context)
        return

    # انتخاب قیمت توسط مشتری
    if data.startswith("clientprice:"):
        parts = data.split(":")

        if len(parts) != 3:
            return

        try:
            order_id = int(parts[1])
        except ValueError:
            return

        order = get_owned_order(order_id, user.id)

        if not order or order["status"] != "price_sent":
            await query.message.reply_text(
                "⚠️ این پیشنهاد قیمت دیگر فعال نیست."
            )
            return

        choice = parts[2]

        if choice == "no":
            update_order(order_id, status="declined")

            await query.message.reply_text(
                "❌ پیشنهاد قیمت رد شد.\n\n"
                "💬 برای ادامه کار می‌توانید با پشتیبانی ارتباط بگیرید."
            )

            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=(
                    "ℹ️ مشتری پیشنهاد قیمت را رد کرد.\n\n"
                    f"🔐 کد سفارش: {order['code']}\n"
                    f"🆔 شناسه مشتری: {user.id}"
                )
            )
            return

        try:
            index = int(choice)
        except ValueError:
            return

        if not 0 <= index < 3:
            return

        base = order.get("quote_base")

        if not base:
            await query.message.reply_text(
                "⚠️ مبلغ سفارش پیدا نشد. با پشتیبانی تماس بگیرید."
            )
            return

        amount = base + index * 500_000

        update_order(
            order_id,
            status="quote_accepted",
            customer_price=amount,
            quote_amount=amount
        )

        updated = get_order(order_id)

        await query.message.reply_text(
            f"✅ گزینه {index + 1} انتخاب شد.\n"
            f"💰 مبلغ انتخابی: {money(amount)}"
        )

        await send_payment_info(
            user.id,
            context,
            updated
        )
        return

    # انتخاب سفارش برای ارسال رسید
    if data.startswith("receiptorder:"):
        try:
            order_id = int(data.split(":")[1])
        except (ValueError, IndexError):
            return

        order = get_owned_order(order_id, user.id)

        if not order or order["status"] != "quote_accepted":
            await query.message.reply_text(
                "⚠️ این سفارش در حال حاضر منتظر رسید پرداخت نیست."
            )
            return

        context.user_data["awaiting_receipt_order"] = order_id

        await query.message.reply_text(
            "🧾 این سفارش برای دریافت رسید انتخاب شد.\n\n"
            f"🔐 کد سفارش: {order['code']}\n"
            f"💰 مبلغ: {money(order['customer_price'])}\n\n"
            "📸 حالا تصویر یا فایل رسید پرداخت را ارسال کنید."
        )
        return

    # شروع ویرایش سفارش توسط مشتری
    if data.startswith("custedit:"):
        try:
            order_id = int(data.split(":")[1])
        except (ValueError, IndexError):
            return

        order = get_owned_order(order_id, user.id)

        if not order or order["status"] != "needs_edit":
            await query.message.reply_text(
                "⚠️ این سفارش در وضعیت قابل ویرایش نیست."
            )
            return

        field = order.get("edit_field")

        if not field:
            await query.message.reply_text(
                "⚠️ بخش موردنیاز برای ویرایش مشخص نیست. با پشتیبانی تماس بگیرید."
            )
            return

        context.user_data["customer_edit_order"] = order_id

        if field.startswith("q"):
            try:
                question_index = int(field[1:])
            except ValueError:
                return

            questions = get_questions(order["service"])

            if not 0 <= question_index < len(questions):
                return

            question = questions[question_index]
            keyboard = []

            for option_index, option in enumerate(question["options"]):
                keyboard.append([
                    InlineKeyboardButton(
                        option,
                        callback_data=f"copt:{order_id}:{option_index}"
                    )
                ])

            await query.message.reply_text(
                "✏️ لطفاً پاسخ جدید این بخش را انتخاب کنید:\n\n"
                f"{question['text']}",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return

        prompts = {
            "name": "👤 نام و نام خانوادگی جدید را وارد کنید:",
            "phone": "📱 شماره تلفن جدید را وارد کنید:",
            "details": "📝 توضیحات تکمیلی جدید را وارد کنید:",
        }

        if field not in prompts:
            return

        context.user_data["customer_edit_wait"] = {
            "order_id": order_id,
            "field": field,
        }

        await query.message.reply_text(prompts[field])
        return

    # انتخاب پاسخ جدید سؤال اصلاح‌شده
    if data.startswith("copt:"):
        parts = data.split(":")

        if len(parts) != 3:
            return

        try:
            order_id = int(parts[1])
            option_index = int(parts[2])
        except ValueError:
            return

        order = get_owned_order(order_id, user.id)

        if not order or order["status"] != "needs_edit":
            return

        field = order.get("edit_field", "")

        if not field.startswith("q"):
            return

        try:
            question_index = int(field[1:])
        except ValueError:
            return

        questions = get_questions(order["service"])

        if not 0 <= question_index < len(questions):
            return

        question = questions[question_index]

        if not 0 <= option_index < len(question["options"]):
            return

        answers = order["answers"]
        answers[question["key"]] = question["options"][option_index]

        update_order(order_id, answers=answers)

        await complete_customer_edit(
            query.message,
            context,
            order_id
        )
        return


# =========================================================
# 🚀 اجرای ربات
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

    application.add_handler(
        CommandHandler("myorders", myorders)
    )

    application.add_handler(
        CommandHandler("reply", reply_command)
    )

    application.add_handler(
        CallbackQueryHandler(button_handler)
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text
        )
    )

    application.add_handler(
        MessageHandler(
            filters.PHOTO | filters.Document.ALL,
            receive_receipt
        )
    )

    logger.info("SiteYar bot started.")

    application.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
