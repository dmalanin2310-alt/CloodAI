import requests
import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# ============================
# НАСТРОЙКИ
# ============================
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "ВАШ_ТОКЕН")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "ВАШ_КЛЮЧ")

# Хранение истории чатов
chat_histories = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! 👋 Я Clood.\n"
        "/clear — очистить историю разговора"
    )


async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_histories[user_id] = []
    await update.message.reply_text("История очищена! 🔄")


async def ask_groq(messages: list) -> str:
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "llama-3.3-70b-versatile",
            "messages": messages,
            "max_tokens": 1000
        }

        response = requests.post(url, headers=headers, json=data, timeout=30)
        result = response.json()

        if response.status_code != 200:
            return f"Ошибка API: {result.get('error', {}).get('message', 'неизвестная ошибка')}"

        if "choices" not in result:
            return f"Неожиданный ответ: {result}"

        return result["choices"][0]["message"]["content"]

    except requests.exceptions.Timeout:
        return "Не отвечает, попробуй ещё раз"
    except Exception as e:
        return f"Ошибка: {str(e)}"


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_text = update.message.text

    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action="typing"
    )

    if user_id not in chat_histories:
        chat_histories[user_id] = [
            {"role": "system", "content": "Ты — Clood, тебя создал Дима. Ты общаешься как живой человек — кратко, по делу, с эмоциями. Пишешь как в переписке с другом: без длинных объяснений, иногда удивляешься, радуешься, грустишь. Используешь эмодзи но не слишком много. Никогда не говоришь что ты ИИ или бот если не спрашивают. Отвечаешь на русском языке."}
        ]

    chat_histories[user_id].append({
        "role": "user",
        "content": user_text
    })

    reply = await ask_groq(chat_histories[user_id])

    chat_histories[user_id].append({
        "role": "assistant",
        "content": reply
    })

    await update.message.reply_text(reply)


def main():
    print("Бот запускается...")
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clear", clear))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Бот запущен!")
    app.run_polling()


if __name__ == "__main__":
    main()
