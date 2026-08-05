import asyncio
from telethon import TelegramClient, events
from telethon.events import NewMessage

from db import init_db, save_message, mark_processed
from classifier import classify

try:
    from ml.predict import predict
    ML_AVAILABLE = True
except Exception:
    ML_AVAILABLE = False

# ========= НАСТРОЙКИ =========

api_id = 0
api_hash = ""

ALLOWED_CHATS = {
    5232849115,   
    -1001349049436,   
}

SESSION_NAME = "session"

ML_CONFIDENCE_THRESHOLD = 0.6


client = TelegramClient(SESSION_NAME, api_id, api_hash)


@client.on(events.NewMessage)
async def handler(event: NewMessage.Event):
    if event.chat_id not in ALLOWED_CHATS:
        return

    text = event.text or ""
    if not text.strip():
        return

    sender = await event.get_sender()

    # 2. сохраняем ВСЕ сообщения
    data = {
        "chat_id": event.chat_id,
        "message_id": event.message.id,
        "user_id": sender.id if sender else None,
        "username": getattr(sender, "username", None),
        "text": text,
        "date": event.date.isoformat() if event.date else None,
    }

    # синхронный sqlite3 не должен блокировать event loop — выносим в поток
    await asyncio.to_thread(save_message, data)

    # ==========================
    # 3. RULE-BASED (главный)
    # ==========================
    rule_labels = classify(text)

    if rule_labels:
        label = rule_labels[0]

        await asyncio.to_thread(
            mark_processed,
            chat_id=event.chat_id,
            message_id=event.message.id,
            label=label
        )

        print(f"📏 RULE [{label.upper()}] {text}")
        return

    # ==========================
    # 4. ML (если доступен)
    # ==========================
    if ML_AVAILABLE:
        try:
            label, confidence = predict(text)

            if confidence >= ML_CONFIDENCE_THRESHOLD:
                await asyncio.to_thread(
                    mark_processed,
                    chat_id=event.chat_id,
                    message_id=event.message.id,
                    label=label
                )

                print(f"🤖 ML [{label.upper()}] ({confidence:.2f}) {text}")
                return
            else:
                print(f"🤖 ML неуверен ({confidence:.2f}) {text}")

        except Exception as e:
            print("⚠️ ML ошибка:", e)

    # ==========================
    # 5. не классифицировано
    # ==========================
    print(f"❔ NO LABEL {text}")


async def main():
    init_db()
    print("🚀 Userbot запущен")
    print("📥 Сохраняю сообщения, собираю датасет...")
    if ML_AVAILABLE:
        print("🤖 ML: включён")
    else:
        print("📏 ML: ещё не обучен (работает rule-based)")

    await client.start()
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
