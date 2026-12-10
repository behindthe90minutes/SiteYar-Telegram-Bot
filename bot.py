
import os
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

# ---------------- تنظیمات ----------------

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_USERNAME = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

SAMPLE_SITE_URL = "https://behindthe90minutes.github.io/Amiri/?utm_source=chatgpt.com"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

# سفارش‌ها فعلاً در حافظه نگهداری می‌شوند
orders = {}
next_order_id = 1

# ---------------- سؤال‌های فرم ----------------

QUESTIONS = [
    {
        "key": "name",
        "title": "👤 نام و نام خانوادگی خود را وارد کنید:",
        "type": "text",
    },
    {
        "key": "phone",
        "title": "📱 شماره تماس خود را وارد کنید:",
        "type": "text",
    },
    {
        "key": "sample_sites",
        "title": "👀 مایل هستید نمونه سایت‌های مجموعه ما را مشاهده کنید؟",
        "type": "buttons",
        "options": [
            "✅ بله، مشاهده نمونه سایت‌ها",
            "❌ نه، ادامه ثبت سفارش",
        ],
    },
    {
        "key": "business",
        "title": "🏢 نوع کسب‌وکار شما چیست؟",
        "type": "buttons",
        "options": [
            "🛍 فروشگاه",
            "🏢 شرکت",
            "👤 شخصی",
            "🎓 آموزشی",
            "🛠 خدماتی",
            "➕ سایر",
        ],
    },
    {
        "key": "activity",
        "title": "📝 زمینه فعالیت خود را توضیح دهید:",
        "type": "text",
    },
    {
        "key": "purpose",
        "title": "🎯 هدف شما از طراحی سایت چیست؟",
        "type": "buttons",
        "options": [
            "🛒 فروش محصول",
            "🏢 معرفی شرکت",
            "🛠 معرفی خدمات",
            "🎓 آموزش آنلاین",
            "ℹ️ اطلاع‌رسانی",
            "➕ سایر",
        ],
    },
    {
        "key": "site_type",
        "title": "🌐 چه نوع سایتی مدنظر دارید؟",
        "type": "buttons",
        "options": [
            "🛍 فروشگاهی",
            "🏢 شرکتی",
            "📰 خبری",
            "👤 شخصی",
            "🎓 آموزشی",
            "✨ اختصاصی",
            "➕ سایر",
        ],
    },
    {
        "key": "details",
        "title": "📌 آیا توضیحات یا درخواست دیگری دارید؟",
        "type": "buttons",
        "options": [
            "✍️ بله، توضیح می‌دهم",
            "❌ خیر، توضیحی ندارم",
        ],
    },
]

LABELS = {
    "name": "نام و نام خانوادگی",
    "phone": "شماره تماس",
    "sample_sites": "مشاهده نمونه سایت‌ها",
    "business": "نوع کسب‌وکار",
    "activity": "زمینه فعالیت",
    "purpose": "هدف طراحی سایت",
    "site_type": "نوع سایت",
    "details": "توضیحات تکمیلی",
}

# ---------------- بررسی عضویت کانال ----------------

async def is_member(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_USERNAME,
            user_id=user_id,
        )
        return member.status in ["member", "administrator", "creator"]
    except Exception:
        return False


