
import os
import sqlite3
import secrets
import string
from datetime import datetime

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# =========================
# تنظیمات اصلی
# =========================

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID_TEXT = os.getenv("ADMIN_ID", "").strip()

if not BOT_TOKEN:
    raise RuntimeError("متغیر BOT_TOKEN تنظیم نشده است.")

if not ADMIN_ID_TEXT:
    raise RuntimeError("متغیر ADMIN_ID تنظیم نشده است.")

ADMIN_ID = int(ADMIN_ID_TEXT)

CHANNEL_USERNAME = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"
SAMPLE_SITE_URL = "https://behindthe90minutes.github.io/siteyar/"

DB_NAME = "siteyar.db"


# =========================
# پایگاه داده
# =========================

def get_db():
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                user_id INTEGER,
                first_name TEXT,
                last_name TEXT,
                phone TEXT,
                service TEXT,
                details TEXT,
                budget TEXT,
                deadline TEXT,
                amount INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                receipt_file_id TEXT,
                receipt_type TEXT,
                created_at TEXT
            )
        """)
        db.commit()


def generate_code():
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

    while True:
        code = "".join(secrets.choice(chars) for _ in range(5))

        with get_db() as db:
            exists = db.execute(
                "SELECT id FROM orders WHERE code = ?",
                (code,)
            ).fetchone()

        if not exists:
            return code


def create_order(user_id, answers, service):
    code = generate_code()

    details = answers.get("details", "")
    features = answers.get("features", "")

    full_details = (
        "توضیحات پروژه: " + details +
        "\nامکانات موردنیاز: " + features
    )

    with get_db() as db:
        db.execute("""
            INSERT INTO orders (
                code, user_id, first_name, last_name,
                phone, service, details, budget,
                deadline, amount, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code,
            user_id,
            answers.get("name", ""),
            "",
            answers.get("phone", ""),
            service,
            full_details,
            answers.get("budget", ""),
            answers.get("deadline", ""),
            0,
            "pending",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ))

        db.commit()

    return code


def get_order_by_code(code):
    with get_db() as db:
        return db.execute(
            "SELECT * FROM orders WHERE code = ?",
            (code.upper(),)
        ).fetchone()


def get_order_by_id(order_id):
    with get_db() as db:
        return db.execute(
            "SELECT * FROM orders WHERE id = ?",
            (order_id,)
        ).fetchone()


def update_order_status(order_id, status):
    with get_db() as db:
        db.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (status, order_id)
        )
        db.commit()


def update_receipt(order_id, file_id, file_type):
    with get_db() as db:
        db.execute("""
            UPDATE orders
            SET receipt_file_id = ?, receipt_type = ?
            WHERE id = ?
        """, (file_id, file_type, order_id))
        db.commit()


# =========================
# منوی اصلی
# =========================

def main_keyboard():
    keyboard = [
        ["طراحی سایت", "ساخت ربات"],
        ["پیگیری سفارش", "پشتیبانی"],
        ["مشاهده نمونه سایت ۲"],
    ]

    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )


def sample_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "مشاهده نمونه سایت ۲",
                url=SAMPLE_SITE_URL
            )
        ]
    ])


async def show_menu(update: Update, text=None):
    message = text or (
        "به مجموعه SiteYar خوش آمدید.\n\n"
        "برای شروع، یکی از خدمات زیر را انتخاب کنید."
    )

    await update.effective_message.reply_text(
        message,
        reply_markup=main_keyboard()
    )


# =========================
# بررسی عضویت کانال
# =========================

async def check_membership(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_USERNAME,
            user_id=user_id
        )

        return member.status not in ("left", "kicked")

    except Exception:
        return False


async def require_membership(update, context):
    user_id = update.effective_user.id

    is_member = await check_membership(user_id, context)

    if is_member:
        return True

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
                callback_data="check_membership"
            )
        ]
    ])

    await update.effective_message.reply_text(
        "برای استفاده از خدمات ربات، ابتدا در کانال ما عضو شوید.",
        reply_markup=keyboard
    )

    return False


# =========================
# شروع ربات
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    if not await require_membership(update, context):
        return

    await show_menu(update)


# =========================
# شروع ثبت سفارش
# =========================

QUESTIONS = [
    ("name", "نام و نام خانوادگی خود را وارد کنید:"),
    ("phone", "شماره تماس خود را وارد کنید:"),
    ("details", "لطفاً درباره پروژه و درخواست خود توضیح دهید:"),
    ("features", "چه امکاناتی برای پروژه خود نیاز دارید؟"),
    ("budget", "بودجه تقریبی موردنظرتان چقدر است؟"),
    ("deadline", "چه زمانی برای تحویل پروژه مدنظر دارید؟"),
]


