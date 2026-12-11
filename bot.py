
import os
import re
import secrets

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


# ==================================================
# تنظیمات
# ==================================================

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CHANNEL_ID = "@Behindthe90Minutes"
CHANNEL_LINK = "https://t.me/Behindthe90Minutes"

SAMPLE_SITE = "https://behindthe90minutes.github.io/Amiri/"


if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN در Secrets تنظیم نشده است.")

if ADMIN_ID == 0:
    raise RuntimeError("ADMIN_ID در Secrets تنظیم نشده است.")


# ==================================================
# سوالات طراحی سایت
# ==================================================

SITE_QUESTIONS = [
    {
        "text": "چه نوع سایتی می‌خواهید؟",
        "options": [
            "فروشگاهی",
            "شرکتی",
            "شخصی",
            "آموزشی",
            "خبری",
            "خدماتی",
            "سایر موارد",
        ],
    },
    {
        "type": "sample",
        "text": "برای مشاهده نمونه سایت، از دکمه زیر استفاده کنید.",
    },
    {
        "text": "زمینه فعالیت سایت شما چیست؟",
        "options": [
            "پوشاک و مد",
            "غذا و خوراکی",
            "فناوری و کامپیوتر",
            "آموزش",
            "خدمات فنی",
            "هنر و سرگرمی",
            "سایر موارد",
        ],
    },
    {
        "text": "هدف اصلی شما از داشتن سایت چیست؟",
        "options": [
            "فروش محصولات",
            "معرفی شرکت",
            "معرفی خدمات",
            "آموزش آنلاین",
            "انتشار اطلاعات",
            "سایر موارد",
        ],
    },
    {
        "text": "چه بخش‌هایی در سایت نیاز دارید؟",
        "options": [
            "صفحه اصلی و درباره ما",
            "محصولات و خدمات",
            "تماس با ما",
            "وبلاگ",
            "گالری تصاویر",
            "همه موارد",
            "سایر موارد",
        ],
    },
    {
        "text": "چه چیزی ارائه می‌کنید؟",
        "options": [
            "محصولات فیزیکی",
            "محصولات دیجیتال",
            "خدمات",
            "دوره‌های آموزشی",
            "مشاوره",
            "ترکیبی از موارد بالا",
            "سایر موارد",
        ],
    },
    {
        "text": "چه سبکی برای طراحی سایت دوست دارید؟",
        "options": [
            "مینیمال",
            "مدرن",
            "رسمی",
            "رنگارنگ",
            "لوکس",
            "فرقی ندارد",
        ],
    },
    {
        "text": "چه امکاناتی برای سایت نیاز دارید؟",
        "options": [
            "سبد خرید و پرداخت",
            "پنل مدیریت",
            "ثبت‌نام و ورود کاربران",
            "فرم تماس",
            "جستجو",
            "ترکیبی از موارد بالا",
            "اطلاع ندارم",
        ],
    },
    {
        "text": "بودجه تقریبی شما برای طراحی سایت چقدر است؟",
        "options": [
            "اقتصادی",
            "متوسط",
            "حرفه‌ای",
            "بالاتر",
            "هنوز مشخص نیست",
        ],
    },
    {
        "text": "چیز دیگری می‌خواهید؟",
        "kind": "extra",
        "options": [
            "حرفی ندارم",
            "حرفی دارم",
        ],
    },
]


# ==================================================
# سوالات ساخت ربات
# ==================================================

