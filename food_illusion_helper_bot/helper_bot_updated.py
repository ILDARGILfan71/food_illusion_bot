#!/usr/bin/env python3
"""
Food Illusion Helper Bot - Полная версия со всеми праздниками
"""

import os
import json
import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from enum import Enum

from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Загрузка переменных окружения
load_dotenv()
TOKEN = os.getenv("HELPER_BOT_TOKEN")

if not TOKEN:
    logger.error("❌ УКАЖИТЕ ВАШ ТОКЕН В ФАЙЛЕ .env!")
    logger.error("Файл .env должен содержать: HELPER_BOT_TOKEN=ваш_токен")
    exit(1)

# Инициализация бота
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()

# Константы
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOLIDAYS_FILE = os.path.join(BASE_DIR, "data", "holidays.json")
USERS_FILE = os.path.join(BASE_DIR, "data", "users.json")
BIRTHDAYS_FILE = os.path.join(BASE_DIR, "data", "birthdays.json")

# Загрузка праздников
def load_holidays() -> Dict:
    try:
        with open(HOLIDAYS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Ошибка загрузки праздников: {e}")
        return {}

HOLIDAYS = load_holidays()

# ========== КЛАССЫ СОСТОЯНИЙ ==========

class CardCreation(StatesGroup):
    waiting_name = State()
    waiting_holiday = State()

# ========== ГЕНЕРАЦИЯ СИМВОЛИЧЕСКИХ ПРОМТОВ ==========

def generate_symbolic_prompt(name: str, holiday_data: dict) -> str:
    """Генерация промта с акцентом на символизм праздника"""
    product, illusion = holiday_data.get("food_pair", ["торт", "свечи"])
    greeting = holiday_data.get("greeting", "Поздравляю")
    holiday_name = holiday_data.get("name", "Праздник")
    prompt_details = holiday_data.get("prompt_details", "")
    symbolism = holiday_data.get("symbolism", "")
    
    # Определяем тип праздника для специфичных инструкций
    holiday_type = holiday_data.get("type", "celebration")
    
    # Маппинг тем для детальных инструкций
    theme_instructions = {
        "patriotic": "• Используйте национальные цвета (белый, синий, красный для России)\n• Добавьте символику: флаги, гербы, исторические отсылки\n• Эмоция: гордость, единство, историческая память",
        "military": "• Цвета: защитный, оранжево-чёрный (георгиевская лента)\n• Символы: военная техника, ордена, вечный огонь\n• Эмоция: уважение, память, благодарность",
        "flowers": "• Нежные пастельные тона: розовый, жёлтый, белый\n• Цветочные мотивы, лепестки, природные текстуры\n• Эмоция: нежность, восхищение, весеннее настроение",
        "space": "• Космические цвета: тёмно-синий, звёздное золото\n• Элементы: звёзды, планеты, ракеты, орбиты\n• Эмоция: мечтательность, стремление к неизведанному",
        "student": "• Академические цвета: тёмно-синий, золото, бордовый\n• Символы: книги, свитки, чернила, научные приборы\n• Эмоция: любознательность, молодость, стремление к знаниям",
        "celebration": "• Яркие праздничные цвета\n• Блестящие элементы, конфетти, серпантин\n• Эмоция: радость, веселье, торжество"
    }
    
    instruction = theme_instructions.get(holiday_type, theme_instructions["celebration"])
    
    prompt = f"""🎬 СИМВОЛИЧЕСКОЕ ВИДЕО: {holiday_name}

✨ ДЕТАЛЬНЫЙ ПРОМТ ДЛЯ AI-ГЕНЕРАТОРА:

**СИМВОЛИЧЕСКАЯ КОНЦЕПЦИЯ:**
{product} трансформируется в {illusion}, представляя суть праздника "{holiday_name}".

**СИМВОЛИЗМ:**
{symbolism if symbolism else f"{product} символизирует аспекты праздника, превращаясь в {illusion}"}

**ДЕТАЛЬНОЕ ОПИСАНИЕ ТРАНСФОРМАЦИИ:**
{prompt_details if prompt_details else f"{product} плавно морфирует в {illusion} с праздничными элементами"}

**ИНСТРУКЦИИ ПО ЦВЕТУ И СТИЛЮ:**
{instruction}

**ФИНАЛЬНЫЙ КАДР С ТЕКСТОМ:**
В последнюю секунду видео появляется текст:
"{greeting}, {name}!"

**ТЕХНИЧЕСКИЕ СПЕЦИФИКАЦИИ:**
• Стиль: кинематографичное фуд-видео профессионального качества
• Ракурс: динамичная макросъёмка с плавным движением камеры
• Освещение: драматическое студийное с контровым светом
• Длительность: 5-7 секунд
• Разрешение: 4K (3840x2160)
• Частота кадров: 60fps с slow-motion на моменте трансформации
• Эффекты: плавный 3D морфинг, частицы света, лёгкий пар

**ПОЛНЫЙ ПРОМТ ДЛЯ AI (скопируйте целиком):**
"cinematic food video, {product} transforming into {illusion}, {prompt_details}, symbolic representation of {holiday_name}, {instruction.lower()}, macro shot, smooth camera movement, studio lighting, 4k resolution, 60fps, slow-motion transformation, white background, text overlay in final frame: '{greeting}, {name}!', vibrant colors, professional food photography" """
    
    return prompt

# ========== КОМАНДЫ И ОБРАБОТЧИКИ ==========

@router.message(Command("start"))
async def cmd_start(message: Message):
    """Стартовое меню с категориями праздников"""
    welcome_text = f"""🎉 <b>Привет, {message.from_user.first_name}!</b>

Я - <b>Food Illusion Helper Bot</b> 🎁

Создаю символические видео-открытки для праздников!

✨ <b>Доступные категории праздников:</b>"""
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎆 ВСЕ ПРАЗДНИКИ", callback_data="all_holidays")],
        [InlineKeyboardButton(text="🇷🇺 Патриотические", callback_data="category_patriotic")],
        [InlineKeyboardButton(text="🎓 Студенческие", callback_data="category_student")],
        [InlineKeyboardButton(text="🌺 Весенние", callback_data="category_spring")],
        [InlineKeyboardButton(text="🎯 Профессиональные", callback_data="category_professional")],
        [InlineKeyboardButton(text="❤️ Личные", callback_data="category_personal")],
        [InlineKeyboardButton(text="🎬 Создать открытку", callback_data="create_card")]
    ])
    
    await message.answer(welcome_text, reply_markup=keyboard)

