#!/usr/bin/env python3
import os
import json
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Загрузка переменных окружения
load_dotenv()
TOKEN = os.getenv("HELPER_BOT_TOKEN")
if not TOKEN or TOKEN == "ВАШ_ТОКЕН_ОТ_@BOTFATHER":
    logger.error("❌ УКАЖИТЕ ВАШ ТОКЕН В ФАЙЛЕ .env!")
    exit(1)

# Инициализация бота с совместимостью aiogram 3.7.0+
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()

# Константы
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOLIDAYS_FILE = os.path.join(BASE_DIR, "data", "holidays.json")

# Классы состояний
class CardCreation(StatesGroup):
    waiting_name = State()
    waiting_holiday = State()

# Загрузка праздников
def load_holidays() -> Dict:
    try:
        with open(HOLIDAYS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Ошибка загрузки праздников: {e}")
        return {}

HOLIDAYS = load_holidays()

# Генерация промтов
def generate_personalized_prompt(name: str, holiday_data: dict) -> str:
    product, illusion = holiday_data.get("food_pair", ["торт", "свечи"])
    greeting = holiday_data.get("greeting", "Поздравляю")
    holiday_name = holiday_data.get("name", "Праздник")
    
    prompt = f"""🎬 ГЕНЕРАЦИЯ ВИДЕО-ОТКРЫТКИ: {holiday_name}

✨ ПРОМТ ДЛЯ ГЕНЕРАТОРА (Qwen / Midjourney / Runway):

Основная сцена:
{product} плавно трансформируется в {illusion} на белом фоне.

Технические параметры:
- Стиль: кинематографичное фуд-видео
- Ракурс: макросъёмка сверху
- Освещение: мягкое студийное
- Длительность: 5 секунд
- Разрешение: 4K

Текст на видео (появляется в конце):
{greeting}, {name}!

Пример промта для AI:
"cinematic food video, {product} transforming into {illusion}, smooth 3D morphing, macro shot, white background, studio lighting, text overlay: '{greeting}, {name}!'"
"""
    return prompt

# КОМАНДЫ БОТА С ИНЛАЙН-КНОПКАМИ

@router.message(Command("start"))
async def cmd_start(message: Message):
    """Стартовое меню с инлайн-кнопками"""
    welcome_text = f"""🎉 <b>Привет, {message.from_user.first_name}!</b>

Я - <b>Food Illusion Helper Bot</b> 🎁

Я помогу создать персонализированные видео-открытки!

✨ <b>Выберите действие:</b>"""
    
    # Создаем инлайн-клавиатуру с кнопками
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Создать видеоткрытку", callback_data="create_card")],
        [InlineKeyboardButton(text="📅 Показать праздники", callback_data="show_holidays")],
        [InlineKeyboardButton(text="⚙️ Настройки", callback_data="show_settings")],
        [InlineKeyboardButton(text="ℹ️ Помощь", callback_data="show_help")]
    ])
    
    await message.answer(welcome_text, reply_markup=keyboard)

# Обработчики инлайн-кнопок
@router.callback_query(F.data == "create_card")
async def create_card_callback(callback: CallbackQuery, state: FSMContext):
    """Обработчик кнопки 'Создать видеоткрытку'"""
    await callback.answer()
    await cmd_card(callback.message, state)

@router.callback_query(F.data == "show_holidays")
async def show_holidays_callback(callback: CallbackQuery):
    """Обработчик кнопки 'Показать праздники'"""
    await callback.answer()
    await cmd_holidays(callback.message)

@router.callback_query(F.data == "show_settings")
async def show_settings_callback(callback: CallbackQuery):
    """Обработчик кнопки 'Настройки'"""
    await callback.answer()
    await cmd_settings(callback.message)

@router.callback_query(F.data == "show_help")
async def show_help_callback(callback: CallbackQuery):
    """Обработчик кнопки 'Помощь'"""
    await callback.answer("ℹ️ Используйте команды /card для создания открытки, /holidays для праздников или /settings для настроек")

@router.message(Command("settings"))
async def cmd_settings(message: Message):
    """Меню настроек"""
    settings_text = """⚙️ <b>Настройки бота</b>

Здесь вы можете настроить работу бота:

🔔 <b>Управление напоминаниями:</b>
• Включить/выключить уведомления о праздниках
• Настроить время напоминаний

📊 <b>Статистика:</b>
• Просмотреть созданные открытки
• Активность использования

🎨 <b>Внешний вид:</b>
• Настройки отображения
• Формат промтов

🔧 <b>Технические настройки:</b>
• Сброс данных
• Экспорт/импорт настроек

Функционал настроек находится в разработке и будет добавлен в ближайшее время! 🚀"""
    
    # Кнопки для настроек
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔔 Напоминания", callback_data="reminder_settings")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="stats_settings")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")]
    ])
    
    await message.answer(settings_text, reply_markup=keyboard)

