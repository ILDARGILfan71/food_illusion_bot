#!/usr/bin/env python3
"""
Food Illusion Helper Bot
Бот для напоминаний о праздниках и создания персонализированных промтов
"""

import os
import json
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import (
    Message, 
    CallbackQuery, 
    InlineKeyboardButton, 
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton
)
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode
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
    logger.error("❌ TOKEN не найден в .env файле!")
    logger.info("Создайте файл .env с содержимым: HELPER_BOT_TOKEN=ваш_токен")
    exit(1)

# Инициализация бота
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()

# Константы
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
HOLIDAYS_FILE = os.path.join(DATA_DIR, "holidays.json")
USERS_FILE = os.path.join(DATA_DIR, "users.json")

# Классы состояний
class CardCreation(StatesGroup):
    waiting_name = State()
    waiting_holiday = State()
    waiting_date = State()

class ReminderSetup(StatesGroup):
    waiting_days = State()
    waiting_holiday = State()

# Дата-классы
@dataclass
class Holiday:
    name: str
    date: str
    greeting: str
    food_pair: Tuple[str, str]
    theme: str
    
    @classmethod
    def from_dict(cls, date_str: str, data: dict):
        return cls(
            name=data["name"],
            date=date_str,
            greeting=data["greeting"],
            food_pair=tuple(data["food_pair"]),
            theme=data["theme"]
        )

@dataclass
class UserSettings:
    user_id: int
    reminders_enabled: bool = True
    days_before: int = 1
    subscribed_holidays: List[str] = field(default_factory=list)