async def begin_order(update, context, service):
    context.user_data.clear()

    context.user_data["flow"] = "order"
    context.user_data["service"] = service
    context.user_data["answers"] = {}
    context.user_data["step"] = 0

    await update.message.reply_text(
        QUESTIONS[0][1],
        reply_markup=ReplyKeyboardMarkup(
            [["لغو سفارش"]],
            resize_keyboard=True
        )
    )


# =========================
# نمایش خلاصه سفارش
# =========================

async def show_order_summary(update, context):
    answers = context.user_data["answers"]
    service = context.user_data["service"]

    summary = (
        "لطفاً اطلاعات سفارش را بررسی کنید:\n\n"
        f"نوع خدمات: {service}\n"
        f"نام: {answers.get('name', '')}\n"
        f"شماره تماس: {answers.get('phone', '')}\n"
        f"توضیحات: {answers.get('details', '')}\n"
        f"امکانات: {answers.get('features', '')}\n"
        f"بودجه: {answers.get('budget', '')}\n"
        f"زمان تحویل: {answers.get('deadline', '')}\n\n"
        "در صورت تأیید، سفارش ثبت می‌شود."
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "تأیید و ثبت سفارش",
                callback_data="confirm_order"
            )
        ],
        [
            InlineKeyboardButton(
                "لغو سفارش",
                callback_data="cancel_order"
            )
        ]
    ])

    context.user_data["flow"] = "confirm"

    await update.message.reply_text(
        summary,
        reply_markup=keyboard
    )


# =========================
# پردازش پیام‌های متنی
# =========================

async def handle_text(update: Update, context):
    text = update.message.text.strip()
    user_id = update.effective_user.id

    if not await require_membership(update, context):
        return

    if text == "مشاهده نمونه سایت ۲":
        await update.message.reply_text(
            "برای مشاهده نمونه سایت روی لینک زیر بزنید:",
            reply_markup=sample_keyboard()
        )
        return

    if text == "طراحی سایت":
        await begin_order(
            update,
            context,
            "طراحی سایت"
        )
        return

    if text == "ساخت ربات":
        await begin_order(
            update,
            context,
            "ساخت ربات تلگرام"
        )
        return

    if text == "پیگیری سفارش":
        context.user_data.clear()
        context.user_data["flow"] = "track"

        await update.message.reply_text(
            "کد پیگیری سفارش خود را وارد کنید:"
        )
        return

    if text == "پشتیبانی":
        context.user_data.clear()
        context.user_data["flow"] = "support"

        await update.message.reply_text(
            "پیام خود را برای پشتیبانی ارسال کنید:"
        )
        return

    if text == "لغو سفارش":
        context.user_data.clear()
        await show_menu(
            update,
            "فرآیند سفارش لغو شد."
        )
        return

    flow = context.user_data.get("flow")

    # دریافت پاسخ‌های سفارش
    if flow == "order":
        step = context.user_data.get("step", 0)

        if step >= len(QUESTIONS):
            context.user_data.clear()
            await show_menu(update)
            return

        key = QUESTIONS[step][0]
        context.user_data["answers"][key] = text

        step += 1
        context.user_data["step"] = step

        if step < len(QUESTIONS):
            await update.message.reply_text(
                QUESTIONS[step][1]
            )
        else:
            await show_order_summary(update, context)

        return

    # پیگیری سفارش
    if flow == "track":
        code = text.upper().strip()
        order = get_order_by_code(code)

        if not order:
            await update.message.reply_text(
                "این کد در سامانه پیدا نشد. لطفاً کد را بررسی کنید."
            )
            return

        if order["user_id"] not in (None, user_id):
            await update.message.reply_text(
                "این کد متعلق به حساب کاربری دیگری است."
            )
            return

        if order["user_id"] is None:
            with get_db() as db:
                db.execute(
                    "UPDATE orders SET user_id = ? WHERE id = ?",
                    (user_id, order["id"])
                )
                db.commit()

        status_names = {
            "pending": "در انتظار بررسی",
            "approved": "تأیید شده",
            "rejected": "رد شده",
        }

        status = status_names.get(
            order["status"],
            order["status"]
        )

        await update.message.reply_text(
            f"سفارش شما پیدا شد.\n\n"
            f"کد پیگیری: {order['code']}\n"
            f"خدمت: {order['service']}\n"
            f"وضعیت: {status}",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "ارسال رسید پرداخت",
                        callback_data=f"receipt:{order['id']}"
                    )
                ]
            ])
        )

        context.user_data.clear()
        return

    # پیام پشتیبانی
    if flow == "support":
        user = update.effective_user

        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                "پیام جدید پشتیبانی\n\n"
                f"نام کاربر: {user.full_name}\n"
                f"شناسه کاربر: {user.id}\n"
                f"پیام:\n{text}\n\n"
                f"برای پاسخ:\n/reply {user.id} متن پاسخ"
            )
        )

        context.user_data.clear()

        await update.message.reply_text(
            "پیام شما برای پشتیبانی ارسال شد."
        )

        await show_menu(update)
        return

    await show_menu(
        update,
        "لطفاً یکی از گزینه‌های منو را انتخاب کنید."
    )