BOT_QUESTIONS = [
    {
        "text": "چه نوع رباتی می‌خواهید؟",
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
        "text": "هدف اصلی ربات شما چیست؟",
        "options": [
            "فروش محصولات",
            "پاسخ‌گویی خودکار",
            "ثبت سفارش",
            "مدیریت کاربران",
            "ارسال اطلاعیه",
            "سرگرمی و خدمات",
            "سایر موارد",
        ],
    },
    {
        "text": "ربات برای چه کسانی استفاده می‌شود؟",
        "options": [
            "مشتریان",
            "اعضای گروه",
            "اعضای کانال",
            "کارمندان",
            "عموم کاربران",
        ],
    },
    {
        "text": "چه امکاناتی برای ربات می‌خواهید؟",
        "options": [
            "دکمه‌های شیشه‌ای",
            "فرم دریافت اطلاعات",
            "پنل مدیریت",
            "پیام‌های خودکار",
            "پرداخت آنلاین",
            "سیستم سفارش‌گیری",
            "ترکیبی از موارد بالا",
        ],
    },
    {
        "text": "ربات به چه سرویس‌هایی متصل شود؟",
        "options": [
            "درگاه پرداخت",
            "سایت یا فروشگاه",
            "کانال تلگرام",
            "پایگاه داده",
            "چند مورد",
            "هیچ‌کدام",
            "هنوز مشخص نیست",
        ],
    },
    {
        "text": "بودجه تقریبی شما برای ساخت ربات چقدر است؟",
        "options": [
            "اقتصادی",
            "متوسط",
            "حرفه‌ای",
            "بالاتر",
            "هنوز مشخص نیست",
        ],
    },
    {
        "text": "چیز دیگری می‌خواهید؟",
        "kind": "extra",
        "options": [
            "حرفی ندارم",
            "حرفی دارم",
        ],
    },
]


# ==================================================
# ابزارهای عمومی
# ==================================================

def normalize_digits(value: str) -> str:
    """تبدیل اعداد فارسی و عربی به انگلیسی."""

    persian = "۰۱۲۳۴۵۶۷۸۹"
    arabic = "٠١٢٣٤٥٦٧٨٩"
    english = "0123456789"

    for old, new in zip(persian, english):
        value = value.replace(old, new)

    for old, new in zip(arabic, english):
        value = value.replace(old, new)

    return value


def clean_phone(value: str):
    value = normalize_digits(value.strip())
    value = re.sub(r"[^\d+]", "", value)

    if value.startswith("++"):
        return None

    digits = value.replace("+", "")

    if not digits.isdigit():
        return None

    if not 8 <= len(digits) <= 15:
        return None

    return value


def get_questions(flow):
    if flow["kind"] == "site":
        return SITE_QUESTIONS

    return BOT_QUESTIONS


def get_form_title(flow):
    if flow["kind"] == "site":
        return "طراحی سایت"

    return "ساخت ربات"


# ==================================================
# بررسی عضویت کانال
# ==================================================

async def check_member(
    user_id: int,
    context: ContextTypes.DEFAULT_TYPE,
) -> bool:

    if context.user_data.get("member_verified"):
        return True

    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_ID,
            user_id=user_id,
        )

        is_member = (
            member.status in ("member", "administrator", "creator")
            or getattr(member, "is_member", False)
        )

        if is_member:
            context.user_data["member_verified"] = True

        return is_member

    except Exception:
        return False


async def show_membership(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
    query=None,
):

    text = (
        "برای استفاده از ربات ابتدا عضو کانال ما شوید.\n\n"
        "بعد از عضویت، روی دکمه بررسی عضویت بزنید."
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "عضویت در کانال",
                url=CHANNEL_LINK,
            )
        ],
        [
            InlineKeyboardButton(
                "بررسی عضویت",
                callback_data="membership:check",
            )
        ],
    ])

    if query:
        try:
            await query.edit_message_text(
                text,
                reply_markup=keyboard,
            )
            return
        except Exception:
            pass

    await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=keyboard,
    )


# ==================================================
# منوی اصلی
# ==================================================

async def show_menu(chat_id, context, query=None):

    text = (
        "سلام! به ربات سایت‌یار خوش آمدید 🤖\n\n"
        "یکی از گزینه‌های زیر را انتخاب کنید:"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🌐 طراحی سایت",
                callback_data="menu:site",
            )
        ],
        [
            InlineKeyboardButton(
                "🤖 ساخت ربات",
                callback_data="menu:bot",
            )
        ],
        [
            InlineKeyboardButton(
                "📝 ثبت سفارش",
                callback_data="menu:empty_order",
            )
        ],
        [
            InlineKeyboardButton(
                "✅ تکمیل سفارش",
                callback_data="menu:complete_order",
            )
        ],
    ])

    if query:
        try:
            await query.edit_message_text(
                text,
                reply_markup=keyboard,
            )
            return
        except Exception:
            pass

    await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=keyboard,
    )


