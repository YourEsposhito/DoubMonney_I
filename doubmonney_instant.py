import os
import requests
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Updater, CommandHandler, CallbackContext
import time

# ===== CONFIGURACIÓN =====
TOKEN = os.getenv("TOKEN")  # Colocar en Railway como variable de entorno
BSC_API_KEY = os.getenv("BSC_API_KEY")  # Colocar en Railway como variable de entorno
WALLET_ADDRESS = "0xbcBE9B8299f495a19d689f169Ed5a79f02e70332"
OWNER_CHAT_ID = 7458559080

if not TOKEN or not BSC_API_KEY:
    raise ValueError("❌ Faltan TOKEN o BSC_API_KEY en las variables de entorno.")

last_tx_hash = None  # Para evitar notificaciones repetidas

# ===== COMANDOS =====
def start(update: Update, context: CallbackContext):
    keyboard = [
        ["/saldo", "/depositar"],
        ["/enviar", "/ayuda"]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    update.message.reply_text(
        "💰 Bienvenido a DoubMonney Instant.\nSelecciona una opción:",
        reply_markup=reply_markup
    )

def saldo(update: Update, context: CallbackContext):
    update.message.reply_text("💳 Tu saldo actual es: 0 USDT")

def depositar(update: Update, context: CallbackContext):
    update.message.reply_text(
        f"📥 Envía tokens a esta dirección BEP20:\n`{WALLET_ADDRESS}`\n"
        f"[🔍 Ver en BscScan](https://bscscan.com/address/{WALLET_ADDRESS})",
        parse_mode="Markdown"
    )

def enviar(update: Update, context: CallbackContext):
    update.message.reply_text("📤 Usa el formato:\n`/enviar cantidad direccion`", parse_mode="Markdown")

def ayuda(update: Update, context: CallbackContext):
    update.message.reply_text(
        "📌 Comandos disponibles:\n"
        "/saldo - Ver saldo\n"
        "/depositar - Dirección para recibir dinero\n"
        "/enviar - Instrucciones para enviar\n"
        "/ayuda - Mostrar esta ayuda"
    )

# ===== MONITOREO DE WALLET =====
def monitor_wallet(context: CallbackContext):
    global last_tx_hash
    try:
        url = f"https://api.bscscan.com/api?module=account&action=tokentx&address={WALLET_ADDRESS}&sort=desc&apikey={BSC_API_KEY}"
        response = requests.get(url).json()

        if response.get("status") != "1":
            return

        txs = response.get("result", [])
        if not txs:
            return

        latest_tx = txs[0]
        tx_hash = latest_tx["hash"]
        token_symbol = latest_tx["tokenSymbol"]
        value = int(latest_tx["value"]) / (10 ** int(latest_tx["tokenDecimal"]))
        from_address = latest_tx["from"].lower()
        to_address = latest_tx["to"].lower()

        if last_tx_hash != tx_hash:
            last_tx_hash = tx_hash

            if to_address == WALLET_ADDRESS.lower():
                movimiento = "📥 Depósito recibido"
            elif from_address == WALLET_ADDRESS.lower():
                movimiento = "📤 Retiro detectado"
            else:
                movimiento = "ℹ Movimiento detectado"

            context.bot.send_message(
                chat_id=OWNER_CHAT_ID,
                text=(
                    f"{movimiento}\n"
                    f"Token: {token_symbol}\n"
                    f"Cantidad: {value}\n"
                    f"[🔍 Ver transacción](https://bscscan.com/tx/{tx_hash})"
                ),
                parse_mode="Markdown"
            )

    except Exception as e:
        print(f"Error en monitoreo: {e}")

# ===== MAIN =====
def main():
    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("saldo", saldo))
    dp.add_handler(CommandHandler("depositar", depositar))
    dp.add_handler(CommandHandler("enviar", enviar))
    dp.add_handler(CommandHandler("ayuda", ayuda))

    job_queue = updater.job_queue
    job_queue.run_repeating(monitor_wallet, interval=30, first=5)

    print("✅ Bot iniciado con monitoreo de depósitos...")
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
