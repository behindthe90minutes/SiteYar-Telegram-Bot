
import os
import sqlite3
import secrets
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

# =========================
# تنظیمات
# =========================

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_USERNAME = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

PRODUCTS_URL = "https://behindthe90minutes.github.io/siteyar/"

IBAN = "IR590560611827016156451201"
IBAN_OWNER = "امیرپارسا فتحی"

DB_NAME = "siteyar.db"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# =========================
# دیتابیس
# =========================

def db_connect():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db_connect()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE,
            user_id INTEGER,
            first_name TEXT,
            last_name TEXT,
            phone TEXT,
            service TEXT,
            amount TEXT,
            status TEXT DEFAULT 'created',
            receipt_file_id TEXT,
            created_at TEXT
        )
    """)

    # اضافه کردن ستون‌های موردنیاز در دیتابیس‌های قدیمی
    existing = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(orders)").fetchall()
    }

    required_columns = {
        "user_id": "INTEGER",
        "first_name": "TEXT",
        "last_name": "TEXT",
        "phone": "TEXT",
        "service": "TEXT",
        "amount": "TEXT",
        "status": "TEXT DEFAULT 'created'",
        "receipt_file_id": "TEXT",
        "created_at": "TEXT",
    }

    for column, definition in required_columns.items():
        if column not in existing:
            conn.execute(
                f"ALTER TABLE orders ADD COLUMN {column} {definition}"
            )

    conn.commit()
    conn.close()


def get_order(code):
    conn = db_connect()
    order = conn.execute(
        "SELECT * FROM orders WHERE code = ?",
        (code.strip(),)
    ).fetchone()
    conn.close()
    return order


def create_order(user_id, first_name, last_name, phone, service, amount="توافقی"):
    code = "SY-" + secrets.token_hex(4).upper()

    conn = db_connect()
    conn.execute("""
        INSERT INTO orders (
            code, user_id, first_name, last_name,
            phone, service, amount, status, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        code,
        user_id,
        first_name,
        last_name,
        phone,
        service,
        amount,
        "created",
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    ))
    conn.commit()
    conn.close()

    return code


def update_order_status(order_id, status):
    conn = db_connect()
    conn.execute(
        "UPDATE orders SET status = ? WHERE id = ?",
        (status, order_id)
    )
    conn.commit()
    conn.close()


def save_receipt(order_id, file_id):
    conn = db_connect()
    conn.execute("""
        UPDATE orders
        SET receipt_file_id = ?, status = ?
        WHERE id = ?
    """, (file_id, "receipt_submitted", order_id))
    conn.commit()
    conn.close()


# =========================
# عضویت اجباری
# =========================

async def is_member(context, user_id):
    try:
        member = await context.bot.get_chat_member(
            CHANNEL_USERNAME,
            user_id
        )
        return member.status in ("member", "administrator", "creator")
    except Exception as error:
        logger.warning("Membership check failed: %s", error)
        return False


async def require_membership(update, context):
    user = update.effective_user

    if await is_member(context, user.id):
        return True

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("عضویت در کانال", url=CHANNEL_LINK)],
        [InlineKeyboardButton("بررسی عضویت", callback_data="check_membership")],
    ])

    message = update.effective_message
    if message:
        await message.reply_text(
            "برای استفاده از ربات، ابتدا در کانال ما عضو شوید.",
            reply_markup=keyboard
        )

    return False


# =========================
# منوها
# =========================

def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📝 ثبت سفارش", callback_data="menu:register"),
            InlineKeyboardButton("💳 تکمیل سفارش", callback_data="menu:complete"),
        ],
        [
            InlineKeyboardButton("🔎 پیگیری سفارش", callback_data="menu:track"),
            InlineKeyboardButton("💬 پشتیبانی", callback_data="menu:support"),
        ],
    ])


