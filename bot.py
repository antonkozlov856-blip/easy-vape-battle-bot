import os

import sqlite3

import logging

import asyncio
from datetime import datetime, timezone

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, MessageHandler,
    ContextTypes, filters
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = {
    int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",")
    if x.strip().isdigit()
}
DB_PATH = os.getenv("DB_PATH", "battle.sqlite3")
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "").strip().strip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip()
PORT = int(os.getenv("PORT", "10000"))

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=logging.INFO
)
log = logging.getLogger("easy-vape-battle")

# Quiz focuses on safe workplace conduct, customer service and compliance.
# It intentionally excludes instructions for using, consuming, or selling nicotine products.
QUESTIONS = [
    {
        "q": "Покупатель выглядит очень молодо. Как правильно поступить?",
        "a": ["Продать, если он уверенно называет возраст", "Попросить документ и действовать по закону и правилам компании", "Попросить коллегу подтвердить возраст"],
        "c": 1,
        "why": "Возраст проверяют по документу в соответствии с законом и правилами компании."
    },
    {
        "q": "Покупатель не может подтвердить возраст документом. Что делать?",
        "a": ["Отказать в продаже регулируемой продукции", "Попросить показать фото документа позже", "Продолжить обслуживание без проверки"],
        "c": 0,
        "why": "Если обязательную проверку провести нельзя, продажу регулируемой продукции не совершают."
    },
    {
        "q": "Клиент раздражён и повышает голос. Какой первый шаг лучше?",
        "a": ["Повысить голос в ответ", "Спокойно выслушать и уточнить суть проблемы", "Сразу прекратить разговор"],
        "c": 1,
        "why": "Спокойное выслушивание помогает понять проблему и снизить напряжение."
    },
    {
        "q": "Вы не знаете точный ответ на вопрос клиента. Что делать?",
        "a": ["Предположить ответ", "Сказать, что уточните информацию у ответственного сотрудника", "Перевести разговор на другую тему"],
        "c": 1,
        "why": "Лучше честно уточнить информацию, чем сообщить неподтверждённые сведения."
    },
    {
        "q": "Клиент сообщает о неисправности товара. Как действовать?",
        "a": ["Обвинить клиента в неправильном обращении", "Выслушать, уточнить обстоятельства и следовать процедуре магазина", "Пообещать любой исход проверки"],
        "c": 1,
        "why": "Нужно сохранять нейтральность и действовать по утверждённой процедуре."
    },
    {
        "q": "Что важно сделать перед передачей смены?",
        "a": ["Передать незакрытые вопросы, важные события и необходимые записи", "Сообщить только устно, если будет время", "Ничего не передавать"],
        "c": 0,
        "why": "Полная передача смены помогает команде продолжить работу без потери информации."
    },
    {
        "q": "Коллега допустил ошибку при обслуживании клиента. Как лучше поступить?",
        "a": ["Обсудить ошибку при клиенте", "Помочь решить ситуацию и спокойно обсудить её с коллегой позже", "Игнорировать проблему"],
        "c": 1,
        "why": "При клиенте команда действует согласованно; разбор проводят конструктивно."
    },
    {
        "q": "Клиент просит обещать результат, который вы не можете гарантировать. Что ответить?",
        "a": ["Пообещать, чтобы избежать конфликта", "Объяснить реальные условия и возможные следующие шаги", "Не отвечать"],
        "c": 1,
        "why": "Нельзя давать обещания, которые не подтверждены правилами и полномочиями."
    },
    {
        "q": "Как корректно работать с персональными данными клиента?",
        "a": ["Передавать их знакомым сотрудникам других магазинов", "Использовать только по рабочей необходимости и по правилам компании", "Публиковать в общем чате для удобства"],
        "c": 1,
        "why": "Персональные данные должны обрабатываться конфиденциально и только по разрешённым правилам."
    },
    {
        "q": "Клиент просит обойти установленное ограничение. Что делать?",
        "a": ["Сделать исключение ради хорошего отзыва", "Вежливо отказать и объяснить правило", "Попросить другого сотрудника провести операцию"],
        "c": 1,
        "why": "Правила и требования безопасности нельзя обходить ради оценки или продажи."
    },
    {
        "q": "Что лучше всего помогает разобраться в жалобе?",
        "a": ["Перебивать клиента", "Уточнить факты, проверить документы и зафиксировать обращение по процедуре", "Сразу спорить с клиентом"],
        "c": 1,
        "why": "Факты и корректная фиксация обращения помогают выбрать правильное решение."
    },
    {
        "q": "Вы заметили потенциально опасную ситуацию в магазине. Что делать?",
        "a": ["Не вмешиваться и никому не сообщать", "Следовать инструкции безопасности и уведомить ответственного", "Снять видео и отправить друзьям"],
        "c": 1,
        "why": "Приоритет — безопасность людей и соблюдение внутреннего порядка оповещения."
    },
    {
        "q": "Как лучше ответить на негативный отзыв?",
        "a": ["Ответить резко и публично спорить", "Поблагодарить за обратную связь и предложить официальный канал решения вопроса", "Удалить отзыв самостоятельно"],
        "c": 1,
        "why": "Вежливый ответ и понятный следующий шаг поддерживают доверие."
    },
    {
        "q": "Коллега просит поделиться личным паролем от рабочего аккаунта. Что делать?",
        "a": ["Передать пароль на время", "Не передавать пароль и направить коллегу к ответственному за доступы", "Написать пароль на кассе"],
        "c": 1,
        "why": "Учётные данные индивидуальны и не должны передаваться другим людям."
    },
    {
        "q": "Что лучше всего характеризует качественный клиентский сервис?",
        "a": ["Любой ценой завершить покупку", "Вежливость, точная информация, соблюдение правил и помощь в рамках полномочий", "Обещать клиенту всё, что он просит"],
        "c": 1,
        "why": "Хороший сервис сочетает уважение к клиенту с честностью и соблюдением правил."
    },
]

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT NOT NULL,
            store TEXT NOT NULL,
            points INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS awards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            admin_id INTEGER NOT NULL,
            points INTEGER NOT NULL,
            reason TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS team_awards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store TEXT NOT NULL,
            admin_id INTEGER NOT NULL,
            points INTEGER NOT NULL,
            reason TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

