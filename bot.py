
import os
import json
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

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

user_data = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data[user_id] = {"answers": [], "step": 0}

    keyboard = [["شروع فرم"]]

    await update.message.reply_text(
        "سلام! به سایت‌یار خوش آمدید 🤖\n"
        "برای ثبت سفارش طراحی سایت، دکمه زیر را بزنید.",
        reply_markup=ReplyKeyboardMarkup(
            keyboard, resize_keyboard=True
        ),
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    if text == "/cancel":
        user_data.pop(user_id, None)
        await update.message.reply_text("فرم لغو شد.")
        return

    if user_id not in user_data:
        await update.message.reply_text("برای شروع دستور /start را بفرستید.")
        return

    data = user_data[user_id]

    if text == "شروع فرم" and data["step"] == 0:
        await update.message.reply_text(QUESTIONS[0])
        return

    data["answers"].append(text)
    data["step"] += 1

    step = data["step"]

    if step >= len(QUESTIONS):
        summary = "📋 سفارش جدید سایت‌یار\n\n"
        for question, answer in zip(QUESTIONS, data["answers"]):
            summary += f"{question}\n{answer}\n\n"

        await update.message.reply_text(
            "✅ اطلاعات شما ثبت شد. از ثبت سفارش شما سپاسگزاریم!"
        )

        if ADMIN_ID:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=summary,
            )

        user_data.pop(user_id, None)
        return

    keyboard = CHOICES.get(step)
    markup = ReplyKeyboardMarkup(
        [keyboard], resize_keyboard=True
    ) if keyboard else ReplyKeyboardMarkup(
        [["لغو فرم"]], resize_keyboard=True
    )

    await update.message.reply_text(
        QUESTIONS[step],
        reply_markup=markup,
    )


def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN تنظیم نشده است.")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )
    app.run_polling()


if __name__ == "__main__":
    main()