@router.callback_query(F.data == "create_card")
async def create_card_callback(callback: CallbackQuery, state: FSMContext):
    """Начало создания открытки"""
    await callback.answer()
    await callback.message.answer(
        "✏️ <b>Введите имя для открытки:</b>\n\n"
        "Пример: АННА, МАКСИМ, МАМА, ПАПА, КОЛЛЕГИ",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_start")]
        ])
    )
    await state.set_state(CardCreation.waiting_name)

@router.message(CardCreation.waiting_name)
async def process_name(message: Message, state: FSMContext):
    """Обработка имени"""
    name = message.text.strip().upper()
    if len(name) < 2:
        await message.answer("⚠️ Имя должно быть минимум 2 символа. Попробуйте еще:")
        return
    
    await state.update_data(recipient_name=name)
    
    # Показываем выбор категории праздников
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎆 ПОКАЗАТЬ ВСЕ ПРАЗДНИКИ", callback_data="select_all_holidays")],
        [InlineKeyboardButton(text="🇷🇺 Патриотические", callback_data="select_patriotic")],
        [InlineKeyboardButton(text="🎓 Студенческие", callback_data="select_student")],
        [InlineKeyboardButton(text="🌺 Весенние", callback_data="select_spring")],
        [InlineKeyboardButton(text="🎯 Профессиональные", callback_data="select_professional")],
        [InlineKeyboardButton(text="❤️ Личные", callback_data="select_personal")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_start")]
    ])
    
    await message.answer(
        f"✅ Имя сохранено: <b>{name}</b>\n\n"
        "🎁 <b>Выберите категорию праздников:</b>",
        reply_markup=keyboard
    )

