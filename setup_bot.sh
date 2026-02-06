#!/bin/bash
echo "🎉 Настройка бота со всеми праздниками..."

# Проверяем Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 не найден. Установите Python 3.8+"
    exit 1
fi

# Создаем структуру папок
echo "📁 Создаю структуру папок..."
mkdir -p data

# Проверяем файл .env
if [ ! -f .env ]; then
    echo "⚠️ Создаю файл .env..."
    echo "HELPER_BOT_TOKEN=ВАШ_ТОКЕН_ОТ_@BOTFATHER" > .env
    echo "❗ ЗАМЕНИТЕ ТОКЕН В ФАЙЛЕ .env!"
fi

# Проверяем зависимости
echo "📦 Проверяю зависимости..."
pip install aiogram python-dotenv > /dev/null 2>&1

# Заменяем основной файл бота
echo "🤖 Обновляю основной файл бота..."
if [ -f helper_bot.py ]; then
    mv helper_bot.py helper_bot_backup.py
    echo "💾 Создана резервная копия: helper_bot_backup.py"
fi

mv helper_bot_updated.py helper_bot.py

# Создаем пустые файлы данных если их нет
echo "📊 Создаю файлы данных..."
[ ! -f data/users.json ] && echo "{}" > data/users.json
[ ! -f data/birthdays.json ] && echo "{}" > data/birthdays.json

# Делаем скрипты исполняемыми
chmod +x helper_bot.py
chmod +x setup_bot.sh

echo ""
echo "✅ НАСТРОЙКА ЗАВЕРШЕНА!"
echo ""
echo "📋 ИТОГ:"
echo "• Добавлено праздников: $(grep -c '"name"' data/holidays.json)"
echo "• Категории: Патриотические, Студенческие, Весенние, Профессиональные, Личные"
echo "• Каждый праздник имеет: символический промт, цветовую палитру, тематическую символику"
echo ""
echo "🎯 ФУНКЦИОНАЛ БОТА:"
echo "1. /start - Категории праздников"
echo "2. Создание открыток с именами"
echo "3. Символические промты для каждого праздника"
echo "4. Цветовые палитры и тематическая символика"
echo ""
echo "🚀 ЗАПУСК:"
echo "1. Отредактируйте .env и вставьте ваш токен"
echo "2. Запустите: python helper_bot.py"
echo ""
echo "📅 ДОСТУПНЫЕ ПРАЗДНИКИ:"
echo "• Новый год, Рождество, Татьянин день"
echo "• 23 Февраля, 8 Марта, День космонавтики"
echo "• 1 Мая, День Победы, День России"
echo "• День молодёжи, День рыбака, День физкультурника"
echo "• День флага России, День знаний, День самбо"
echo "• День студентов, День матери"
echo "• День рождения, Годовщина, День влюблённых"
