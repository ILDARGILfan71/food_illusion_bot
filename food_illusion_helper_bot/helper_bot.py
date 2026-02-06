#!/usr/bin/env python3
"""
Food Illusion Helper Bot
Полная версия с напоминаниями о праздниках и днях рождения
"""

import os
import json
import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Any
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

# Классы состояний
class CardCreation(StatesGroup):
    waiting_name = State()
    waiting_holiday = State()

class ReminderSetup(StatesGroup):
    waiting_type = State()
    waiting_holiday = State()
    waiting_birthday_name = State()
    waiting_birthday_date = State()
    waiting_days = State()

# ========== УПРАВЛЕНИЕ ДАННЫМИ ==========

def load_json_file(filename: str, default: Any = None) -> Any:
    """Загрузка JSON файла"""
    try:
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Ошибка загрузки {filename}: {e}")
    return default if default is not None else {}

def save_json_file(filename: str, data: Any):
    """Сохранение JSON файла"""
    try:
        # Создаем директорию если нет
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    except Exception as e:
        logger.error(f"Ошибка сохранения {filename}: {e}")

class DataManager:
    """Управление всеми данными"""
    
    @staticmethod
    def load_holidays() -> Dict:
        return load_json_file(HOLIDAYS_FILE, {})
    
    @staticmethod
    def load_users() -> Dict:
        return load_json_file(USERS_FILE, {})
    
    @staticmethod
    def load_birthdays() -> Dict:
        return load_json_file(BIRTHDAYS_FILE, {})
    
    @staticmethod
    def save_users(users_data: Dict):
        save_json_file(USERS_FILE, users_data)
    
    @staticmethod
    def save_birthdays(birthdays_data: Dict):
        save_json_file(BIRTHDAYS_FILE, birthdays_data)
    
    @staticmethod
    def get_user_data(user_id: int) -> Dict:
        """Получение данных пользователя"""
        users = DataManager.load_users()
        user_str = str(user_id)
        
        if user_str not in users:
            users[user_str] = {
                "stats": {
                    "cards_created": 0,
                    "last_activity": None,
                    "reminder_suggested": False
                },
                "reminders": {
                    "enabled": False,
                    "holidays": [],  # Праздники из holidays.json
                    "birthdays": [],  # ID дней рождения
                    "days_before": 1
                }
            }
            DataManager.save_users(users)
        
        return users[user_str]
    
    @staticmethod
    def update_user_stats(user_id: int, cards_increment: int = 1) -> Dict:
        """Обновление статистики пользователя"""
        users = DataManager.load_users()
        user_str = str(user_id)
        
        user_data = users.get(user_str, DataManager.get_user_data(user_id))
        user_data["stats"]["cards_created"] += cards_increment
        user_data["stats"]["last_activity"] = datetime.now().isoformat()
        
        # Предложить настройку напоминаний после 3 открыток
        if (user_data["stats"]["cards_created"] >= 3 and 
            not user_data["stats"]["reminder_suggested"]):
            user_data["stats"]["reminder_suggested"] = True
        
        users[user_str] = user_data
        DataManager.save_users(users)
        return user_data
    
    @staticmethod
    def add_birthday(user_id: int, name: str, birth_date: str) -> str:
        """Добавление дня рождения"""
        birthdays = DataManager.load_birthdays()
        birthday_id = f"bd_{datetime.now().timestamp()}_{user_id}"
        
        birthdays[birthday_id] = {
            "user_id": user_id,
            "name": name,
            "date": birth_date,  # Формат "MM-DD"
            "created_at": datetime.now().isoformat()
        }
        
        DataManager.save_birthdays(birthdays)
        return birthday_id
    
    @staticmethod
    def get_user_birthdays(user_id: int) -> List[Dict]:
        """Получение дней рождения пользователя"""
        birthdays = DataManager.load_birthdays()
        user_birthdays = []
        
        for bd_id, bd_data in birthdays.items():
            if bd_data["user_id"] == user_id:
                bd_data["id"] = bd_id
                user_birthdays.append(bd_data)
        
        return user_birthdays
    
    @staticmethod
    def update_user_reminders(user_id: int, reminders_data: Dict):
        """Обновление настроек напоминаний"""
        users = DataManager.load_users()
        user_str = str(user_id)
        
        if user_str not in users:
            users[user_str] = DataManager.get_user_data(user_id)
        
        users[user_str]["reminders"] = reminders_data
        DataManager.save_users(users)