@router.callback_query(F.data.startswith("select_"))
async def show_holiday_selection(callback: CallbackQuery, state: FSMContext):
    """Показ праздников выбранной категории"""
    category = callback.data.replace("select_", "")
    
    # Фильтрация праздников по категории
    filtered_holidays = {}
    
    if category == "all_holidays":
        filtered_holidays = HOLIDAYS
    else:
        category_map = {
            "patriotic": ["patriotic", "national", "military", "victory", "flag"],
            "student": ["student", "education", "academic"],
            "spring": ["spring", "flowers", "celebration"],
            "professional": ["professional", "sports", "space", "labor", "martial_arts"],
            "personal": ["personal", "romance", "family", "religious"]
        }
        
        target_types = category_map.get(category, [])
        for key, holiday in HOLIDAYS.items():
            if holiday.get("type") in target_types:
                filtered_holidays[key] = holiday
    
    if not filtered_holidays:
        await callback.answer("❌ В этой категории пока нет праздников")
        return
    
    # Создаем клавиатуру с праздниками
    keyboard_buttons = []
    
    # Сортируем: сначала датированные праздники, потом общие
    dated_holidays = []
    undated_holidays = []
    
    for date_key, holiday in filtered_holidays.items():
        if date_key[0].isdigit():
            dated_holidays.append((date_key, holiday))
        else:
            undated_holidays.append((date_key, holiday))
    
    dated_holidays.sort()
    
    # Добавляем датированные праздники
    for date_key, holiday in dated_holidays:
        try:
            holiday_date = datetime.strptime(date_key, "%Y-%m-%d")
            date_str = holiday_date.strftime("%d.%m")
        except:
            date_str = ""
        
        emoji = {
            "patriotic": "🇷🇺",
            "student": "🎓",
            "spring": "🌺",
            "professional": "🎯",
            "personal": "❤️",
            "major": "⭐",
            "religious": "⛪"
        }.get(holiday.get("type", ""), "🎉")
        
        keyboard_buttons.append([InlineKeyboardButton(
            text=f"{emoji} {holiday['name']} ({date_str})",
            callback_data=f"holiday_choose:{date_key}"
        )])
    
    # Добавляем общие праздники
    for date_key, holiday in undated_holidays:
        emoji = {
            "birthday": "🎂",
            "anniversary": "💍",
            "valentine": "❤️"
        }.get(date_key, "🎁")
        
        keyboard_buttons.append([InlineKeyboardButton(
            text=f"{emoji} {holiday['name']} (любой день)",
            callback_data=f"holiday_choose:{date_key}"
        )])
    
    # Кнопки навигации
    keyboard_buttons.append([
        InlineKeyboardButton(text="⬅️ Назад к категориям", callback_data="back_to_categories"),
        InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")
    ])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    category_names = {
        "all_holidays": "ВСЕ ПРАЗДНИКИ",
        "patriotic": "ПАТРИОТИЧЕСКИЕ",
        "student": "СТУДЕНЧЕСКИЕ",
        "spring": "ВЕСЕННИЕ",
        "professional": "ПРОФЕССИОНАЛЬНЫЕ",
        "personal": "ЛИЧНЫЕ"
    }
    
    await callback.message.edit_text(
        f"🎁 <b>{category_names.get(category, 'ПРАЗДНИКИ')}</b>\n\n"
        "Выберите праздник для создания открытки:",
        reply_markup=keyboard
    )
    await callback.answer()

@router.callback_query(F.data == "back_to_categories")
async def back_to_categories(callback: CallbackQuery, state: FSMContext):
    """Возврат к выбору категории"""
    data = await state.get_data()
    name = data.get("recipient_name", "ДРУГ")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎆 ПОКАЗАТЬ ВСЕ ПРАЗДНИКИ", callback_data="select_all_holidays")],
        [InlineKeyboardButton(text="🇷🇺 Патриотические", callback_data="select_patriotic")],
        [InlineKeyboardButton(text="🎓 Студенческие", callback_data="select_student")],
        [InlineKeyboardButton(text="🌺 Весенние", callback_data="select_spring")],
        [InlineKeyboardButton(text="🎯 Профессиональные", callback_data="select_professional")],
        [InlineKeyboardButton(text="❤️ Личные", callback_data="select_personal")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_start")]
    ])
    
    await callback.message.edit_text(
        f"✅ Имя сохранено: <b>{name}</b>\n\n"
        "🎁 <b>Выберите категорию праздников:</b>",
        reply_markup=keyboard
    )
    await callback.answer()