def get_user(user_id: int):
    with db() as con:
        return con.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()

def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏁 Пройти тест", callback_data="quiz_start")],
        [InlineKeyboardButton("⭐ Мои баллы", callback_data="my_points"),
         InlineKeyboardButton("🏆 Рейтинг", callback_data="leaderboard")],
        [InlineKeyboardButton("🤝 Командное испытание", callback_data="team_info")],
        [InlineKeyboardButton("ℹ️ Правила", callback_data="rules")]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    existing = get_user(user.id)
    if existing:
        await update.message.reply_text(
            f"С возвращением, {existing['full_name']}!\nВыбери действие:",
            reply_markup=main_menu()
        )
        return
    context.user_data["registration"] = "name"
    await update.message.reply_text(
        "Добро пожаловать в «Битву продавцов» EASY VAPE!\n\n"
        "Для регистрации напиши имя и фамилию."
    )

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = context.user_data.get("registration")
    if state == "name":
        context.user_data["reg_name"] = update.message.text.strip()[:80]
        context.user_data["registration"] = "store"
        await update.message.reply_text("Теперь напиши название своего магазина/точки.")
        return
    if state == "store":
        name = context.user_data.get("reg_name", "Участник")
        store = update.message.text.strip()[:100]
        u = update.effective_user
        with db() as con:
            con.execute(
                "INSERT OR REPLACE INTO users(user_id, username, full_name, store, points, created_at) VALUES(?,?,?,?,COALESCE((SELECT points FROM users WHERE user_id=?),0),?)",
                (u.id, u.username or "", name, store, u.id, datetime.now(timezone.utc).isoformat())
            )
        context.user_data.pop("registration", None)
        context.user_data.pop("reg_name", None)
        await update.message.reply_text(
            f"Готово, {name}! Ты зарегистрирован(а).\nТвоя точка: {store}",
            reply_markup=main_menu()
        )
        return
    await update.message.reply_text("Используй меню ниже или команду /start.", reply_markup=main_menu())