# =========================
# پردازش دکمه‌های شیشه‌ای
# =========================

async def handle_callback(update: Update, context):
    query = update.callback_query
    await query.answer()

    data = query.data
    user_id = query.from_user.id

    if data == "check_membership":
        if await check_membership(user_id, context):
            await query.message.reply_text(
                "عضویت شما تأیید شد."
            )
            await show_menu(
                update,
                "به SiteYar خوش آمدید."
            )
        else:
            await query.message.reply_text(
                "هنوز عضویت شما تأیید نشده است."
            )
        return

    if data in ("confirm_order", "cancel_order"):
        if data == "cancel_order":
            context.user_data.clear()

            await query.message.reply_text(
                "فرآیند سفارش لغو شد.",
                reply_markup=main_keyboard()
            )
            return

        if context.user_data.get("flow") != "confirm":
            await query.message.reply_text(
                "اطلاعات سفارش در دسترس نیست. دوباره شروع کنید."
            )
            return

        answers = context.user_data["answers"]
        service = context.user_data["service"]

        code = create_order(
            user_id,
            answers,
            service
        )

        context.user_data.clear()

        await query.message.reply_text(
            "سفارش شما ثبت شد.\n\n"
            f"کد پیگیری: {code}\n\n"
            "این کد را برای پیگیری سفارش نزد خود نگه دارید.",
            reply_markup=main_keyboard()
        )

        admin_text = (
            "سفارش جدید SiteYar\n\n"
            f"کد: {code}\n"
            f"کاربر: {user_id}\n"
            f"نام: {answers.get('name', '')}\n"
            f"تلفن: {answers.get('phone', '')}\n"
            f"خدمت: {service}\n"
            f"توضیحات: {answers.get('details', '')}\n"
            f"امکانات: {answers.get('features', '')}\n"
            f"بودجه: {answers.get('budget', '')}\n"
            f"زمان تحویل: {answers.get('deadline', '')}"
        )

        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=admin_text
        )

        return

    # درخواست ارسال رسید
    if data.startswith("receipt:"):
        order_id = int(data.split(":")[1])
        order = get_order_by_id(order_id)

        if not order:
            await query.message.reply_text(
                "سفارش پیدا نشد."
            )
            return

        if order["user_id"] != user_id:
            await query.message.reply_text(
                "این سفارش متعلق به شما نیست."
            )
            return

        context.user_data.clear()
        context.user_data["flow"] = "receipt"
        context.user_data["receipt_order_id"] = order_id

        await query.message.reply_text(
            "لطفاً تصویر یا فایل رسید پرداخت را ارسال کنید."
        )
        return

    # تأیید یا رد رسید توسط مدیر
    if data.startswith("admin:"):
        if user_id != ADMIN_ID:
            await query.message.reply_text(
                "شما اجازه انجام این عملیات را ندارید."
            )
            return

        parts = data.split(":")
        action = parts[1]
        order_id = int(parts[2])

        order = get_order_by_id(order_id)

        if not order:
            await query.message.reply_text(
                "سفارش پیدا نشد."
            )
            return

        if action == "approve":
            update_order_status(order_id, "approved")

            result_text = "پرداخت شما توسط مدیریت تأیید شد."

        elif action == "reject":
            update_order_status(order_id, "rejected")

            result_text = (
                "رسید پرداخت شما تأیید نشد. "
                "لطفاً برای بررسی بیشتر با پشتیبانی تماس بگیرید."
            )

        else:
            return

        await query.edit_message_reply_markup(
            reply_markup=None
        )

        await query.message.reply_text(
            f"وضعیت سفارش {order['code']} به‌روزرسانی شد."
        )

        if order["user_id"]:
            await context.bot.send_message(
                chat_id=order["user_id"],
                text=result_text
            )

        return


# =========================
# دریافت رسید پرداخت
# =========================

