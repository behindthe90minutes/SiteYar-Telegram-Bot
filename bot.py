
import os
import json
import sqlite3
import logging
import secrets
import string

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    CopyTextButton,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# =========================
# تنظیمات اصلی
# =========================

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_ID = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

SAMPLE_SITE = "https://behindthe90minutes.github.io/Amiri/"

BANK_IBAN = "IR590560611827016156451201"
BANK_OWNER = "امیر پارسا فتحی"

DB_PATH = os.getenv("DB_PATH", "siteyar.db")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# =========================
# سوال‌های فرم
# =========================

SITE_QUESTIONS = [
    ("نوع سایت موردنظر چیست؟", [
        "فروشگاهی", "شرکتی", "شخصی", "آموزشی", "سایر"
    ]),
    ("نام سایت یا کسب‌وکار چیست؟", None),
    ("سایت چه امکاناتی داشته باشد؟", [
        "صفحه اصلی", "فروش آنلاین", "وبلاگ",
        "پنل مدیریت", "فرم تماس", "سایر"
    ]),
    ("رنگ‌بندی موردعلاقه شما چیست؟", None),
    ("نمونه سایت موردعلاقه دارید؟", None),
    ("توضیحات تکمیلی را بنویسید.", None),
]

BOT_QUESTIONS = [
    ("ربات برای چه کاری ساخته شود؟", [
        "فروشگاهی", "پشتیبانی", "مدیریت گروه",
        "ثبت سفارش", "سایر"
    ]),
    ("نام ربات چیست؟", None),
    ("چه امکاناتی نیاز دارید؟", [
        "پنل مدیریت", "پرداخت", "ثبت سفارش",
        "ارسال پیام", "سایر"
    ]),
    ("آیا ربات نمونه‌ای دارد؟", None),
    ("توضیحات تکمیلی را بنویسید.", None),
]


# =========================
# دیتابیس
# =========================

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tracking_code TEXT UNIQUE,
                user_id INTEGER NOT NULL,
                full_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                service TEXT NOT NULL,
                answers TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                admin_message_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def make_code():
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(5))


def create_request(user_id, full_name, phone, service, answers):
    with db() as conn:
        while True:
            code = make_code()
            exists = conn.execute(
                "SELECT id FROM requests WHERE tracking_code=?",
                (code,),
            ).fetchone()
            if not exists:
                break

        cur = conn.execute("""
            INSERT INTO requests
            (tracking_code, user_id, full_name, phone, service, answers, status)
            VALUES (?, ?, ?, ?, ?, ?, 'pending')
        """, (
            code,
            user_id,
            full_name,
            phone,
            service,
            json.dumps(answers, ensure_ascii=False),
        ))

        return cur.lastrowid, code


def get_request(request_id):
    with db() as conn:
        return conn.execute(
            "SELECT * FROM requests WHERE id=?",
            (request_id,),
        ).fetchone()


def update_status(request_id, status):
    with db() as conn:
        conn.execute(
            "UPDATE requests SET status=? WHERE id=?",
            (status, request_id),
        )


def set_admin_message_id(request_id, message_id):
    with db() as conn:
        conn.execute(
            "UPDATE requests SET admin_message_id=? WHERE id=?",
            (message_id, request_id),
        )


def get_request_by_code(code):
    with db() as conn:
        return conn.execute(
            "SELECT * FROM requests WHERE tracking_code=?",
            (code.upper(),),
        ).fetchone()


def get_user_requests(user_id):
    with db() as conn:
        return conn.execute(
            "SELECT * FROM requests WHERE user_id=? ORDER BY id DESC",
            (user_id,),
        ).fetchall()


def request_details(req):
    answers = json.loads(req["answers"])

    lines = [
        f"🧾 درخواست شماره: {req['id']}",
        f"🔑 کد پیگیری: {req['tracking_code']}",
        f"👤 نام: {req['full_name']}",
        f"📞 تلفن: {req['phone']}",
        f"🛠 نوع درخواست: {req['service']}",
        "",
        "📝 پاسخ‌ها:",
    ]

    for question, answer in answers.items():
        lines.append(f"• {question}: {answer}")

    return "\n".join(lines)

# =========================
# بررسی عضویت کانال
# =========================