async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    user = get_user(uid)
    data = q.data

    if data == "quiz_start":
        if not user:
            await q.message.reply_text("Сначала зарегистрируйся командой /start.")
            return
        if context.user_data.get("quiz_active"):
            await q.message.reply_text("У тебя уже идёт тест. Ответь на текущий вопрос.")
            return
        # One scored attempt per user per UTC day prevents answer farming.
        today = datetime.now(timezone.utc).date().isoformat()
        with db() as con:
            already = con.execute(
                "SELECT 1 FROM attempts WHERE user_id=? AND substr(created_at,1,10)=? LIMIT 1",
                (uid, today)
            ).fetchone()
        if already:
            await q.message.reply_text(
                "Сегодня зачётная попытка уже использована. Новая попытка будет доступна завтра.",
                reply_markup=main_menu()
            )
            return
        context.user_data["quiz_active"] = True
        context.user_data["quiz_index"] = 0
        context.user_data["quiz_score"] = 0
        await send_question(q.message, context)
    elif data.startswith("answer:"):
        if not context.user_data.get("quiz_active"):
            await q.message.reply_text("Тест не запущен. Нажми «Пройти тест».", reply_markup=main_menu())
            return
        chosen = int(data.split(":")[1])
        idx = context.user_data["quiz_index"]
        item = QUESTIONS[idx]
        correct = chosen == item["c"]
        if correct:
            context.user_data["quiz_score"] += 1
        context.user_data["quiz_index"] += 1
        msg = ("✅ Верно! " if correct else "❌ Не совсем. ") + item["why"]
        await q.message.reply_text(msg)
        if context.user_data["quiz_index"] >= len(QUESTIONS):
            score = context.user_data["quiz_score"]
            earned = score * 10
            with db() as con:
                con.execute("UPDATE users SET points=points+? WHERE user_id=?", (earned, uid))
                con.execute(
                    "INSERT INTO attempts(user_id, score, total, created_at) VALUES(?,?,?,?)",
                    (uid, score, len(QUESTIONS), datetime.now(timezone.utc).isoformat())
                )
            context.user_data["quiz_active"] = False
            await q.message.reply_text(
                f"🏁 Тест завершён!\nРезультат: {score}/{len(QUESTIONS)}\n"
                f"Начислено: +{earned} баллов.\n\n"
                "Баллы за лучший результат и специальные испытания начисляются отдельно администраторами.",
                reply_markup=main_menu()
            )
        else:
            await send_question(q.message, context)
    elif data == "my_points":
        if not user:
            await q.message.reply_text("Сначала зарегистрируйся через /start.")
            return
        with db() as con:
            attempts = con.execute(
                "SELECT COUNT(*) AS n, MAX(score) AS best FROM attempts WHERE user_id=?", (uid,)
            ).fetchone()
        await q.message.reply_text(
            f"⭐ {user['full_name']}\nМагазин: {user['store']}\n"
            f"Баллы: {user['points']}\nПопыток: {attempts['n']}\n"
            f"Лучший тест: {attempts['best'] or 0}/{len(QUESTIONS)}",
            reply_markup=main_menu()
        )
    elif data == "leaderboard":
        with db() as con:
            rows = con.execute(
                "SELECT full_name, store, points FROM users ORDER BY points DESC, full_name LIMIT 10"
            ).fetchall()
        if not rows:
            await q.message.reply_text("Пока участников нет.")
        else:
            lines = ["🏆 ТОП-10 ПРОДАВЦОВ\n"]
            for i, row in enumerate(rows, 1):
                lines.append(f"{i}. {row['full_name']} — {row['points']} баллов ({row['store']})")
            await q.message.reply_text("\n".join(lines), reply_markup=main_menu())
    elif data == "team_info":
        await q.message.reply_text(
            "🤝 Командные баллы начисляются администраторами за совместное решение задач, "
            "помощь коллегам и качественную передачу смены.\n"
            "Предложения по командному испытанию можно передать руководителю.",
            reply_markup=main_menu()
        )
    elif data == "rules":
        await q.message.reply_text(
            "Правила:\n• За правильный ответ — 10 баллов.\n"
            "• Тест содержит 15 вопросов.\n"
            "• Специальные и командные баллы начисляет администратор.\n"
            "• Не публикуй персональные данные клиентов.\n"
            "• Соблюдай законодательство и внутренние правила компании.",
            reply_markup=main_menu()
        )