# Загрузка данных
HOLIDAYS = DataManager.load_holidays()

# ========== ГЕНЕРАЦИЯ ПРОМТОВ ==========

def generate_personalized_prompt(name: str, holiday_data: dict) -> str:
    """Генерация промта для открытки"""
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

# ========== КОМАНДЫ БОТА ==========

@router.message(Command("start"))
async def cmd_start(message: Message):
    """Стартовое меню с инлайн-кнопками"""
    welcome_text = f"""🎉 <b>Привет, {message.from_user.first_name}!</b>

Я - <b>Food Illusion Helper Bot</b> 🎁

Я помогу создать персонализированные видео-открытки!

✨ <b>Выберите действие:</b>"""
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Создать видеоткрытку", callback_data="create_card")],
        [InlineKeyboardButton(text="📅 Показать праздники", callback_data="show_holidays")],
        [InlineKeyboardButton(text="🔔 Настроить напоминания", callback_data="setup_reminders")],
        [InlineKeyboardButton(text="📊 Моя статистика", callback_data="show_stats")],
        [InlineKeyboardButton(text="ℹ️ Помощь", callback_data="show_help")]
    ])
    
    await message.answer(welcome_text, reply_markup=keyboard)

@router.message(Command("card"))
async def cmd_card(message: Message, state: FSMContext):
    """Создание открытки"""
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
    
    # Обновляем статистику
    user_data = DataManager.update_user_stats(message.from_user.id)
    
    # Проверяем, нужно ли предложить напоминания
    if (user_data["stats"]["cards_created"] == 3 and 
        not user_data["reminders"]["enabled"]):
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Да, настроить!", callback_data="setup_reminders")],
            [InlineKeyboardButton(text="⏰ Позже", callback_data="continue_without_reminders")]
        ])
        
        await message.answer(
            "🎉 <b>Вы создали 3 открытки — вы активный пользователь!</b>\n\n"
            "Хотите настроить напоминания о праздниках?\n"
            "Я буду напоминать вам заранее, чтобы вы успели создать открытки!",
            reply_markup=keyboard
        )
        return
    
    # Продолжаем стандартный процесс
    await show_holiday_selection(message, name, state)

async def show_holiday_selection(message: Message, name: str, state: FSMContext):
    """Показ выбора праздника"""
    keyboard_buttons = []
    for date_key, holiday in HOLIDAYS.items():
        keyboard_buttons.append([InlineKeyboardButton(
            text=f"🎉 {holiday['name']}",
            callback_data=f"holiday_select:{date_key}"
        )])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await message.answer(f"✅ Имя сохранено: <b>{name}</b>\n\n🎁 <b>Выберите праздник:</b>", reply_markup=keyboard)
    await state.set_state(CardCreation.waiting_holiday)

@router.callback_query(F.data == "continue_without_reminders")
async def continue_without_reminders(callback: CallbackQuery, state: FSMContext):
    """Продолжение без настройки напоминаний"""
    await callback.answer()
    data = await state.get_data()
    name = data.get("recipient_name", "ДРУГ")
    await show_holiday_selection(callback.message, name, state)

# ========== СИСТЕМА НАПОМИНАНИЙ ==========

@router.callback_query(F.data == "setup_reminders")
async def setup_reminders_callback(callback: CallbackQuery, state: FSMContext):
    """Начало настройки напоминаний"""
    await callback.answer()
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Официальные праздники", callback_data="reminder_type:holiday")],
        [InlineKeyboardButton(text="🎂 Дни рождения", callback_data="reminder_type:birthday")],
        [InlineKeyboardButton(text="📋 Оба типа", callback_data="reminder_type:both")],
        [InlineKeyboardButton(text="⏭ Пропустить", callback_data="reminder_skip")]
    ])
    
    await callback.message.answer(
        "🔔 <b>Настройка напоминаний</b>\n\n"
        "О чём вы хотите получать напоминания?",
        reply_markup=keyboard
    )
    await state.set_state(ReminderSetup.waiting_type)

