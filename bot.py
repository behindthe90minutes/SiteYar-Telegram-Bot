
import os
import logging
import uuid

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# ---------------- تنظیمات ----------------

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_USERNAME = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

# ---------------- اطلاعات فرم ----------------

QUESTIONS = [
    ("name", "👤 نام و نام خانوادگی خود را وارد کنید:"),
    ("phone", "📱 شماره تماس خود را وارد کنید:"),
    ("business", "🏢 نام کسب‌وکار یا مجموعه شما چیست؟"),
    ("activity", "📝 زمینه فعالیت شما چیست؟"),
    ("domain", "🌐 دامنه دارید؟ نام دامنه را بنویسید یا «ندارم»."),
    (
        "hosting",
        "🖥 وضعیت هاست شما چگونه است؟\n\n"
        "یکی از گزینه‌ها را انتخاب کنید:",
    ),
    ("purpose", "🎯 هدف شما از طراحی سایت چیست؟"),
    ("site_type", "💻 چه نوع سایتی نیاز دارید؟"),
    ("details", "📌 توضیحات تکمیلی یا امکانات موردنظر خود را بنویسید:"),
]

HOSTING_OPTIONS = [
    ["✅ هاست دارم", "❌ هاست ندارم"],
    ["🛒 نیاز به خرید هاست دارم", "🔄 نیاز به انتقال هاست دارم"],
    ["❓ درباره هاست اطلاعاتی ندارم", "🔘 سایر"],
]

# سفارش‌ها در حافظه نگهداری می‌شوند.
orders = {}

# ---------------- ابزارهای کمکی ----------------

async def is_member(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_USERNAME,
            user_id=user_id,
        )
        return member.status in ("member", "administrator", "creator")
    except Exception:
        return False


