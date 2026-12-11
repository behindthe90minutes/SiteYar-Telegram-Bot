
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

logger = logging.getLogger(__name__)


# ================= اطلاعات موقت =================

code_requests = {}
next_request_id = 1


# ================= سوالات طراحی سایت =================

SITE_QUESTIONS = [
    {
        "title": "۱. چه نوع سایتی می‌خواهید؟",
        "options": [
            "فروشگاهی",
            "شرکتی",
            "شخصی",
            "آموزشی",
            "خبری",
            "خدماتی",
            "سایر",
        ],
    },
    {
        "title": "۲. زمینه فعالیت شما چیست؟",
        "options": [
            "پوشاک و مد",
            "مواد غذایی",
            "فناوری و کامپیوتر",
            "آموزش",
            "خدمات فنی",
            "هنر و سرگرمی",
            "سایر",
        ],
    },
    {
        "title": "۳. هدف اصلی شما از داشتن سایت چیست؟",
        "options": [
            "فروش محصولات",
            "معرفی شرکت یا مجموعه",
            "معرفی خدمات",
            "آموزش آنلاین",
            "اطلاع‌رسانی",
            "سایر",
        ],
    },
    {
        "title": "۴. چه بخش‌هایی در سایت نیاز دارید؟",
        "options": [
            "صفحه اصلی و درباره ما",
            "محصولات و خدمات",
            "تماس با ما",
            "وبلاگ و مقالات",
            "گالری تصاویر",
            "همه موارد",
            "سایر",
        ],
    },
    {
        "title": "۵. چه محصول یا خدماتی ارائه می‌کنید؟",
        "options": [
            "محصولات فیزیکی",
            "محصولات دیجیتال",
            "خدمات",
            "دوره‌های آموزشی",
            "مشاوره",
            "ترکیبی از موارد بالا",
            "سایر",
        ],
    },
    {
        "title": "۶. چه سبک طراحی‌ای می‌پسندید؟",
        "options": [
            "ساده و مینیمال",
            "مدرن و حرفه‌ای",
            "رسمی و شرکتی",
            "رنگی و خلاقانه",
            "لوکس",
            "فرقی ندارد",
        ],
    },
    {
        "title": "۷. چه امکاناتی برای سایت می‌خواهید؟",
        "options": [
            "سبد خرید و پرداخت آنلاین",
            "پنل مدیریت",
            "ثبت‌نام و ورود کاربران",
            "فرم تماس و ثبت درخواست",
            "جست‌وجوی محصولات",
            "چند مورد از این‌ها",
            "هنوز نمی‌دانم",
        ],
    },
    {
        "title": "۸. بودجه تقریبی شما چقدر است؟",
        "options": [
            "اقتصادی",
            "متوسط",
            "حرفه‌ای",
            "بیش از حد معمول",
            "هنوز مشخص نیست",
        ],
    },
]


# ================= سوالات ساخت ربات =================