# Обработчики для кнопок настроек
@router.callback_query(F.data == "reminder_settings")
async def reminder_settings_callback(callback: CallbackQuery):
    await callback.answer("⚙️ Настройки напоминаний скоро будут доступны!")

@router.callback_query(F.data == "stats_settings")
async def stats_settings_callback(callback: CallbackQuery):
    await callback.answer("📊 Статистика скоро будет доступна!")

@router.message(Command("card"))
async def cmd_card(message: Message, state: FSMContext):
    """Начало создания открытки (также вызывается через инлайн-кнопку)"""
    await message.answer("✏️ <b>Введите имя для открытки:</b>\n\nПример: АННА, МАКСИМ, МАМА")
    await state.set_state(CardCreation.waiting_name)

@router.message(CardCreation.waiting_name)
async def process_name(message: Message, state: FSMContext):
    """Обработка имени для открытки"""
    name = message.text.strip().upper()
    if len(name) < 2:
        await message.answer("⚠️ Имя должно быть минимум 2 символа. Попробуйте еще:")
        return
    
    await state.update_data(recipient_name=name)
    
    # Клавиатура с праздниками
    keyboard_buttons = []
    for date_key, holiday in HOLIDAYS.items():
        keyboard_buttons.append([InlineKeyboardButton(
            text=f"🎉 {holiday['name']}",
            callback_data=f"holiday_select:{date_key}"
        )])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await message.answer(f"✅ Имя сохранено: <b>{name}</b>\n\n🎁 <b>Выберите праздник:</b>", reply_markup=keyboard)
    await state.set_state(CardCreation.waiting_holiday)

@router.callback_query(F.data.startswith("holiday_select:"), CardCreation.waiting_holiday)
async def process_holiday(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора праздника"""
    holiday_key = callback.data.split(":")[1]
    data = await state.get_data()
    name = data.get("recipient_name", "ДРУГ")
    
    holiday = HOLIDAYS.get(holiday_key)
    if not holiday:
        await callback.answer("❌ Праздник не найден")
        return
    
    prompt = generate_personalized_prompt(name, holiday)
    
    # Кнопки для действий после создания промта
    action_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Создать еще открытку", callback_data="create_card")],
        [InlineKeyboardButton(text="📅 Показать праздники", callback_data="show_holidays")],
        [InlineKeyboardButton(text="⚙️ Настройки", callback_data="show_settings")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")]
    ])
    
    await callback.message.answer(
        f"✅ <b>Открытка готова!</b>\n\n"
        f"🎁 <b>{holiday['name']}</b> для <b>{name}</b>\n\n"
        "📋 Промт для AI-генератора:",
        reply_markup=action_keyboard
    )
    
    await callback.message.answer(f"<code>{prompt}</code>")
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "back_to_start")
async def back_to_start_callback(callback: CallbackQuery):
    """Возврат в главное меню"""
    await callback.answer()
    await cmd_start(callback.message)

@router.message(Command("holidays"))
async def cmd_holidays(message: Message):
    """Показать праздники (также вызывается через инлайн-кнопку)"""
    if not HOLIDAYS:
        await message.answer("📅 <b>Праздники не найдены</b>")
        return
    
    text = "📅 <b>ДОСТУПНЫЕ ПРАЗДНИКИ:</b>\n\n"
    for date_key, holiday in HOLIDAYS.items():
        if date_key[0].isdigit():  # Если это дата
            holiday_date = datetime.strptime(date_key, "%Y-%m-%d")
            text += f"<b>{holiday['name']}</b>\n📅 {holiday_date.strftime('%d.%m.%Y')}\n\n"
        else:  # Если это общий праздник (день рождения)
            text += f"<b>{holiday['name']}</b> (любой день)\n\n"
    
    # Кнопка для создания открытки
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Создать открытку к празднику", callback_data="create_card")],
        [InlineKeyboardButton(text="⚙️ Настройки", callback_data="show_settings")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")]
    ])
    
    await message.answer(text, reply_markup=keyboard)

# Основная функция
async def main():
    logger.info("🚀 Запуск Food Illusion Helper Bot...")
    dp.include_router(router)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Бот остановлен")