@router.callback_query(F.data.startswith("reminder_type:"), ReminderSetup.waiting_type)
async def process_reminder_type(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора типа напоминаний"""
    reminder_type = callback.data.split(":")[1]
    await state.update_data(reminder_type=reminder_type)
    
    if reminder_type == "holiday":
        await show_holiday_selection_for_reminders(callback, state)
    elif reminder_type == "birthday":
        await process_birthday_reminder(callback, state)
    elif reminder_type == "both":
        await show_holiday_selection_for_reminders(callback, state)
    elif reminder_type == "skip":
        await callback.answer("Настройка пропущена")
        await state.clear()

async def show_holiday_selection_for_reminders(callback: CallbackQuery, state: FSMContext):
    """Показ выбора праздников для напоминаний"""
    keyboard_buttons = []
    for date_key, holiday in HOLIDAYS.items():
        if date_key[0].isdigit():  # Только датированные праздники
            keyboard_buttons.append([InlineKeyboardButton(
                text=f"🎉 {holiday['name']}",
                callback_data=f"reminder_holiday:{date_key}"
            )])
    
    keyboard_buttons.append([InlineKeyboardButton(text="✅ Выбрать все", callback_data="reminder_all_holidays")])
    keyboard_buttons.append([InlineKeyboardButton(text="➡️ Далее", callback_data="reminder_next_step")])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await callback.message.answer(
        "📅 <b>Выберите официальные праздники:</b>\n\n"
        "Отметьте праздники, о которых хотите получать напоминания:",
        reply_markup=keyboard
    )
    await state.set_state(ReminderSetup.waiting_holiday)

@router.callback_query(F.data.startswith("reminder_holiday:"), ReminderSetup.waiting_holiday)
async def process_reminder_holiday(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора праздника для напоминаний"""
    holiday_key = callback.data.split(":")[1]
    
    data = await state.get_data()
    selected_holidays = data.get("selected_holidays", [])
    
    if holiday_key in selected_holidays:
        selected_holidays.remove(holiday_key)
        await callback.answer(f"❌ {HOLIDAYS[holiday_key]['name']} удалён")
    else:
        selected_holidays.append(holiday_key)
        await callback.answer(f"✅ {HOLIDAYS[holiday_key]['name']} добавлен")
    
    await state.update_data(selected_holidays=selected_holidays)

@router.callback_query(F.data == "reminder_all_holidays")
async def select_all_holidays(callback: CallbackQuery, state: FSMContext):
    """Выбор всех праздников"""
    selected_holidays = []
    for date_key in HOLIDAYS:
        if date_key[0].isdigit():
            selected_holidays.append(date_key)
    
    await state.update_data(selected_holidays=selected_holidays)
    await callback.answer("✅ Все праздники выбраны")

async def process_birthday_reminder(callback: CallbackQuery, state: FSMContext):
    """Обработка напоминаний о днях рождения"""
    user_id = callback.from_user.id
    user_birthdays = DataManager.get_user_birthdays(user_id)
    
    if user_birthdays:
        # Показываем существующие дни рождения
        text = "🎂 <b>Ваши сохранённые дни рождения:</b>\n\n"
        for i, bd in enumerate(user_birthdays, 1):
            text += f"{i}. <b>{bd['name']}</b> - {bd['date']}\n"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить новый день рождения", callback_data="add_birthday")],
            [InlineKeyboardButton(text="➡️ Далее", callback_data="reminder_next_step")]
        ])
        
        await callback.message.answer(text, reply_markup=keyboard)
    else:
        await callback.message.answer(
            "🎂 <b>Добавьте день рождения</b>\n\n"
            "У вас пока нет сохранённых дней рождения. Хотите добавить?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="➕ Добавить день рождения", callback_data="add_birthday")],
                [InlineKeyboardButton(text="⏭ Пропустить", callback_data="reminder_next_step")]
            ])
        )

@router.callback_query(F.data == "add_birthday")
async def add_birthday_callback(callback: CallbackQuery, state: FSMContext):
    """Добавление дня рождения"""
    await callback.message.answer("👤 <b>Введите имя человека:</b>\n\nПример: МАМА, ПАПА, АННА")
    await state.set_state(ReminderSetup.waiting_birthday_name)
    await callback.answer()

