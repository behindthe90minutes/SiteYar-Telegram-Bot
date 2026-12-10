
import os
import uuid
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

# =============== تنظیمات ===============

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_USERNAME = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

logging.basicConfig(level=logging.INFO)

orders = {}

# =============== سؤال‌ها ===============

QUESTIONS = [
    {
        "key": "name",
        "title": "👤 نام و نام خانوادگی خود را وارد کنید:",
        "options": None,
    },
    {
        "key": "phone",
        "title": "📱 شماره تماس خود را وارد کنید:",
        "options": None,
    },
    {
        "key": "business",
        "title": "🏢 نوع کسب‌وکار شما چیست؟",
        "options": [
            "🛍 فروشگاهی",
            "🏢 شرکتی",
            "👤 شخصی",
            "🎓 آموزشی",
            "🔧 خدماتی",
            "🔘 سایر",
        ],
    },
    {
        "key": "activity",
        "title": "📝 زمینه فعالیت شما چیست؟",
        "options": None,
    },
    {
        "key": "domain",
        "title": "🌐 وضعیت دامنه شما چگونه است؟",
        "options": [
            "✅ دامنه دارم",
            "❌ دامنه ندارم",
            "🆕 نیاز به ثبت دامنه دارم",
            "❓ نیاز به راهنمایی دارم",
            "🔘 سایر",
        ],
    },
    {
        "key": "hosting",
        "title": "🖥 وضعیت هاست شما چگونه است؟",
        "options": [
            "✅ هاست دارم",
            "❌ هاست ندارم",
            "🛒 نیاز به خرید هاست دارم",
            "🔄 نیاز به انتقال هاست دارم",
            "❓ درباره هاست اطلاعاتی ندارم",
            "🔘 سایر",
        ],
    },
    {
        "key": "purpose",
        "title": "🎯 هدف شما از طراحی سایت چیست؟",
        "options": [
            "💰 فروش محصول",
            "🏢 معرفی شرکت",
            "📢 معرفی خدمات",
            "🎓 آموزش آنلاین",
            "📰 اطلاع‌رسانی",
            "🔘 سایر",
        ],
    },
    {
        "key": "site_type",
        "title": "💻 چه نوع سایتی نیاز دارید؟",
        "options": [
            "🛒 فروشگاهی",
            "🏢 شرکتی",
            "📰 خبری",
            "👤 شخصی",
            "🎓 آموزشی",
            "🎨 طراحی اختصاصی",
            "🔘 سایر",
        ],
    },
    {
        "key": "details",
        "title": "📌 توضیحات تکمیلی یا امکانات موردنظر شما چیست؟",
        "options": [
            "✍️ توضیح دارم",
            "💬 حرفی ندارم",
        ],
    },
]

LABELS = {
    "name": "👤 نام",
    "phone": "📱 شماره تماس",
    "business": "🏢 نوع کسب‌وکار",
    "activity": "📝 زمینه فعالیت",
    "domain": "🌐 دامنه",
    "hosting": "🖥 هاست",
    "purpose": "🎯 هدف سایت",
    "site_type": "💻 نوع سایت",
    "details": "📌 توضیحات",
}

# =============== عضویت کانال ===============

async def is_member(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            CHANNEL_USERNAME,
            user_id,
        )
        return member.status in (
            "member",
            "administrator",
            "creator",
        )
    except Exception:
        return False


async def show_join(message):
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
        "👋 به ربات سایت‌یار خوش آمدید!\n\n"
        "برای استفاده از خدمات، ابتدا در کانال ما عضو شوید.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# =============== نمایش سؤال‌ها ===============

async def ask_question(message, context):
    index = context.user_data.get("question_index", 0)

    if index >= len(QUESTIONS):
        await submit_order(message, context)
        return

    question = QUESTIONS[index]
    keyboard = []

    if question["options"]:
        for option in question["options"]:
            keyboard.append([
                InlineKeyboardButton(
                    option,
                    callback_data=f"answer:{index}:{question['options'].index(option)}",
                )
            ])

    await message.reply_text(
        question["title"],
        reply_markup=(
            InlineKeyboardMarkup(keyboard)
            if keyboard else None
        ),
    )


