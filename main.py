from telegram.ext import Application
# import os
# from dotenv import load_dotenv
import os
import random
import time
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()
def main():
    application = Application.builder().token(os.getenv('BOT_TOKEN')).build()

# Глобальные переменные для хранения данных
user_games = {}  # {user_id: {secret_number: int, attempts: int, start_time: datetime}}
user_stats = {}  # {user_id: {games_played: int, games_won: int, total_attempts: int, best_score: int}}
active_players = set()  # Множество активных игроков


# Создаем клавиатуру с кнопками
def get_main_keyboard():
    """Создает основную клавиатуру с кнопками"""
    keyboard = [
        [KeyboardButton("🎮 Новая игра"), KeyboardButton("📊 Моя статистика")],
        [KeyboardButton("🏆 Таблица лидеров"), KeyboardButton("❌ Завершить игру")],
        [KeyboardButton("ℹ️ Помощь")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, input_field_placeholder="Выберите действие...")


def get_game_keyboard():
    """Создает клавиатуру для игры"""
    keyboard = [
        [KeyboardButton("1-25"), KeyboardButton("26-50"), KeyboardButton("51-75"), KeyboardButton("76-100")],
        [KeyboardButton("🎮 Новая игра"), KeyboardButton("❌ Завершить игру")],
        [KeyboardButton("📊 Статистика"), KeyboardButton("ℹ️ Помощь")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True,
                               input_field_placeholder="Введите число или выберите диапазон...")


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    welcome_text = (
        f'👋 Привет, {user.first_name}!\n'
        f'Я бот для игры "Угадай число".\n\n'
        f'🎯 <b>Правила игры:</b>\n'
        f'• Я загадываю число от 1 до 100\n'
        f'• Ты пытаешься угадать\n'
        f'• Я подсказываю "больше" или "меньше"\n'
        f'• Цель - угадать за минимальное количество попыток!\n\n'
        f'💡 <b>Быстрые команды:</b>\n'
        f'• Используй кнопки ниже для быстрого доступа\n'
        f'• Или пиши числа от 1 до 100\n'
        f'• Диапазоны помогут быстрее найти число!\n\n'
        f'<i>Нажми "🎮 Новая игра" чтобы начать!</i>'
    )

    await update.message.reply_text(
        welcome_text,
        reply_markup=get_main_keyboard(),
        parse_mode='HTML'
    )


async def guess_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /guess - начинает новую игру"""
    await start_new_game(update, context)


async def start_new_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начинает новую игру"""
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name

    # Завершаем предыдущую игру если она была
    if user_id in user_games:
        secret_number = user_games[user_id]['secret_number']
        await update.message.reply_text(
            f'🔚 Завершена предыдущая игра.\n'
            f'Загаданное число было: {secret_number}\n'
            f'Начинаем новую игру! 🎮'
        )

    # Начинаем новую игру
    secret_number = random.randint(1, 100)
    user_games[user_id] = {
        'secret_number': secret_number,
        'attempts': 0,
        'start_time': datetime.now()
    }
    active_players.add(user_id)

    # Инициализируем статистику если нужно
    if user_id not in user_stats:
        user_stats[user_id] = {
            'games_played': 0,
            'games_won': 0,
            'total_attempts': 0,
            'best_score': None
        }

    game_start_text = (
        f'🎮 <b>Новая игра началась, {user_name}!</b>\n\n'
        f'Я загадал число от 1 до 100.\n'
        f'Попробуй угадать! Просто напиши число или используй кнопки диапазонов.\n\n'
        f'💡 <i>Совет: используй кнопки диапазонов для быстрого поиска!</i>'
    )

    await update.message.reply_text(
        game_start_text,
        reply_markup=get_game_keyboard(),
        parse_mode='HTML'
    )


async def stop_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /stop - завершает текущую игру"""
    await stop_current_game(update, context)


async def stop_current_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Завершает текущую игру"""
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name

    if user_id in user_games:
        secret_number = user_games[user_id]['secret_number']
        attempts = user_games[user_id]['attempts']

        del user_games[user_id]
        active_players.discard(user_id)

        stop_text = (
            f'🛑 Игра завершена, {user_name}!\n'
            f'Загаданное число было: <b>{secret_number}</b>\n'
            f'Количество попыток: <b>{attempts}</b>\n\n'
            f'<i>Нажми "🎮 Новая игра" чтобы попробовать снова!</i>'
        )

        await update.message.reply_text(
            stop_text,
            reply_markup=get_main_keyboard(),
            parse_mode='HTML'
        )
    else:
        await update.message.reply_text(
            f'❌ У тебя нет активной игры, {user_name}!\n'
            f'Нажми "🎮 Новая игра" чтобы начать!',
            reply_markup=get_main_keyboard()
        )


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /stats - показывает статистику"""
    await show_stats(update, context)


async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает статистику игрока"""
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name

    if user_id in user_stats and user_stats[user_id]['games_played'] > 0:
        stats = user_stats[user_id]

        if stats['games_played'] > 0:
            win_rate = (stats['games_won'] / stats['games_played']) * 100
            avg_attempts = stats['total_attempts'] / stats['games_played']
        else:
            win_rate = 0
            avg_attempts = 0

        best_score_text = f"🏆 Лучший результат: {stats['best_score']} попыток" if stats[
            'best_score'] else "🏆 Лучший результат: пока нет"

        stats_text = (
            f'📊 <b>Статистика игрока {user_name}:</b>\n\n'
            f'🎯 Игр сыграно: {stats["games_played"]}\n'
            f'✅ Побед: {stats["games_won"]}\n'
            f'📈 Процент побед: {win_rate:.1f}%\n'
            f'🎪 Среднее количество попыток: {avg_attempts:.1f}\n'
            f'{best_score_text}\n\n'
            f'<i>Продолжай в том же духе! 💪</i>'
        )

        await update.message.reply_text(
            stats_text,
            reply_markup=get_main_keyboard(),
            parse_mode='HTML'
        )
    else:
        await update.message.reply_text(
            f'📊 У тебя еще нет статистики, {user_name}!\n'
            f'Нажми "🎮 Новая игра" чтобы сыграть первую игру! 🎮',
            reply_markup=get_main_keyboard()
        )


async def leaderboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /leaderboard - показывает таблицу лидеров"""
    await show_leaderboard(update, context)


async def show_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает таблицу лидеров"""
    # Фильтруем игроков с статистикой
    players_with_stats = {uid: stats for uid, stats in user_stats.items() if stats.get('best_score')}

    if not players_with_stats:
        leaderboard_text = (
            '🏆 <b>Таблица лидеров</b>\n\n'
            'Пока здесь пусто! 🏜️\n'
            'Стань первым - сыграй в игру! 🎮'
        )

        await update.message.reply_text(
            leaderboard_text,
            reply_markup=get_main_keyboard(),
            parse_mode='HTML'
        )
        return

    # Сортируем по лучшему результату (меньше попыток - лучше)
    sorted_players = sorted(
        players_with_stats.items(),
        key=lambda x: x[1]['best_score']
    )[:10]  # Топ-10
    leaderboard_text = '🏆 <b>Топ-10 игроков:</b>\n\n'


    for i, (user_id, stats) in enumerate(sorted_players, 1):
        try:
            user = await context.bot.get_chat(user_id)
            user_name = user.first_name
        except:
            user_name = f"Игрок {user_id}"

        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
        leaderboard_text += f'{medal} {user_name}: {stats["best_score"]} попыток\n'

    leaderboard_text += f'\nВсего игроков: {len(players_with_stats)}'

    await update.message.reply_text(
        leaderboard_text,
reply_markup=get_main_keyboard(),
        parse_mode='HTML'
)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    text = update.message.text

    # Обработка нажатий на кнопки
    if text == "🎮 Новая игра":
        await start_new_game(update, context)
        return
    elif text == "📊 Моя статистика" or text == "📊 Статистика":
        await show_stats(update, context)
        return
    elif text == "🏆 Таблица лидеров":
        await show_leaderboard(update, context)
        return
    elif text == "❌ Завершить игру":
        await stop_current_game(update, context)
        return
    elif text == "ℹ️ Помощь":
        await help_command(update, context)
        return
    elif text in ["1-25", "26-50", "51-75", "76-100"]:
        # Обработка диапазонов
        await handle_range_selection(update, context, text)
        return

    # Проверяем, есть ли активная игра у пользователя
    if user_id not in user_games:
        await update.message.reply_text(
            f'🤔 {user_name}, у тебя нет активной игры!\n'
            f'Нажми "🎮 Новая игра" чтобы начать! 🎮',
            reply_markup=get_main_keyboard()
        )
        return

    # Проверяем, является ли сообщение числом
    if not text.isdigit():
        await update.message.reply_text(
            f'❌ {user_name}, пожалуйста, введи число от 1 до 100!',
            reply_markup=get_game_keyboard()
        )
        return

    guess = int(text)

    # Проверяем диапазон
    if guess < 1 or guess > 100:
        await update.message.reply_text(
            f'📏 {user_name}, число должно быть от 1 до 100!',
            reply_markup=get_game_keyboard()
        )
        return

    # Обрабатываем попытку угадать число
    await process_guess(update, context, guess)


async def handle_range_selection(update: Update, context: ContextTypes.DEFAULT_TYPE, range_text: str):
    """Обрабатывает выбор диапазона"""
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name

    if user_id not in user_games:
        await update.message.reply_text(
            f'🤔 {user_name}, у тебя нет активной игры!\n'
            f'Нажми "🎮 Новая игра" чтобы начать! 🎮',
            reply_markup=get_main_keyboard()
        )
        return

    # Определяем середину диапазона для подсказки
    if range_text == "1-25":
        suggestion = 13
        range_info = "1-25"
    elif range_text == "26-50":
        suggestion = 38
        range_info = "26-50"
    elif range_text == "51-75":
        suggestion = 63
        range_info = "51-75"
    else:  # "76-100"
        suggestion = 88
        range_info = "76-100"

    await update.message.reply_text(
        f'🎯 Ты выбрал диапазон {range_info}\n'
        f'💡 Попробуй число <b>{suggestion}</b> - это середина диапазона!\n\n'
        f'<i>Введи число от {range_info} или выбери другой диапазон</i>',
        reply_markup=get_game_keyboard(),
        parse_mode='HTML'
    )


async def process_guess(update: Update, context: ContextTypes.DEFAULT_TYPE, guess: int):
    """Обрабатывает попытку угадать число"""
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name

    # Увеличиваем счетчик попыток
    user_games[user_id]['attempts'] += 1
    attempts = user_games[user_id]['attempts']
    secret_number = user_games[user_id]['secret_number']

# Проверяем угадал ли пользователь
    if guess < secret_number:
        await update.message.reply_text(
            f'📈 Мое число <b>больше</b> чем {guess}\n'
            f'Попытка: {attempts}', reply_markup=get_game_keyboard(),
            parse_mode='HTML'
    )
    elif guess > secret_number:
        await update.message.reply_text(
            f'📉 Мое число <b>меньше</b> чем {guess}\n'
            f'Попытка: {attempts}', reply_markup=get_game_keyboard(),
            parse_mode='HTML'
    )
    else:
    # ПОБЕДА!
        game_time = datetime.now() - user_games[user_id]['start_time']
        minutes, seconds = divmod(game_time.total_seconds(), 60)

    # Обновляем статистику
        user_stats[user_id]['games_played'] += 1
        user_stats[user_id]['games_won'] += 1
        user_stats[user_id]['total_attempts'] += attempts

    # Обновляем лучший результат
        if (user_stats[user_id]['best_score'] is None or
            attempts < user_stats[user_id]['best_score']):
            user_stats[user_id]['best_score'] = attempts

        victory_message = (
            f'🎉 <b>ПОЗДРАВЛЯЮ, {user_name}!</b>\n\n'
            f'Ты угадал число <b>{secret_number}</b>!\n'
            f'🕒 Время: {int(minutes)}м {int(seconds)}с\n'
            f'🎯 Попыток: <b>{attempts}</b>\n\n'
    )

    # Добавляем похвалу в зависимости от количества попыток
        if attempts <= 5:
            victory_message += '🤯 <b>ГЕНИАЛЬНО!</b> Ты настоящий мастер!\n'
        elif attempts <= 10:
            victory_message += '👏 <b>ОТЛИЧНО!</b> Очень хороший результат!\n'
        elif attempts <= 15:
            victory_message += '👍 <b>ХОРОШО!</b> Неплохо справился!\n'
        else:
            victory_message += '💪 Главное - не сдаваться!\n'

        victory_message += '\nНажми "🎮 Новая игра" чтобы сыграть еще раз!'

        await update.message.reply_text(
            victory_message, reply_markup=get_main_keyboard(),
            parse_mode='HTML'
    )

    # Удаляем завершенную игру
        del user_games[user_id]
    active_players.discard(user_id)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = (
        '🤖 <b>Бот "Угадай число" - справка</b>\n\n'
        '🎯 <b>Быстрые кнопки:</b>\n'
        '• 🎮 Новая игра - начать игру\n'
        '• 📊 Статистика - твоя статистика\n'
        '• 🏆 Таблица лидеров - топ игроков\n'
        '• ❌ Завершить игру - остановить игру\n'
        '• ℹ️ Помощь - эта справка\n\n'
        '🎮 <b>Кнопки диапазонов в игре:</b>\n'
        '• 1-25, 26-50, 51-75, 76-100\n'
        '• Помогают быстро сузить поиск\n'
        '• Бот подскажет середину диапазона\n\n'
        '💡 <b>Совет:</b> Используй стратегию половинного деления!\n'
        'Начинай с 50, затем дели диапазон пополам.\n\n'
        '🎲 <b>Удачи в игре!</b>'
    )
    await update.message.reply_text(
        help_text,
        reply_markup=get_main_keyboard(),
        parse_mode='HTML'
    )


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    print(f"❌ Ошибка: {context.error}")
    if update and update.effective_message:
        await update.effective_message.reply_text(
            '😵 Произошла ошибка! Попробуйте еще раз.',
            reply_markup=get_main_keyboard()
        )


def main():
    """Основная функция"""
    print("🔄 Запускаем бота 'Угадай число' с кнопками...")
    time.sleep(2)

    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()

    # Добавляем обработчики команд
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("guess", guess_command))
    application.add_handler(CommandHandler("stop", stop_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(CommandHandler("leaderboard", leaderboard_command))
    application.add_handler(CommandHandler("help", help_command))

# Обработчик текстовых сообщений (включая кнопки)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

# Обработчик ошибок
    application.add_error_handler(error_handler)

    print("✅ Бот запущен и готов к работе!")
    print("🎮 Теперь с красивыми кнопками!")
    print("📊 Активных игроков:", len(active_players))

# Запускаем бота с очисткой очереди
    application.run_polling(
    drop_pending_updates=True,
    allowed_updates=Update.ALL_TYPES
)

    application.run_polling()

if __name__ == "__main__":
    main()
