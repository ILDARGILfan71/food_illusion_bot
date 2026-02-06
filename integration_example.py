"""
Пример интеграции исправленного класса в ваш helper_bot.py
"""

import asyncio
import os
from dotenv import load_dotenv

# Загружаем .env в начале файла helper_bot.py
load_dotenv()

# Получаем токен (ваш случай)
TOKEN = os.getenv('HELPER_BOT_TOKEN')  # Используйте правильное имя переменной

# Класс PromptDisappear для вставки в helper_bot.py
class PromptDisappear:
    """Класс для управления исчезновением промтов - ИСПРАВЛЕННЫЙ"""
    
    @staticmethod
    async def send_prompt_with_options(message, prompt: str, holiday_name: str, recipient_name: str):
        """Отправка промта с опциями удаления"""
        
        # Промт с кнопкой "Исчезни"
        prompt_msg = await message.answer(
            f"<code>{prompt}</code>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🪄 Исчезни (магия!)", callback_data="magic_disappear")]
            ])
        )
        
        # Управляющее сообщение
        await message.answer(
            f"✨ <b>Промт для {recipient_name} готов!</b>\n\n"
            "💡 <b>Что делать дальше:</b>\n"
            "1. Скопируйте текст выше\n"
            "2. Нажмите 'Исчезни' чтобы убрать промт\n"
            "3. Или он исчезнет сам через 2 минуты\n\n"
            "🎭 <b>Быстрые действия:</b>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(text="🔄 Новая открытка", callback_data="create_card"),
                    InlineKeyboardButton(text="🏠 В меню", callback_data="back_to_start")
                ]
            ])
        )
        
        # Автоудаление через 120 секунд
        asyncio.create_task(PromptDisappear.auto_delete(prompt_msg, 120))
        
        return prompt_msg
    
    @staticmethod
    async def magic_disappear(callback):  # ← Важно: принимает callback, а не message!
        """Магическое исчезновение промта"""
        try:
            # Эффект "растворения"
            steps = [
                "🪄 Абракадабра!",
                "✨ Промт растворяется...",
                "🌟 Почти не видно...",
                "💨 Исчез!"
            ]
            
            for text in steps:
                await callback.message.edit_text(text)
                await asyncio.sleep(0.4)
            
            await callback.message.delete()
            return True
            
        except Exception as e:
            print(f"Ошибка при удалении: {e}")
            try:
                await callback.message.delete()
            except:
                pass
            return False
    
    @staticmethod
    async def auto_delete(message, seconds: int):
        """Автоудаление через N секунд"""
        await asyncio.sleep(seconds)
        try:
            await message.delete()
        except:
            pass

# Пример обработчика для вставки в helper_bot.py
"""
@router.callback_query(F.data == "magic_disappear")
async def handle_magic_disappear(callback: CallbackQuery):
    # Важно: передаем callback, а не callback.message!
    await callback.answer("✨ Исполняю магию...")
    await PromptDisappear.magic_disappear(callback)  # ← передаем callback!
"""