async def is_member(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            CHANNEL_ID, user_id
        )
        return member.status in ("member", "administrator", "creator")
    except Exception:
        return False


async def show_membership(update, context):
    keyboard = [
        [InlineKeyboardButton(
            "عضویت در کانال",
            url=CHANNEL_LINK
        )],
        [InlineKeyboardButton(
            "بررسی عضویت",
            callback_data="membership_check"
        )],
    ]

    text = (
        "برای استفاده از خدمات سایت‌یار، ابتدا در کانال ما عضو شوید."
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    else:
        await update.message.reply_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


# =========================
# منوی اصلی
# =========================

def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "💻 طراحی سایت",
            callback_data="form_site"
        )],
        [InlineKeyboardButton(
            "🤖 ساخت ربات تلگرام",
            callback_data="form_bot"
        )],
        [InlineKeyboardButton(
            "🔎 پیگیری سفارش",
            callback_data="track"
        )],
        [InlineKeyboardButton(
            "📦 تکمیل سفارش",
            callback_data="coming_soon"
        )],
    ])


async def show_menu(update, context):
    text = (
        "🌐 به ربات سایت‌یار خوش آمدید!\n\n"
        "برای شروع، یکی از خدمات زیر را انتخاب کنید."
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text,
            reply_markup=main_menu(),
        )
    else:
        await update.message.reply_text(
            text,
            reply_markup=main_menu(),
        )


# =========================
# شروع و لغو
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    if not await is_member(update.effective_user.id, context):
        await show_membership(update, context)
        return

    await show_menu(update, context)


async def cancel_command(update, context):
    context.user_data.clear()
    await update.message.reply_text(
        "عملیات لغو شد.",
        reply_markup=main_menu(),
    )


# =========================
# آغاز فرم
# =========================

async def begin_form(update, context, service):
    query = update.callback_query
    await query.answer()

    if not await is_member(update.effective_user.id, context):
        await show_membership(update, context)
        return

    context.user_data.clear()

    context.user_data["form"] = {
        "service": service,
        "step": "name",
        "full_name": "",
        "phone": "",
        "answers": {},
        "question_index": 0,
    }

    await query.edit_message_text(
        "👤 لطفاً نام و نام خانوادگی خود را وارد کنید:"
    )


def questions_for(service):
    if service == "طراحی سایت":
        return SITE_QUESTIONS
    return BOT_QUESTIONS


# =========================
# نمایش سوال فرم
# =========================