@router.message(ReminderSetup.waiting_birthday_name)
async def process_birthday_name(message: Message, state: FSMContext):
    """Обработка имени для дня рождения"""
    name = message.text.strip().upper()
    if len(name) < 2:
        await message.answer("⚠️ Имя должно быть минимум 2 символа. Попробуйте еще:")
        return
    
    await state.update_data(birthday_name=name)
    
    await message.answer(
        f"✅ Имя сохранено: <b>{name}</b>\n\n"
        "📅 <b>Введите дату рождения:</b>\n\n"
        "Формат: <b>ДД.ММ</b>\n"
        "Пример: 15.05 (15 мая)\n"
        "Или: 01.12 (1 декабря)"
    )
    await state.set_state(ReminderSetup.waiting_birthday_date)

@router.message(ReminderSetup.waiting_birthday_date)
async def process_birthday_date(message: Message, state: FSMContext):
    """Обработка даты дня рождения"""
    date_text = message.text.strip()
    
    try:
        # Парсим дату
        day, month = map(int, date_text.split('.'))
        
        # Проверяем валидность даты
        if month < 1 or month > 12 or day < 1 or day > 31:
            raise ValueError
        
        # Преобразуем в формат "MM-DD" для хранения
        birth_date = f"{month:02d}-{day:02d}"
        
        data = await state.get_data()
        name = data.get("birthday_name")
        
        # Сохраняем день рождения
        user_id = message.from_user.id
        birthday_id = DataManager.add_birthday(user_id, name, birth_date)
        
        # Добавляем в выбранные дни рождения
        selected_birthdays = data.get("selected_birthdays", [])
        selected_birthdays.append(birthday_id)
        await state.update_data(selected_birthdays=selected_birthdays)
        
        await message.answer(
            f"✅ <b>День рождения добавлен!</b>\n\n"
            f"👤 Имя: <b>{name}</b>\n"
            f"📅 Дата: <b>{day:02d}.{month:02d}</b>\n\n"
            "Хотите добавить ещё один день рождения?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="➕ Добавить ещё", callback_data="add_birthday")],
                [InlineKeyboardButton(text="➡️ Далее", callback_data="reminder_next_step")]
            ])
        )
        
    except (ValueError, IndexError):
        await message.answer(
            "⚠️ <b>Некорректный формат даты!</b>\n\n"
            "Пожалуйста, введите дату в формате <b>ДД.ММ</b>\n"
            "Примеры:\n• 15.05 (15 мая)\n• 01.12 (1 декабря)\n\n"
            "Попробуйте ещё раз:"
        )

@router.callback_query(F.data == "reminder_next_step")
async def reminder_next_step(callback: CallbackQuery, state: FSMContext):
    """Переход к выбору времени напоминания"""
    await callback.answer()
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏰ За 1 день", callback_data="days_before:1")],
        [InlineKeyboardButton(text="📅 За 3 дня", callback_data="days_before:3")],
        [InlineKeyboardButton(text="🗓️ За неделю", callback_data="days_before:7")],
        [InlineKeyboardButton(text="🔔 В день праздника", callback_data="days_before:0")]
    ])
    
    await callback.message.answer(
        "⏰ <b>За сколько дней напоминать?</b>\n\n"
        "Выберите, когда вы хотите получать напоминания:",
        reply_markup=keyboard
    )
    await state.set_state(ReminderSetup.waiting_days)