async def start_form(message, context):
    context.user_data.clear()
    context.user_data["form"] = {}
    context.user_data["question_index"] = 0

    await message.reply_text(
        "🚀 ثبت سفارش سایت‌یار آغاز شد!\n\n"
        "لطفاً به سؤال‌ها پاسخ دهید."
    )

    await ask_question(message, context)


async def save_answer(message, context, answer):
    index = context.user_data.get("question_index", 0)

    if index >= len(QUESTIONS):
        return

    key = QUESTIONS[index]["key"]

    # انتخاب «توضیح دارم» در سؤال آخر
    if key == "details" and answer == "✍️ توضیح دارم":
        context.user_data["waiting_details"] = True
        await message.reply_text(
            "✍️ لطفاً توضیحات خود را بنویسید:"
        )
        return

    # گزینه «حرفی ندارم»
    if key == "details" and answer == "💬 حرفی ندارم":
        answer = "توضیحی ندارم."

    context.user_data["form"][key] = answer
    context.user_data["question_index"] = index + 1

    await ask_question(message, context)


# =============== شروع ربات ===============

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    if not await is_member(update.effective_user.id, context):
        await show_join(update.message)
        return

    await start_form(update.message, context)


# =============== ساخت گزارش سفارش ===============

def make_report(order_id):
    order = orders[order_id]
    form = order["form"]

    report = (
        "🆕 سفارش جدید سایت‌یار\n"
        "━━━━━━━━━━━━━━\n"
        f"🆔 کد سفارش: {order_id}\n"
        f"👤 شناسه مشتری: {order['user_id']}\n\n"
    )

    for key, label in LABELS.items():
        report += f"{label}: {form.get(key, 'ثبت نشده')}\n"

    return report


def admin_keyboard(order_id):
    return InlineKeyboardMarkup([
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
            )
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
    ])


async def send_order_to_admin(context, order_id):
    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=make_report(order_id),
        reply_markup=admin_keyboard(order_id),
    )


# =============== ثبت سفارش ===============

async def submit_order(message, context):
    user = message.from_user
    order_id = uuid.uuid4().hex[:8]

    orders[order_id] = {
        "user_id": user.id,
        "form": context.user_data["form"].copy(),
    }

    await send_order_to_admin(context, order_id)

    await message.reply_text(
        "🎉 سفارش شما با موفقیت ثبت شد!\n\n"
        "📨 اطلاعات برای مدیریت ارسال شد.\n"
        f"🆔 کد پیگیری: {order_id}\n\n"
        "پس از بررسی، نتیجه به شما اطلاع داده می‌شود."
    )

    context.user_data.clear()