# Утилиты загрузки/сохранения
def load_holidays() -> Dict[str, Holiday]:
    """Загружает праздники из файла"""
    try:
        with open(HOLIDAYS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        holidays = {}
        for date_str, holiday_data in data.items():
            holidays[date_str] = Holiday.from_dict(date_str, holiday_data)
        
        logger.info(f"Загружено {len(holidays)} праздников")
        return holidays
    except Exception as e:
        logger.error(f"Ошибка загрузки праздников: {e}")
        return {}

def load_users() -> Dict[int, UserSettings]:
    """Загружает настройки пользователей"""
    try:
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        users = {}
        reminders = data.get("reminders", {})
        settings = data.get("settings", {})
        
        for user_id_str, user_reminders in reminders.items():
            user_id = int(user_id_str)
            user_settings = settings.get(user_id_str, {})
            
            users[user_id] = UserSettings(
                user_id=user_id,
                reminders_enabled=user_reminders.get("enabled", True),
                days_before=user_settings.get("days_before", 1),
                subscribed_holidays=user_reminders.get("holidays", [])
            )
        
        logger.info(f"Загружено {len(users)} пользователей")
        return users
    except Exception as e:
        logger.error(f"Ошибка загрузки пользователей: {e}")
        return {}

def save_users(users: Dict[int, UserSettings]):
    """Сохраняет настройки пользователей"""
    try:
        reminders_data = {}
        settings_data = {}
        
        for user_id, user_settings in users.items():
            user_id_str = str(user_id)
            
            reminders_data[user_id_str] = {
                "enabled": user_settings.reminders_enabled,
                "holidays": user_settings.subscribed_holidays
            }
            
            settings_data[user_id_str] = {
                "days_before": user_settings.days_before
            }
        
        data = {
            "reminders": reminders_data,
            "settings": settings_data
        }
        
        with open(USERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.debug("Настройки пользователей сохранены")
    except Exception as e:
        logger.error(f"Ошибка сохранения пользователей: {e}")

# Глобальные данные
HOLIDAYS = load_holidays()
USERS = load_users()

# Утилиты для работы с праздниками
def get_upcoming_holidays(days_ahead: int = 30) -> List[Holiday]:
    """Возвращает список предстоящих праздников"""
    today = datetime.now()
    upcoming = []
    
    for date_str, holiday in HOLIDAYS.items():
        # Пропускаем специальные праздники (день рождения и т.д.)
        if not date_str[0].isdigit():
            continue
        
        try:
            holiday_date = datetime.strptime(date_str, "%Y-%m-%d")
            if 0 <= (holiday_date - today).days <= days_ahead:
                upcoming.append(holiday)
        except ValueError:
            continue
    
    return sorted(upcoming, key=lambda x: x.date)

def get_holiday_by_date(date_str: str) -> Optional[Holiday]:
    """Возвращает праздник по дате"""
    return HOLIDAYS.get(date_str)

def get_personal_holidays() -> List[Holiday]:
    """Возвращает персональные праздники (день рождения и т.д.)"""
    personal = []
    for date_str, holiday in HOLIDAYS.items():
        if not date_str[0].isdigit():  # Не даты
            personal.append(holiday)
    return personal

# Генерация промтов
def generate_personalized_prompt(name: str, holiday: Holiday) -> str:
    """Генерирует персонализированный промт для праздника"""
    product, illusion = holiday.food_pair
    
    return f"""🎬 ГЕНЕРАЦИЯ ВИДЕО-ОТКРЫТКИ: {holiday.name}

✨ **ПРОМТ ДЛЯ ГЕНЕРАТОРА (Qwen / Midjourney / Runway):**

**Основная сцена:**
{product} плавно трансформируется в {illusion} на белом фоне. Кинематографичное качество, макросъёмка.

**Технические параметры:**
- Стиль: кинематографичное фуд-видео
- Ракурс: макросъёмка сверху
- Освещение: мягкое студийное, акцентное
- Длительность: 5 секунд
- Разрешение: 4K
- Аспект: 9:16 (вертикальный)

**Трансформация:**
1. Крупный план {product}
2. Плавная морфинг 3D-анимация
3. Появление {illusion}
4. Эффекты: лёгкий пар, свечение

**Текст на видео (появляется в конце):**
{holiday.greeting}, {name}!

**Запрещено:**
- Лица, руки, люди
- Водяные знаки, логотипы
- Тёмный фон
- Нереалистичные цвета

**Пример промта для AI:**
"cinematic food video, {product} transforming into {illusion}, smooth 3D morphing, macro shot, white background, studio lighting, steam particles, elegant, 4k, vertical 9:16 aspect ratio, text overlay: '{holiday.greeting}, {name}!'"
"""

def generate_birthday_prompt(name: str) -> str:
    """Генерирует промт для дня рождения"""
    return generate_personalized_prompt(
        name, 
        HOLIDAYS.get("birthday", Holiday("День рождения", "birthday", "С Днём рождения", ("торт", "свечи"), "celebration"))
    )

# Команды бота
@router.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    user_id = message.from_user.id
    
    # Добавляем пользователя если его нет
    if user_id not in USERS:
        USERS[user_id] = UserSettings(user_id=user_id)
        save_users(USERS)
    
    welcome_text = f"""🎉 <b>Привет, {message.from_user.first_name}!</b>

Я - <b>Food Illusion Helper Bot</b> 🎁

Я помогу:
1. 📅 Напоминать о праздниках
2. ✨ Создавать персонализированные видео-открытки
3. 🎬 Генерировать промты для AI-видео

✨ <b>Основные команды:</b>
/reminder - настроить напоминания
/card - создать открытку с именем
/holidays - показать ближайшие праздники
/settings - мои настройки

Начните с команды /card чтобы создать свою первую открытку! 🎨"""
    
    # Клавиатура с основными кнопками
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎁 Создать открытку"), KeyboardButton(text="📅 Напоминания")],
            [KeyboardButton(text="📋 Ближайшие праздники"), KeyboardButton(text="⚙️ Настройки")]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    
    await message.answer(welcome_text, reply_markup=keyboard)

@router.message(F.text == "🎁 Создать открытку")
@router.message(Command("card"))
async def cmd_card(message: Message, state: FSMContext):
    """Начало создания открытки"""
    await message.answer(
        "✏️ <b>Введите имя для открытки:</b>\n\n"
        "Пример: АННА, МАКСИМ, МАМА, ПАПА, КОЛЛЕГИ",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="⬅️ Назад")]],
            resize_keyboard=True
        )
    )
    await state.set_state(CardCreation.waiting_name)

@router.message(CardCreation.waiting_name)
async def process_name(message: Message, state: FSMContext):
    """Обработка имени для открытки"""
    if message.text == "⬅️ Назад":
        await state.clear()
        await cmd_start(message)
        return
    
    name = message.text.strip().upper()
    if len(name) < 2 or len(name) > 30:
        await message.answer("⚠️ Имя должно быть от 2 до 30 символов. Попробуйте еще:")
        return
    
    await state.update_data(recipient_name=name)
    
    # Выбор типа праздника
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎂 День рождения", callback_data="holiday_type:birthday")],
        [InlineKeyboardButton(text="❤️ День влюблённых", callback_data="holiday_type:2026-02-14")],
        [InlineKeyboardButton(text="🌸 8 Марта", callback_data="holiday_type:2026-03-08")],
        [InlineKeyboardButton(text="🎄 Новый год", callback_data="holiday_type:2026-12-31")],
        [InlineKeyboardButton(text="🎉 Другое событие", callback_data="holiday_type:custom")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_start")]
    ])
    
    await message.answer(
        f"✅ Имя сохранено: <b>{name}</b>\n\n"
        "🎁 <b>Выберите праздник:</b>",
        reply_markup=keyboard
    )
    await state.set_state(CardCreation.waiting_holiday)