@router.callback_query(F.data.startswith("days_before:"), ReminderSetup.waiting_days)
async def process_days_before(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора количества дней"""
    days_before = int(callback.data.split(":")[1])
    data = await state.get_data()
    
    user_id = callback.from_user.id
    
    # Получаем выбранные праздники и дни рождения
    selected_holidays = data.get("selected_holidays", [])
    selected_birthdays = data.get("selected_birthdays", [])
    reminder_type = data.get("reminder_type", "holiday")
    
    # Создаем финальный список отслеживаемых праздников
    holidays_to_track = []
    
    if reminder_type in ["holiday", "both"]:
        holidays_to_track.extend([f"holiday:{h}" for h in selected_holidays])
    
    if reminder_type in ["birthday", "both"]:
        holidays_to_track.extend([f"birthday:{b}" for b in selected_birthdays])
    
    # Сохраняем настройки
    reminders_data = {
        "enabled": True,
        "holidays": holidays_to_track,
        "days_before": days_before
    }
    
    DataManager.update_user_reminders(user_id, reminders_data)
    
    # Формируем отчёт
    report_text = "✅ <b>Напоминания настроены!</b>\n\n"
    
    if selected_holidays:
        report_text += "📅 <b>Праздники:</b>\n"
        for holiday_key in selected_holidays:
            holiday = HOLIDAYS.get(holiday_key)
            if holiday:
                if holiday_key[0].isdigit():
                    holiday_date = datetime.strptime(holiday_key, "%Y-%m-%d")
                    report_text += f"• {holiday['name']} ({holiday_date.strftime('%d.%m.%Y')})\n"
                else:
                    report_text += f"• {holiday['name']}\n"
    
    if selected_birthdays:
        report_text += "\n🎂 <b>Дни рождения:</b>\n"
        birthdays_data = DataManager.load_birthdays()
        for bd_id in selected_birthdays:
            bd = birthdays_data.get(bd_id)
            if bd:
                month, day = bd['date'].split('-')
                report_text += f"• {bd['name']} ({int(day):02d}.{int(month):02d})\n"
    
    report_text += f"\n⏰ <b>Напоминать за:</b> {days_before} день(дней)\n\n"
    report_text += "Я буду уведомлять вас перед каждым выбранным событием! 🎉"
    
    await callback.message.answer(
        report_text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Создать открытку", callback_data="create_card")],
            [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")]
        ])
    )
    
    await state.clear()
    await callback.answer()

# ========== СТАТИСТИКА ==========

@router.callback_query(F.data == "show_stats")
async def show_stats_callback(callback: CallbackQuery):
    """Показ статистики"""
    user_id = callback.from_user.id
    user_data = DataManager.get_user_data(user_id)
    stats = user_data.get("stats", {})
    reminders = user_data.get("reminders", {})
    
    cards_count = stats.get("cards_created", 0)
    
    # Уровень активности
    if cards_count == 0:
        activity_level = "🆕 Новичок"
    elif cards_count < 5:
        activity_level = "🎯 Начинающий"
    elif cards_count < 10:
        activity_level = "⭐ Активный"
    elif cards_count < 20:
        activity_level = "🔥 Опытный"
    else:
        activity_level = "🏆 Мастер"
    
    # Статистика напоминаний
    reminders_info = "❌ Выключены"
    if reminders.get("enabled"):
        tracked_count = len(reminders.get("holidays", []))
        days_before = reminders.get("days_before", 1)
        reminders_info = f"✅ Включены\n📊 Отслеживается: {tracked_count} событий\n⏰ Напоминать за: {days_before} дней"
    
    stats_text = f"""📊 <b>ВАША СТАТИСТИКА</b>

{activity_level}
🎴 Создано открыток: <b>{cards_count}</b>

🔔 <b>Напоминания:</b>
{reminders_info}

💡 <b>Советы:</b>
"""
    
    if cards_count < 3:
        stats_text += f"• Создайте ещё {3 - cards_count} открытки, чтобы настроить напоминания"
    elif not reminders.get("enabled") and cards_count >= 3:
        stats_text += "• Настройте напоминания, чтобы не пропустить праздники!"
    else:
        stats_text += "• Продолжайте в том же духе! Вы отлично справляетесь!"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔔 Управление напоминаниями", callback_data="setup_reminders")],
        [InlineKeyboardButton(text="🎬 Создать открытку", callback_data="create_card")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")]
    ])
    
    await callback.message.answer(stats_text, reply_markup=keyboard)
    await callback.answer()

# ========== ФОНОВЫЕ ЗАДАЧИ ==========

async def check_and_send_reminders():
    """Фоновая задача для отправки напоминаний"""
    while True:
        try:
            today = date.today()
            users = DataManager.load_users()
            birthdays = DataManager.load_birthdays()
            
            for user_id_str, user_data in users.items():
                if not user_data.get("reminders", {}).get("enabled", False):
                    continue
                
                days_before = user_data["reminders"].get("days_before", 1)
                tracked_events = user_data["reminders"].get("holidays", [])
                
                for event in tracked_events:
                    event_type, event_id = event.split(":", 1)
                    
                    if event_type == "holiday":
                        # Проверка официальных праздников
                        if not event_id[0].isdigit():
                            continue
                        
                        try:
                            holiday_date = datetime.strptime(event_id, "%Y-%m-%d").date()
                            days_until = (holiday_date - today).days
                            
                            if days_until == days_before:
                                holiday = HOLIDAYS.get(event_id)
                                if holiday:
                                    await send_reminder(int(user_id_str), holiday['name'], holiday_date, days_before)
                        except ValueError:
                            continue
                    
                    elif event_type == "birthday":
                        # Проверка дней рождения
                        bd_data = birthdays.get(event_id)
                        if not bd_data:
                            continue
                        
                        try:
                            # Получаем месяц и день из "MM-DD"
                            bd_month, bd_day = map(int, bd_data['date'].split('-'))
                            
                            # Создаем дату в текущем году
                            bd_date_this_year = date(today.year, bd_month, bd_day)
                            
                            # Если день рождения уже прошёл в этом году, берём следующий год
                            if bd_date_this_year < today:
                                bd_date_this_year = date(today.year + 1, bd_month, bd_day)
                            
                            days_until = (bd_date_this_year - today).days
                            
                            if days_until == days_before:
                                await send_birthday_reminder(
                                    int(user_id_str), 
                                    bd_data['name'], 
                                    bd_date_this_year, 
                                    days_before
                                )
                        except ValueError:
                            continue
            
            # Ждем 1 час до следующей проверки
            await asyncio.sleep(3600)
            
        except Exception as e:
            logger.error(f"Ошибка в задаче напоминаний: {e}")
            await asyncio.sleep(300)

async def send_reminder(user_id: int, holiday_name: str, holiday_date: date, days_before: int):
    """Отправка напоминания о празднике"""
    try:
        message_text = f"🔔 <b>НАПОМИНАНИЕ О ПРАЗДНИКЕ!</b>\n\n"
        
        if days_before == 0:
            message_text += f"<b>Сегодня</b> — {holiday_name}!\n"
        else:
            message_text += f"Через {days_before} день будет <b>{holiday_name}</b>!\n"
        
        message_text += f"📅 Дата: {holiday_date.strftime('%d.%m.%Y')}\n\n"
        message_text += "✨ <b>Успейте создать открытку для друзей!</b>"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Создать открытку", callback_data="create_card")]
        ])
        
        await bot.send_message(user_id, message_text, reply_markup=keyboard)
        logger.info(f"Напоминание отправлено пользователю {user_id} о {holiday_name}")
        
    except Exception as e:
        logger.error(f"Ошибка отправки напоминания пользователю {user_id}: {e}")

async def send_birthday_reminder(user_id: int, name: str, birthday_date: date, days_before: int):
    """Отправка напоминания о дне рождения"""
    try:
        message_text = f"🎂 <b>НАПОМИНАНИЕ О ДНЕ РОЖДЕНИЯ!</b>\n\n"
        
        if days_before == 0:
            message_text += f"<b>Сегодня день рождения у {name}!</b>\n"
        else:
            message_text += f"Через {days_before} день у <b>{name}</b> день рождения!\n"
        
        message_text += f"📅 Дата: {birthday_date.strftime('%d.%m.%Y')}\n\n"
        message_text += "✨ <b>Создайте особую открытку!</b>"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"🎬 Создать открытку для {name}", 
                                 callback_data=f"create_card_for:{name}")]
        ])
        
        await bot.send_message(user_id, message_text, reply_markup=keyboard)
        logger.info(f"Напоминание о ДР отправлено пользователю {user_id} для {name}")
        
    except Exception as e:
        logger.error(f"Ошибка отправки напоминания о ДР пользователю {user_id}: {e}")

# ========== ОСТАЛЬНЫЕ ОБРАБОТЧИКИ ==========

@router.callback_query(F.data.startswith("holiday_select:"), CardCreation.waiting_holiday)
async def process_holiday_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора праздника для открытки"""
    holiday_key = callback.data.split(":")[1]
    data = await state.get_data()
    name = data.get("recipient_name", "ДРУГ")
    
    holiday = HOLIDAYS.get(holiday_key)
    if not holiday:
        await callback.answer("❌ Праздник не найден")
        return
    
    prompt = generate_personalized_prompt(name, holiday)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Создать ещё открытку", callback_data="create_card")],
        [InlineKeyboardButton(text="📅 Показать праздники", callback_data="show_holidays")],
        [InlineKeyboardButton(text="🔔 Настроить напоминания", callback_data="setup_reminders")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")]
    ])
    
    await callback.message.answer(
        f"✅ <b>Открытка готова!</b>\n\n"
        f"🎁 <b>{holiday['name']}</b> для <b>{name}</b>\n\n"
        "📋 Промт для AI-генератора:",
        reply_markup=keyboard
    )
    
    await callback.message.answer(f"<code>{prompt}</code>")
    await state.clear()
    await callback.answer()