async def show_join_message(message):
    keyboard = [
        [
            InlineKeyboardButton(
                "📢 عضویت در کانال",
                url=CHANNEL_LINK,
            )
        ],
        [
            InlineKeyboardButton(
                "🔄 بررسی عضویت",
                callback_data="check_membership",
            )
        ],
    ]

    await message.reply_text(
        "سلام! 👋 به ربات سایت‌یار خوش آمدید.\n\n"
        "برای استفاده از ربات، ابتدا در کانال ما عضو شوید "
        "و سپس روی «بررسی عضویت» بزنید.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def start_form(message, context):
    context.user_data["form"] = {}
    context.user_data["question_index"] = 0
    context.user_data.pop("waiting_other", None)

    await message.reply_text(
        "🚀 فرم ثبت سفارش طراحی سایت آغاز شد!\n\n"
        "لطفاً به پرسش‌ها با دقت پاسخ دهید."
    )

    await ask_question(message, context)


async def ask_question(message, context):
    index = context.user_data.get("question_index", 0)

    if index >= len(QUESTIONS):
        await submit_order(message, context)
        return

    key, question = QUESTIONS[index]

    if key == "hosting":
        keyboard = [
            [InlineKeyboardButton(x, callback_data=f"hosting:{x}")]
            for row in HOSTING_OPTIONS
            for x in row
        ]

        await message.reply_text(
            question,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    else:
        await message.reply_text(question)


async def save_answer(message, context, answer):
    index = context.user_data.get("question_index", 0)

    if index >= len(QUESTIONS):
        return

    key, _ = QUESTIONS[index]
    context.user_data["form"][key] = answer

    context.user_data["question_index"] = index + 1
    await ask_question(message, context)


# ---------------- شروع ربات ----------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    user_id = update.effective_user.id

    if not await is_member(user_id, context):
        await show_join_message(update.message)
        return

    await start_form(update.message, context)


# ---------------- دکمه‌های عضویت و فرم ----------------

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    user_id = query.from_user.id

    if data == "check_membership":
        if await is_member(user_id, context):
            await query.message.reply_text(
                "✅ عضویت شما تأیید شد!\n\n"
                "برای شروع ثبت سفارش، دستور /start را ارسال کنید."
            )
        else:
            await query.answer(
                "❌ هنوز عضویت شما تأیید نشده است.",
                show_alert=True,
            )
        return

    if data.startswith("hosting:"):
        if not await is_member(user_id, context):
            await show_join_message(query.message)
            return

        answer = data.split(":", 1)[1]

        if answer == "🔘 سایر":
            context.user_data["waiting_other"] = True
            await query.message.reply_text(
                "✍️ لطفاً وضعیت هاست خود را توضیح دهید:"
            )
            return

        await save_answer(query.message, context, answer)
        return

    # دکمه‌های مدیریت سفارش فقط برای مدیر
    if user_id != ADMIN_ID:
        return

    if ":" not in data:
        return

    action, order_id = data.split(":", 1)

    if order_id not in orders:
        await query.message.reply_text(
            "⚠️ این سفارش پیدا نشد یا اطلاعات آن پس از راه‌اندازی مجدد پاک شده است."
        )
        return

    order = orders[order_id]
    target = order["user_id"]

    if action == "approve":
        await context.bot.send_message(
            target,
            "✅ سفارش شما تأیید شد!\n\n"
            "از اعتماد شما به سایت‌یار سپاسگزاریم.",
        )
        await finish_admin_action(query, "✅ سفارش تأیید شد.")

    elif action == "reject":
        await context.bot.send_message(
            target,
            "❌ سفارش شما لغو شد.\n\n"
            "برای اطلاعات بیشتر می‌توانید با پشتیبانی در ارتباط باشید.",
        )
        await finish_admin_action(query, "❌ سفارش لغو شد.")

    elif action == "change":
        await context.bot.send_message(
            target,
            "✏️ سفارش شما نیاز به تغییر دارد.\n\n"
            "لطفاً برای اصلاح اطلاعات با پشتیبانی در ارتباط باشید.",
        )
        await finish_admin_action(query, "✏️ پیام نیاز به تغییر ارسال شد.")

    elif action == "other":
        keyboard = [
            [
                InlineKeyboardButton(
                    "⏳ در حال بررسی",
                    callback_data=f"preset_wait:{order_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "📩 برای هماهنگی با شما تماس می‌گیریم",
                    callback_data=f"preset_more:{order_id}",
                )
            ],
        ]

        await query.message.reply_text(
            "یکی از پیام‌های زیر را انتخاب کنید:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif action == "preset_wait":
        await context.bot.send_message(
            target,
            "⏳ سفارش شما در حال بررسی است.",
        )
        await finish_admin_action(query, "⏳ پیام بررسی ارسال شد.")

    elif action == "preset_more":
        await context.bot.send_message(
            target,
            "📩 برای هماهنگی بیشتر با شما تماس می‌گیریم.",
        )
        await finish_admin_action(query, "📩 پیام ارسال شد.")

    elif action == "custom":
        context.user_data["admin_message_mode"] = target
        context.user_data["admin_order_id"] = order_id

        await query.message.reply_text(
            "✍️ پیام دلخواه خود را برای مشتری ارسال کنید:"
        )


async def finish_admin_action(query, text):
    await query.edit_message_reply_markup(reply_markup=None)
    await query.message.reply_text(text)


# ---------------- ارسال پاسخ‌ها ----------------

async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    user_id = update.effective_user.id
    text = message.text.strip()

    # پیام دلخواه مدیر برای مشتری
    if user_id == ADMIN_ID and context.user_data.get("admin_message_mode"):
        target = context.user_data.pop("admin_message_mode")
        order_id = context.user_data.pop("admin_order_id", None)

        await context.bot.send_message(
            target,
            "📩 پیام از طرف مدیریت سایت‌یار:\n\n" + text,
        )

        await message.reply_text("✅ پیام شما برای مشتری ارسال شد.")

        if order_id in orders:
            orders[order_id]["last_admin_message"] = text

        return

    # پاسخ «سایر» در فرم
    if context.user_data.get("waiting_other"):
        context.user_data.pop("waiting_other", None)
        await save_answer(message, context, text)
        return

    # پاسخ‌های فرم
    if "form" in context.user_data:
        if not await is_member(user_id, context):
            await show_join_message(message)
            return

        await save_answer(message, context, text)
        return

    await message.reply_text(
        "برای شروع ثبت سفارش، دستور /start را ارسال کنید."
    )


# ---------------- ثبت و ارسال سفارش ----------------

async def submit_order(message, context):
    user = message.from_user
    order_id = uuid.uuid4().hex[:8]

    form = context.user_data.get("form", {})

    orders[order_id] = {
        "user_id": user.id,
        "form": form.copy(),
    }

    labels = {
        "name": "👤 نام",
        "phone": "📱 شماره تماس",
        "business": "🏢 کسب‌وکار",
        "activity": "📝 زمینه فعالیت",
        "domain": "🌐 دامنه",
        "hosting": "🖥 وضعیت هاست",
        "purpose": "🎯 هدف سایت",
        "site_type": "💻 نوع سایت",
        "details": "📌 توضیحات",
    }

    report = (
        "🆕 سفارش جدید سایت‌یار\n"
        "━━━━━━━━━━━━━━\n"
        f"🆔 کد سفارش: {order_id}\n"
        f"👤 شناسه کاربر: {user.id}\n"
        f"🔗 نام کاربری: @{user.username or 'ندارد'}\n\n"
    )

    for key, label in labels.items():
        report += f"{label}: {form.get(key, 'ثبت نشده')}\n"

    keyboard = [
        [
            InlineKeyboardButton(
                "✅ تأیید سفارش",
                callback_data=f"approve:{order_id}",
            ),
            InlineKeyboardButton(
                "❌ لغو سفارش",
                callback_data=f"reject:{order_id}",
            ),
        ],
        [
            InlineKeyboardButton(
                "✏️ نیاز به تغییر دارد",
                callback_data=f"change:{order_id}",
            ),
        ],
        [
            InlineKeyboardButton(
                "🔘 سایر",
                callback_data=f"other:{order_id}",
            ),
            InlineKeyboardButton(
                "✍️ پیام دلخواه",
                callback_data=f"custom:{order_id}",
            ),
        ],
    ]

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=report,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

    await message.reply_text(
        "🎉 اطلاعات شما با موفقیت ثبت شد!\n\n"
        "📨 سفارش برای مدیریت ارسال شد.\n"
        "پس از بررسی، نتیجه از طریق همین ربات به شما اطلاع داده می‌شود.\n\n"
        f"🆔 کد پیگیری: {order_id}"
    )

    context.user_data.clear()


# ---------------- اجرای برنامه ----------------

def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN تنظیم نشده است.")

    if not ADMIN_ID:
        raise ValueError("ADMIN_ID تنظیم نشده یا عددی نیست.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            message_handler,
        )
    )

    print("SiteYar Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