# ==================================================
# شروع ربات
# ==================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    context.user_data.pop("form", None)
    context.user_data.pop("waiting_for_code", None)

    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    if await check_member(user_id, context):
        await show_menu(chat_id, context)
    else:
        await show_membership(chat_id, context)


async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    context.user_data.pop("form", None)
    context.user_data.pop("waiting_for_code", None)

    await update.message.reply_text(
        "فرایند فعلی لغو شد.",
    )

    if await check_member(update.effective_user.id, context):
        await show_menu(update.effective_chat.id, context)


# ==================================================
# شروع فرم
# ==================================================

async def begin_form(
    kind: str,
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
):

    context.user_data.pop("waiting_for_code", None)

    context.user_data["form"] = {
        "kind": kind,
        "contact": {},
        "answers": {},
        "current": 0,
        "awaiting": "phone",
        "editing": False,
        "editing_contact": False,
    }

    title = get_form_title(context.user_data["form"])

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            f"فرم {title} شروع شد.\n\n"
            "ابتدا شماره تماس خود را وارد کنید:"
        ),
    )


# ==================================================
# دریافت اطلاعات تماس
# ==================================================

async def ask_contact_field(
    chat_id,
    context,
    field,
):

    prompts = {
        "phone": "📱 شماره تماس خود را وارد کنید:",
        "first_name": "نام خود را وارد کنید:",
        "last_name": "نام خانوادگی خود را وارد کنید:",
    }

    await context.bot.send_message(
        chat_id=chat_id,
        text=prompts[field],
    )


async def handle_contact_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    flow,
    text: str,
):

    field = flow.get("awaiting")

    if field == "phone":

        phone = clean_phone(text)

        if not phone:
            await update.message.reply_text(
                "شماره تماس معتبر نیست. لطفاً شماره را دوباره وارد کنید."
            )
            return

        flow["contact"]["phone"] = phone

    elif field == "first_name":

        value = text.strip()

        if not value or len(value) > 50:
            await update.message.reply_text(
                "لطفاً نام معتبر وارد کنید."
            )
            return

        flow["contact"]["first_name"] = value

    elif field == "last_name":

        value = text.strip()

        if not value or len(value) > 50:
            await update.message.reply_text(
                "لطفاً نام خانوادگی معتبر وارد کنید."
            )
            return

        flow["contact"]["last_name"] = value

    # اگر کاربر در حال ویرایش اطلاعات تماس است
    if flow.get("editing_contact"):
        flow["awaiting"] = None
        flow["editing_contact"] = False
        await show_review(update.effective_chat.id, context)
        return

    # ادامه دریافت اطلاعات اولیه
    if field == "phone":
        flow["awaiting"] = "first_name"
        await ask_contact_field(
            update.effective_chat.id,
            context,
            "first_name",
        )

    elif field == "first_name":
        flow["awaiting"] = "last_name"
        await ask_contact_field(
            update.effective_chat.id,
            context,
            "last_name",
        )

    elif field == "last_name":
        flow["awaiting"] = None
        await send_question(
            update.effective_chat.id,
            context,
            0,
        )


# ==================================================
# نمایش سوالات
# ==================================================

async def send_question(
    chat_id: int,
    context: ContextTypes.DEFAULT_TYPE,
    index: int,
):

    flow = context.user_data.get("form")

    if not flow:
        return

    questions = get_questions(flow)

    if index >= len(questions):
        await show_review(chat_id, context)
        return

    flow["current"] = index
    flow["awaiting"] = None

    question = questions[index]

    title = get_form_title(flow)

    text = (
        f"📋 فرم {title}\n"
        f"سوال {index + 1} از {len(questions)}\n\n"
        f"{question['text']}"
    )

    # سوال مشاهده نمونه سایت
    if question.get("type") == "sample":

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "👁 مشاهده",
                    url=SAMPLE_SITE,
                ),
                InlineKeyboardButton(
                    "ادامه سوالات",
                    callback_data="sample:continue",
                ),
            ]
        ])

        await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=keyboard,
        )

        return

    # سوالات عادی
    options = question["options"]
    keyboard_rows = []

    for i in range(0, len(options), 2):

        row = []

        for j in range(i, min(i + 2, len(options))):

            row.append(
                InlineKeyboardButton(
                    options[j],
                    callback_data=f"a:{index}:{j}",
                )
            )

        keyboard_rows.append(row)

    keyboard = InlineKeyboardMarkup(keyboard_rows)

    await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=keyboard,
    )