@router.callback_query(F.data.startswith("create_card_for:"))
async def create_card_for_callback(callback: CallbackQuery, state: FSMContext):
    """Создание открытки для конкретного человека из напоминания"""
    name = callback.data.split(":")[1]
    await state.update_data(recipient_name=name)
    await show_holiday_selection(callback.message, name, state)
    await callback.answer()

@router.callback_query(F.data == "show_holidays")
async def show_holidays_callback(callback: CallbackQuery):
    """Показ праздников"""
    await callback.answer()
    
    if not HOLIDAYS:
        await callback.message.answer("📅 <b>Праздники не найдены</b>")
        return
    
    text = "📅 <b>ДОСТУПНЫЕ ПРАЗДНИКИ:</b>\n\n"
    for date_key, holiday in HOLIDAYS.items():
        if date_key[0].isdigit():
            holiday_date = datetime.strptime(date_key, "%Y-%m-%d")
            text += f"<b>{holiday['name']}</b>\n📅 {holiday_date.strftime('%d.%m.%Y')}\n\n"
        else:
            text += f"<b>{holiday['name']}</b> (любой день)\n\n"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Создать открытку", callback_data="create_card")],
        [InlineKeyboardButton(text="🔔 Настроить напоминания", callback_data="setup_reminders")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="back_to_start")]
    ])
    
    await callback.message.answer(text, reply_markup=keyboard)