def registration_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🌐 طراحی سایت", callback_data="register:design"),
            InlineKeyboardButton("🤖 ساخت ربات", callback_data="register:bot"),
        ],
        [
            InlineKeyboardButton(
                "🛍 خرید محصولات",
                url=PRODUCTS_URL
            )
        ],
        [
            InlineKeyboardButton("🔙 بازگشت", callback_data="menu:home")
        ],
    ])


async def show_menu(update, context):
    message = update.effective_message
    if message:
        await message.reply_text(
            "به ربات SiteYar خوش آمدید.\n\n"
            "لطفاً یکی از گزینه‌های زیر را انتخاب کنید:",
            reply_markup=main_menu_keyboard()
        )


# =========================
# شروع ربات
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_membership(update, context):
        return

    context.user_data.clear()
    await show_menu(update, context)


# =========================
# ثبت سفارش طراحی سایت و ربات
# =========================

QUESTIONS = {
    "design": [
        {
            "text": "🌐 چه نوع سایتی نیاز دارید؟",
            "options": [
                "شخصی",
                "شرکتی",
                "فروشگاهی",
                "خبری",
                "لندینگ پیج",
                "سایر",
            ],
        },
        {
            "text": "⚙️ چه امکاناتی نیاز دارید؟",
            "options": [
                "فروش آنلاین",
                "مقالات",
                "پنل مدیریت",
                "فرم تماس",
                "درگاه پرداخت",
                "سایر",
            ],
        },
        {
            "text": "💰 بودجه تقریبی شما چقدر است؟",
            "options": [
                "۷ تا ۱۰ میلیون",
                "۱۰ تا ۱۵ میلیون",
                "۱۵ تا ۲۰ میلیون",
                "بیشتر از ۲۰ میلیون",
            ],
        },
        {
            "text": "⏳ چه زمانی برای تحویل مدنظر دارید؟",
            "options": [
                "فوری",
                "یک هفته",
                "دو هفته",
                "زمان خاصی ندارم",
            ],
        },
    ],
    "bot": [
        {
            "text": "🤖 چه نوع رباتی نیاز دارید؟",
            "options": [
                "پشتیبانی",
                "فروشگاهی",
                "مدیریت گروه",
                "عضویت",
                "اختصاصی",
                "سایر",
            ],
        },
        {
            "text": "⚙️ چه امکاناتی نیاز دارید؟",
            "options": [
                "منوی دکمه‌ای",
                "ذخیره اطلاعات",
                "پرداخت",
                "پنل مدیریت",
                "پیام خودکار",
                "سایر",
            ],
        },
        {
            "text": "💰 بودجه تقریبی شما چقدر است؟",
            "options": [
                "۷ تا ۱۰ میلیون",
                "۱۰ تا ۱۵ میلیون",
                "۱۵ تا ۲۰ میلیون",
                "بیشتر از ۲۰ میلیون",
            ],
        },
        {
            "text": "⏳ چه زمانی برای تحویل مدنظر دارید؟",
            "options": [
                "فوری",
                "یک هفته",
                "دو هفته",
                "زمان خاصی ندارم",
            ],
        },
    ],
}


def make_option_keyboard(options, prefix, index):
    rows = []
    row = []

    for option in options:
        row.append(
            InlineKeyboardButton(
                option,
                callback_data=f"{prefix}:{index}:{option}"
            )
        )

        if len(row) == 2:
            rows.append(row)
            row = []

    if row:
        rows.append(row)

    return InlineKeyboardMarkup(rows)


async def ask_registration_question(message, context):
    order_type = context.user_data["order_type"]
    index = context.user_data["question_index"]
    questions = QUESTIONS[order_type]

    if index >= len(questions):
        context.user_data["registration_state"] = "name"
        await message.reply_text("👤 لطفاً نام و نام خانوادگی خود را وارد کنید:")
        return

    question = questions[index]

    # دکمه نمونه سایت فقط در سؤال نوع سایت نمایش داده می‌شود.
    keyboard = make_option_keyboard(
        question["options"],
        "regans",
        index
    )

    if order_type == "design" and index == 0:
        keyboard = InlineKeyboardMarkup(
            keyboard.inline_keyboard + [[
                InlineKeyboardButton(
                    "🔗 مشاهده نمونه سایت ۲",
                    url=PRODUCTS_URL
                )
            ]]
        )

    await message.reply_text(
        question["text"],
        reply_markup=keyboard
    )