async def send_question(chat_id, context):
    form = context.user_data.get("form")

    if not form:
        return

    questions = questions_for(form["service"])
    index = form["question_index"]

    if index >= len(questions):
        await show_review(chat_id, context)
        return

    question, options = questions[index]

    if options:
        keyboard = [
            [InlineKeyboardButton(
                option,
                callback_data=f"answer:{index}:{i}"
            )]
            for i, option in enumerate(options)
        ]

        keyboard.append([
            InlineKeyboardButton(
                "❌ انصراف",
                callback_data="form_cancel"
            )
        ])

        await context.bot.send_message(
            chat_id,
            question,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    else:
        form["waiting_answer"] = True

        await context.bot.send_message(
            chat_id,
            question + "\n\nپاسخ خود را به صورت پیام ارسال کنید."
        )


# =========================
# نمایش بازبینی
# =========================

async def show_review(chat_id, context):
    form = context.user_data.get("form")

    if not form:
        return

    lines = [
        "📋 لطفاً اطلاعات درخواست خود را بررسی کنید.",
        "",
        f"👤 نام: {form['full_name']}",
        f"📞 تلفن: {form['phone']}",
        f"🛠 خدمت: {form['service']}",
        "",
        "📝 پاسخ‌ها:",
    ]

    for question, answer in form["answers"].items():
        lines.append(f"• {question}: {answer}")

    keyboard = [
        [InlineKeyboardButton(
            "✅ ثبت نهایی درخواست",
            callback_data="submit_request"
        )],
        [InlineKeyboardButton(
            "✏️ ویرایش پاسخ‌ها",
            callback_data="edit_answers"
        )],
        [InlineKeyboardButton(
            "❌ انصراف",
            callback_data="form_cancel"
        )],
    ]

    await context.bot.send_message(
        chat_id,
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# =========================
# پردازش پیام‌های متنی فرم
# =========================

async def handle_form_text(update, context):
    form = context.user_data.get("form")

    if not form:
        return False

    text = update.message.text.strip()

    if form["step"] == "name":
        if len(text) < 3:
            await update.message.reply_text(
                "لطفاً نام و نام خانوادگی معتبر وارد کنید."
            )
            return True

        form["full_name"] = text
        form["step"] = "phone"

        await update.message.reply_text(
            "📞 لطفاً شماره تلفن خود را وارد کنید:"
        )
        return True

    if form["step"] == "phone":
        phone = text.replace(" ", "").replace("-", "")

        if not phone.replace("+", "").isdigit() or len(phone) < 10:
            await update.message.reply_text(
                "شماره تلفن معتبر نیست. دوباره وارد کنید:"
            )
            return True

        form["phone"] = phone
        form["step"] = "questions"
        form["question_index"] = 0

        await send_question(update.effective_chat.id, context)
        return True

    if form.get("waiting_answer"):
        form["waiting_answer"] = False

        questions = questions_for(form["service"])
        index = form["question_index"]
        question = questions[index][0]

        form["answers"][question] = text
        form["question_index"] += 1

        await send_question(update.effective_chat.id, context)
        return True

    return False


# =========================
# پاسخ به سوال‌های گزینه‌ای
# =========================

async def handle_answer(query, context):
    form = context.user_data.get("form")

    if not form:
        await query.answer(
            "فرم فعال نیست. دوباره از منو شروع کنید.",
            show_alert=True,
        )
        return

    try:
        _, index_text, option_text = query.data.split(":")
        index = int(index_text)
        option_index = int(option_text)

        questions = questions_for(form["service"])
        question, options = questions[index]
        answer = options[option_index]

    except (ValueError, IndexError):
        await query.answer("پاسخ معتبر نیست.", show_alert=True)
        return

    await query.answer()

    form["answers"][question] = answer
    form["question_index"] = index + 1

    await query.edit_message_reply_markup(reply_markup=None)
    await send_question(query.message.chat_id, context)


# =========================
# ثبت نهایی درخواست
# =========================

async def submit_request(query, context):
    form = context.user_data.get("form")

    if not form:
        await query.answer("فرم پیدا نشد.", show_alert=True)
        return

    await query.answer()

    request_id, code = create_request(
        user_id=query.from_user.id,
        full_name=form["full_name"],
        phone=form["phone"],
        service=form["service"],
        answers=form["answers"],
    )

    req = get_request(request_id)

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ تأیید سفارش",
                callback_data=f"admin_approve:{request_id}"
            )
        ],
        [
            InlineKeyboardButton(
                "❌ لغو درخواست",
                callback_data=f"admin_reject:{request_id}"
            )
        ],
    ])

    admin_text = (
        "📥 درخواست جدید سایت‌یار\n\n"
        + request_details(req)
        + "\n\n⏳ وضعیت: در انتظار بررسی مدیر"
    )

    try:
        admin_message = await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=admin_text,
            reply_markup=keyboard,
        )
        set_admin_message_id(request_id, admin_message.message_id)

    except Exception:
        logger.exception("ارسال درخواست به مدیر ناموفق بود.")
        await query.message.reply_text(
            "ثبت درخواست انجام شد، اما ارسال آن برای مدیر با خطا مواجه شد. "
            "لطفاً کمی بعد با پشتیبانی تماس بگیرید."
        )
        return

    context.user_data.pop("form", None)

    await query.edit_message_text(
        "✅ درخواست شما ثبت شد.\n\n"
        f"🔑 کد پیگیری: {code}\n\n"
        "پس از بررسی مدیر، نتیجه از طریق همین ربات به شما اطلاع داده می‌شود."
    )

# =========================
# بررسی مدیر
# =========================

def is_admin(user_id):
    return user_id == ADMIN_ID


# =========================
# دکمه‌های پرداخت مشتری
# =========================

def payment_keyboard(request_id):
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                text="📋 کپی شماره شبا",
                copy_text=CopyTextButton(text=BANK_IBAN),
            )
        ],
        [
            InlineKeyboardButton(
                "📤 ارسال رسید پرداخت",
                callback_data=f"send_receipt:{request_id}"
            )
        ],
        [
            InlineKeyboardButton(
                "❌ لغو سفارش",
                callback_data=f"customer_cancel:{request_id}"
            )
        ],
    ])