@router.callback_query(F.data == "show_help")
async def show_help_callback(callback: CallbackQuery):
    """Показ помощи"""
    help_text = """ℹ️ <b>ПОМОЩЬ ПО КОМАНДАМ</b>

<b>Основные команды:</b>
/start - Главное меню
/card - Создать видеоткрытку
/settings - Настройки (скоро)

<b>Работа с ботом:</b>
1. Нажмите "🎬 Создать видеоткрытку"
2. Введите имя получателя
3. Выберите праздник
4. Получите промт для AI-генератора

<b>Напоминания:</b>
• После 3 созданных открыток бот предложит настроить напоминания
• Можно настроить напоминания о праздниках и днях рождения
• Выберите за сколько дней напоминать

<b>Статистика:</b>
• Отслеживайте свою активность
• Смотрите достижения"""
    
    await callback.message.answer(help_text)
    await callback.answer()

@router.callback_query(F.data == "create_card")
async def create_card_callback_handler(callback: CallbackQuery, state: FSMContext):
    """Обработчик кнопки создания открытки"""
    await callback.answer()
    await cmd_card(callback.message, state)

@router.callback_query(F.data == "back_to_start")
async def back_to_start_callback(callback: CallbackQuery):
    """Возврат в главное меню"""
    await callback.answer()
    await cmd_start(callback.message)

# ========== ОСНОВНАЯ ФУНКЦИЯ ==========

async def main():
    """Главная функция"""
    logger.info("🚀 Запуск Food Illusion Helper Bot с напоминаниями...")
    
    # Запускаем фоновую задачу для напоминаний
    asyncio.create_task(check_and_send_reminders())
    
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