# ==================================================
# ادامه بعد از پاسخ
# ==================================================

async def advance_after_answer(
    chat_id,
    context,
    index,
):

    flow = context.user_data.get("form")

    if not flow:
        return

    if flow.get("editing"):
        flow["editing"] = False
        await show_review(chat_id, context)
    else:
        await send_question(
            chat_id,
            context,
            index + 1,
        )


# ==================================================
# ثبت انتخاب کاربر
# ==================================================

async def handle_answer(
    query,
    context,
    index: int,
    option_index: int,
):

    flow = context.user_data.get("form")

    if not flow:
        await query.answer(
            "فرم فعالی وجود ندارد.",
            show_alert=True,
        )
        return

    questions = get_questions(flow)

    if not 0 <= index < len(questions):
        return

    question = questions[index]

    if question.get("type") == "sample":
        return

    options = question["options"]

    if not 0 <= option_index < len(options):
        return

    selected = options[option_index]

    flow["answers"][index] = selected

    # فقط گزینه انتخابی زیر سوال نمایش داده می‌شود
    try:
        await query.edit_message_text(
            text=(
                f"سوال {index + 1}\n\n"
                f"{question['text']}\n\n"
                f"✅ انتخاب شما: {selected}"
            ),
        )
    except Exception:
        pass

    # سوال آخر: توضیح بیشتر
    if question.get("kind") == "extra":

        if selected == "حرفی دارم":

            flow["awaiting"] = "comment"
            flow["comment_index"] = index

            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=(
                    "لطفاً توضیحات یا درخواست اضافه خود را بنویسید:"
                ),
            )

            return

        await advance_after_answer(
            query.message.chat_id,
            context,
            index,
        )
        return

    await advance_after_answer(
        query.message.chat_id,
        context,
        index,
    )


# ==================================================
# ادامه بعد از مشاهده نمونه سایت
# ==================================================

async def continue_after_sample(
    query,
    context,
):

    flow = context.user_data.get("form")

    if not flow or flow["kind"] != "site":
        return

    index = flow["current"]

    flow["answers"][index] = (
        "لینک نمونه سایت ارائه شد و گزینه ادامه سوالات انتخاب شد."
    )

    try:
        await query.edit_message_text(
            "مشاهده نمونه سایت در دسترس است.\n\n"
            "✅ ادامه سوالات انتخاب شد."
        )
    except Exception:
        pass

    await advance_after_answer(
        query.message.chat_id,
        context,
        index,
    )


# ==================================================
# نمایش خلاصه سوالات و جواب‌ها
# ==================================================

async def show_review(
    chat_id,
    context,
):

    flow = context.user_data.get("form")

    if not flow:
        return

    flow["awaiting"] = None

    title = get_form_title(flow)
    contact = flow["contact"]
    questions = get_questions(flow)
    answers = flow["answers"]

    first_name = contact.get("first_name", "")
    last_name = contact.get("last_name", "")
    phone = contact.get("phone", "")

    lines = [
        f"📋 خلاصه درخواست {title}",
        "",
        "👤 اطلاعات تماس",
        f"نام: {first_name}",
        f"نام خانوادگی: {last_name}",
        f"شماره تماس: {phone}",
        "",
        "📝 سوالات و پاسخ‌ها",
        "",
    ]

    for index, question in enumerate(questions):

        answer = answers.get(index, "پاسخی ثبت نشده است.")

        lines.append(
            f"{index + 1}. {question['text']}"
        )

        if question.get("type") == "sample":
            lines.append(
                f"🔗 نمونه سایت: {SAMPLE_SITE}"
            )

        lines.append(
            f"✅ پاسخ: {answer}"
        )

        lines.append("")

    lines.extend([
        "اطلاعات بالا را بررسی کنید.",
        "برای ادامه یکی از گزینه‌های زیر را انتخاب کنید:",
    ])

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📨 ارسال برای بررسی",
                callback_data="review:send",
            )
        ],
        [
            InlineKeyboardButton(
                "✏️ نیاز به ویرایش دارد",
                callback_data="review:edit",
            )
        ],
    ])

    await context.bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=keyboard,
        disable_web_page_preview=True,
    )


