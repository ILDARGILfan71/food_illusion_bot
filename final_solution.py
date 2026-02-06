"""
КОМПЛЕКСНОЕ РЕШЕНИЕ для удаления промтов
"""

import asyncio
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

class PromptManager:
    """Менеджер для управления промтами"""
    
    @staticmethod
    async def send_prompt_with_disappear(message, prompt: str, holiday_name: str, recipient_name: str):
        """Отправка промта с системой удаления"""
        
        # 1. Отправляем сам промт с кнопкой удаления
        prompt_msg = await message.answer(
            f"<code>{prompt}</code>",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(text="📋 Копировать", callback_data="copy_action"),
                    InlineKeyboardButton(text="🪄 Исчезни", callback_data="disappear_prompt")
                ],
                [InlineKeyboardButton(text="⏰ Удалится через 2 мин", callback_data="schedule_delete")]
            ])
        )
        
        # 2. Отправляем управляющее сообщение
        control_msg = await message.answer(
            f"🎬 <b>Промт для {recipient_name}</b>\n"
            f"🎁 <b>{holiday_name}</b>\n\n"
            "💡 <b>Управление промтом:</b>\n"
            "• Скопируйте текст выше\n"
            "• Нажмите 'Исчезни' для удаления\n"
            "• Или выберите эффект удаления\n\n"
            "✨ <b>Действия с промтом:</b>",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(text="🎭 Эффекты", callback_data="show_effects"),
                    InlineKeyboardButton(text="🔄 Новый", callback_data="new_prompt")
                ],
                [InlineKeyboardButton(text="🏠 Меню", callback_data="go_home")]
            ])
        )
        
        # 3. Запускаем автоудаление через 120 секунд
        asyncio.create_task(PromptManager.auto_delete(prompt_msg, 120))
        
        return prompt_msg, control_msg
    
    @staticmethod
    async def auto_delete(message, seconds: int):
        """Автоматическое удаление через N секунд"""
        await asyncio.sleep(seconds)
        try:
            await message.edit_text(f"⏰ Промт удалён (автоочистка через {seconds} сек)")
            await asyncio.sleep(2)
            await message.delete()
        except:
            pass
    
    @staticmethod
    async def disappear_with_animation(message, effect_type: str = "magic"):
        """Удаление с анимацией"""
        
        effects = {
            "magic": [
                ("🔮", "Магическое исчезновение..."),
                ("✨", "Промт растворяется в сиянии..."),
                ("🌟", "Исчез!")
            ],
            "tech": [
                ("🤖", "Техническое удаление..."),
                ("💾", "Стираю данные..."),
                ("✅", "Удалено!")
            ],
            "food": [
                ("🍕", "Съедаю промт..."),
                ("🍰", "Перевариваю..."),
                ("💨", "Переварено!")
            ]
        }
        
        animation = effects.get(effect_type, effects["magic"])
        
        for emoji, text in animation:
            try:
                await message.edit_text(f"{emoji} {text}")
                await asyncio.sleep(0.5)
            except:
                break
        
        try:
            await message.delete()
        except:
            pass
    
    @staticmethod
    def get_disappear_keyboard(prompt_id: int = None):
        """Клавиатура для удаления промта"""
        return InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🪄 Быстро исчезни", callback_data="quick_disappear"),
                InlineKeyboardButton(text="🎭 С эффектом", callback_data="disappear_with_effect")
            ],
            [
                InlineKeyboardButton(text="⏳ Через 10 сек", callback_data="disappear_in_10"),
                InlineKeyboardButton(text="🕐 Через 30 сек", callback_data="disappear_in_30")
            ],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_disappear")]
        ])

# Интеграция в обработчик выбора праздника
@router.callback_query(F.data.startswith("holiday_choose:"))
async def process_holiday_with_disappear(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора праздника с системой удаления"""
    holiday_key = callback.data.split(":")[1]
    data = await state.get_data()
    name = data.get("recipient_name", "ДРУГ")
    
    holiday = HOLIDAYS.get(holiday_key)
    if not holiday:
        await callback.answer("❌ Праздник не найден")
        return
    
    prompt = generate_symbolic_prompt(name, holiday)
    
    # Используем менеджер промтов
    prompt_msg, control_msg = await PromptManager.send_prompt_with_disappear(
        callback.message, prompt, holiday['name'], name
    )
    
    # Сохраняем ID сообщений для управления
    await state.update_data({
        'prompt_msg_id': prompt_msg.message_id,
        'control_msg_id': control_msg.message_id,
        'chat_id': callback.message.chat.id
    })
    
    await callback.answer()

# Обработчики для кнопок удаления
@router.callback_query(F.data == "disappear_prompt")
async def handle_disappear(callback: CallbackQuery):
    """Обработка кнопки 'Исчезни'"""
    await callback.answer("🪄 Исчезаю...")
    await PromptManager.disappear_with_animation(callback.message)

@router.callback_query(F.data == "show_effects")
async def show_disappear_effects(callback: CallbackQuery):
    """Показать эффекты удаления"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔮 Магия", callback_data="effect_magic")],
        [InlineKeyboardButton(text="🤖 Техно", callback_data="effect_tech")],
        [InlineKeyboardButton(text="🍕 Еда", callback_data="effect_food")],
        [InlineKeyboardButton(text="🎲 Случайный", callback_data="effect_random")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_prompt")]
    ])
    
    await callback.message.edit_text(
        "🎭 <b>Выберите эффект удаления:</b>\n\n"
        "Как должен исчезнуть промт?",
        reply_markup=keyboard
    )
    await callback.answer()

@router.callback_query(F.data.startswith("effect_"))
async def apply_disappear_effect(callback: CallbackQuery):
    """Применить эффект удаления"""
    effect_type = callback.data.split("_")[1]
    if effect_type == "random":
        import random
        effect_type = random.choice(["magic", "tech", "food"])
    
    await callback.answer(f"Применяю {effect_type} эффект...")
    await PromptManager.disappear_with_animation(callback.message, effect_type)

@router.callback_query(F.data.startswith("disappear_in_"))
async def schedule_disappear(callback: CallbackQuery):
    """Запланировать удаление через время"""
    try:
        seconds = int(callback.data.split("_")[2])
        await callback.answer(f"⏳ Удалю через {seconds} сек...")
        
        # Меняем текст на отсчет
        for i in range(seconds, 0, -1):
            try:
                await callback.message.edit_text(
                    f"⏳ Удалю промт через {i} сек...\n"
                    f"{'⬛' * (seconds - i)}{'🟩' * i}"
                )
                await asyncio.sleep(1)
            except:
                break
        
        await callback.message.delete()
        
    except Exception as e:
        await callback.answer("❌ Ошибка планирования")
        await callback.message.delete()

@router.callback_query(F.data == "copy_action")
async def handle_copy_action(callback: CallbackQuery):
    """Обработка копирования"""
    await callback.answer("✅ Скопируйте текст выше!")
    
    # Меняем кнопку после копирования
    try:
        await callback.message.edit_reply_markup(
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Скопировано! Удалить?", callback_data="disappear_prompt")]
            ])
        )
    except:
        pass
