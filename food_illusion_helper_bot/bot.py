import os
import json
import asyncio
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("HELPER_BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("❌ Укажите HELPER_BOT_TOKEN в .env")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
router = Router()

# Загрузка праздников
try:
    with open('../food_illusion_bot/data/holidays.json', 'r', encoding='utf-8') as f:
        HOLIDAYS = json.load(f)
except FileNotFoundError:
    print("⚠️ Файл holidays.json не найден, использую пустой словарь")
    HOLIDAYS = {}
except json.JSONDecodeError as e:
    print(f"⚠️ Ошибка в формате holidays.json: {e}, использую пустой словарь")
    HOLIDAYS = {}

# Файл для хранения подписанных пользователей
SUBSCRIBED_USERS_FILE = 'subscribed_users.json'

def load_subscribed_users() -> set:
    """Загружает подписанных пользователей из файла"""
    if os.path.exists(SUBSCRIBED_USERS_FILE):
        try:
            with open(SUBSCRIBED_USERS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return set(data)
        except (json.JSONDecodeError, FileNotFoundError):
            return set()
    return set()

def save_subscribed_users(users: set):
    """Сохраняет подписанных пользователей в файл"""
    with open(SUBSCRIBED_USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(list(users), f, indent=2, ensure_ascii=False)

# Загружаем подписанных пользователей при старте
SUBSCRIBED_USERS = load_subscribed_users()

@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "🤖 <b>Food Illusion Helper Bot</b>\n\n"
        "✨ Помогу создать персонализированные открытки и напомню о праздниках!\n\n"
        "🔑 Для доступа к функциям подпишись на один из каналов:\n"
        "• @food_flowers_naw\n"
        "• @food_magic_now\n"
        "• @tarelka_otpuck\n\n"
        "✅ После подписки нажми:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Я ПОДПИСАЛСЯ", callback_data="activate_helper")]
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "activate_helper")
async def activate_helper(callback: CallbackQuery):
    SUBSCRIBED_USERS.add(callback.from_user.id)
    save_subscribed_users(SUBSCRIBED_USERS)  # Сохраняем изменения
    
    await callback.message.answer(
        "🎉 <b>ДОСТУП АКТИВИРОВАН!</b>\n\n"
        "Теперь доступны функции:\n"
        "1️⃣ /reminder — Включить напоминания о праздниках\n"
        "2️⃣ /card — Создать открытку с именем",
        parse_mode="HTML"
    )

@router.message(Command("reminder"))
async def reminder_command(message: Message):
    if message.from_user.id not in SUBSCRIBED_USERS:
        await message.answer("🔒 Подпишись на канал и активируй доступ через /start")
        return
    
    await message.answer("🔔 Напоминания о праздниках включены!")

@router.message(Command("card"))
async def card_command(message: Message):
    if message.from_user.id not in SUBSCRIBED_USERS:
        await message.answer("🔒 Подпишись на канал и активируй доступ через /start")
        return
    
    await message.answer("✏️ Введи имя получателя открытки:")

@router.message(F.text)
async def handle_name(message: Message):
    if message.from_user.id not in SUBSCRIBED_USERS:
        return
    
    recipient_name = message.text.strip().upper()
    if len(recipient_name) < 2 or len(recipient_name) > 20:
        await message.answer("⚠️ Имя должно быть от 2 до 20 символов")
        return
    
    prompt = (
        "5-second hyper-dynamic vertical food video cinematic ASMR:\n"
        "strawberry halves fuse into perfect red heart with glossy surface steam rising like breath romantic slow-motion ASMR\n\n"
        "🎬 CINEMATIC TECHNIQUES:\n"
        "• Dynamic camera: dolly zoom + slow-motion (60fps) on transformation moment\n"
        "• Lighting: dramatic studio lighting with rim light highlighting edges\n"
        "• Effects: steam explosion particle burst light flare on morph completion\n"
        "• Sound design: crisp ASMR sounds (sizzle pop crunch) synced to visuals\n"
        "• Color grade: vibrant saturation boost cinematic contrast\n\n"
        "✅ TEXT OVERLAY RULES (CRITICAL FOR QWEN):\n"
        f"• Text MUST appear ONLY at final frame (last 1 second of video)\n"
        f"• Text content: С ДНЁМ РОЖДЕНИЯ, {recipient_name}!\n"
        "• Font: bold modern sans-serif (Helvetica Bold style)\n"
        "• Position: centered horizontally AND vertically on plate\n"
        "• Color: pure white (#FFFFFF) with 1px black stroke for contrast\n"
        "• Size: large occupies 15% of frame height\n"
        "• Animation: smooth fade-in over 0.3 seconds (NO slide NO bounce)\n"
        "• Background: ABSOLUTELY NO background box NO shadow NO glow — text floats on food\n"
        "• Punctuation: STRICTLY NO commas periods exclamation marks in text\n\n"
        "🚫 STRICT BANNED ELEMENTS:\n"
        "• NO humans NO hands NO utensils NO logos\n"
        "• NO text/numbers/symbols during video (ONLY at final frame)\n"
        "• NO percentages (70% 50%) NO watermarks NO UI elements\n"
        "• NO dark background — MUST be bright white seamless backdrop\n"
        "• NO color blending — ingredients MUST retain distinct vibrant colors\n\n"
        "📐 TECHNICAL SPECS:\n"
        "• Resolution: 4K (3840x2160)\n"
        "• Aspect ratio: 9:16 vertical\n"
        "• Frame rate: 60fps with slow-motion on key moment\n"
        "• Duration: exactly 5 seconds"
    )
    
    await message.answer(
        "✅ <b>ПЕРСОНАЛИЗИРОВАННЫЙ ПРОМТ ГОТОВ!</b>\n\n"
        "1️⃣ Скопируй текст ниже\n"
        "2️⃣ Вставь в Qwen\n"
        "3️⃣ Получи видео с именем!",
        parse_mode="HTML"
    )
    await message.answer(f"<code>{prompt}</code>", parse_mode="HTML")

async def check_upcoming_holidays():
    while True:
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        if tomorrow in HOLIDAYS:
            holiday_name = HOLIDAYS[tomorrow]["name"]
            for user_id in SUBSCRIBED_USERS:
                try:
                    await bot.send_message(
                        user_id,
                        f"🎉 <b>Завтра {holiday_name}!</b>\n\n"
                        f"✨ Создай персонализированную открытку для друзей:",
                        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                            [InlineKeyboardButton(text="💌 Создать открытку", callback_data="create_card_reminder")]
                        ]),
                        parse_mode="HTML"
                    )
                except Exception as e:
                    print(f"Не удалось отправить напоминание пользователю {user_id}: {e}")
        
        await asyncio.sleep(86400)  # Ждём 24 часа

@router.callback_query(F.data == "create_card_reminder")
async def create_card_reminder(callback: CallbackQuery):
    await callback.message.answer("✏️ Введи имя получателя открытки:")

async def main():
    dp.include_router(router)
    asyncio.create_task(check_upcoming_holidays())
    print(f"✅ Helper Bot запущен!")
    print(f"   Загружено подписанных пользователей: {len(SUBSCRIBED_USERS)}")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