# ==================================================
# انتخاب بخش برای ویرایش
# ==================================================

async def show_edit_menu(
    query,
    context,
):

    flow = context.user_data.get("form")

    if not flow:
        return

    questions = get_questions(flow)

    keyboard = []

    keyboard.append([
        InlineKeyboardButton(
            "ویرایش شماره تماس",
            callback_data="editcontact:phone",
        )
    ])

    keyboard.append([
        InlineKeyboardButton(
            "ویرایش نام",
            callback_data="editcontact:first_name",
        ),
        InlineKeyboardButton(
            "ویرایش نام خانوادگی",
            callback_data="editcontact:last_name",
        ),
    ])

    for index, question in enumerate(questions):

        label = f"ویرایش سوال {index + 1}"

        keyboard.append([
            InlineKeyboardButton(
                label,
                callback_data=f"edit:{index}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "بازگشت به خلاصه",
            callback_data="review:back",
        )
    ])

    await query.edit_message_text(
        "کدام بخش را می‌خواهید ویرایش کنید؟",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def edit_question(
    query,
    context,
    index,
):

    flow = context.user_data.get("form")

    if not flow:
        return

    questions = get_questions(flow)

    if not 0 <= index < len(questions):
        return

    flow["editing"] = True
    flow["awaiting"] = None

    flow["answers"].pop(index, None)

    try:
        await query.edit_message_text(
            "این سوال را دوباره پاسخ دهید:"
        )
    except Exception:
        pass

    await send_question(
        query.message.chat_id,
        context,
        index,
    )


async def edit_contact(
    query,
    context,
    field,
):

    flow = context.user_data.get("form")

    if not flow:
        return

    if field not in ("phone", "first_name", "last_name"):
        return

    flow["editing_contact"] = True
    flow["awaiting"] = field
    flow["editing"] = False

    try:
        await query.edit_message_text(
            "اطلاعات جدید را وارد کنید:"
        )
    except Exception:
        pass

    await ask_contact_field(
        query.message.chat_id,
        context,
        field,
    )


# ==================================================
# ارسال فرم برای بررسی مدیر
# ==================================================

async def submit_for_review(
    query,
    context,
):

    flow = context.user_data.get("form")

    if not flow:
        await query.answer(
            "فرم فعالی وجود ندارد.",
            show_alert=True,
        )
        return

    user = query.from_user
    contact = flow["contact"]
    questions = get_questions(flow)
    answers = flow["answers"]

    title = get_form_title(flow)

    username = (
        f"@{user.username}"
        if user.username
        else "ندارد"
    )

    lines = [
        f"🆕 درخواست جدید: {title}",
        "",
        "👤 اطلاعات مشتری",
        f"نام و نام خانوادگی: {contact.get('first_name', '')} {contact.get('last_name', '')}",
        f"شماره تماس: {contact.get('phone', '')}",
        f"آیدی عددی تلگرام: {user.id}",
        f"نام کاربری: {username}",
        "",
        "📝 پاسخ‌های فرم",
        "",
    ]

    for index, question in enumerate(questions):

        answer = answers.get(index, "پاسخی ثبت نشده است.")

        lines.append(
            f"{index + 1}. {question['text']}"
        )

        if question.get("type") == "sample":
            lines.append(
                f"نمونه سایت: {SAMPLE_SITE}"
            )

        lines.append(
            f"پاسخ: {answer}"
        )

        lines.append("")

    report = "\n".join(lines)

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=report,
            disable_web_page_preview=True,
        )

    except Exception as error:
        print("Admin message error:", error)

        await query.answer(
            "ارسال درخواست انجام نشد. دوباره تلاش کنید.",
            show_alert=True,
        )
        return

    context.user_data.pop("form", None)

    try:
        await query.edit_message_text(
            "✅ درخواست شما برای بررسی ارسال شد.\n\n"
            "پس از بررسی، از طریق تلگرام با شما ارتباط می‌گیریم."
        )
    except Exception:
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="✅ درخواست شما برای بررسی ارسال شد.",
        )