# =========================
# تأیید سفارش توسط مدیر
# =========================

async def admin_approve(query, context, request_id):
    if not is_admin(query.from_user.id):
        await query.answer(
            "شما اجازه انجام این کار را ندارید.",
            show_alert=True,
        )
        return

    req = get_request(request_id)

    if not req:
        await query.answer("درخواست پیدا نشد.", show_alert=True)
        return

    if req["status"] != "pending":
        await query.answer(
            "این درخواست قبلاً بررسی شده است.",
            show_alert=True,
        )
        return

    update_status(request_id, "awaiting_payment")

    await query.answer("سفارش تأیید شد.")

    await query.edit_message_text(
        request_details(req)
        + "\n\n✅ وضعیت: تأیید شده و اطلاعات پرداخت ارسال شد."
    )

    customer_text = (
        "🎉 سفارش شما توسط مدیر تأیید شد!\n\n"
        "💳 اطلاعات پرداخت:\n\n"
        f"👤 نام صاحب حساب: {BANK_OWNER}\n"
        f"🏦 شماره شبا:\n{BANK_IBAN}\n\n"
        "برای کپی شماره شبا، دکمه زیر را بزنید.\n"
        "پس از پرداخت، رسید را ارسال کنید.\n\n"
        "اگر قصد ادامه سفارش را ندارید، گزینه لغو سفارش را بزنید."
    )

    try:
        await context.bot.send_message(
            chat_id=req["user_id"],
            text=customer_text,
            reply_markup=payment_keyboard(request_id),
        )
    except Exception:
        logger.exception("ارسال اطلاعات پرداخت به مشتری ناموفق بود.")
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                f"⚠️ سفارش {req['tracking_code']} تأیید شد، "
                "اما پیام پرداخت به مشتری ارسال نشد. "
                "ممکن است مشتری ربات را مسدود کرده باشد."
            ),
        )


# =========================
# لغو درخواست توسط مدیر
# =========================

async def admin_reject(query, context, request_id):
    if not is_admin(query.from_user.id):
        await query.answer(
            "شما اجازه انجام این کار را ندارید.",
            show_alert=True,
        )
        return

    req = get_request(request_id)

    if not req:
        await query.answer("درخواست پیدا نشد.", show_alert=True)
        return

    if req["status"] not in ("pending", "awaiting_payment"):
        await query.answer(
            "این درخواست قبلاً بررسی شده است.",
            show_alert=True,
        )
        return

    update_status(request_id, "cancelled")

    await query.answer("درخواست لغو شد.")

    await query.edit_message_text(
        request_details(req)
        + "\n\n❌ وضعیت: لغو شده توسط مدیر"
    )

    try:
        await context.bot.send_message(
            chat_id=req["user_id"],
            text=(
                "❌ درخواست شما توسط مدیر لغو شد.\n\n"
                f"کد پیگیری: {req['tracking_code']}"
            ),
        )
    except Exception:
        logger.exception("ارسال پیام لغو به مشتری ناموفق بود.")


# =========================
# لغو سفارش توسط مشتری
# =========================

async def customer_cancel(query, context, request_id):
    req = get_request(request_id)

    if not req:
        await query.answer("سفارش پیدا نشد.", show_alert=True)
        return

    if query.from_user.id != req["user_id"]:
        await query.answer(
            "این سفارش متعلق به شما نیست.",
            show_alert=True,
        )
        return

    if req["status"] not in ("awaiting_payment", "pending"):
        await query.answer(
            "این سفارش در وضعیت قابل لغو نیست.",
            show_alert=True,
        )
        return

    update_status(request_id, "customer_cancelled")

    await query.answer("درخواست لغو ثبت شد.")

    await query.edit_message_text(
        "❌ درخواست لغو سفارش شما ثبت شد.\n"
        "مدیر از لغو سفارش مطلع شد."
    )

    admin_text = (
        "⚠️ مشتری درخواست لغو سفارش داده است.\n\n"
        + request_details(req)
        + "\n\n❌ وضعیت: لغو توسط مشتری"
    )

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=admin_text,
        )
    except Exception:
        logger.exception("اطلاع‌رسانی لغو به مدیر ناموفق بود.")