@router.callback_query(F.data.startswith("holiday_choose:"))
async def process_holiday_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора конкретного праздника"""
    holiday_key = callback.data.split(":")[1]
    data = await state.get_data()
    name = data.get("recipient_name", "ДРУГ")
    
    holiday = HOLIDAYS.get(holiday_key)
    if not holiday:
        await callback.answer("❌ Праздник не найден")
        return
    
    # Генерация символического промта
    prompt = generate_symbolic_prompt(name, holiday)
    
    # Информация о символике
    product, illusion = holiday.get("food_pair", ["", ""])
    symbolism = holiday.get("symbolism", "")
    
    # Кнопки для действий
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Скопировать промт", callback_data="copy_prompt")],
        [InlineKeyboardButton(text="🔄 Создать ещё открытку", callback_data="create_card")],
        [InlineKeyboardButton(text="🎁 Выбрать другой праздник", callback_data="back_to_categories")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")]
    ])
    
    # Отправляем информацию о символике
    symbolism_text = f"""✅ <b>СИМВОЛИЧЕСКАЯ ОТКРЫТКА ГОТОВА!</b>

🎁 <b>{holiday['name']}</b> для <b>{name}</b>

🎨 <b>Символизм:</b>
{symbolism}

🍽️ <b>Преобразование:</b>
{product} → {illusion}

✨ <b>Тема:</b> {holiday.get('theme', '').replace('_', ' ').title()}
📅 <b>Тип:</b> {holiday.get('type', '').replace('_', ' ').title()}