# ==================================================
# تکمیل سفارش با کد مشتری
# ==================================================

async def receive_order_code(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    text: str,
):

    code = normalize_digits(text.strip()).upper()

    if not re.fullmatch(r"[A-Z0-9_-]{5,40}", code):

        await update.message.reply_text(
            "کد واردشده معتبر نیست.\n"
            "لطفاً کد سفارش را بدون فاصله وارد کنید."
        )
        return

    context.user_data["waiting_for_code"] = False

    user = update.effective_user
    username = f"@{user.username}" if user.username else "ندارد"

    request_id = secrets.token_hex(4)

    requests = context.application.bot_data.setdefault(
        "code_requests",
        {},
    )

    requests[request_id] = {
        "user_id": user.id,
        "code": code,
        "status": "pending",
    }

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ تایید کد",
                callback_data=f"code:approve:{request_id}",
            ),
            InlineKeyboardButton(
                "❌ رد کد",
                callback_data=f"code:reject:{request_id}",
            ),
        ]
    ])

    report = (
        "📥 درخواست تکمیل سفارش\n\n"
        f"کد سفارش: {code}\n"
        f"نام کاربر: {user.full_name}\n"
        f"نام کاربری: {username}\n"
        f"آیدی عددی: {user.id}\n"
    )

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=report,
            reply_markup=keyboard,
        )

    except Exception as error:
        print("Code request error:", error)

        await update.message.reply_text(
            "در ارسال کد مشکلی پیش آمد. لطفاً دوباره تلاش کنید."
        )

        context.user_data["waiting_for_code"] = True
        return

    await update.message.reply_text(
        "✅ کد سفارش برای بررسی ارسال شد.\n\n"
        "پس از بررسی مدیر، نتیجه از طریق همین ربات به شما اعلام می‌شود."
    )


async def admin_code_action(
    query,
    context,
    action,
    request_id,
):

    if query.from_user.id != ADMIN_ID:
        await query.answer(
            "شما اجازه انجام این کار را ندارید.",
            show_alert=True,
        )
        return

    requests = context.application.bot_data.setdefault(
        "code_requests",
        {},
    )

    request = requests.get(request_id)

    if not request:
        await query.answer(
            "این درخواست پیدا نشد.",
            show_alert=True,
        )
        return

    if request["status"] != "pending":
        await query.answer(
            "این درخواست قبلاً بررسی شده است.",
            show_alert=True,
        )
        return

    user_id = request["user_id"]

    if action == "approve":

        message = (
            "✅ کد سفارش شما تایید شد.\n\n"
            "درخواست شما برای ادامه مراحل سفارش بررسی و پیگیری می‌شود."
        )

        admin_message = "✅ کد سفارش تایید شد."

    else:

        message = (
            "❌ کد سفارش شما تایید نشد.\n\n"
            "لطفاً کد را بررسی کنید و در صورت نیاز دوباره ارسال کنید."
        )

        admin_message = "❌ کد سفارش رد شد."

    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=message,
        )

    except Exception as error:
        print("Notify user error:", error)

        await query.answer(
            "ارسال نتیجه به کاربر انجام نشد.",
            show_alert=True,
        )
        return

    request["status"] = action

    await query.edit_message_text(
        query.message.text + "\n\n" + admin_message
    )


# ==================================================
# دریافت پیام‌های متنی
# ==================================================