# =========================
# درخواست ارسال رسید
# =========================

async def ask_for_receipt(query, context, request_id):
    req = get_request(request_id)

    if not req:
        await query.answer("سفارش پیدا نشد.", show_alert=True)
        return

    if query.from_user.id != req["user_id"]:
        await query.answer(
            "این سفارش متعلق به شما نیست.",
            show_alert=True,
        )
        return

    if req["status"] != "awaiting_payment":
        await query.answer(
            "این سفارش در وضعیت ارسال رسید نیست.",
            show_alert=True,
        )
        return

    await query.answer()

    context.user_data["waiting_receipt"] = request_id

    await query.message.reply_text(
        "📤 لطفاً تصویر رسید پرداخت را همین‌جا ارسال کنید."
    )


# =========================
# دریافت رسید مشتری
# =========================

async def receive_receipt(update, context):
    request_id = context.user_data.get("waiting_receipt")

    if not request_id:
        return

    req = get_request(request_id)

    if not req or req["user_id"] != update.effective_user.id:
        context.user_data.pop("waiting_receipt", None)
        await update.message.reply_text(
            "سفارش معتبر پیدا نشد."
        )
        return

    if req["status"] != "awaiting_payment":
        context.user_data.pop("waiting_receipt", None)
        await update.message.reply_text(
            "این سفارش در وضعیت دریافت رسید نیست."
        )
        return

    caption = (
        "📥 رسید پرداخت جدید\n\n"
        f"کد پیگیری: {req['tracking_code']}\n"
        f"نام مشتری: {req['full_name']}\n"
        f"شماره تماس: {req['phone']}\n"
        f"شناسه کاربر: {req['user_id']}"
    )

    try:
        if update.message.photo:
            await context.bot.send_photo(
                chat_id=ADMIN_ID,
                photo=update.message.photo[-1].file_id,
                caption=caption,
            )
        elif update.message.document:
            await context.bot.send_document(
                chat_id=ADMIN_ID,
                document=update.message.document.file_id,
                caption=caption,
            )
        else:
            await update.message.reply_text(
                "لطفاً تصویر یا فایل رسید را ارسال کنید."
            )
            return

        update_status(request_id, "receipt_received")
        context.user_data.pop("waiting_receipt", None)

        await update.message.reply_text(
            "✅ رسید شما برای مدیر ارسال شد.\n"
            "پس از بررسی، نتیجه به شما اطلاع داده می‌شود."
        )

    except Exception:
        logger.exception("ارسال رسید به مدیر ناموفق بود.")
        await update.message.reply_text(
            "ارسال رسید با خطا مواجه شد. لطفاً دوباره تلاش کنید."
        )


# =========================
# پیگیری سفارش با کد پنج‌کاراکتری
# =========================

async def track_order(update, context):
    code = update.message.text.strip().upper()

    if len(code) != 5:
        await update.message.reply_text(
            "کد پیگیری باید دقیقاً ۵ کاراکتر باشد. دوباره وارد کنید:"
        )
        return

    req = get_request_by_code(code)

    if not req or req["user_id"] != update.effective_user.id:
        await update.message.reply_text(
            "❌ سفارش با این کد برای حساب شما پیدا نشد."
        )
        return

    await update.message.reply_text(
        request_details(req)
        + f"\n\nوضعیت فعلی: {req['status']}"
    )