@router.callback_query(F.data.startswith("holiday_type:"))
async def process_holiday_type(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора праздника"""
    holiday_type = callback.data.split(":")[1]
    data = await state.get_data()
    name = data.get("recipient_name", "ДРУГ")
    
    if holiday_type == "custom":
        await callback.message.answer(
            "✏️ <b>Введите название вашего праздника:</b>\n\n"
            "Пример: С ДНЁМ СВАДЬБЫ, С ДНЁМ УЧИТЕЛЯ, С 1 СЕНТЯБРЯ"
        )
        await state.set_state(CardCreation.waiting_date)
        return
    
    holiday = HOLIDAYS.get(holiday_type)
    if not holiday:
        await callback.answer("❌ Праздник не найден")
        return
    
    # Генерация промта
    prompt = generate_personalized_prompt(name, holiday)
    
    # Кнопки для действий
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Скопировать промт", callback_data=f"copy_prompt:{holiday_type}")],
        [InlineKeyboardButton(text="📅 Включить напоминания", callback_data=f"enable_reminders:{holiday_type}")],
        [InlineKeyboardButton(text="🔄 Новая открытка", callback_data="new_card")]
    ])
    
    await callback.message.answer(
        f"✅ <b>Открытка готова!</b>\n\n"
        f"🎁 <b>{holiday.name}</b> для <b>{name}</b>\n\n"
        "📋 Промт ниже можно скопировать и использовать в любом AI-генераторе видео:",
        reply_markup=keyboard
    )
    
    # Отправляем промт отдельным сообщением
    await callback.message.answer(f"<code>{prompt}</code>")
    await state.clear()

@router.message(CardCreation.waiting_date)
async def process_custom_holiday(message: Message, state: FSMContext):
    """Обработка пользовательского праздника"""
    custom_holiday = message.text.strip().upper()
    data = await state.get_data()
    name = data.get("recipient_name", "ДРУГ")
    
    # Создаем кастомный праздник
    custom = Holiday(
        name=custom_holiday,
        date="custom",
        greeting=custom_holiday,
        food_pair=("торт", "подарок"),
        theme="celebration"
    )
    
    prompt = generate_personalized_prompt(name, custom)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Скопировать промт", callback_data="copy_prompt:custom")],
        [InlineKeyboardButton(text="🔄 Новая открытка", callback_data="new_card")]
    ])
    
    await message.answer(
        f"✅ <b>Персонализированная открытка готова!</b>\n\n"
        f"🎁 <b>{custom_holiday}</b> для <b>{name}</b>",
        reply_markup=keyboard
    )
    
    await message.answer(f"<code>{prompt}</code>")
    await state.clear()

@router.message(F.text == "📅 Напоминания")
@router.message(Command("reminder"))
async def cmd_reminder(message: Message):
    """Настройка напоминаний"""
    user_id = message.from_user.id
    user_settings = USERS.get(user_id)
    
    if not user_settings:
        user_settings = UserSettings(user_id=user_id)
        USERS[user_id] = user_settings
    
    status = "✅ ВКЛЮЧЕНЫ" if user_settings.reminders_enabled else "❌ ВЫКЛЮЧЕНЫ"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{'🔕 Выключить' if user_settings.reminders_enabled else '🔔 Включить'} напоминания", 
                             callback_data="toggle_reminders")],
        [InlineKeyboardButton(text="📅 Выбрать праздники", callback_data="select_holidays")],
        [InlineKeyboardButton(text="⏰ Изменить время", callback_data="change_time")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_start")]
    ])
    
    await message.answer(
        f"📅 <b>Управление напоминаниями</b>\n\n"
        f"Статус: {status}\n"
        f"Дней заранее: {user_settings.days_before}\n"
        f"Праздников отслеживается: {len(user_settings.subscribed_holidays)}\n\n"
        "Я буду напоминать о праздниках заранее, чтобы вы успели создать открытки!",
        reply_markup=keyboard
    )

@router.callback_query(F.data == "toggle_reminders")
async def toggle_reminders(callback: CallbackQuery):
    """Включение/выключение напоминаний"""
    user_id = callback.from_user.id
    user_settings = USERS.get(user_id)
    
    if user_settings:
        user_settings.reminders_enabled = not user_settings.reminders_enabled
        save_users(USERS)
        
        status = "✅ ВКЛЮЧЕНЫ" if user_settings.reminders_enabled else "❌ ВЫКЛЮЧЕНЫ"
        await callback.answer(f"Напоминания {status}")
        await cmd_reminder(callback.message)

@router.message(F.text == "📋 Ближайшие праздники")
@router.message(Command("holidays"))
async def cmd_holidays(message: Message):
    """Показать ближайшие праздники"""
    upcoming = get_upcoming_holidays(60)  # На 60 дней вперед
    
    if not upcoming:
        await message.answer("📅 <b>Ближайшие 60 дней праздников не найдено</b>")
        return
    
    text = "📅 <b>БЛИЖАЙШИЕ ПРАЗДНИКИ:</b>\n\n"
    
    for holiday in upcoming:
        holiday_date = datetime.strptime(holiday.date, "%Y-%m-%d")
        today = datetime.now()
        days_left = (holiday_date - today).days
        
        text += f"<b>{holiday.name}</b>\n"
        text += f"📅 {holiday_date.strftime('%d.%m.%Y')} ({days_left} дней)\n"
        text += f"🎁 {holiday.greeting}\n\n"
    
    text += "Используйте /card чтобы создать открытку к празднику!"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎁 Создать открытку", callback_data="create_card_from_holidays")],
        [InlineKeyboardButton(text="📅 Включить напоминания", callback_data="enable_all_reminders")]
    ])
    
    await message.answer(text, reply_markup=keyboard)

@router.message(F.text == "⚙️ Настройки")
@router.message(Command("settings"))
async def cmd_settings(message: Message):
    """Показать настройки пользователя"""
    user_id = message.from_user.id
    user_settings = USERS.get(user_id)
    
    if not user_settings:
        user_settings = UserSettings(user_id=user_id)
        USERS[user_id] = user_settings
        save_users(USERS)
    
    text = f"""⚙️ <b>ВАШИ НАСТРОЙКИ</b>

👤 ID: {user_id}
📅 Напоминания: {'✅ ВКЛЮЧЕНЫ' if user_settings.reminders_enabled else '❌ ВЫКЛЮЧЕНЫ'}
⏰ Дней заранее: {user_settings.days_before}
🎁 Отслеживаемых праздников: {len(user_settings.subscribed_holidays)}

💡 <b>Совет:</b> Настройте напоминания, чтобы не пропустить важные даты!"""
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Управление напоминаниями", callback_data="manage_reminders")],
        [InlineKeyboardButton(text="🔄 Сбросить настройки", callback_data="reset_settings")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="show_stats")]
    ])
    
    await message.answer(text, reply_markup=keyboard)

@router.callback_query(F.data == "back_to_start")
async def back_to_start(callback: CallbackQuery, state: FSMContext):
    """Вернуться в главное меню"""
    await state.clear()
    await cmd_start(callback.message)

@router.callback_query(F.data == "new_card")
async def new_card(callback: CallbackQuery, state: FSMContext):
    """Создать новую открытку"""
    await state.clear()
    await cmd_card(callback.message, state)

# Функция для отправки напоминаний
async def send_reminders():
    """Фоновая задача для отправки напоминаний"""
    while True:
        try:
            today = datetime.now()
            
            for user_id, user_settings in USERS.items():
                if not user_settings.reminders_enabled:
                    continue
                
                # Проверяем каждый праздник
                for date_str, holiday in HOLIDAYS.items():
                    # Пропускаем не-даты
                    if not date_str[0].isdigit():
                        continue
                    
                    try:
                        holiday_date = datetime.strptime(date_str, "%Y-%m-%d")
                        days_until = (holiday_date - today).days
                        
                        # Если до праздника осталось столько дней, сколько указано в настройках
                        if days_until == user_settings.days_before:
                            # Отправляем напоминание
                            try:
                                await bot.send_message(
                                    user_id,
                                    f"🔔 <b>НАПОМИНАНИЕ О ПРАЗДНИКЕ!</b>\n\n"
                                    f"Через {days_until} день будет <b>{holiday.name}</b>!\n"
                                    f"📅 Дата: {holiday_date.strftime('%d.%m.%Y')}\n\n"
                                    f"✨ <b>Успейте создать открытку!</b>\n"
                                    f"Используйте команду /card",
                                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                                        [InlineKeyboardButton(text="🎁 Создать открытку", callback_data="create_card_now")]
                                    ])
                                )
                                logger.info(f"Напоминание отправлено пользователю {user_id} о {holiday.name}")
                            except Exception as e:
                                logger.error(f"Ошибка отправки напоминания пользователю {user_id}: {e}")
                    except ValueError:
                        continue
            
            # Ждем 1 час до следующей проверки
            await asyncio.sleep(3600)
            
        except Exception as e:
            logger.error(f"Ошибка в задаче напоминаний: {e}")
            await asyncio.sleep(300)  # Ждем 5 минут при ошибке

# Основная функция
async def main():
    """Основная функция запуска бота"""
    logger.info("🚀 Запуск Food Illusion Helper Bot...")
    
    # Запускаем фонную задачу для напоминаний
    asyncio.create_task(send_reminders())
    
    # Регистрируем роутеры
    dp.include_router(router)
    
    # Запускаем бота
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Бот остановлен пользователем")
        save_users(USERS)
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        save_users(USERS)