BOT_QUESTIONS = [
    {
        "title": "۱. چه نوع رباتی می‌خواهید؟",
        "options": [
            "ربات فروشگاهی",
            "ربات پشتیبانی",
            "ربات عضویت اجباری",
            "ربات مدیریت گروه",
            "ربات ثبت سفارش",
            "ربات اختصاصی",
        ],
    },
    {
        "title": "۲. هدف اصلی ربات چیست؟",
        "options": [
            "فروش محصولات",
            "پاسخ‌گویی خودکار",
            "ثبت سفارش مشتریان",
            "مدیریت کاربران",
            "ارسال پیام و اطلاع‌رسانی",
            "سرگرمی و خدمات",
            "سایر",
        ],
    },
    {
        "title": "۳. ربات برای چه افرادی استفاده می‌شود؟",
        "options": [
            "مشتریان",
            "اعضای یک گروه",
            "اعضای یک کانال",
            "کارمندان مجموعه",
            "استفاده عمومی",
        ],
    },
    {
        "title": "۴. چه امکاناتی برای ربات نیاز دارید؟",
        "options": [
            "دکمه‌های شیشه‌ای",
            "فرم و پرسش‌وپاسخ",
            "پنل مدیریت",
            "ارسال پیام خودکار",
            "پرداخت آنلاین",
            "سیستم ثبت سفارش",
            "ترکیبی از چند مورد",
        ],
    },
    {
        "title": "۵. آیا ربات باید به سرویس دیگری متصل شود؟",
        "options": [
            "درگاه پرداخت",
            "سایت یا فروشگاه",
            "کانال تلگرام",
            "پایگاه داده",
            "چند سرویس مختلف",
            "خیر",
            "هنوز نمی‌دانم",
        ],
    },
    {
        "title": "۶. بودجه تقریبی شما چقدر است؟",
        "options": [
            "اقتصادی",
            "متوسط",
            "حرفه‌ای",
            "بیش از حد معمول",
            "هنوز مشخص نیست",
        ],
    },
]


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
        logger.exception("Membership check failed")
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

    context.user_data.clear()

    # بررسی عضویت فقط هنگام شروع
    if not await is_member(user_id, context):
        context.user_data["member_verified"] = False
        await show_membership(update, context)
        return

    context.user_data["member_verified"] = True

    await update.message.reply_text(
        "سلام! 👋\n\n"
        "به ربات سایت‌یار خوش آمدید.\n"
        "لطفاً یکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=main_menu(),
    )


# ================= شروع فرم طراحی سایت یا ربات =================

async def start_form(query, context, form_type):
    if form_type == "site":
        questions = SITE_QUESTIONS
        title = "🌐 فرم درخواست طراحی سایت"

    else:
        questions = BOT_QUESTIONS
        title = "🤖 فرم درخواست ساخت ربات"

    context.user_data["form"] = {
        "type": form_type,
        "title": title,
        "questions": questions,
        "index": 0,
        "answers": [],
    }

    user = query.from_user

    context.user_data["form_user"] = {
        "id": user.id,
        "name": user.full_name,
        "username": (
            f"@{user.username}"
            if user.username
            else "ندارد"
        ),
    }

    await query.message.reply_text(
        f"{title}\n\n"
        "لطفاً به سؤال‌های زیر پاسخ دهید.\n"
        "برای هر سؤال، گزینه موردنظر را انتخاب کنید."
    )

    await ask_question(query.message, context)


# ================= نمایش سوال =================

async def ask_question(message, context):
    form = context.user_data.get("form")

    if not form:
        return

    index = form["index"]
    questions = form["questions"]

    if index >= len(questions):
        await finish_form(message, context)
        return

    question = questions[index]

    keyboard = []

    for option_index, option in enumerate(question["options"]):
        keyboard.append([
            InlineKeyboardButton(
                option,
                callback_data=f"form_answer:{option_index}"
            )
        ])

    await message.reply_text(
        question["title"],
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ================= ثبت پاسخ سوال =================

async def save_form_answer(query, context):
    form = context.user_data.get("form")

    if not form:
        await query.message.reply_text(
            "فرم فعالی ندارید. برای شروع دوباره از منوی اصلی استفاده کنید.",
            reply_markup=main_menu()
        )
        return

    index = form["index"]
    questions = form["questions"]

    if index >= len(questions):
        return

    question = questions[index]

    try:
        option_index = int(query.data.split(":")[1])
    except (ValueError, IndexError):
        return

    options = question["options"]

    if option_index < 0 or option_index >= len(options):
        return

    selected_option = options[option_index]

    form["answers"].append({
        "question": question["title"],
        "answer": selected_option,
    })

    form["index"] += 1

    await query.message.reply_text(
        f"پاسخ شما ثبت شد: {selected_option} ✅"
    )

    if form["index"] >= len(questions):
        await finish_form(query.message, context)
    else:
        await ask_question(query.message, context)


# ================= پایان فرم و ارسال برای ادمین =================

async def finish_form(message, context):
    form = context.user_data.get("form")
    user_data = context.user_data.get("form_user")

    if not form or not user_data:
        return

    report = (
        "📥 درخواست جدید سایت‌یار\n\n"
        f"نوع درخواست: {form['title']}\n"
        f"نام کاربر: {user_data['name']}\n"
        f"یوزرنیم: {user_data['username']}\n"
        f"شناسه عددی: {user_data['id']}\n\n"
        "📋 پاسخ‌های کاربر:\n"
    )

    for number, answer in enumerate(form["answers"], start=1):
        report += (
            f"\n{number}. {answer['question']}\n"
            f"پاسخ: {answer['answer']}\n"
        )

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=report
        )

    except Exception:
        logger.exception("Sending form to admin failed")

        await message.reply_text(
            "ارسال درخواست با خطا مواجه شد.\n"
            "لطفاً کمی بعد دوباره تلاش کنید."
        )
        return

    await message.reply_text(
        "✅ درخواست شما با موفقیت ثبت شد.\n\n"
        "پاسخ‌های شما برای مدیریت سایت‌یار ارسال شد.\n"
        "درخواست شما بررسی خواهد شد.\n\n"
        "از اعتماد شما سپاسگزاریم 🌹",
        reply_markup=main_menu()
    )

    context.user_data.pop("form", None)
    context.user_data.pop("form_user", None)


