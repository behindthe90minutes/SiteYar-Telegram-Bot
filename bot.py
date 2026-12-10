
import os
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

QUESTIONS = [
    ("👤 نام و نام خانوادگی شما چیست؟", None),
    ("📞 شماره تماس خود را وارد کنید:", None),
    ("🏢 نام کسب‌وکار یا برند شما چیست؟", None),
    ("💼 زمینه فعالیت شما چیست؟", ["فروشگاهی", "خدماتی", "آموزشی", "شخصی", "سایر"]),
    ("🌐 آیا دامنه دارید؟", ["بله", "خیر", "نیاز به راهنمایی دارم", "سایر"]),
    ("💻 وضعیت هاست شما چگونه است؟", [
        "✅ هاست دارم",
        "❌ هاست ندارم",
        "🛒 نیاز به خرید هاست دارم",
        "🔄 نیاز به انتقال هاست دارم",
        "❓ اطلاعاتی درباره هاست ندارم",
        "سایر"
    ]),
    ("🎯 هدف شما از طراحی سایت چیست؟", [
        "فروش محصولات",
        "معرفی کسب‌وکار",
        "ارائه خدمات",
        "آموزشی",
        "شخصی",
        "سایر"
    ]),
    ("🖥 چه نوع سایتی نیاز دارید؟", [
        "فروشگاهی",
        "شرکتی",
        "شخصی",
        "آموزشی",
        "خبری",
        "سایر"
    ]),
    ("📝 توضیحات تکمیلی پروژه را بنویسید:", None),
]

user_data = {}
orders = {}


def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 عضویت در کانال", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ عضو شدم، ادامه", callback_data="check_join")]
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "سلام! به سایت‌یار خوش آمدید 🤖🌐\n\n"
        "برای ادامه، ابتدا عضو کانال ما شوید:",
        reply_markup=main_keyboard()
    )


async def ask_question(chat_id, context):
    step = context.user_data["step"]
    question, choices = QUESTIONS[step]

    if choices:
        keyboard = [[x] for x in choices]
        keyboard.append(["❌ لغو فرم"])
        markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    else:
        markup = ReplyKeyboardMarkup(
            [["❌ لغو فرم"]],
            resize_keyboard=True
        )

    await context.bot.send_message(
        chat_id=chat_id,
        text=question,
        reply_markup=markup
    )


async def check_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    try:
        member = await context.bot.get_chat_member(
            CHANNEL, query.from_user.id
        )

        if member.status in ("member", "administrator", "creator") or (
            member.status == "restricted" and member.is_member
        ):
            await query.edit_message_text(
                "🎉 عضویت شما تأیید شد!\n"
                "برای ثبت سفارش آماده‌اید.",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton(
                        "🚀 شروع ثبت سفارش",
                        callback_data="start_form"
                    )
                ]])
            )
        else:
            await query.answer(
                "ابتدا عضو کانال شوید و دوباره امتحان کنید.",
                show_alert=True
            )
    except Exception:
        await query.answer(
            "⚠️ ربات باید در کانال مدیر باشد.",
            show_alert=True
        )


async def start_form(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["step"] = 0
    context.user_data["answers"] = []
    context.user_data["awaiting_submit"] = False
    await query.edit_message_text("📝 فرم ثبت سفارش شروع شد.")
    await ask_question(query.message.chat_id, context)


async def receive_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id

    if text == "❌ لغو فرم":
        context.user_data.clear()
        await update.message.reply_text(
            "فرم لغو شد.",
            reply_markup=ReplyKeyboardRemove()
        )
        return

    # دریافت پیام دلخواه مدیر
    if context.user_data.get("admin_message_mode"):
        target_id = context.user_data.pop("admin_message_mode")
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text="📩 پیام سایت‌یار:\n\n" + text
            )
            await update.message.reply_text("✅ پیام ارسال شد.")
        except Exception:
            await update.message.reply_text("❌ ارسال پیام ناموفق بود.")
        return

    if user_id == ADMIN_ID and context.user_data.get("admin_reply"):
        target_id = context.user_data.pop("admin_reply")
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text="📩 پیام سایت‌یار:\n\n" + text
            )
            await update.message.reply_text("✅ پیام ارسال شد.")
        except Exception:
            await update.message.reply_text("❌ ارسال پیام ناموفق بود.")
        return

    if "step" not in context.user_data:
        await update.message.reply_text("برای شروع /start را بفرستید.")
        return

    if context.user_data.get("awaiting_submit"):
        await update.message.reply_text(
            "برای ارسال سفارش، دکمه 📨 ارسال برای بررسی را بزنید."
        )
        return

    context.user_data["answers"].append(text)
    context.user_data["step"] += 1
    step = context.user_data["step"]

    if step < len(QUESTIONS):
        await ask_question(update.effective_chat.id, context)
        return

    summary = "📥 سفارش جدید سایت‌یار\n\n"
    for (question, _), answer in zip(QUESTIONS, context.user_data["answers"]):
        summary += f"{question}\n{answer}\n\n"

    context.user_data["summary"] = summary
    context.user_data["awaiting_submit"] = True

    await update.message.reply_text(
        summary + "لطفاً اطلاعات را بررسی کنید:",
        reply_markup=ReplyKeyboardRemove()
    )
    await update.message.reply_text(
        "آیا سفارش را ارسال می‌کنید؟",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("📨 ارسال برای بررسی", callback_data="submit_order")
        ]])
    )