async def begin_registration(update, context, order_type):
    context.user_data.clear()
    context.user_data["order_type"] = order_type
    context.user_data["question_index"] = 0
    context.user_data["answers"] = {}
    context.user_data["registration_state"] = "questions"

    await ask_registration_question(
        update.effective_message,
        context
    )


async def finish_registration(update, context):
    answers = context.user_data.get("answers", {})
    order_type = context.user_data.get("order_type", "design")

    service_name = (
        "طراحی سایت"
        if order_type == "design"
        else "ساخت ربات"
    )

    details = "\n".join(
        f"• {key}: {value}"
        for key, value in answers.items()
    )

    first_name = context.user_data.get("first_name", "")
    last_name = context.user_data.get("last_name", "")
    phone = context.user_data.get("phone", "")

    code = create_order(
        user_id=update.effective_user.id,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        service=service_name + "\n" + details,
    )

    await update.effective_message.reply_text(
        "✅ درخواست شما ثبت شد.\n\n"
        f"🧾 کد پیگیری: `{code}`\n\n"
        "این کد را برای پیگیری سفارش نگه دارید.\n"
        "برای پرداخت، از بخش «تکمیل سفارش» استفاده کنید.",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard()
    )

    if ADMIN_ID:
        try:
            await context.bot.send_message(
                ADMIN_ID,
                "🆕 سفارش جدید ثبت شد.\n\n"
                f"نام: {first_name} {last_name}\n"
                f"تلفن: {phone}\n"
                f"خدمت: {service_name}\n"
                f"{details}\n\n"
                f"کد سفارش: {code}"
            )
        except Exception as error:
            logger.warning("Admin notification failed: %s", error)

    context.user_data.clear()


# =========================
# تکمیل سفارش و پرداخت
# =========================

async def begin_complete(update, context):
    context.user_data.clear()
    context.user_data["state"] = "waiting_order_code"

    await update.effective_message.reply_text(
        "💳 برای تکمیل سفارش، کدی را که دریافت کرده‌اید وارد کنید:"
    )


async def validate_payment_code(update, context, code):
    order = get_order(code)

    if not order:
        await update.effective_message.reply_text(
            "❌ این کد در سیستم ثبت نشده است.\n"
            "لطفاً کد را بررسی و دوباره وارد کنید."
        )
        return

    if order["status"] == "paid":
        await update.effective_message.reply_text(
            "✅ پرداخت این سفارش قبلاً تأیید شده است."
        )
        context.user_data.clear()
        return

    if order["status"] == "receipt_submitted":
        await update.effective_message.reply_text(
            "⏳ تصویر رسید این سفارش قبلاً ارسال شده و در انتظار بررسی مدیر است."
        )
        context.user_data.clear()
        return

    context.user_data["state"] = "waiting_receipt"
    context.user_data["payment_order_id"] = order["id"]
    context.user_data["payment_code"] = code.strip()

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📋 کپی شبا",
                copy_text=CopyTextButton(text=IBAN)
            )
        ]
    ])

    await update.effective_message.reply_text(
        "✅ کد سفارش شما معتبر است.\n\n"
        f"👤 به نام: {IBAN_OWNER}\n\n"
        "برای دریافت شماره شبا، دکمه زیر را بزنید.\n"
        "سپس تصویر رسید پرداخت را همین‌جا ارسال کنید.",
        reply_markup=keyboard
    )


# =========================
# پیگیری سفارش
# =========================

async def begin_tracking(update, context):
    context.user_data.clear()
    context.user_data["state"] = "waiting_track_code"

    await update.effective_message.reply_text(
        "🔎 لطفاً کد پیگیری سفارش خود را وارد کنید:"
    )