async def send_question(message, context):
    idx = context.user_data["quiz_index"]
    item = QUESTIONS[idx]
    keyboard = [[InlineKeyboardButton(text, callback_data=f"answer:{i}")]
                for i, text in enumerate(item["a"])]
    await message.reply_text(
        f"Вопрос {idx + 1}/{len(QUESTIONS)}\n\n{item['q']}",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def admin_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("Эта команда доступна только администраторам.")
        return
    await update.message.reply_text(
        "Админ-команды:\n"
        "/award TELEGRAM_ID БАЛЛЫ ПРИЧИНА — начислить личные баллы\n"
        "/teamaward НАЗВАНИЕ_ТОЧКИ БАЛЛЫ ПРИЧИНА — командные баллы\n"
        "/teams — рейтинг магазинов\n"
        "/stats — статистика участников\n"
        "/adminid — показать твой Telegram ID"
    )

async def adminid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Твой Telegram ID: {update.effective_user.id}")

async def award(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("Нет доступа.")
        return
    if len(context.args) < 3:
        await update.message.reply_text("Формат: /award TELEGRAM_ID БАЛЛЫ ПРИЧИНА")
        return
    try:
        target = int(context.args[0])
        points = int(context.args[1])
        reason = " ".join(context.args[2:])[:200]
        if points <= 0 or points > 10000:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Проверь ID и количество баллов (от 1 до 10000).")
        return
    with db() as con:
        found = con.execute("SELECT user_id FROM users WHERE user_id=?", (target,)).fetchone()
        if not found:
            await update.message.reply_text("Участник не найден. Он должен сначала зарегистрироваться через /start.")
            return
        con.execute("UPDATE users SET points=points+? WHERE user_id=?", (points, target))
        con.execute(
            "INSERT INTO awards(user_id, admin_id, points, reason, created_at) VALUES(?,?,?,?,?)",
            (target, update.effective_user.id, points, reason, datetime.now(timezone.utc).isoformat())
        )
    await update.message.reply_text(f"Начислено +{points} баллов участнику {target}.\nПричина: {reason}")


async def teamaward(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("Нет доступа.")
        return
    if len(context.args) < 3:
        await update.message.reply_text("Формат: /teamaward НАЗВАНИЕ_ТОЧКИ БАЛЛЫ ПРИЧИНА")
        return
    try:
        points = int(context.args[-2])
        store = " ".join(context.args[:-2]).replace("_", " ")[:100]
        reason = context.args[-1][:200]
        if points <= 0 or points > 10000 or not store:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Проверь название точки и количество баллов (от 1 до 10000).")
        return
    with db() as con:
        con.execute(
            "INSERT INTO team_awards(store, admin_id, points, reason, created_at) VALUES(?,?,?,?,?)",
            (store, update.effective_user.id, points, reason, datetime.now(timezone.utc).isoformat())
        )
    await update.message.reply_text(f"Команде «{store}» начислено +{points} командных баллов.\\nПричина: {reason}")

async def teams(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with db() as con:
        rows = con.execute(
            """SELECT store, SUM(points) AS points FROM (
                 SELECT store, points FROM users
                 UNION ALL
                 SELECT store, points FROM team_awards
               ) GROUP BY store ORDER BY points DESC, store LIMIT 10"""
        ).fetchall()
    if not rows:
        await update.message.reply_text("Пока нет командных результатов.")
        return
    lines = ["🏬 РЕЙТИНГ МАГАЗИНОВ\\n"]
    for i, row in enumerate(rows, 1):
        lines.append(f"{i}. {row['store']} — {row['points']} баллов")
    await update.message.reply_text("\\n".join(lines), reply_markup=main_menu())


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("Нет доступа.")
        return
    with db() as con:
        users = con.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
        attempts = con.execute("SELECT COUNT(*) AS n FROM attempts").fetchone()["n"]
        total = con.execute("SELECT COALESCE(SUM(points),0) AS n FROM users").fetchone()["n"]
    await update.message.reply_text(
        f"📊 Статистика\nУчастников: {users}\nПопыток теста: {attempts}\nВсего баллов: {total}"
    )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("Укажи BOT_TOKEN в переменных окружения.")

    if not RENDER_EXTERNAL_URL or not WEBHOOK_PATH or not WEBHOOK_SECRET:
        raise RuntimeError(
            "Для Render задай RENDER_EXTERNAL_URL, WEBHOOK_PATH и WEBHOOK_SECRET."
        )

    # Создаём event loop для совместимости с Render
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_help))
    app.add_handler(CommandHandler("adminid", adminid))
    app.add_handler(CommandHandler("award", award))
    app.add_handler(CommandHandler("teamaward", teamaward))
    app.add_handler(CommandHandler("teams", teams))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CallbackQueryHandler(callbacks))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    log.info("EASY VAPE Battle bot starting in webhook mode")

    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=WEBHOOK_PATH,
        webhook_url=f"{RENDER_EXTERNAL_URL}/{WEBHOOK_PATH}",
        secret_token=WEBHOOK_SECRET,
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    main()
