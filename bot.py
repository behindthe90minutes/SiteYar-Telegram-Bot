
import os
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ==================== تنظیمات ====================

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)


# ==================== سوالات طراحی سایت ====================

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


# ==================== سوالات ساخت ربات ====================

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


# ==================== منوی اصلی ====================

def main_menu():
    keyboard = [
        [
            InlineKeyboardButton(
                "🌐 طراحی سایت",
                callback_data="site"
            )
        ],
        [
            InlineKeyboardButton(
                "🤖 ساخت ربات",
                callback_data="bot"
            )
        ],
        [
            InlineKeyboardButton(
                "📝 ثبت سفارش",
                callback_data="disabled"
            )
        ],
        [
            InlineKeyboardButton(
                "✅ تکمیل سفارش",
                callback_data="disabled"
            )
        ],
    ]

    return InlineKeyboardMarkup(keyboard)


# ==================== بررسی عضویت ====================

async def check_membership(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL,
            user_id=user_id
        )

        return member.status in [
            "member",
            "administrator",
            "creator",
        ]

    except Exception:
        logger.exception("Membership check failed")
        return False


# ==================== دستور شروع ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    context.user_data.pop("form", None)

    is_member = await check_membership(user.id, context)

    if not is_member:
        keyboard = [
            [
                InlineKeyboardButton(
                    "📢 عضویت در کانال",
                    url=CHANNEL_LINK
                )
            ],
            [
                InlineKeyboardButton(
                    "🔄 بررسی عضویت",
                    callback_data="check_join"
                )
            ],
        ]

        await update.message.reply_text(
            "سلام! به ربات سایت‌یار خوش آمدید 🤖\n\n"
            "برای استفاده از ربات، ابتدا در کانال ما عضو شوید.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    await update.message.reply_text(
        "سلام! به سایت‌یار خوش آمدید 🤖\n\n"
        "لطفاً یکی از خدمات زیر را انتخاب کنید:",
        reply_markup=main_menu()
    )


# ==================== شروع فرم ====================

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

    await query.message.reply_text(
        f"{title}\n\n"
        "لطفاً به سؤال‌های زیر پاسخ دهید.\n"
        "برای هر سؤال، گزینه موردنظر را انتخاب کنید."
    )

    await ask_question(query.message, context)


# ==================== نمایش سوال ====================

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
                callback_data=f"answer:{option_index}"
            )
        ])

    await message.reply_text(
        question["title"],
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ==================== ثبت پاسخ ====================

async def save_answer(query, context):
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
    option_index = int(query.data.split(":")[1])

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


# ==================== پایان فرم و ارسال به ادمین ====================

async def finish_form(message, context):
    form = context.user_data.get("form")

    if not form:
        return

    user = message.chat

    # اطلاعات کاربر از اطلاعات فرم گرفته می‌شود.
    user_data = context.user_data.get("form_user")

    if not user_data:
        await message.reply_text(
            "اطلاعات کاربر در دسترس نیست. لطفاً دوباره /start را بزنید."
        )
        context.user_data.pop("form", None)
        return

    report = (
        "📥 درخواست جدید سایت‌یار\n\n"
        f"نوع درخواست: {form['title']}\n"
        f"نام کاربر: {user_data['name']}\n"
        f"آیدی عددی: {user_data['id']}\n"
        f"یوزرنیم: {user_data['username']}\n\n"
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
        logger.exception("Sending order to admin failed")

        await message.reply_text(
            "متأسفانه ارسال درخواست با مشکل مواجه شد.\n"
            "لطفاً کمی بعد دوباره تلاش کنید."
        )

        context.user_data.pop("form", None)
        context.user_data.pop("form_user", None)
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


# ==================== مدیریت دکمه‌ها ====================

async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    data = query.data

    # بررسی عضویت
    if data == "check_join":
        is_member = await check_membership(
            query.from_user.id,
            context
        )

        if is_member:
            await query.message.reply_text(
                "عضویت شما تأیید شد ✅\n\n"
                "اکنون می‌توانید از خدمات سایت‌یار استفاده کنید.",
                reply_markup=main_menu()
            )
        else:
            await query.message.reply_text(
                "هنوز عضویت شما تأیید نشده است.\n"
                "ابتدا در کانال عضو شوید و دوباره بررسی کنید."
            )

        return

    # بخش‌های غیرفعال
    if data == "disabled":
        await query.message.reply_text(
            "⏳ این بخش در آپدیت‌های بعدی فعال می‌شود."
        )
        return

    # اطمینان از عضویت هنگام انتخاب خدمات
    if not await check_membership(query.from_user.id, context):
        keyboard = [
            [
                InlineKeyboardButton(
                    "📢 عضویت در کانال",
                    url=CHANNEL_LINK
                )
            ],
            [
                InlineKeyboardButton(
                    "🔄 بررسی عضویت",
                    callback_data="check_join"
                )
            ],
        ]

        await query.message.reply_text(
            "برای استفاده از خدمات، ابتدا عضو کانال شوید.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    # ثبت اطلاعات کاربر برای فرم
    context.user_data["form_user"] = {
        "name": query.from_user.full_name,
        "id": query.from_user.id,
        "username": (
            f"@{query.from_user.username}"
            if query.from_user.username
            else "ندارد"
        ),
    }

    # شروع فرم طراحی سایت
    if data == "site":
        await start_form(query, context, "site")
        return

    # شروع فرم ساخت ربات
    if data == "bot":
        await start_form(query, context, "bot")
        return

    # انتخاب پاسخ سؤال
    if data.startswith("answer:"):
        await save_answer(query, context)
        return


# ==================== اجرای ربات ====================

def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN در Secrets تنظیم نشده است.")

    if not ADMIN_ID:
        raise ValueError("ADMIN_ID در Secrets تنظیم نشده است.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))

    app.add_handler(
        CallbackQueryHandler(button_handler)
    )

    print("SiteYar Bot is running...")

    app.run_polling()


if __name__ == "__main__":
    main()
