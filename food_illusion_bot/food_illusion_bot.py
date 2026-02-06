import os
import json
import random
import asyncio
import signal
import sys
from datetime import datetime
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.exceptions import TelegramBadRequest
from dotenv import load_dotenv
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
USERS_FILE = os.path.join(DATA_DIR, 'users.json')

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN or BOT_TOKEN == "ВАШ_ТОКЕН_ОТ_BOTFATHER":
    raise ValueError("❌ ОШИБКА: Замените 'ВАШ_ТОКЕН_ОТ_BOTFATHER' в файле .env на настоящий токен от @BotFather!")

# Функции для загрузки и сохранения данных пользователей
def load_users_data() -> dict:
    """Загружает данные пользователей из файла"""
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Преобразуем строковые ключи обратно в int для user_id
                return {int(k): v for k, v in data.items()}
        except (json.JSONDecodeError, FileNotFoundError):
            return {}
    return {}

def save_users_data(users_data: dict):
    """Сохраняет данные пользователей в файл"""
    # Преобразуем int ключи в строки для корректного сохранения JSON
    data_to_save = {str(k): v for k, v in users_data.items()}
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data_to_save, f, indent=2, ensure_ascii=False)

# Загружаем данные пользователей при старте
USER_ACCESS = load_users_data()

def load_database(filename: str) -> list:
    filepath = os.path.join(DATA_DIR, filename)
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if not data:  # ИСПРАВЛЕНО: добавлена проверка на пустые данные
                raise ValueError(f"Файл {filepath} пустой!")
            return data
    except FileNotFoundError:
        raise FileNotFoundError(f"❌ Файл {filepath} не найден!")
    except json.JSONDecodeError as e:
        raise ValueError(f"❌ Ошибка в формате JSON файла {filepath}: {e}")

def load_holidays() -> dict:
    filepath = os.path.join(DATA_DIR, 'holidays.json')
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if not data:  # ИСПРАВЛЕНО: добавлена проверка на пустые данные
                raise ValueError(f"Файл {filepath} пустой!")
            return data
    except FileNotFoundError:
        raise FileNotFoundError(f"❌ Файл {filepath} не найден!")
    except json.JSONDecodeError as e:
        raise ValueError(f"❌ Ошибка в формате JSON файла {filepath}: {e}")

IDEAS = load_database('ideas.json')
CRINGE_IDEAS = load_database('cringe_ideas.json')
HOLIDAYS = load_holidays()

# Глобальные индексы для чередования
wheel_current_index = 0
cringe_current_index = 0

def get_next_wheel_pair():
    """Получить следующую пару для колеса удачи с чередованием"""
    global wheel_current_index
    pair = IDEAS[wheel_current_index]
    wheel_current_index = (wheel_current_index + 1) % len(IDEAS)
    return pair, wheel_current_index - 1  # возвращаем пару и индекс

def get_next_cringe_pair():
    """Получить следующую пару для кринж-кухни с чередованием"""
    global cringe_current_index
    pair = CRINGE_IDEAS[cringe_current_index]
    cringe_current_index = (cringe_current_index + 1) % len(CRINGE_IDEAS)
    return pair, cringe_current_index - 1  # возвращаем пару и индекс



bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
router = Router()

def safe_title(text: str) -> str:
    words = re.split(r'([ -])', text)
    return ''.join(word.capitalize() if word.isalpha() else word for word in words)

def extract_cringe_name(name_with_emoji: str) -> str:
    match = re.search(r'[^\s\W]+.*', name_with_emoji)
    return match.group(0).strip() if match else name_with_emoji.strip()

def get_transformation_description(product: str, illusion: str) -> str:
    for p, i, _, _, trans in IDEAS:
        if p == product and i == illusion:
            return trans
    return f"{product} dynamically transforms into {illusion} with cinematic effects steam burst and vibrant color pop"

def get_cringe_transformation(name: str) -> str:
    for n, _, _, _, trans in CRINGE_IDEAS:
        if n == name:
            return trans
    return f"{name} transforms with cinematic effects steam burst and vibrant color pop"

def get_holiday_transformation(holiday_data: dict) -> str:  # ИСПРАВЛЕНО: убрано лишнее подчеркивание
    if holiday_data.get("pairs"):
        # Безопасная распаковка
        pair = holiday_data["pairs"][0]
        if len(pair) >= 5:
            return pair[4]
    return "food transformation with cinematic effects steam burst and vibrant color pop"