async def track_order(update, context, code):
    order = get_order(code)

    if not order:
        await update.effective_message.reply_text(
            "❌ سفارشی با این کد پیدا نشد."
        )
        return

    status_names = {
        "created": "ثبت شده",
        "receipt_submitted": "رسید ارسال شده و در انتظار بررسی",
        "paid": "پرداخت تأیید شده",
        "payment_rejected": "رسید نیاز به بررسی مجدد دارد",
    }

    status = status_names.get(order["status"], order["status"])

    await update.effective_message.reply_text(
        "📦 وضعیت سفارش شما:\n\n"
        f"🧾 کد: {order['code']}\n"
        f"🛠 خدمت: {order['service']}\n"
        f"💰 مبلغ: {order['amount'] or 'توافقی'}\n"
        f"📌 وضعیت: {status}"
    )


# =========================
# پشتیبانی
# =========================

async def begin_support(update, context):
    context.user_data.clear()
    context.user_data["state"] = "waiting_support"

    await update.effective_message.reply_text(
        "💬 پیام خود را برای پشتیبانی ارسال کنید."
    )


# =========================
# مدیریت دکمه‌ها
# =========================

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if not await is_member(context, update.effective_user.id):
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("عضویت در کانال", url=CHANNEL_LINK)],
            [InlineKeyboardButton("بررسی عضویت", callback_data="check_membership")],
        ])
        await query.message.reply_text(
            "برای استفاده از ربات ابتدا عضو کانال شوید.",
            reply_markup=keyboard
        )
        return

    data = query.data

    if data == "check_membership":
        if await is_member(context, update.effective_user.id):
            await query.message.reply_text(
                "✅ عضویت شما تأیید شد."
            )
            await show_menu(update, context)
        else:
            await query.message.reply_text(
                "❌ هنوز عضویت شما تأیید نشده است."
            )
        return

    if data == "menu:home":
        context.user_data.clear()
        await show_menu(update, context)
        return

    if data == "menu:register":
        context.user_data.clear()
        await query.message.reply_text(
            "📝 نوع سفارش خود را انتخاب کنید:",
            reply_markup=registration_keyboard()
        )
        return

    if data == "menu:complete":
        await begin_complete(update, context)
        return

    if data == "menu:track":
        await begin_tracking(update, context)
        return

    if data == "menu:support":
        await begin_support(update, context)
        return

    if data == "register:design":
        await begin_registration(update, context, "design")
        return

    if data == "register:bot":
        await begin_registration(update, context, "bot")
        return

    if data.startswith("regans:"):
        try:
            _, index_text, value = data.split(":", 2)
            index = int(index_text)
        except ValueError:
            await query.message.reply_text("خطا در دریافت گزینه. دوباره تلاش کنید.")
            return

        if context.user_data.get("registration_state") != "questions":
            return

        current_index = context.user_data.get("question_index")

        # جلوگیری از انتخاب دکمه‌های قدیمی سؤال‌های قبلی
        if current_index != index:
            await query.answer(
                "این سؤال قبلاً پاسخ داده شده است.",
                show_alert=True
            )
            return

        order_type = context.user_data.get("order_type")
        questions = QUESTIONS.get(order_type, [])

        if index < 0 or index >= len(questions):
            return

        question_text = questions[index]["text"]
        key = question_text

        context.user_data["answers"][key] = value
        context.user_data["question_index"] = index + 1

        await ask_registration_question(query.message, context)
        return

    if data == "details:yes":
        context.user_data["registration_state"] = "details"
        await query.message.reply_text(
            "✍️ توضیحات بیشتر خود را ارسال کنید:"
        )
        return

    if data == "details:no":
        context.user_data["answers"]["توضیحات تکمیلی"] = "ندارم"
        await finish_registration(update, context)
        return

    if data.startswith("receipt:"):
        if update.effective_user.id != ADMIN_ID:
            return

        _, action, order_id_text = data.split(":")
        order_id = int(order_id_text)

        if action == "approve":
            update_order_status(order_id, "paid")
            await query.message.reply_text("✅ پرداخت تأیید شد.")

            conn = db_connect()
            order = conn.execute(
                "SELECT user_id, code FROM orders WHERE id = ?",
                (order_id,)
            ).fetchone()
            conn.close()

            if order and order["user_id"]:
                await context.bot.send_message(
                    order["user_id"],
                    f"✅ پرداخت سفارش {order['code']} تأیید شد."
                )

        elif action == "reject":
            update_order_status(order_id, "payment_rejected")
            await query.message.reply_text("❌ رسید رد شد.")

            conn = db_connect()
            order = conn.execute(
                "SELECT user_id, code FROM orders WHERE id = ?",
                (order_id,)
            ).fetchone()
            conn.close()

            if order and order["user_id"]:
                await context.bot.send_message(
                    order["user_id"],
                    f"❌ رسید سفارش {order['code']} تأیید نشد. "
                    "لطفاً با پشتیبانی تماس بگیرید."
                )
        return