# =========================
# مدیریت تمام دکمه‌های ربات
# =========================

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data or ""

    # بررسی عضویت
    if data == "membership_check":
        if await is_member(query.from_user.id, context):
            await query.answer("عضویت شما تأیید شد.")
            await show_menu(update, context)
        else:
            await query.answer(
                "هنوز عضو کانال نشده‌اید.",
                show_alert=True,
            )
        return

    # شروع فرم طراحی سایت
    if data == "form_site":
        await begin_form(update, context, "طراحی سایت")
        return

    # شروع فرم ساخت ربات
    if data == "form_bot":
        await begin_form(update, context, "ساخت ربات تلگرام")
        return

    # پاسخ به سوال‌های فرم
    if data.startswith("answer:"):
        await handle_answer(query, context)
        return

    # ثبت نهایی درخواست
    if data == "submit_request":
        await submit_request(query, context)
        return

    # انصراف از فرم
    if data == "form_cancel":
        await query.answer("فرم لغو شد.")
        context.user_data.pop("form", None)

        await query.edit_message_text(
            "درخواست شما لغو شد."
        )
        return

    # ویرایش پاسخ‌ها
    if data == "edit_answers":
        await query.answer()

        form = context.user_data.get("form")
        if not form:
            await query.edit_message_text(
                "فرم فعال نیست. دوباره از منو شروع کنید."
            )
            return

        form["answers"] = {}
        form["question_index"] = 0

        await query.edit_message_text(
            "برای ثبت دوباره پاسخ‌ها، سوال‌ها را از ابتدا پاسخ دهید."
        )

        await send_question(query.message.chat_id, context)
        return

    # تأیید سفارش توسط مدیر
    if data.startswith("admin_approve:"):
        try:
            request_id = int(data.split(":")[1])
        except (ValueError, IndexError):
            await query.answer("شناسه درخواست نامعتبر است.", show_alert=True)
            return

        await admin_approve(query, context, request_id)
        return

    # لغو درخواست توسط مدیر
    if data.startswith("admin_reject:"):
        try:
            request_id = int(data.split(":")[1])
        except (ValueError, IndexError):
            await query.answer("شناسه درخواست نامعتبر است.", show_alert=True)
            return

        await admin_reject(query, context, request_id)
        return

    # ارسال رسید
    if data.startswith("send_receipt:"):
        try:
            request_id = int(data.split(":")[1])
        except (ValueError, IndexError):
            await query.answer("شناسه سفارش نامعتبر است.", show_alert=True)
            return

        await ask_for_receipt(query, context, request_id)
        return

    # لغو سفارش توسط مشتری
    if data.startswith("customer_cancel:"):
        try:
            request_id = int(data.split(":")[1])
        except (ValueError, IndexError):
            await query.answer("شناسه سفارش نامعتبر است.", show_alert=True)
            return

        await customer_cancel(query, context, request_id)
        return

    # پیگیری سفارش
    if data == "track":
        await query.answer()
        context.user_data["waiting_track_code"] = True

        await query.message.reply_text(
            "🔎 لطفاً کد پنج‌کاراکتری سفارش خود را وارد کنید:"
        )
        return

    # تکمیل سفارش هنوز فعال نیست
    if data == "coming_soon":
        await query.answer()
        await query.message.reply_text(
            "⏳ این بخش در به‌روزرسانی‌های بعدی فعال می‌شود."
        )
        return

    await query.answer(
        "این دکمه شناخته نشد.",
        show_alert=True,
    )


# =========================
# مدیریت پیام‌های متنی
# =========================

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    # ادامه فرم ثبت درخواست
    handled = await handle_form_text(update, context)
    if handled:
        return

    # دریافت کد پیگیری
    if context.user_data.get("waiting_track_code"):
        context.user_data["waiting_track_code"] = False
        await track_order(update, context)
        return

    # اگر مشتری منتظر ارسال رسید است
    if context.user_data.get("waiting_receipt"):
        await update.message.reply_text(
            "لطفاً تصویر یا فایل رسید پرداخت را ارسال کنید."
        )
        return

    # پیام پیش‌فرض
    await update.message.reply_text(
        "برای استفاده از خدمات، از منوی اصلی یکی از گزینه‌ها را انتخاب کنید.",
        reply_markup=main_menu(),
    )


# =========================
# مدیریت خطاها
# =========================

async def error_handler(update, context):
    logger.exception(
        "خطای پیش‌بینی‌نشده در ربات:",
        exc_info=context.error,
    )


# =========================
# اجرای ربات
# =========================

def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "متغیر محیطی BOT_TOKEN تنظیم نشده است."
        )

    if ADMIN_ID == 0:
        raise RuntimeError(
            "متغیر محیطی ADMIN_ID تنظیم نشده است."
        )

    init_db()

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("cancel", cancel_command))

    application.add_handler(
        CallbackQueryHandler(buttons)
    )

    application.add_handler(
        MessageHandler(
            filters.PHOTO | filters.Document.ALL,
            receive_receipt,
        )
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text,
        )
    )

    application.add_error_handler(error_handler)

    logger.info("SiteYar bot is starting...")
    application.run_polling()


if __name__ == "__main__":
    main()