def generate_video_prompt(product: str, illusion: str, video_title: str) -> str:
    transformation = get_transformation_description(product, illusion)
    return (
        f"5-second hyper-dynamic vertical food video cinematic ASMR:\n{transformation}\n\n"
        "🎬 CINEMATIC TECHNIQUES:\n"
        "• Dynamic camera: dolly zoom + slow-motion (60fps) on transformation moment\n"
        "• Lighting: dramatic studio lighting with rim light highlighting edges\n"
        "• Effects: steam explosion particle burst light flare on morph completion\n"
        "• Sound design: crisp ASMR sounds (sizzle pop crunch) synced to visuals\n"
        "• Color grade: vibrant saturation boost cinematic contrast\n\n"
        "✅ TEXT OVERLAY RULES (CRITICAL FOR QWEN):\n"
        f"• Text MUST appear ONLY at final frame (last 1 second of video)\n"
        f"• Text content: {video_title}\n"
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
        "• Duration: exactly 5 seconds\n\n"
        f"💡 EXAMPLE:\ncarrot → lobster tail with steam burst → final frame: white text '{video_title}' centered on plate"
    )

def generate_cringe_prompt(name: str, video_title: str) -> str:
    transformation = get_cringe_transformation(name)
    return (
        f"5-second hyper-dynamic vertical food video cinematic ASMR:\n{transformation}\n\n"
        "🎬 CINEMATIC TECHNIQUES:\n"
        "• Dynamic camera: dolly zoom + slow-motion (60fps) on transformation moment\n"
        "• Lighting: dramatic studio lighting with rim light highlighting edges\n"
        "• Effects: steam explosion particle burst light flare on morph completion\n"
        "• Sound design: crisp ASMR sounds (sizzle pop crunch) synced to visuals\n"
        "• Color grade: vibrant saturation boost cinematic contrast\n\n"
        "✅ TEXT OVERLAY RULES (CRITICAL FOR QWEN):\n"
        f"• Text MUST appear ONLY at final frame (last 1 second of video)\n"
        f"• Text content: {video_title}\n"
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
        "• Duration: exactly 5 seconds\n\n"
        f"💡 EXAMPLE:\n{name} transformation with steam burst → final frame: white text '{video_title}' centered on plate"
    )

def generate_holiday_prompt(holiday_data: dict, video_title: str) -> str:
    transformation = get_holiday_transformation(holiday_data)
    return (
        f"5-second hyper-dynamic vertical food video cinematic ASMR:\n{transformation}\n\n"
        "🎬 CINEMATIC TECHNIQUES:\n"
        "• Dynamic camera: dolly zoom + slow-motion (60fps) on transformation moment\n"
        "• Lighting: dramatic studio lighting with rim light highlighting edges\n"
        "• Effects: steam explosion particle burst light flare on morph completion\n"
        "• Sound design: crisp ASMR sounds (sizzle pop crunch) synced to visuals\n"
        "• Color grade: vibrant saturation boost cinematic contrast\n\n"
        "✅ TEXT OVERLAY RULES (CRITICAL FOR QWEN):\n"
        f"• Text MUST appear ONLY at final frame (last 1 second of video)\n"
        f"• Text content: {video_title}\n"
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
        "• Duration: exactly 5 seconds\n\n"
        f"💡 EXAMPLE:\n{holiday_data['name']} transformation → final frame: white text '{video_title}' centered on plate"
    )

async def spin_wheel_animation(chat_id: int):
    frames = [
        ("🎡", 1), ("🎡", 2), ("🎡", 3),
        ("🎡⏳", 1), ("🎡⏳", 2),
        ("🎡💥", 0)
    ]
    dots = "." * frames[0][1]
    msg = await bot.send_message(chat_id, f"{frames[0][0]} Кручу колесо удачи{dots}")
    
    for frame, dot_count in frames[1:]:
        await asyncio.sleep(0.3)
        dots = "." * dot_count
        new_text = f"{frame} Кручу колесо удачи{dots}"
        try:
            await msg.edit_text(new_text)
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                raise
    return msg