async def show_membership(update, context):
    keyboard = [
        [InlineKeyboardButton("📢 عضویت در کانال", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ عضو شدم، بررسی کن", callback_data="check_join")],
    ]

    text = (
        "سلام! به ربات سایت‌یار خوش آمدید 🤖\n\n"
        "برای استفاده از ربات، ابتدا در کانال ما عضو شوید."
    )

    if update.callback_query:
        await update.callback_query.message.reply_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    else:
        await update.message.reply_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


# ---------------- شروع ربات ----------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    if not await is_member(update.effective_user.id, context):
        await show_membership(update, context)
        return

    keyboard = [
        [InlineKeyboardButton("🚀 ثبت سفارش طراحی سایت", callback_data="start_form")]
    ]

    await update.message.reply_text(
        "سلام 👋\n"
        "به سایت‌یار خوش آمدید.\n\n"
        "برای ثبت درخواست طراحی سایت، روی دکمه زیر بزنید.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ---------------- نمایش سؤال فرم ----------------

async def ask_question(message, context):
    index = context.user_data.get("question_index", 0)

    if index >= len(QUESTIONS):
        await finish_order(message, context)
        return

    question = QUESTIONS[index]

    if question["type"] == "buttons":
        keyboard = [
            [InlineKeyboardButton(option, callback_data=f"answer:{index}:{i}")]
            for i, option in enumerate(question["options"])
        ]

        await message.reply_text(
            question["title"],
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    else:
        await message.reply_text(question["title"])


async def start_form(update, context):
    query = update.callback_query
    await query.answer()

    if not await is_member(query.from_user.id, context):
        await show_membership(update, context)
        return

    context.user_data["answers"] = {}
    context.user_data["question_index"] = 0

    await query.message.reply_text("📝 فرم ثبت سفارش شروع شد.")
    await ask_question(query.message, context)


# ---------------- ثبت پاسخ دکمه‌ای ----------------

async def answer_button(update, context):
    query = update.callback_query
    await query.answer()

    data = query.data.split(":")
    index = int(data[1])
    option_index = int(data[2])

    if index >= len(QUESTIONS):
        return

    question = QUESTIONS[index]
    option = question["options"][option_index]

    if context.user_data.get("question_index") != index:
        return

    context.user_data.setdefault("answers", {})
    context.user_data["answers"][question["key"]] = option

    await query.edit_message_reply_markup(reply_markup=None)

    # اگر کاربر مشاهده نمونه سایت‌ها را انتخاب کرد
    if question["key"] == "sample_sites":
        if option_index == 0:
            keyboard = [[
                InlineKeyboardButton(
                    "🌐 مشاهده سایت مجموعه خودمون",
                    url=SAMPLE_SITE_URL,
                )
            ]]

            await query.message.reply_text(
                "برای مشاهده نمونه سایت مجموعه خودمون، روی دکمه زیر بزنید:",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )

        context.user_data["question_index"] += 1
        await ask_question(query.message, context)
        return

    # گزینه سایر
    if option == "➕ سایر":
        context.user_data["waiting_custom_answer"] = True
        await query.message.reply_text(
            "لطفاً توضیحات خود را بنویسید:"
        )
        return

    # توضیحات تکمیلی
    if question["key"] == "details":
        if option_index == 0:
            context.user_data["waiting_details"] = True
            await query.message.reply_text(
                "لطفاً توضیحات یا درخواست خود را بنویسید:"
            )
            return
        else:
            context.user_data["answers"]["details"] = "توضیحی ندارم."

    context.user_data["question_index"] += 1
    await ask_question(query.message, context)


# ---------------- دریافت پاسخ متنی ----------------

async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text.strip()

    # حالت پیام سفارشی مدیر به مشتری
    if user_id == ADMIN_ID and context.user_data.get("admin_message_mode"):
        order_id = context.user_data.pop("admin_message_mode")
        order = orders.get(order_id)

        if order:
            await context.bot.send_message(
                chat_id=order["user_id"],
                text=f"📩 پیام از طرف مدیریت سایت‌یار:\n\n{text}",
            )
            await update.message.reply_text("✅ پیام برای مشتری ارسال شد.")
        else:
            await update.message.reply_text("❌ سفارش پیدا نشد.")
        return

    # حالت ویرایش پاسخ توسط مشتری
    if context.user_data.get("customer_edit_field"):
        order_id = context.user_data["customer_edit_order"]
        field = context.user_data["customer_edit_field"]

        if order_id in orders:
            orders[order_id]["answers"][field] = text
            context.user_data.pop("customer_edit_field", None)
            context.user_data.pop("customer_edit_order", None)

            await update.message.reply_text("✅ پاسخ شما ویرایش شد.")

            await send_order_to_admin(
                context,
                order_id,
                updated=True,
            )
        return

    # دریافت پاسخ «سایر»
    if context.user_data.get("waiting_custom_answer"):
        context.user_data.pop("waiting_custom_answer", None)

        index = context.user_data["question_index"]
        key = QUESTIONS[index]["key"]
        context.user_data["answers"][key] = text

        context.user_data["question_index"] += 1
        await ask_question(update.message, context)
        return

    # دریافت توضیحات تکمیلی
    if context.user_data.get("waiting_details"):
        context.user_data.pop("waiting_details", None)
        context.user_data["answers"]["details"] = text

        context.user_data["question_index"] += 1
        await ask_question(update.message, context)
        return

    # دریافت پاسخ متنی عادی فرم
    if "question_index" in context.user_data:
        index = context.user_data["question_index"]

        if index < len(QUESTIONS):
            question = QUESTIONS[index]

            if question["type"] == "text":
                context.user_data.setdefault("answers", {})
                context.user_data["answers"][question["key"]] = text
                context.user_data["question_index"] += 1

                await ask_question(update.message, context)
                return

    await update.message.reply_text(
        "برای شروع ثبت سفارش، دستور /start را ارسال کنید."
    )


# ---------------- پایان ثبت سفارش ----------------

async def finish_order(message, context):
    global next_order_id

    order_id = next_order_id
    next_order_id += 1

    user = message.from_user

    orders[order_id] = {
        "user_id": user.id,
        "answers": context.user_data.get("answers", {}).copy(),
    }

    await message.reply_text(
        "✅ اطلاعات شما با موفقیت ثبت شد.\n\n"
        "درخواست شما برای مدیریت ارسال شد. پس از بررسی با شما تماس می‌گیریم."
    )

    await send_order_to_admin(context, order_id)


# ---------------- ارسال سفارش به مدیر ----------------

async def send_order_to_admin(context, order_id, updated=False):
    order = orders.get(order_id)

    if not order:
        return

    text = (
        f"📥 {'ویرایش سفارش' if updated else 'سفارش جدید'}\n"
        f"🆔 شماره سفارش: {order_id}\n"
        f"👤 شناسه مشتری: {order['user_id']}\n\n"
    )

    for key, label in LABELS.items():
        value = order["answers"].get(key, "ثبت نشده")
        text += f"{label}:\n{value}\n\n"

    keyboard = [
        [
            InlineKeyboardButton("✅ تأیید سفارش", callback_data=f"approve:{order_id}"),
            InlineKeyboardButton("❌ رد سفارش", callback_data=f"reject:{order_id}"),
        ],
        [
            InlineKeyboardButton("✏️ درخواست اصلاح", callback_data=f"change:{order_id}"),
            InlineKeyboardButton("💬 پیام‌های آماده", callback_data=f"other:{order_id}"),
        ],
        [
            InlineKeyboardButton("📝 پیام دلخواه", callback_data=f"custom:{order_id}")
        ],
    ]

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=text,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ---------------- دکمه‌های مدیریت ----------------

async def admin_buttons(update, context):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        await query.message.reply_text("⛔ شما دسترسی مدیریت ندارید.")
        return

    data = query.data.split(":")
    action = data[0]
    order_id = int(data[1])

    if order_id not in orders:
        await query.message.reply_text("❌ سفارش پیدا نشد.")
        return

    order = orders[order_id]
    customer_id = order["user_id"]

    if action == "approve":
        await context.bot.send_message(
            customer_id,
            "✅ سفارش شما توسط مدیریت تأیید شد.\nبه‌زودی برای هماهنگی با شما تماس می‌گیریم.",
        )
        await query.message.reply_text("✅ سفارش تأیید شد.")

    elif action == "reject":
        await context.bot.send_message(
            customer_id,
            "❌ متأسفانه درخواست شما در حال حاضر پذیرفته نشد.",
        )
        await query.message.reply_text("درخواست رد شد.")

    elif action == "change":
        keyboard = [
            [InlineKeyboardButton(label, callback_data=f"edit:{order_id}:{key}")]
            for key, label in LABELS.items()
        ]

        await context.bot.send_message(
            customer_id,
            "✏️ مدیریت درخواست اصلاح اطلاعات را دارد.\n"
            "لطفاً بخشی را که می‌خواهید اصلاح کنید انتخاب کنید:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        await query.message.reply_text("درخواست اصلاح برای مشتری ارسال شد.")

    elif action == "custom":
        context.user_data["admin_message_mode"] = order_id
        await query.message.reply_text(
            "📝 پیام دلخواه خود را برای مشتری بنویسید:"
        )

    elif action == "other":
        keyboard = [
            [InlineKeyboardButton("🔎 در حال بررسی سفارش", callback_data=f"preset:checking:{order_id}")],
            [InlineKeyboardButton("📞 برای هماهنگی تماس می‌گیریم", callback_data=f"preset:call:{order_id}")],
            [InlineKeyboardButton("📌 اطلاعات بیشتری نیاز داریم", callback_data=f"preset:info:{order_id}")],
            [InlineKeyboardButton("💰 در حال بررسی هزینه", callback_data=f"preset:price:{order_id}")],
            [InlineKeyboardButton("⏳ در حال بررسی زمان اجرا", callback_data=f"preset:time:{order_id}")],
            [InlineKeyboardButton("🤝 برای هماهنگی با شما تماس می‌گیریم", callback_data=f"preset:coordinate:{order_id}")],
        ]

        await query.message.reply_text(
            "یکی از پیام‌های آماده را انتخاب کنید:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


# ---------------- ویرایش اطلاعات مشتری ----------------

async def edit_customer_field(update, context):
    query = update.callback_query
    await query.answer()

    data = query.data.split(":")
    order_id = int(data[1])
    field = data[2]

    if order_id not in orders:
        await query.message.reply_text("❌ سفارش پیدا نشد.")
        return

    if query.from_user.id != orders[order_id]["user_id"]:
        await query.message.reply_text("⛔ این سفارش متعلق به شما نیست.")
        return

    context.user_data["customer_edit_order"] = order_id
    context.user_data["customer_edit_field"] = field

    await query.message.reply_text(
        f"✏️ لطفاً پاسخ جدید برای «{LABELS[field]}» را وارد کنید:"
    )


# ---------------- پیام‌های آماده مدیر ----------------

async def preset_message(update, context):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        return

    data = query.data.split(":")
    preset = data[1]
    order_id = int(data[2])

    messages = {
        "checking": "🔎 سفارش شما در حال بررسی است.",
        "call": "📞 برای هماهنگی بیشتر با شما تماس می‌گیریم.",
        "info": "📌 لطفاً اطلاعات بیشتری درباره درخواست خود ارائه دهید.",
        "price": "💰 هزینه درخواست شما در حال بررسی است.",
        "time": "⏳ زمان موردنیاز برای اجرای پروژه در حال بررسی است.",
        "coordinate": "🤝 برای هماهنگی بیشتر با شما تماس خواهیم گرفت.",
    }

    if order_id not in orders:
        await query.message.reply_text("❌ سفارش پیدا نشد.")
        return

    await context.bot.send_message(
        orders[order_id]["user_id"],
        messages[preset],
    )

    await query.message.reply_text("✅ پیام برای مشتری ارسال شد.")


# ---------------- بررسی عضویت و مدیریت دکمه‌ها ----------------

async def general_buttons(update, context):
    query = update.callback_query
    data = query.data

    if data == "check_join":
        await query.answer()

        if await is_member(query.from_user.id, context):
            await query.message.reply_text(
                "✅ عضویت شما تأیید شد.\nبرای شروع /start را بزنید."
            )
        else:
            await query.message.reply_text(
                "❌ هنوز عضویت شما در کانال تأیید نشده است."
            )
        return

    if data == "start_form":
        await start_form(update, context)
        return

    if data.startswith("answer:"):
        await answer_button(update, context)
        return

    if data.startswith("edit:"):
        await edit_customer_field(update, context)
        return

    if data.startswith("preset:"):
        await preset_message(update, context)
        return

    if data.startswith(("approve:", "reject:", "change:", "other:", "custom:")):
        await admin_buttons(update, context)
        return


# ---------------- اجرای ربات ----------------

def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN در Secrets تنظیم نشده است.")

    if not ADMIN_ID:
        raise ValueError("ADMIN_ID در Secrets تنظیم نشده است.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", start))
    app.add_handler(CallbackQueryHandler(general_buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text))

    print("SiteYar Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
