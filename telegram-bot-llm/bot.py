import os
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Загрузка переменных окружения из .env файла (для локального запуска)
load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Получение настроек из переменных окружения
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "openchat/openchat-7b:free")

if not TELEGRAM_TOKEN or not OPENROUTER_API_KEY:
    raise ValueError("Необходимо установить TELEGRAM_BOT_TOKEN и OPENROUTER_API_KEY в переменных окружения")

# Инициализация бота и диспетчера
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()

# Инициализация клиента OpenAI (настроенного на OpenRouter)
client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

# Хранилище контекста диалогов: {user_id: [{"role": "...", "content": "..."}]}
# В продакшене лучше использовать Redis или базу данных.
dialogue_history = {}

MAX_HISTORY_LENGTH = 10  # Максимальное количество сообщений в истории


async def get_llm_response(user_id: int, user_message: str) -> str:
    """
    Отправляет сообщение в LLM и возвращает ответ.
    Поддерживает контекст диалога.
    """
    # Инициализация истории для нового пользователя
    if user_id not in dialogue_history:
        dialogue_history[user_id] = [
            {"role": "system", "content": "Ты полезный ассистент в Telegram. Отвечай кратко и по делу."}
        ]

    # Добавляем сообщение пользователя в историю
    dialogue_history[user_id].append({"role": "user", "content": user_message})

    # Ограничиваем историю, чтобы не переполнять контекст
    if len(dialogue_history[user_id]) > MAX_HISTORY_LENGTH + 1:  # +1 для system prompt
        # Удаляем самые старые сообщения пользователя/ассистента, оставляя system prompt
        dialogue_history[user_id] = [dialogue_history[user_id][0]] + dialogue_history[user_id][-MAX_HISTORY_LENGTH:]

    try:
        completion = await client.chat.completions.create(
            model=LLM_MODEL,
            messages=dialogue_history[user_id],
        )
        
        answer = completion.choices[0].message.content
        
        # Добавляем ответ ассистента в историю
        dialogue_history[user_id].append({"role": "assistant", "content": answer})
        
        return answer

    except Exception as e:
        logger.error(f"Ошибка при запросе к LLM: {e}")
        return "Извините, произошла ошибка при связи с интеллектом. Попробуйте позже."


@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    await message.answer("Привет! Я AI-бот. Напиши мне что-нибудь, и я отвечу, используя нейросеть.")
    # Сброс истории при старте
    dialogue_history[message.from_user.id] = [
        {"role": "system", "content": "Ты полезный ассистент в Telegram."}
    ]


@dp.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    await message.answer("Доступные команды:\n/start - начать заново\n/help - справка\n\nПросто отправь текст, чтобы пообщаться.")


@dp.message(F.text)
async def handle_text(message: Message):
    """Обработчик всех текстовых сообщений"""
    # Отправляем сообщение "печатает...", чтобы пользователь видел активность
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    
    user_id = message.from_user.id
    user_text = message.text
    
    # Получаем ответ от LLM
    response_text = await get_llm_response(user_id, user_text)
    
    # Отправляем ответ пользователю
    await message.answer(response_text)


async def main():
    """Запуск бота"""
    logger.info("Запуск бота...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())