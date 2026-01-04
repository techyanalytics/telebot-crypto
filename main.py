import requests
import telebot
import time
import threading
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

# =========================
# BOT TOKEN
# =========================
BOT_TOKEN = "8265179925:AAFw6PxMbk_HiVeeATYiQU_1O9jZ72tZ7m4"
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="Markdown")

# =========================
# MEMORY DICTS
# =========================
user_steps = {}
user_limits = {}

# =========================
# FETCH PRICE
# =========================
def get_crypto_price(coin):
    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {"ids": coin, "vs_currencies": "usd"}

    try:
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
        if coin not in data:
            return None
        return data[coin]["usd"]
    except:
        return None

# =========================
# START
# =========================
@bot.message_handler(commands=["start"])
def start(message):
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton("🔔 Set Price Limit"))

    bot.send_message(
        message.chat.id,
        "🤖 *Crypto Alert Bot*\n\nPress button to set alert 👇",
        reply_markup=keyboard
    )

# =========================
# BUTTON CLICK
# =========================
@bot.message_handler(func=lambda m: m.text == "🔔 Set Price Limit")
def ask_coin(message):
    chat_id = message.chat.id
    user_steps[chat_id] = "coin"

    bot.send_message(
        chat_id,
        "🪙 Enter coin name (bitcoin / ethereum):",
        reply_markup=ReplyKeyboardRemove()
    )

# =========================
# COIN INPUT
# =========================
@bot.message_handler(func=lambda m: user_steps.get(m.chat.id) == "coin")
def save_coin(message):
    chat_id = message.chat.id
    coin = message.text.lower()

    price = get_crypto_price(coin)
    if not price:
        bot.reply_to(message, "❌ Invalid coin. Try again:")
        return

    user_limits[chat_id] = {
        "coin": coin,
        "current_price": price
    }
    user_steps[chat_id] = "limit"

    bot.send_message(
        chat_id,
        (
            f"📊 *{coin.upper()} Current Price*\n"
            f"💵 USD: `${price}`\n\n"
            f"✍️ Enter price limit in USD:"
        )
    )

# =========================
# LIMIT INPUT
# =========================
@bot.message_handler(func=lambda m: user_steps.get(m.chat.id) == "limit")
def save_limit(message):
    chat_id = message.chat.id

    try:
        limit = float(message.text)
    except:
        bot.reply_to(message, "❌ Enter valid number:")
        return

    data = user_limits[chat_id]
    data["limit"] = limit
    user_steps.pop(chat_id, None)

    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton("🔔 Set Price Limit"))

    bot.send_message(
        chat_id,
        (
            f"✅ *Alert Set Successfully!*\n\n"
            f"🪙 Coin: *{data['coin'].upper()}*\n"
            f"💵 Current Price: `${data['current_price']}`\n"
            f"🔔 Alert At: `${limit}`"
        ),
        reply_markup=keyboard
    )

# =========================
# ALERT CHECK LOOP
# =========================
def check_alerts():
    while True:
        for chat_id in list(user_limits.keys()):
            data = user_limits[chat_id]
            price = get_crypto_price(data["coin"])

            if price and price >= data["limit"]:
                bot.send_message(
                    chat_id,
                    (
                        f"🚨 *PRICE ALERT!*\n\n"
                        f"{data['coin'].upper()} crossed `${data['limit']}`\n"
                        f"💵 Current Price: `${price}`"
                    )
                )
                del user_limits[chat_id]

        time.sleep(60)

# =========================
# RUN
# =========================
threading.Thread(target=check_alerts, daemon=True).start()

print("🤖 Bot running...")
bot.infinity_polling()