async def check_limit_and_respond(callback: CallbackQuery) -> bool:
    user_id = callback.from_user.id
    user_data = USER_ACCESS.get(user_id, {"count": 0, "unlocked": False})
    
    if user_data["unlocked"]:
        return False
    
    if user_data["count"] >= 3:
        await callback.message.answer(
            "🔒 <b>ДОСТУП ОГРАНИЧЕН</b>\n\n"
            "ТЫ СОЗДАЛ 3 ОТКРЫТКИ — ТЫ ПРОФИ!\n\n"
            "✨ Выбери <b>один</b> из трёх эксклюзивов:\n\n"
            "🌸 <b>@food_flowers_naw</b>\n"
            "   • Готовые эффекты для цветочных праздников\n"
            "   • Пост «Как генерировать видео из России»\n\n"
            "🚀 <b>@food_magic_now</b>\n"
            "   • Универсальные магические трансформации\n"
            "   • Доступ к боту @food_illusion_helper_bot\n\n"
            "🍽️ <b>@tarelka_otpuck</b>\n"
            "   • Рецепты рациональной готовки — бесплатный путь к морю.\n"
            "   • Расчёт стоимости блюд + копилка на отпуск",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🌸 ЦВЕТЫ ИЗ ЕДЫ", url="https://t.me/food_flowers_naw")],
                [InlineKeyboardButton(text="🚀 ЕДА-МАГИЯ", url="https://t.me/food_magic_now")],
                [InlineKeyboardButton(text="🍽️ БЮДЖЕТ И ОТПУСК", url="https://t.me/tarelka_otpuck")],
                [InlineKeyboardButton(text="✅ Я ПОДПИСАЛСЯ → ГЕНЕРИРОВАТЬ ДАЛЬШЕ", callback_data="unlock_access")]
            ]),
            parse_mode="HTML"
        )
        return True
    return False