# ================= دریافت کد سفارش از سایت =================

async def receive_code(update, context):
    global next_request_id

    user_id = update.effective_user.id

    # فقط اگر وضعیت عضویت هنوز تأیید نشده باشد، بررسی می‌شود
    if not context.user_data.get("member_verified"):
        if not await is_member(user_id, context):
            await show_membership(update, context)
            return

        context.user_data["member_verified"] = True

    if not context.user_data.get("waiting_for_code"):
        return

    code = update.message.text.strip().upper()

    if (
        len(code) < 5
        or len(code) > 40
        or " " in code
    ):
        await update.message.reply_text(
            "کد واردشده معتبر به نظر نمی‌رسد.\n"
            "لطفاً کد را دقیقاً از سایت کپی کنید."
        )
        return

    request_id = next_request_id
    next_request_id += 1

    user = update.effective_user

    request_data = {
        "user_id": user_id,
        "username": user.username or "ندارد",
        "name": user.full_name,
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
        f"نام کاربر: {user.full_name}\n"
        f"آیدی تلگرام: @{user.username or 'ندارد'}\n"
        f"شناسه عددی: {user_id}\n\n"
        "لطفاً کد را بررسی و نتیجه را مشخص کنید."
    )

    # ثبت موقت درخواست
    code_requests[request_id] = request_data

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=admin_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    except Exception:
        logger.exception("Sending code request to admin failed")

        code_requests.pop(request_id, None)

        await update.message.reply_text(
            "ارسال درخواست با خطا مواجه شد.\n"
            "لطفاً بعداً دوباره تلاش کنید."
        )
        return

    context.user_data["waiting_for_code"] = False

    await update.message.reply_text(
        "✅ کد شما با موفقیت برای مدیریت سایت‌یار ارسال شد.\n\n"
        "پس از بررسی و تأیید مدیر، نتیجه از طریق همین ربات اطلاع داده می‌شود.",
        reply_markup=main_menu(),
    )


# ================= بررسی درخواست توسط مدیر =================

