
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
    "نام و نام خانوادگی شما چیست؟",
    "شماره تماس خود را وارد کنید؟",
    "نام کسب‌وکار یا برند شما چیست؟",
    "زمینه فعالیت شما چیست؟",
    "آیا دامنه دارید؟",
    "آیا هاست دارید؟",
    "هدف اصلی شما از طراحی سایت چیست؟",
    "چه نوع سایتی نیاز دارید؟",
    "توضیحات تکمیلی پروژه را بنویسید.",
]

CHOICES = {
    4: ["بله", "خیر", "نمی‌دانم"],
    5: ["بله", "خیر", "نمی‌دانم"],
    6: ["فروش محصولات", "معرفی کسب‌وکار", "آموزشی", "شخصی", "سایر"],
    7: ["فروشگاهی", "شرکتی", "شخصی", "آموزشی", "سایر"],
}


async def show_join(update, context):
    keyboard = [
        [InlineKeyboardButton("عضویت در کانال", url=CHANNEL_LINK)],
        [InlineKeyboardButton("عضو شدم، ادامه", callback_data="check_join")]
    ]

    await update.message.reply_text(
        "سلام! به سایت‌یار خوش آمدید 🤖\n\n"
        "برای ادامه ابتدا عضو کانال ما شوید:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await show_join(update, context)


async def check_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL,
            user_id=query.from_user.id
        )

        if member.status in ("member", "administrator", "creator") or (
            member.status == "restricted" and member.is_member
        ):
            keyboard = [[
                InlineKeyboardButton(
                    "شروع ثبت سفارش",
                    callback_data="start_form"
                )
            ]]

            await query.edit_message_text(
                "✅ عضویت شما تأیید شد!\n"
                "برای ثبت سفارش طراحی سایت روی دکمه زیر بزنید.",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            await query.answer(
                "هنوز عضو کانال نشده‌اید!",
                show_alert=True
            )

    except Exception:
        await query.answer(
            "بررسی عضویت انجام نشد. لطفاً ادمین بودن ربات در کانال را بررسی کنید.",
            show_alert=True
        )


async def start_form(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    context.user_data["answers"] = []
    context.user_data["step"] = 0
    context.user_data["awaiting_submit"] = False

    await query.edit_message_text(QUESTIONS[0])


async def ask_question(update, context):
    step = context.user_data["step"]
    keyboard = CHOICES.get(step)

    markup = ReplyKeyboardMarkup(
        [keyboard],
        resize_keyboard=True
    ) if keyboard else ReplyKeyboardMarkup(
        [["لغو فرم"]],
        resize_keyboard=True
    )

    await update.message.reply_text(
        QUESTIONS[step],
        reply_markup=markup
    )


async def receive_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if "step" not in context.user_data:
        await update.message.reply_text("برای شروع دستور /start را بفرستید.")
        return

    text = update.message.text

    if text == "لغو فرم":
        context.user_data.clear()
        await update.message.reply_text(
            "فرم لغو شد.",
            reply_markup=ReplyKeyboardRemove()
        )
        return

    if context.user_data.get("awaiting_submit"):
        await update.message.reply_text(
            "برای ثبت سفارش، دکمه «ارسال برای بررسی» را بزنید."
        )
        return

    context.user_data["answers"].append(text)
    context.user_data["step"] += 1

    step = context.user_data["step"]

    if step < len(QUESTIONS):
        await ask_question(update, context)
        return

    summary = "📋 پیش‌نمایش سفارش سایت‌یار\n\n"

    for question, answer in zip(
        QUESTIONS,
        context.user_data["answers"]
    ):
        summary += f"{question}\n{answer}\n\n"

    context.user_data["awaiting_submit"] = True
    context.user_data["summary"] = summary

    keyboard = [[
        InlineKeyboardButton(
            "📨 ارسال برای بررسی",
            callback_data="submit_order"
        )
    ]]

    await update.message.reply_text(
        summary + "اگر اطلاعات درست است، دکمه زیر را بزنید:",
        reply_markup=ReplyKeyboardRemove()
    )

    await update.message.reply_text(
        "آماده ارسال سفارش هستید؟",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def submit_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if not context.user_data.get("awaiting_submit"):
        await query.edit_message_text("سفارشی برای ارسال وجود ندارد.")
        return

    if not ADMIN_ID:
        await query.edit_message_text(
            "خطا: شناسه مدیر تنظیم نشده است."
        )
        return

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                context.user_data["summary"]
                + f"\nشناسه مشتری: {query.from_user.id}"
                + f"\nنام کاربری: @{query.from_user.username or 'ندارد'}"
            )
        )

        context.user_data.clear()

        await query.edit_message_text(
            "✅ سفارش شما با موفقیت برای بررسی ارسال شد.\n"
            "از اعتماد شما به سایت‌یار سپاسگزاریم 🤖"
        )

    except Exception:
        await query.edit_message_text(
            "ارسال سفارش انجام نشد. لطفاً بعداً دوباره تلاش کنید."
        )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "فرم لغو شد.",
        reply_markup=ReplyKeyboardRemove()
    )


def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN تنظیم نشده است.")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(check_join, pattern="^check_join$"))
    app.add_handler(CallbackQueryHandler(start_form, pattern="^start_form$"))
    app.add_handler(CallbackQueryHandler(submit_order, pattern="^submit_order$"))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, receive_answer)
    )

    app.run_polling()


if __name__ == "__main__":
    main()