# =========================
# دریافت پیام‌های متنی
# =========================

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_membership(update, context):
        return

    text = update.message.text.strip()
    state = context.user_data.get("state")
    registration_state = context.user_data.get("registration_state")

    # کد تکمیل سفارش
    if state == "waiting_order_code":
        await validate_payment_code(update, context, text)
        return

    # کد پیگیری
    if state == "waiting_track_code":
        await track_order(update, context, text)
        context.user_data.clear()
        return

    # دریافت توضیحات بیشتر سفارش
    if registration_state == "details":
        context.user_data["answers"]["توضیحات تکمیلی"] = text
        await finish_registration(update, context)
        return

    # دریافت نام
    if registration_state == "name":
        parts = text.split(maxsplit=1)
        context.user_data["first_name"] = parts[0]
        context.user_data["last_name"] = parts[1] if len(parts) > 1 else ""
        context.user_data["registration_state"] = "phone"

        await update.message.reply_text(
            "📱 لطفاً شماره تماس خود را وارد کنید:"
        )
        return

    # دریافت شماره تماس
    if registration_state == "phone":
        context.user_data["phone"] = text
        context.user_data["registration_state"] = "details_choice"

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("دارم ✍️", callback_data="details:yes"),
                InlineKeyboardButton("حرفی ندارم ✅", callback_data="details:no"),
            ]
        ])

        await update.message.reply_text(
            "📝 توضیحات بیشتری دارید؟",
            reply_markup=keyboard
        )
        return

    # پشتیبانی
    if state == "waiting_support":
        if not ADMIN_ID:
            await update.message.reply_text(
                "در حال حاضر امکان ارسال پیام به پشتیبانی وجود ندارد."
            )
            return

        user = update.effective_user

        await context.bot.send_message(
            ADMIN_ID,
            "📩 پیام جدید پشتیبانی\n\n"
            f"نام: {user.full_name}\n"
            f"شناسه کاربر: {user.id}\n\n"
            f"پیام:\n{text}\n\n"
            f"برای پاسخ:\n/reply {user.id} متن پاسخ"
        )

        await update.message.reply_text(
            "✅ پیام شما برای پشتیبانی ارسال شد."
        )
        context.user_data.clear()
        return

    await update.message.reply_text(
        "لطفاً از منوی اصلی یک گزینه انتخاب کنید.",
        reply_markup=main_menu_keyboard()
    )


