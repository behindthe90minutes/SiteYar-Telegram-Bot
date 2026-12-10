
import logging
import os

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

# ================= تنظیمات =================

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_USERNAME = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

SITE_LINK = "https://YOUR-WEBSITE-ADDRESS"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

# ================= اطلاعات موقت =================

sessions = {}
code_requests = {}
next_request_id = 1

# ================= منوی اصلی =================

def main_menu():
    keyboard = [
        [
            InlineKeyboardButton(
                "🌐 طراحی سایت",
                callback_data="design_site"
            ),
            InlineKeyboardButton(
                "🤖 ساخت ربات",
                callback_data="make_bot"
            ),
        ],
        [
            InlineKeyboardButton(
                "📝 ثبت سفارش",
                callback_data="empty_order"
            ),
            InlineKeyboardButton(
                "✅ تکمیل سفارش",
                callback_data="complete_order"
            ),
        ],
    ]

    return InlineKeyboardMarkup(keyboard)


# ================= عضویت کانال =================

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


async def show_membership(update, context):
    keyboard = [
        [
            InlineKeyboardButton(
                "📢 عضویت در کانال",
                url=CHANNEL_LINK,
            )
        ],
        [
            InlineKeyboardButton(
                "✅ بررسی عضویت",
                callback_data="check_member",
            )
        ],
    ]

    text = (
        "برای استفاده از ربات ابتدا در کانال ما عضو شوید.\n\n"
        "پس از عضویت، روی دکمه بررسی عضویت بزنید."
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


# ================= شروع ربات =================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    if not await is_member(user_id, context):
        await show_membership(update, context)
        return

    sessions.pop(user_id, None)

    await update.message.reply_text(
        "سلام! 👋\n\n"
        "به ربات سایت‌یار خوش آمدید.\n"
        "لطفاً یکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=main_menu(),
    )


# ================= دریافت کد سفارش =================

async def receive_code(update, context):

    global next_request_id

    user_id = update.effective_user.id

    if not await is_member(user_id, context):
        await show_membership(update, context)
        return

    if not context.user_data.get("waiting_for_code"):
        return

    code = update.message.text.strip().upper()

    if len(code) < 5 or len(code) > 40 or " " in code:
        await update.message.reply_text(
            "کد واردشده معتبر به نظر نمی‌رسد.\n"
            "لطفاً کد را دقیقاً از سایت کپی کنید."
        )
        return

    context.user_data["waiting_for_code"] = False

    request_id = next_request_id
    next_request_id += 1

    code_requests[request_id] = {
        "user_id": user_id,
        "username": update.effective_user.username or "ندارد",
        "name": update.effective_user.full_name,
        "code": code,
        "status": "در انتظار بررسی",
    }

    keyboard = [
        [
            InlineKeyboardButton(
                "✅ تأیید سفارش",
                callback_data=f"approve:{request_id}",
            ),
            InlineKeyboardButton(
                "❌ رد سفارش",
                callback_data=f"reject:{request_id}",
            ),
        ]
    ]

    admin_text = (
        "📥 درخواست تکمیل سفارش جدید\n\n"
        f"شماره درخواست: {request_id}\n"
        f"کد دریافتی از سایت: {code}\n"
        f"نام کاربر: {update.effective_user.full_name}\n"
        f"آیدی تلگرام: @{update.effective_user.username or 'ندارد'}\n"
        f"شناسه عددی: {user_id}\n\n"
        "لطفاً کد را بررسی و نتیجه را مشخص کنید."
    )

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=admin_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    except Exception:
        logging.exception("ارسال درخواست به مدیر ناموفق بود.")

        await update.message.reply_text(
            "ارسال درخواست با خطا مواجه شد. لطفاً بعداً دوباره تلاش کنید."
        )
        return

    await update.message.reply_text(
        "✅ کد شما با موفقیت برای مدیریت سایت‌یار ارسال شد.\n\n"
        "پس از بررسی و تأیید مدیر، نتیجه از طریق همین ربات اطلاع داده می‌شود.",
        reply_markup=main_menu(),
    )


# ================= بررسی درخواست توسط مدیر =================

async def review_request(update, context):

    query = update.callback_query
    admin_id = query.from_user.id

    if admin_id != ADMIN_ID:
        await query.answer(
            "فقط مدیر ربات اجازه بررسی سفارش را دارد.",
            show_alert=True,
        )
        return

    await query.answer()

    try:
        action, request_id = query.data.split(":")
        request_id = int(request_id)
    except ValueError:
        return

    request_data = code_requests.get(request_id)

    if not request_data:
        await query.message.reply_text(
            "این درخواست پیدا نشد."
        )
        return

    if request_data["status"] != "در انتظار بررسی":
        await query.message.reply_text(
            "این درخواست قبلاً بررسی شده است."
        )
        return

    user_id = request_data["user_id"]

    if action == "approve":

        request_data["status"] = "تأیید شده"

        await context.bot.send_message(
            chat_id=user_id,
            text=(
                "🎉 کد سفارش شما توسط مدیریت سایت‌یار تأیید شد.\n\n"
                "سفارش شما برای پیگیری مراحل بعدی ثبت شده است.\n"
                "منتظر اطلاع‌رسانی بعدی باشید."
            ),
        )

        await query.edit_message_reply_markup(
            reply_markup=None
        )

        await query.message.reply_text(
            f"✅ درخواست شماره {request_id} تأیید شد."
        )

    elif action == "reject":

        request_data["status"] = "رد شده"

        await context.bot.send_message(
            chat_id=user_id,
            text=(
                "❌ کد سفارش شما تأیید نشد.\n\n"
                "لطفاً کد دریافتی از سایت را بررسی کنید."
            ),
        )

        await query.edit_message_reply_markup(
            reply_markup=None
        )

        await query.message.reply_text(
            f"❌ درخواست شماره {request_id} رد شد."
        )


# ================= دکمه‌های اصلی =================

async def buttons(update, context):

    query = update.callback_query
    user_id = query.from_user.id
    data = query.data

    await query.answer()

    if data == "check_member":

        if await is_member(user_id, context):

            await query.message.reply_text(
                "✅ عضویت شما تأیید شد.",
                reply_markup=main_menu(),
            )

        else:
            await show_membership(update, context)

        return

    if not await is_member(user_id, context):
        await show_membership(update, context)
        return

    # طراحی سایت

    if data == "design_site":

        await query.message.reply_text(
            "🌐 بخش طراحی سایت\n\n"
            "برای مشاهده خدمات و قیمت‌ها وارد سایت شوید:\n"
            f"{SITE_LINK}"
        )

    # ساخت ربات

    elif data == "make_bot":

        await query.message.reply_text(
            "🤖 بخش ساخت ربات\n\n"
            "برای مشاهده خدمات و قیمت‌ها وارد سایت شوید:\n"
            f"{SITE_LINK}"
        )

    # ثبت سفارش فعلاً خالی

    elif data == "empty_order":

        await query.message.reply_text(
            "📝 بخش ثبت سفارش فعلاً خالی است.\n\n"
            "این قسمت در آینده فعال خواهد شد."
        )

    # تکمیل سفارش

    elif data == "complete_order":

        context.user_data["waiting_for_code"] = True

        await query.message.reply_text(
            "✅ تکمیل سفارش\n\n"
            "لطفاً کدی را که پس از ثبت سفارش از سایت دریافت کرده‌اید، ارسال کنید.\n\n"
            "مثال:\n"
            "SY-ABC123\n\n"
            "برای لغو عملیات دستور /cancel را ارسال کنید."
        )

    # تأیید یا رد مدیر

    elif data.startswith("approve:") or data.startswith("reject:"):

        await review_request(update, context)


# ================= لغو عملیات =================

async def cancel(update, context):

    context.user_data["waiting_for_code"] = False

    await update.message.reply_text(
        "عملیات لغو شد.",
        reply_markup=main_menu(),
    )


# ================= مدیریت پیام‌های متنی =================

async def receive_text(update, context):

    if context.user_data.get("waiting_for_code"):
        await receive_code(update, context)


# ================= اجرای ربات =================

def main():

    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN تنظیم نشده است.")

    if not ADMIN_ID:
        raise ValueError("ADMIN_ID تنظیم نشده است.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))

    app.add_handler(
        CallbackQueryHandler(buttons)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            receive_text,
        )
    )

    print("SiteYar Bot is running...")

    app.run_polling()


if __name__ == "__main__":
    main()