# =============== دکمه‌های ربات ===============

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    user_id = query.from_user.id

    # بررسی عضویت
    if data == "check_membership":
        if await is_member(user_id, context):
            await query.message.reply_text(
                "✅ عضویت شما تأیید شد!\n"
                "برای شروع، دستور /start را بفرستید."
            )
        else:
            await query.answer(
                "❌ ابتدا در کانال عضو شوید.",
                show_alert=True,
            )
        return

    # پاسخ به سؤال‌های فرم
    if data.startswith("answer:"):
        if not await is_member(user_id, context):
            await show_join(query.message)
            return

        _, index_text, option_text = data.split(":")
        index = int(index_text)
        option_index = int(option_text)

        if context.user_data.get("question_index") != index:
            return

        option = QUESTIONS[index]["options"][option_index]

        if option == "🔘 سایر":
            context.user_data["waiting_other"] = True
            await query.message.reply_text(
                "✍️ لطفاً پاسخ دلخواه خود را بنویسید:"
            )
            return

        await save_answer(query.message, context, option)
        return

    # ادامه این بخش فقط برای مدیر است
    if user_id != ADMIN_ID:
        return

    # انتخاب فیلد برای اصلاح سفارش
    if data.startswith("field:"):
        _, order_id, key = data.split(":")

        if order_id not in orders:
            await query.message.reply_text("⚠️ سفارش پیدا نشد.")
            return

        if key not in LABELS:
            return

        context.user_data["editing_order"] = order_id
        context.user_data["editing_field"] = key

        question = next(q for q in QUESTIONS if q["key"] == key)

        if question["options"]:
            keyboard = []

            for i, option in enumerate(question["options"]):
                keyboard.append([
                    InlineKeyboardButton(
                        option,
                        callback_data=f"editpick:{order_id}:{key}:{i}",
                    )
                ])

            await query.message.reply_text(
                f"✏️ مقدار جدید {LABELS[key]} را انتخاب کنید:",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        else:
            await query.message.reply_text(
                f"✏️ مقدار جدید {LABELS[key]} را بنویسید:"
            )
        return

    # انتخاب پاسخ جدید برای فیلدهای گزینه‌ای
    if data.startswith("editpick:"):
        _, order_id, key, option_index = data.split(":")

        if order_id not in orders:
            await query.message.reply_text("⚠️ سفارش پیدا نشد.")
            return

        question = next(q for q in QUESTIONS if q["key"] == key)
        option = question["options"][int(option_index)]

        if option == "🔘 سایر":
            context.user_data["editing_order"] = order_id
            context.user_data["editing_field"] = key
            context.user_data["waiting_edit_other"] = True
            await query.message.reply_text(
                "✍️ مقدار جدید را بنویسید:"
            )
            return

        if key == "details" and option == "✍️ توضیح دارم":
            context.user_data["editing_order"] = order_id
            context.user_data["editing_field"] = key
            context.user_data["waiting_edit_other"] = True
            await query.message.reply_text(
                "✍️ توضیحات جدید را بنویسید:"
            )
            return

        if key == "details" and option == "💬 حرفی ندارم":
            option = "توضیحی ندارم."

        orders[order_id]["form"][key] = option
        await edit_finished(query, context, order_id)
        return

    # دکمه‌های مدیریت سفارش
    if ":" not in data:
        return

    action, order_id = data.split(":", 1)

    if order_id not in orders:
        await query.message.reply_text(
            "⚠️ سفارش پیدا نشد یا اطلاعات آن پاک شده است."
        )
        return

    target = orders[order_id]["user_id"]

    if action == "approve":
        await context.bot.send_message(
            target,
            "✅ سفارش شما تأیید شد!\n\n"
            "از اعتماد شما به سایت‌یار سپاسگزاریم.",
        )
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("✅ سفارش تأیید شد.")

    elif action == "reject":
        await context.bot.send_message(
            target,
            "❌ سفارش شما لغو شد.\n"
            "برای اطلاعات بیشتر با پشتیبانی در ارتباط باشید.",
        )
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("❌ سفارش لغو شد.")

    elif action == "change":
        keyboard = []

        for key, label in LABELS.items():
            keyboard.append([
                InlineKeyboardButton(
                    label,
                    callback_data=f"customeredit:{order_id}:{key}",
                )
            ])

        await context.bot.send_message(
            target,
            "✏️ سفارش شما نیاز به اصلاح دارد.\n\n"
            "لطفاً بخشی را که می‌خواهید اصلاح کنید انتخاب کنید:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text(
            "✏️ درخواست اصلاح برای مشتری ارسال شد."
        )

    elif action == "other":
        keyboard = [
            [
                InlineKeyboardButton(
                    "⏳ سفارش در حال بررسی است",
                    callback_data=f"preset_wait:{order_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "📞 برای هماهنگی تماس می‌گیریم",
                    callback_data=f"preset_call:{order_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "📋 لطفاً اطلاعات بیشتری ارسال کنید",
                    callback_data=f"preset_info:{order_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "💰 هزینه سفارش نیاز به بررسی دارد",
                    callback_data=f"preset_price:{order_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "🕒 زمان اجرا باید مشخص شود",
                    callback_data=f"preset_time:{order_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "🤝 برای ادامه سفارش هماهنگ می‌کنیم",
                    callback_data=f"preset_follow:{order_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "✍️ پیام دلخواه",
                    callback_data=f"custom:{order_id}",
                )
            ],
        ]

        await query.message.reply_text(
            "🔘 یکی از پیام‌های آماده را انتخاب کنید:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif action.startswith("preset_"):
        messages = {
            "preset_wait": "⏳ سفارش شما در حال بررسی است.",
            "preset_call": "📞 برای هماهنگی بیشتر با شما تماس می‌گیریم.",
            "preset_info": "📋 لطفاً اطلاعات بیشتری درباره سفارش خود ارسال کنید.",
            "preset_price": "💰 هزینه سفارش شما نیاز به بررسی دارد.",
            "preset_time": "🕒 زمان اجرای سفارش باید مشخص شود.",
            "preset_follow": "🤝 برای ادامه سفارش با شما هماهنگ خواهیم کرد.",
        }

        await context.bot.send_message(
            target,
            messages[action],
        )
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("✅ پیام برای مشتری ارسال شد.")

    elif action == "custom":
        context.user_data["admin_message_mode"] = target
        context.user_data["admin_order_id"] = order_id

        await query.message.reply_text(
            "✍️ پیام دلخواه خود را برای مشتری بنویسید:"
        )

    elif action == "customeredit":
        pass


# =============== پایان اصلاح سفارش ===============

async def edit_finished(query, context, order_id):
    context.user_data.pop("editing_order", None)
    context.user_data.pop("editing_field", None)
    context.user_data.pop("waiting_edit_other", None)

    await context.bot.send_message(
        orders[order_id]["user_id"],
        "✅ اطلاعات شما اصلاح شد و برای مدیریت ارسال می‌شود.",
    )

    await send_order_to_admin(context, order_id)
    await query.message.reply_text(
        "✅ اطلاعات اصلاح شد و سفارش جدید برای مدیریت ارسال شد."
    )


# =============== دریافت پیام متنی ===============

async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    user_id = update.effective_user.id
    text = message.text.strip()

    # پیام دلخواه مدیر
    if user_id == ADMIN_ID and context.user_data.get("admin_message_mode"):
        target = context.user_data.pop("admin_message_mode")
        context.user_data.pop("admin_order_id", None)

        await context.bot.send_message(
            target,
            "📩 پیام مدیریت سایت‌یار:\n\n" + text,
        )
        await message.reply_text("✅ پیام برای مشتری ارسال شد.")
        return

    # پاسخ مدیر برای اصلاح فیلد متنی
    if user_id == ADMIN_ID and context.user_data.get("waiting_edit_other"):
        order_id = context.user_data.get("editing_order")
        key = context.user_data.get("editing_field")

        if order_id not in orders or key not in LABELS:
            await message.reply_text("⚠️ سفارش پیدا نشد.")
            return

        orders[order_id]["form"][key] = text
        await context.bot.send_message(
            orders[order_id]["user_id"],
            "✅ اطلاعات شما اصلاح شد و برای مدیریت ارسال می‌شود.",
        )

        context.user_data.pop("waiting_edit_other", None)
        context.user_data.pop("editing_order", None)
        context.user_data.pop("editing_field", None)

        await send_order_to_admin(context, order_id)
        await message.reply_text(
            "✅ اطلاعات اصلاح شد و سفارش برای مدیریت ارسال شد."
        )
        return

    # پاسخ سایر در فرم مشتری
    if context.user_data.get("waiting_other"):
        context.user_data.pop("waiting_other", None)
        await save_answer(message, context, text)
        return

    # پاسخ توضیحات تکمیلی
    if context.user_data.get("waiting_details"):
        context.user_data.pop("waiting_details", None)
        await save_answer(message, context, text)
        return

    # پاسخ متنی مشتری برای اصلاح سفارش
    if context.user_data.get("customer_edit_order"):
        order_id = context.user_data["customer_edit_order"]
        key = context.user_data["customer_edit_field"]

        if order_id not in orders:
            context.user_data.clear()
            await message.reply_text("⚠️ سفارش پیدا نشد.")
            return

        orders[order_id]["form"][key] = text
        context.user_data.pop("customer_edit_order", None)
        context.user_data.pop("customer_edit_field", None)

        await message.reply_text("✅ پاسخ شما ثبت شد.")

        await context.bot.send_message(
            ADMIN_ID,
            "✏️ مشتری اطلاعات سفارش را اصلاح کرده است.",
        )
        await send_order_to_admin(context, order_id)
        return

    # پاسخ‌های فرم
    if "form" in context.user_data:
        if not await is_member(user_id, context):
            await show_join(message)
            return

        await save_answer(message, context, text)
        return

    await message.reply_text(
        "برای شروع ثبت سفارش، دستور /start را ارسال کنید."
    )


# =============== اصلاح مشتری ===============

async def customer_edit_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if not data.startswith("customeredit:"):
        return

    _, order_id, key = data.split(":")

    if order_id not in orders:
        await query.message.reply_text("⚠️ سفارش پیدا نشد.")
        return

    if query.from_user.id != orders[order_id]["user_id"]:
        return

    question = next(q for q in QUESTIONS if q["key"] == key)

    if question["options"]:
        keyboard = []

        for i, option in enumerate(question["options"]):
            keyboard.append([
                InlineKeyboardButton(
                    option,
                    callback_data=f"customerpick:{order_id}:{key}:{i}",
                )
            ])

        await query.message.reply_text(
            f"✏️ مقدار جدید {LABELS[key]} را انتخاب کنید:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    else:
        context.user_data["customer_edit_order"] = order_id
        context.user_data["customer_edit_field"] = key

        await query.message.reply_text(
            f"✏️ مقدار جدید {LABELS[key]} را بنویسید:"
        )


async def customer_pick_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    _, order_id, key, option_index = query.data.split(":")

    if order_id not in orders:
        await query.message.reply_text("⚠️ سفارش پیدا نشد.")
        return

    if query.from_user.id != orders[order_id]["user_id"]:
        return

    question = next(q for q in QUESTIONS if q["key"] == key)
    option = question["options"][int(option_index)]

    if option == "🔘 سایر":
        context.user_data["customer_edit_order"] = order_id
        context.user_data["customer_edit_field"] = key
        await query.message.reply_text("✍️ پاسخ جدید را بنویسید:")
        return

    if key == "details" and option == "✍️ توضیح دارم":
        context.user_data["customer_edit_order"] = order_id
        context.user_data["customer_edit_field"] = key
        await query.message.reply_text("✍️ توضیحات جدید را بنویسید:")
        return

    if key == "details" and option == "💬 حرفی ندارم":
        option = "توضیحی ندارم."

    orders[order_id]["form"][key] = option

    await query.message.reply_text("✅ اطلاعات شما اصلاح شد.")

    await context.bot.send_message(
        orders[order_id]["user_id"],
        "📨 اطلاعات اصلاح‌شده شما ثبت شد.",
    )

    await send_order_to_admin(context, order_id)


# =============== اجرای ربات ===============

def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN تنظیم نشده است.")

    if not ADMIN_ID:
        raise ValueError("ADMIN_ID تنظیم نشده است.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))

    app.add_handler(
        CallbackQueryHandler(
            customer_edit_handler,
            pattern=r"^customeredit:",
        )
    )

    app.add_handler(
        CallbackQueryHandler(
            customer_pick_handler,
            pattern=r"^customerpick:",
        )
    )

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