# =========================
# دریافت تصویر رسید
# =========================

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_membership(update, context):
        return

    if context.user_data.get("state") != "waiting_receipt":
        await update.message.reply_text(
            "برای ارسال رسید، ابتدا از بخش «تکمیل سفارش» کد سفارش خود را وارد کنید."
        )
        return

    order_id = context.user_data.get("payment_order_id")
    code = context.user_data.get("payment_code")

    if not order_id or not code:
        await update.message.reply_text(
            "اطلاعات سفارش پیدا نشد. لطفاً دوباره از بخش تکمیل سفارش شروع کنید."
        )
        context.user_data.clear()
        return

    file_id = update.message.photo[-1].file_id
    save_receipt(order_id, file_id)

    await update.message.reply_text(
        "✅ تصویر رسید شما دریافت شد.\n"
        "پس از بررسی مدیر، نتیجه برای شما ارسال می‌شود.",
        reply_markup=main_menu_keyboard()
    )

    if ADMIN_ID:
        order = get_order(code)
        user = update.effective_user

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "✅ تأیید پرداخت",
                    callback_data=f"receipt:approve:{order_id}"
                ),
                InlineKeyboardButton(
                    "❌ رد رسید",
                    callback_data=f"receipt:reject:{order_id}"
                ),
            ]
        ])

        await context.bot.send_photo(
            chat_id=ADMIN_ID,
            photo=file_id,
            caption=(
                "🧾 رسید پرداخت جدید\n\n"
                f"کد سفارش: {code}\n"
                f"نام: {user.full_name}\n"
                f"شناسه کاربر: {user.id}\n"
                f"خدمت: {order['service'] if order else 'نامشخص'}"
            ),
            reply_markup=keyboard
        )

    context.user_data.clear()


# =========================
# دستورات مدیر
# =========================

async def add_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return

    raw = update.message.text.partition(" ")[2].strip()

    if not raw:
        await update.message.reply_text(
            "فرمت دستور:\n"
            "/addorder CODE | first | last | phone | service | amount"
        )
        return

    parts = [part.strip() for part in raw.split("|")]

    if len(parts) != 6:
        await update.message.reply_text(
            "❌ اطلاعات ناقص است.\n\n"
            "فرمت صحیح:\n"
            "/addorder CODE | first | last | phone | service | amount"
        )
        return

    code, first, last, phone, service, amount = parts

    conn = db_connect()

    try:
        conn.execute("""
            INSERT INTO orders (
                code, first_name, last_name, phone,
                service, amount, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code,
            first,
            last,
            phone,
            service,
            amount,
            "created",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ))

        conn.commit()

    except sqlite3.IntegrityError:
        await update.message.reply_text(
            "❌ این کد قبلاً در سیستم ثبت شده است."
        )
        conn.close()
        return

    conn.close()

    await update.message.reply_text(
        f"✅ سفارش با کد {code} ثبت شد."
    )


async def reply_to_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return

    raw = update.message.text.partition(" ")[2].strip()
    parts = raw.split(maxsplit=1)

    if len(parts) != 2:
        await update.message.reply_text(
            "فرمت صحیح:\n/reply USER_ID متن پاسخ"
        )
        return

    try:
        user_id = int(parts[0])
    except ValueError:
        await update.message.reply_text("شناسه کاربر نامعتبر است.")
        return

    message = parts[1]

    try:
        await context.bot.send_message(
            user_id,
            "💬 پاسخ پشتیبانی:\n\n" + message
        )
        await update.message.reply_text("✅ پاسخ ارسال شد.")

    except Exception as error:
        logger.warning("Reply failed: %s", error)
        await update.message.reply_text(
            "❌ ارسال پیام انجام نشد. ممکن است کاربر ربات را مسدود کرده باشد."
        )


# =========================
# اجرای ربات
# =========================

def main():
    if not BOT_TOKEN:
        raise RuntimeError("متغیر محیطی BOT_TOKEN تنظیم نشده است.")

    if not ADMIN_ID:
        raise RuntimeError("متغیر محیطی ADMIN_ID تنظیم نشده است.")

    init_db()

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("addorder", add_order))
    app.add_handler(CommandHandler("reply", reply_to_user))

    app.add_handler(CallbackQueryHandler(handle_callback))

    app.add_handler(MessageHandler(
        filters.PHOTO,
        handle_photo
    ))

    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_text
    ))

    logger.info("SiteYar bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