@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "🎩 <b>Food Illusion Bot</b>\n\n"
        "✨ Создай вирусное фуд-видео за 5 секунд!\n\n"
        "🎲 <b>КОЛЕСО УДАЧИ</b> — случайная пара из 1 проверенных вариантов\n"
        "🤪 <b>КРИНЖ-КУХНЯ</b> — мемные блюда про гаджеты, учёбу, родителей и т.д.\n"
        "🎉 <b>ПРАЗДНИКИ</b> — видеопоздравки к ближайшим праздникам",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎲 КОЛЕСО УДАЧИ", callback_data="spin")],
            [InlineKeyboardButton(text="🤪 КРИНЖ-КУХНЯ", callback_data="cringe_spin")],
            [InlineKeyboardButton(text="🎉 ПРАЗДНИКИ", callback_data="holidays")],
            [InlineKeyboardButton(text="📚 МОИ КАНАЛЫ", callback_data="my_channels")]
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "my_channels")
async def my_channels(callback: CallbackQuery):
    await callback.message.answer(
        "📚 <b>МОИ КАНАЛЫ</b>\n\n"
        "🌸 <b>@food_flowers_naw</b> — цветы из еды + генерация из России\n"
        "🚀 <b>@food_magic_now</b> — магические трансформации + бот-помощник\n"
        "🍽️ <b>@tarelka_otpuck</b> — рациональная готовка + копилка на отпуск",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🌸 ЦВЕТЫ ИЗ ЕДЫ", url="https://t.me/food_flowers_naw")],
            [InlineKeyboardButton(text="🚀 ЕДА-МАГИЯ", url="https://t.me/food_magic_now")],
            [InlineKeyboardButton(text="🍽️ БЮДЖЕТ И ОТПУСК", url="https://t.me/tarelka_otpuck")],
            [InlineKeyboardButton(text="🏠 В ГЛАВНОЕ МЕНЮ", callback_data="start_menu")]
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "spin")
async def spin_wheel(callback: CallbackQuery):
    try:
        await callback.answer()
    except TelegramBadRequest:
        pass
    
    msg = await spin_wheel_animation(callback.message.chat.id)
    
    index = random.randrange(len(IDEAS))
    # БЕЗОПАСНАЯ РАСПАКОВКА: проверяем количество элементов
    pair = IDEAS[index]
    if len(pair) >= 5:
        product, illusion, description, video_title_raw, _ = pair
    else:
        # Если не хватает элементов — используем заглушки
        product = pair[0] if len(pair) > 0 else "продукт"
        illusion = pair[1] if len(pair) > 1 else "иллюзия"
        description = pair[2] if len(pair) > 2 else f"{product} → {illusion}"
        video_title_raw = pair[3] if len(pair) > 3 else f"{product} {illusion}"
    
    formatted_title = f"<b>{safe_title(video_title_raw)}</b>"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"🎯 {safe_title(product)} → {safe_title(illusion)} ✨",
            callback_data=f"use_pair:{index}"
        )]
    ])
    
    await msg.edit_text(
        f"🎉 <b>ВЫПАЛО:</b>\n{formatted_title}\n\n{description}",
        reply_markup=keyboard,
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("use_pair:"))
async def use_pair(callback: CallbackQuery):
    if await check_limit_and_respond(callback):
        return
    
    try:
        await callback.answer("✅ Генерирую промт...")
    except TelegramBadRequest:
        pass
    
    user_id = callback.from_user.id
    user_data = USER_ACCESS.get(user_id, {"count": 0, "unlocked": False})
    USER_ACCESS[user_id] = {"count": user_data["count"] + 1, "unlocked": user_data["unlocked"]}
    save_users_data(USER_ACCESS)  # СОХРАНЯЕМ ДАННЫЕ ПОСЛЕ ИЗМЕНЕНИЯ
    
    index = int(callback.data.split(":")[1])
    # БЕЗОПАСНАЯ РАСПАКОВКА
    pair = IDEAS[index]
    if len(pair) >= 5:
        product, illusion, description, video_title_raw, _ = pair
    else:
        product = pair[0] if len(pair) > 0 else "продукт"
        illusion = pair[1] if len(pair) > 1 else "иллюзия"
        description = pair[2] if len(pair) > 2 else f"{product} → {illusion}"
        video_title_raw = pair[3] if len(pair) > 3 else f"{product} {illusion}"
    
    video_title = video_title_raw.strip()
    final_prompt = generate_video_prompt(product, illusion, video_title)
    
    await callback.message.answer(
        "✅ <b>ПРОМТ ГОТОВ!</b>\n\n"
        "🎬 Скопируй текст ниже → вставь в Qwen → получи видео за 20 секунд:",
        parse_mode="HTML"
    )
    await callback.message.answer(
        f"<code>{final_prompt}</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Создать видео в Qwen", url="https://tongyi.aliyun.com/wanxiang/")],
            [InlineKeyboardButton(text="📤 Поделиться работой", url="https://t.me/foodillusion_gallery")],
            [InlineKeyboardButton(text="🔄 Новая иллюзия", callback_data="spin")],
            [InlineKeyboardButton(text="🤪 Кринж-кухня", callback_data="cringe_spin")],
            [InlineKeyboardButton(text="🎉 Праздники", callback_data="holidays")],
            [InlineKeyboardButton(text="📚 МОИ КАНАЛЫ", callback_data="my_channels")]
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "cringe_spin")
async def cringe_spin(callback: CallbackQuery):
    try:
        await callback.answer()
    except TelegramBadRequest:
        pass
    
    msg = await spin_wheel_animation(callback.message.chat.id)
    
    index = random.randrange(len(CRINGE_IDEAS))
    # БЕЗОПАСНАЯ РАСПАКОВКА
    pair = CRINGE_IDEAS[index]
    if len(pair) >= 5:
        name, emoji, description, video_title_raw, _ = pair
    else:
        name = pair[0] if len(pair) > 0 else "кринж-блюдо"
        emoji = pair[1] if len(pair) > 1 else "🤪"
        description = pair[2] if len(pair) > 2 else name
        video_title_raw = pair[3] if len(pair) > 3 else name
    
    clean_name = extract_cringe_name(name)
    formatted_title = f"<b>{safe_title(video_title_raw)}</b>"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"🤪 {safe_title(clean_name)} 💥",
            callback_data=f"use_cringe:{index}"
        )]
    ])
    
    await msg.edit_text(
        f"🎉 <b>ВЫПАЛО (по очереди):</b>\n{formatted_title}\n\n{description}",
        reply_markup=keyboard,
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("use_cringe:"))
async def use_cringe(callback: CallbackQuery):
    if await check_limit_and_respond(callback):
        return
    
    try:
        await callback.answer("✅ Генерирую промт...")
    except TelegramBadRequest:
        pass
    
    user_id = callback.from_user.id
    user_data = USER_ACCESS.get(user_id, {"count": 0, "unlocked": False})
    USER_ACCESS[user_id] = {"count": user_data["count"] + 1, "unlocked": user_data["unlocked"]}
    save_users_data(USER_ACCESS)  # СОХРАНЯЕМ ДАННЫЕ ПОСЛЕ ИЗМЕНЕНИЯ
    
    index = int(callback.data.split(":")[1])
    # БЕЗОПАСНАЯ РАСПАКОВКА
    pair = CRINGE_IDEAS[index]
    if len(pair) >= 5:
        name, emoji, description, video_title_raw, _ = pair
    else:
        name = pair[0] if len(pair) > 0 else "кринж-блюдо"
        emoji = pair[1] if len(pair) > 1 else "🤪"
        description = pair[2] if len(pair) > 2 else name
        video_title_raw = pair[3] if len(pair) > 3 else name
    
    video_title = video_title_raw.strip()
    final_prompt = generate_cringe_prompt(name, video_title)
    
    await callback.message.answer(
        "✅ <b>ПРОМТ ГОТОВ!</b>\n\n"
        "🎬 Скопируй текст ниже → вставь в Qwen → получи видео за 20 секунд:",
        parse_mode="HTML"
    )
    await callback.message.answer(
        f"<code>{final_prompt}</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Создать видео в Qwen", url="https://tongyi.aliyun.com/wanxiang/")],
            [InlineKeyboardButton(text="📤 Поделиться работой", url="https://t.me/foodillusion_gallery")],
            [InlineKeyboardButton(text="🔄 Новая иллюзия", callback_data="spin")],
            [InlineKeyboardButton(text="🤪 Кринж-кухня", callback_data="cringe_spin")],
            [InlineKeyboardButton(text="🎉 Праздники", callback_data="holidays")],
            [InlineKeyboardButton(text="📚 МОИ КАНАЛЫ", callback_data="my_channels")]
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "holidays")
async def show_holiday(callback: CallbackQuery):
    try:
        await callback.answer()
    except TelegramBadRequest:
        pass
    
    today = datetime.now().strftime("%Y-%m-%d")
    holiday_dates = sorted([d for d in HOLIDAYS.keys() if d >= today])
    
    if not holiday_dates:
        await callback.message.answer(
            "📅 <b>КАЛЕНДАРЬ ПРАЗДНИКОВ</b>\n\n"
            "В этом году все праздники прошли 😢\n"
            "Но не расстраивайся — в следующем году будет ещё больше поводов для открыток!\n\n"
            "🔄 Нажми «КОЛЕСО УДАЧИ» или «КРИНЖ-КУХНЯ» для новых идей:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🎲 КОЛЕСО УДАЧИ", callback_data="spin")],
                [InlineKeyboardButton(text="🤪 КРИНЖ-КУХНЯ", callback_data="cringe_spin")],
                [InlineKeyboardButton(text="📚 МОИ КАНАЛЫ", callback_data="my_channels")]
            ]),
            parse_mode="HTML"
        )
        return
    
    next_holiday_date = holiday_dates[0]
    holiday_data = HOLIDAYS[next_holiday_date]
    holiday_name = holiday_data["name"]
    
    await callback.message.answer(
        f"🎉 <b>БЛИЖАЙШИЙ ПРАЗДНИК:</b> {holiday_name}\n\n"
        f"👉 Нажми кнопку ниже, чтобы создать открытку:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💌 СОЗДАТЬ ОТКРЫТКУ", callback_data=f"use_holiday:{next_holiday_date}")],
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("use_holiday:"))
async def use_holiday(callback: CallbackQuery):
    if await check_limit_and_respond(callback):
        return
    
    try:
        await callback.answer("✅ Генерирую промт...")
    except TelegramBadRequest:
        pass
    
    user_id = callback.from_user.id
    user_data = USER_ACCESS.get(user_id, {"count": 0, "unlocked": False})
    USER_ACCESS[user_id] = {"count": user_data["count"] + 1, "unlocked": user_data["unlocked"]}
    save_users_data(USER_ACCESS)  # СОХРАНЯЕМ ДАННЫЕ ПОСЛЕ ИЗМЕНЕНИЯ
    
    holiday_date = callback.data.split(":")[1]
    holiday_data = HOLIDAYS[holiday_date]
    
    # БЕЗОПАСНАЯ РАСПАКОВКА для праздничных пар
    if holiday_data.get("pairs"):
        pair = random.choice(holiday_data["pairs"])
        if len(pair) >= 5:
            product, illusion, description, video_title_raw, _ = pair
        else:
            product = pair[0] if len(pair) > 0 else "продукт"
            illusion = pair[1] if len(pair) > 1 else "иллюзия"
            description = pair[2] if len(pair) > 2 else f"{product} → {illusion}"
            video_title_raw = pair[3] if len(pair) > 3 else f"{product} {illusion}"
    else:
        # Если нет пар для праздника
        product, illusion, description, video_title_raw = "клубника", "сердце", "❤️ Клубничное сердце", "Клубничное сердце"
    
    video_title = video_title_raw.strip()
    final_prompt = generate_holiday_prompt(holiday_data, video_title)
    
    await callback.message.answer(
        "✅ <b>ПРОМТ ГОТОВ!</b>\n\n"
        "🎬 Скопируй текст ниже → вставь в Qwen → получи видео за 20 секунд:",
        parse_mode="HTML"
    )
    await callback.message.answer(
        f"<code>{final_prompt}</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Создать видео в Qwen", url="https://tongyi.aliyun.com/wanxiang/")],
            [InlineKeyboardButton(text="📤 Поделиться работой", url="https://t.me/foodillusion_gallery")],
            [InlineKeyboardButton(text="🔄 Новая иллюзия", callback_data="spin")],
            [InlineKeyboardButton(text="🤪 Кринж-кухня", callback_data="cringe_spin")],
            [InlineKeyboardButton(text="🎉 Праздники", callback_data="holidays")],
            [InlineKeyboardButton(text="📚 МОИ КАНАЛЫ", callback_data="my_channels")]
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "unlock_access")
async def unlock_access(callback: CallbackQuery):
    user_id = callback.from_user.id
    USER_ACCESS[user_id] = {"count": 3, "unlocked": True}
    save_users_data(USER_ACCESS)  # СОХРАНЯЕМ ДАННЫЕ ПОСЛЕ ИЗМЕНЕНИЯ
    
    await callback.message.answer(
        "🎉 <b>ДОСТУП РАЗБЛОКИРОВАН!</b>\n\n"
        "Теперь ты можешь генерировать промты <b>без ограничений</b>!\n\n"
        "Выбери действие:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎲 КОЛЕСО УДАЧИ", callback_data="spin")],
            [InlineKeyboardButton(text="🤪 КРИНЖ-КУХНЯ", callback_data="cringe_spin")],
            [InlineKeyboardButton(text="🎉 ПРАЗДНИКИ", callback_data="holidays")],
            [InlineKeyboardButton(text="📚 МОИ КАНАЛЫ", callback_data="my_channels")]
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "start_menu")
async def start_menu(callback: CallbackQuery):
    try:
        await callback.answer()
    except TelegramBadRequest:
        pass
    
    await cmd_start(callback.message)

async def shutdown(signal, loop):
    print(f"\nПолучен сигнал {signal.name} — останавливаю бота...")
    # Сохраняем данные перед завершением
    save_users_data(USER_ACCESS)
    print("✅ Данные пользователей сохранены")
    
    tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    [task.cancel() for task in tasks]
    await asyncio.gather(*tasks, return_exceptions=True)
    loop.stop()

async def main():
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda s=sig: asyncio.create_task(shutdown(s, loop)))
    
    dp.include_router(router)
    print(f"✅ Food Illusion Bot запущен!")
    print(f"   База колеса удачи: {len(IDEAS)} пар")
    print(f"   База кринж-кухни: {len(CRINGE_IDEAS)} пар")
    print(f"   База праздников: {len(HOLIDAYS)} дат")
    print(f"   Загружено пользователей: {len(USER_ACCESS)}")
    print(f"   Данные загружены из: {DATA_DIR}")
    print("   Нажмите Ctrl+C для остановки")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✅ Бот остановлен пользователем")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        sys.exit(1)