async def review_request(update, context):
    query = update.callback_query

    if query.from_user.id != ADMIN_ID:
        await query.answer(
            "فقط مدیر ربات اجازه بررسی سفارش را دارد.",
            show_alert=True,
        )
        return

    await query.answer()

    try:
        action, request_id = query.data.split(":")
        request_id = int(request_id)
    except (ValueError, IndexError):
        return

    request_data = code_requests.get(request_id)

    if not request_data:
        await query.message.reply_text(
            "این درخواست پیدا نشد یا اطلاعات آن پس از راه‌اندازی مجدد پاک شده است."
        )
        return

    if request_data["status"] != "در انتظار بررسی":
        await query.message.reply_text(
            "این درخواست قبلاً بررسی شده است."
        )
        return

    user_id = request_data["user_id"]

    if action == "approve":
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    "🎉 کد سفارش شما توسط مدیریت سایت‌یار تأیید شد.\n\n"
                    "سفارش شما برای پیگیری مراحل بعدی ثبت شده است.\n"
                    "منتظر اطلاع‌رسانی بعدی باشید."
                ),
            )

        except Exception:
            logger.exception("Sending approval message failed")
            await query.message.reply_text(
                "ارسال پیام به کاربر ناموفق بود. دوباره تلاش کنید."
            )
            return

        request_data["status"] = "تأیید شده"

        await query.edit_message_reply_markup(reply_markup=None)

        await query.message.reply_text(
            f"✅ درخواست شماره {request_id} تأیید شد."
        )

    elif action == "reject":
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    "❌ کد سفارش شما تأیید نشد.\n\n"
                    "لطفاً کد دریافتی از سایت را بررسی کنید."
                ),
            )

        except Exception:
            logger.exception("Sending rejection message failed")
            await query.message.reply_text(
                "ارسال پیام به کاربر ناموفق بود. دوباره تلاش کنید."
            )
            return

        request_data["status"] = "رد شده"

        await query.edit_message_reply_markup(reply_markup=None)

        await query.message.reply_text(
            f"❌ درخواست شماره {request_id} رد شد."
        )


# ================= دکمه‌های اصلی =================

async def buttons(update, context):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data

    # پاسخ سریع به فشردن دکمه
    await query.answer()

    # دکمه‌های بررسی مدیر
    if data.startswith("approve:") or data.startswith("reject:"):
        await review_request(update, context)
        return

    # پاسخ سؤال‌های فرم
    if data.startswith("form_answer:"):
        await save_form_answer(query, context)
        return

    # بررسی عضویت
    if data == "check_member":
        if await is_member(user_id, context):
            context.user_data["member_verified"] = True

            await query.message.reply_text(
                "✅ عضویت شما تأیید شد.",
                reply_markup=main_menu(),
            )
        else:
            context.user_data["member_verified"] = False
            await show_membership(update, context)

        return

    # از این قسمت به بعد کاربر باید قبلاً تأیید شده باشد
    if not context.user_data.get("member_verified"):
        await show_membership(update, context)
        return

    # طراحی سایت
    if data == "design_site":
        context.user_data["waiting_for_code"] = False
        await start_form(query, context, "site")
        return

    # ساخت ربات
    if data == "make_bot":
        context.user_data["waiting_for_code"] = False
        await start_form(query, context, "bot")
        return

    # ثبت سفارش غیرفعال
    if data == "empty_order":
        await query.message.reply_text(
            "📝 بخش ثبت سفارش\n\n"
            "⏳ این بخش در آپدیت‌های بعدی فعال می‌شود."
        )
        return

    # تکمیل سفارش
    if data == "complete_order":
        context.user_data.pop("form", None)
        context.user_data.pop("form_user", None)

        context.user_data["waiting_for_code"] = True

        await query.message.reply_text(
            "✅ تکمیل سفارش\n\n"
            "لطفاً کدی را که پس از ثبت سفارش از سایت دریافت کرده‌اید، ارسال کنید.\n\n"
            "مثال:\n"
            "SY-ABC123\n\n"
            "برای لغو عملیات دستور /cancel را ارسال کنید."
        )
        return


# ================= لغو عملیات =================

async def cancel(update, context):
    context.user_data["waiting_for_code"] = False
    context.user_data.pop("form", None)
    context.user_data.pop("form_user", None)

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

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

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

    app.run_polling(
        drop_pending_updates=True,
        timeout=10,
        bootstrap_retries=5,
    )


if __name__ == "__main__":
    main()