async def handle_media(update: Update, context):
    if not await require_membership(update, context):
        return

    if context.user_data.get("flow") != "receipt":
        return

    order_id = context.user_data.get("receipt_order_id")
    order = get_order_by_id(order_id)

    if not order:
        context.user_data.clear()
        await update.message.reply_text(
            "سفارش پیدا نشد."
        )
        return

    if order["user_id"] != update.effective_user.id:
        context.user_data.clear()
        await update.message.reply_text(
            "این سفارش متعلق به شما نیست."
        )
        return

    if update.message.photo:
        file_id = update.message.photo[-1].file_id
        file_type = "photo"
    elif update.message.document:
        file_id = update.message.document.file_id
        file_type = "document"
    else:
        await update.message.reply_text(
            "لطفاً تصویر یا فایل رسید را ارسال کنید."
        )
        return

    update_receipt(
        order_id,
        file_id,
        file_type
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "تأیید رسید",
                callback_data=f"admin:approve:{order_id}"
            ),
            InlineKeyboardButton(
                "رد رسید",
                callback_data=f"admin:reject:{order_id}"
            )
        ]
    ])

    caption = (
        "رسید پرداخت جدید\n\n"
        f"کد سفارش: {order['code']}\n"
        f"نام: {order['first_name']}\n"
        f"شماره تماس: {order['phone']}\n"
        f"شناسه کاربر: {update.effective_user.id}"
    )

    if file_type == "photo":
        await context.bot.send_photo(
            chat_id=ADMIN_ID,
            photo=file_id,
            caption=caption,
            reply_markup=keyboard
        )
    else:
        await context.bot.send_document(
            chat_id=ADMIN_ID,
            document=file_id,
            caption=caption,
            reply_markup=keyboard
        )

    context.user_data.clear()

    await update.message.reply_text(
        "رسید برای مدیریت ارسال شد و پس از بررسی، نتیجه به شما اعلام می‌شود.",
        reply_markup=main_keyboard()
    )


# =========================
# ثبت دستی سفارش توسط مدیر
# =========================

async def add_order_command(update, context):
    if update.effective_user.id != ADMIN_ID:
        return

    raw = update.message.text.partition(" ")[2].strip()

    parts = [x.strip() for x in raw.split("|")]

    if len(parts) != 6:
        await update.message.reply_text(
            "فرمت دستور:\n\n"
            "/addorder CODE | نام | نام خانوادگی | تلفن | خدمت | مبلغ"
        )
        return

    code, first, last, phone, service, amount_text = parts

    try:
        amount = int(amount_text.replace(",", ""))
    except ValueError:
        await update.message.reply_text(
            "مبلغ باید عددی باشد."
        )
        return

    try:
        with get_db() as db:
            db.execute("""
                INSERT INTO orders (
                    code, user_id, first_name, last_name,
                    phone, service, amount, status, created_at
                )
                VALUES (?, NULL, ?, ?, ?, ?, ?, 'pending', ?)
            """, (
                code.upper(),
                first,
                last,
                phone,
                service,
                amount,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))
            db.commit()

        await update.message.reply_text(
            f"سفارش با کد {code.upper()} ثبت شد."
        )

    except sqlite3.IntegrityError:
        await update.message.reply_text(
            "این کد قبلاً در سامانه ثبت شده است."
        )


# =========================
# پاسخ مدیر به کاربر
# =========================

async def reply_command(update, context):
    if update.effective_user.id != ADMIN_ID:
        return

    parts = update.message.text.split(maxsplit=2)

    if len(parts) < 3:
        await update.message.reply_text(
            "فرمت:\n/reply USER_ID متن پاسخ"
        )
        return

    try:
        target_id = int(parts[1])
    except ValueError:
        await update.message.reply_text(
            "شناسه کاربر معتبر نیست."
        )
        return

    reply_text = parts[2]

    try:
        await context.bot.send_message(
            chat_id=target_id,
            text=(
                "پاسخ پشتیبانی SiteYar:\n\n"
                + reply_text
            )
        )

        await update.message.reply_text(
            "پاسخ ارسال شد."
        )

    except Exception:
        await update.message.reply_text(
            "ارسال پیام انجام نشد. ممکن است کاربر ربات را مسدود کرده باشد."
        )


# =========================
# لغو عملیات
# =========================

async def cancel_command(update, context):
    context.user_data.clear()

    await show_menu(
        update,
        "عملیات لغو شد."
    )


# =========================
# اجرای ربات
# =========================

def main():
    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel_command))
    app.add_handler(CommandHandler("addorder", add_order_command))
    app.add_handler(CommandHandler("reply", reply_command))

    app.add_handler(CallbackQueryHandler(handle_callback))

    app.add_handler(
        MessageHandler(
            filters.PHOTO | filters.Document.ALL,
            handle_media
        )
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text
        )
    )

    print("SiteYar Bot is running...")

    app.run_polling()


if __name__ == "__main__":
    main()