📋 <b>Промт скопирован ниже →</b>"""
    
    await callback.message.answer(symbolism_text, reply_markup=keyboard)
    
    # Отправляем сам промт
    await callback.message.answer(f"<code>{prompt}</code>")
    
    await state.clear()
    await callback.answer()

@router.callback_query(F.data.startswith("category_"))
async def show_category_holidays(callback: CallbackQuery):
    """Показ праздников категории из главного меню"""
    category = callback.data.replace("category_", "")
    
    # Фильтрация праздников
    filtered_holidays = {}
    category_map = {
        "patriotic": ["patriotic", "national", "military", "victory", "flag"],
        "student": ["student", "education", "academic"],
        "spring": ["spring", "flowers", "celebration"],
        "professional": ["professional", "sports", "space", "labor", "martial_arts"],
        "personal": ["personal", "romance", "family", "religious"]
    }
    
    target_types = category_map.get(category, [])
    for key, holiday in HOLIDAYS.items():
        if holiday.get("type") in target_types:
            filtered_holidays[key] = holiday
    
    if not filtered_holidays:
        await callback.answer("❌ В этой категории пока нет праздников")
        return
    
    # Формируем текст с праздниками
    category_names = {
        "patriotic": "🇷🇺 ПАТРИОТИЧЕСКИЕ ПРАЗДНИКИ",
        "student": "🎓 СТУДЕНЧЕСКИЕ ПРАЗДНИКИ",
        "spring": "🌺 ВЕСЕННИЕ ПРАЗДНИКИ",
        "professional": "🎯 ПРОФЕССИОНАЛЬНЫЕ ПРАЗДНИКИ",
        "personal": "❤️ ЛИЧНЫЕ ПРАЗДНИКИ"
    }
    
    text = f"<b>{category_names.get(category, 'ПРАЗДНИКИ')}</b>\n\n"
    
    # Группируем по типам для лучшего отображения
    for holiday_type in target_types:
        type_holidays = []
        for key, holiday in filtered_holidays.items():
            if holiday.get("type") == holiday_type:
                type_holidays.append((key, holiday))
        
        if type_holidays:
            type_name = holiday_type.replace("_", " ").title()
            text += f"<b>{type_name}:</b>\n"
            
            for date_key, holiday in sorted(type_holidays):
                if date_key[0].isdigit():
                    try:
                        holiday_date = datetime.strptime(date_key, "%Y-%m-%d")
                        date_str = holiday_date.strftime("%d.%m.%Y")
                        text += f"• {holiday['name']} - {date_str}\n"
                    except:
                        text += f"• {holiday['name']}\n"
                else:
                    text += f"• {holiday['name']} (любой день)\n"
            
            text += "\n"
    
    text += "🎬 <b>Чтобы создать открытку, нажмите кнопку ниже:</b>"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Создать открытку", callback_data="create_card")],
        [InlineKeyboardButton(text="🎆 Все праздники", callback_data="all_holidays")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data == "all_holidays")
async def show_all_holidays(callback: CallbackQuery):
    """Показ всех праздников"""
    await callback.answer()
    
    if not HOLIDAYS:
        await callback.message.answer("📅 <b>Праздники не найдены</b>")
        return
    
    text = "📅 <b>ВСЕ ДОСТУПНЫЕ ПРАЗДНИКИ</b>\n\n"
    
    # Группируем по месяцам
    months = {}
    undated = []
    
    for date_key, holiday in HOLIDAYS.items():
        if date_key[0].isdigit():
            try:
                holiday_date = datetime.strptime(date_key, "%Y-%m-%d")
                month_key = holiday_date.strftime("%Y-%m")
                month_name = holiday_date.strftime("%B").upper()
                
                if month_key not in months:
                    months[month_key] = {"name": month_name, "holidays": []}
                
                months[month_key]["holidays"].append((holiday_date.strftime("%d"), holiday['name']))
            except:
                undated.append(holiday['name'])
        else:
            undated.append(holiday['name'])
    
    # Сортируем месяцы
    for month_key in sorted(months.keys()):
        month_data = months[month_key]
        text += f"<b>{month_data['name']} 2026:</b>\n"
        
        # Сортируем праздники по дате
        month_data["holidays"].sort(key=lambda x: int(x[0]))
        
        for day, holiday_name in month_data["holidays"]:
            text += f"• {day} - {holiday_name}\n"
        
        text += "\n"
    
    # Недатированные праздники
    if undated:
        text += "<b>ПРАЗДНИКИ БЕЗ КОНКРЕТНОЙ ДАТЫ:</b>\n"
        for holiday_name in sorted(undated):
            text += f"• {holiday_name}\n"
    
    text += "\n🎬 <b>Всего доступно:</b> {}/{} праздников\n".format(
        len([k for k in HOLIDAYS.keys() if k[0].isdigit()]),
        len(HOLIDAYS)
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Создать открытку", callback_data="create_card")],
        [InlineKeyboardButton(text="🇷🇺 Патриотические", callback_data="category_patriotic")],
        [InlineKeyboardButton(text="🎓 Студенческие", callback_data="category_student")],
        [InlineKeyboardButton(text="🌺 Весенние", callback_data="category_spring")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard)

@router.callback_query(F.data == "copy_prompt")
async def copy_prompt_notice(callback: CallbackQuery):
    """Уведомление о копировании промта"""
    await callback.answer("📋 Промт уже отправлен выше! Просто скопируйте его")
    await callback.message.answer(
        "💡 <b>Как использовать промт:</b>\n\n"
        "1. Скопируйте текст промта выше\n"
        "2. Вставьте в AI-генератор (Qwen, Midjourney, Runway)\n"
        "3. Настройте параметры генерации\n"
        "4. Получите видео за 20-60 секунд!\n\n"
        "✨ <b>Рекомендуемые генераторы:</b>\n"
        "• Qwen: https://tongyi.aliyun.com/wanxiang/\n"
        "• Runway: https://runwayml.com/\n"
        "• Leonardo.ai: https://leonardo.ai/"
    )

@router.callback_query(F.data == "back_to_start")
async def back_to_main_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    await cmd_start(callback.message)
    await callback.answer()

# ========== ОСНОВНАЯ ФУНКЦИЯ ==========

async def main():
    """Главная функция запуска"""
    logger.info("🚀 Запуск Food Illusion Helper Bot со всеми праздниками...")
    logger.info(f"📅 Загружено праздников: {len(HOLIDAYS)}")
    
    # Логируем категории
    categories = {}
    for holiday in HOLIDAYS.values():
        holiday_type = holiday.get("type", "other")
        categories[holiday_type] = categories.get(holiday_type, 0) + 1
    
    logger.info(f"📊 Категории: {categories}")
    
    # Регистрируем роутеры
    dp.include_router(router)
    
    # Запускаем бота
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
