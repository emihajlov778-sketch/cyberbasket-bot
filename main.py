import telebot
import re
import csv
from datetime import datetime

# === ВСТАВЬ СВОЙ ТОКЕН ===
TOKEN = "8058998025:AAENZg-iE5MrVWhE5DHhna7jy0oSkB_WMb8"
bot = telebot.TeleBot(TOKEN)

CSV_FILE = "matches.csv"

# === ИНИЦИАЛИЗАЦИЯ CSV ===
with open(CSV_FILE, "a", newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow([
        "timestamp", "match", "player_a", "player_b", "format",
        "quarter", "time_left", "score_a", "score_b",
        "OT", "LT", "FT", "projection", "delta_OT", "delta_FT",
        "risk", "recommendation", "comment"
    ])

# === СОСТОЯНИЕ ПОЛЬЗОВАТЕЛЯ ===
user_state = {}

# === ОБРАБОТКА КОМАНД /start ===
@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message,
                 "Привет! Я бот-аналитик по кибербаскетболу 🏀\n\n"
                 "Перед матчем пришли данные в формате:\n"
                 "```\nМатч: Индиана (BOSSVLADOSLL_LL) — Портленд (MACRONTHEONE)\nOT=155.5\n4x5\n```",
                 parse_mode="Markdown")

# === ОСНОВНОЙ ОБРАБОТЧИК ===
@bot.message_handler(func=lambda msg: True)
def process_message(message):
    text = message.text.strip()
    user_id = message.from_user.id

    if user_id not in user_state:
        user_state[user_id] = {}

    # формат матча
    if re.search(r'\b4x[45]\b', text, re.IGNORECASE):
        fmt = "4x5" if "5" in text else "4x4"
        user_state[user_id]["format"] = fmt
        bot.reply_to(message, f"✅ Формат зафиксирован: {fmt} ({'20' if fmt=='4x5' else '16'} мин)")
        return

    # исходный тотал
    if "ot=" in text.lower():
        try:
            ot = float(re.findall(r'ot\s*=?\s*(\d+(\.\d+)?)', text.lower())[0][0])
            user_state[user_id]["OT"] = ot
            bot.reply_to(message, f"📊 Исходный тотал зафиксирован: {ot}")
        except:
            bot.reply_to(message, "⚠️ Не удалось распознать OT. Напиши, например: OT=155.5")
        return

    # текущие апдейты
    if re.search(r'q\d', text.lower()):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        user_state[user_id]["timestamp"] = now
        bot.reply_to(message, f"🕒 Апдейт получен ({now}). Записываю динамику...")

        with open(CSV_FILE, "a", newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([now, text])
        return

    # финальный тотал
    if "ft=" in text.lower():
        try:
            ft = float(re.findall(r'ft\s*=?\s*(\d+(\.\d+)?)', text.lower())[0][0])
            ot = user_state[user_id].get("OT", None)
            if ot:
                delta = ft - ot
                risk = "📈 Повышение" if delta > 0 else "📉 Понижение"
                bot.reply_to(message,
                             f"🏁 Финальный тотал: {ft}\n📊 Разница с OT: {delta:+.1f}\nРиск: {risk}")
            else:
                bot.reply_to(message, f"🏁 Финальный тотал зафиксирован: {ft}")
        except:
            bot.reply_to(message, "⚠️ Не удалось распознать FT. Напиши, например: FT=147.5")
        return

    # если ничего не подошло
    bot.reply_to(message, "Я зафиксировал твое сообщение, но не распознал формат. Пришли OT, FT или формат 4x4 / 4x5.")

print("Бот запущен...")
bot.polling(non_stop=True)