async def submit_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if not context.user_data.get("awaiting_submit"):
        await query.edit_message_text("سفارشی برای ارسال وجود ندارد.")
        return

    if not ADMIN_ID:
        await query.edit_message_text("شناسه مدیر تنظیم نشده است.")
        return

    user = query.from_user
    order_id = str(user.id) + "_" + str(query.message.message_id)

    summary = (
        context.user_data["summary"]
        + f"\n🆔 شناسه مشتری: {user.id}"
        + f"\n👤 نام کاربری: @{user.username or 'ندارد'}"
    )

    orders[order_id] = {
        "user_id": user.id,
        "summary": summary
    }

    keyboard = [
        [
            InlineKeyboardButton("✅ تأیید سفارش", callback_data=f"approve:{order_id}"),
            InlineKeyboardButton("❌ لغو سفارش", callback_data=f"reject:{order_id}")
        ],
        [
            InlineKeyboardButton("🔘 سایر", callback_data=f"other:{order_id}"),
            InlineKeyboardButton("✍️ پیام دلخواه", callback_data=f"custom:{order_id}")
        ]
    ]

    try:
        await context.bot.send_message(
            ADMIN_ID,
            summary,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        context.user_data.clear()
        await query.edit_message_text(
            "✅ سفارش شما برای بررسی ارسال شد.\n"
            "از اعتماد شما به سایت‌یار سپاسگزاریم 🤖"
        )
    except Exception:
        await query.edit_message_text("❌ ارسال سفارش ناموفق بود.")


async def admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        await query.answer("این بخش مخصوص مدیر است.", show_alert=True)
        return

    action, order_id = query.data.split(":", 1)
    order = orders.get(order_id)

    if not order:
        await query.edit_message_text("این سفارش در دسترس نیست.")
        return

    target = order["user_id"]

    if action == "approve":
        await context.bot.send_message(
            target,
            "🎉 سفارش شما تأیید شد!\n"
            "به‌زودی برای ادامه کار با شما تماس می‌گیریم."
        )
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("✅ سفارش تأیید شد.")

    elif action == "reject":
        await context.bot.send_message(
            target,
            "❌ سفارش شما در حال حاضر لغو شد.\n"
            "در صورت نیاز می‌توانید دوباره با ما تماس بگیرید."
        )
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("❌ سفارش لغو شد.")

    elif action == "other":
        keyboard = [
            [InlineKeyboardButton("📩 درخواست اطلاعات بیشتر", callback_data=f"preset_more:{order_id}")],
            [InlineKeyboardButton("⏳ در انتظار بررسی", callback_data=f"preset_wait:{order_id}")],
            [InlineKeyboardButton("💬 ارسال پیام دلخواه", callback_data=f"custom:{order_id}")]
        ]
        await query.message.reply_text(
            "یکی از پیام‌های آماده را انتخاب کنید:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif action == "custom":
        context.user_data["admin_message_mode"] = target
        await query.message.reply_text(
            "✍️ پیام دلخواه خود را در همین گفت‌وگو بنویسید:"
        )

    elif action == "preset_more":
        await context.bot.send_message(
            target,
            "📩 لطفاً برای تکمیل بررسی، اطلاعات بیشتری برای ما ارسال کنید."
        )
        await query.message.reply_text("پیام درخواست اطلاعات ارسال شد.")

    elif action == "preset_wait":
        await context.bot.send_message(
            target,
            "⏳ سفارش شما دریافت شد و در انتظار بررسی است."
        )
        await query.message.reply_text("پیام انتظار بررسی ارسال شد.")


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "فرم لغو شد.",
        reply_markup=ReplyKeyboardRemove()
    )


def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN تنظیم نشده است.")

    if not ADMIN_ID:
        raise ValueError("ADMIN_ID تنظیم نشده است.")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(check_join, pattern="^check_join$"))
    app.add_handler(CallbackQueryHandler(start_form, pattern="^start_form$"))
    app.add_handler(CallbackQueryHandler(submit_order, pattern="^submit_order$"))
    app.add_handler(
        CallbackQueryHandler(
            admin_action,
            pattern="^(approve|reject|other|custom|preset_more|preset_wait):"
        )
    )
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, receive_answer)
    )

    app.run_polling()


if __name__ == "__main__":
    main()