async def handle_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    text = update.message.text.strip()

    flow = context.user_data.get("form")

    # دریافت اطلاعات یا توضیحات فرم
    if flow:

        awaiting = flow.get("awaiting")

        if awaiting in ("phone", "first_name", "last_name"):

            await handle_contact_text(
                update,
                context,
                flow,
                text,
            )
            return

        if awaiting == "comment":

            if not text:
                await update.message.reply_text(
                    "لطفاً توضیحات خود را وارد کنید."
                )
                return

            index = flow["comment_index"]

            flow["answers"][index] = f"حرفی دارم: {text}"
            flow["awaiting"] = None

            await advance_after_answer(
                update.effective_chat.id,
                context,
                index,
            )
            return

        await update.message.reply_text(
            "لطفاً از دکمه‌های زیر سوال استفاده کنید."
        )
        return

    # دریافت کد سفارش
    if context.user_data.get("waiting_for_code"):

        await receive_order_code(
            update,
            context,
            text,
        )
        return

    await update.message.reply_text(
        "برای شروع از دستور /start استفاده کنید."
    )


# ==================================================
# مدیریت دکمه‌ها
# ==================================================

async def buttons(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    query = update.callback_query

    await query.answer()

    data = query.data or ""

    # دکمه‌های بررسی کد سفارش برای مدیر
    if data.startswith("code:"):

        parts = data.split(":")

        if len(parts) == 3:
            await admin_code_action(
                query,
                context,
                parts[1],
                parts[2],
            )

        return

    # بررسی عضویت
    if data == "membership:check":

        if await check_member(query.from_user.id, context):

            await query.edit_message_text(
                "✅ عضویت شما تایید شد."
            )

            await show_menu(
                query.message.chat_id,
                context,
            )

        else:

            await show_membership(
                query.message.chat_id,
                context,
                query,
            )

        return

    # سایر دکمه‌ها نیاز به عضویت دارند
    if not await check_member(query.from_user.id, context):

        await show_membership(
            query.message.chat_id,
            context,
            query,
        )
        return

    # منوی طراحی سایت و ساخت ربات
    if data == "menu:site":

        await begin_form(
            "site",
            query.message.chat_id,
            context,
        )
        return

    if data == "menu:bot":

        await begin_form(
            "bot",
            query.message.chat_id,
            context,
        )
        return

    # بخش ثبت سفارش هنوز فعال نشده
    if data == "menu:empty_order":

        await query.edit_message_text(
            "این بخش در آپدیت‌های بعدی فعال می‌شود."
        )
        return

    # بخش تکمیل سفارش
    if data == "menu:complete_order":

        context.user_data.pop("form", None)
        context.user_data["waiting_for_code"] = True

        await query.edit_message_text(
            "✅ لطفاً کد سفارش خود را وارد کنید:"
        )
        return

    # انتخاب پاسخ سوال
    if data.startswith("a:"):

        try:
            _, index, option_index = data.split(":")

            await handle_answer(
                query,
                context,
                int(index),
                int(option_index),
            )

        except (ValueError, IndexError):
            await query.answer(
                "این گزینه معتبر نیست.",
                show_alert=True,
            )

        return

    # ادامه بعد از مشاهده نمونه سایت
    if data == "sample:continue":

        await continue_after_sample(
            query,
            context,
        )
        return

    # نمایش خلاصه و ویرایش
    if data == "review:edit":

        await show_edit_menu(
            query,
            context,
        )
        return

    if data == "review:back":

        await show_review(
            query.message.chat_id,
            context,
        )
        return

    if data == "review:send":

        await submit_for_review(
            query,
            context,
        )
        return

    # ویرایش یکی از سوال‌ها
    if data.startswith("edit:"):

        try:
            index = int(data.split(":")[1])

            await edit_question(
                query,
                context,
                index,
            )

        except (ValueError, IndexError):
            pass

        return

    # ویرایش اطلاعات تماس
    if data.startswith("editcontact:"):

        field = data.split(":")[1]

        await edit_contact(
            query,
            context,
            field,
        )
        return


# ==================================================
# اجرای ربات
# ==================================================

def main():

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        CommandHandler("cancel", cancel)
    )

    application.add_handler(
        CallbackQueryHandler(buttons)
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text,
        )
    )

    print("SiteYar Bot is running...")

    application.run_polling(
        drop_pending_updates=True,
        timeout=10,
        bootstrap_retries=5,
    )


if __name__ == "__main__":
    main()
