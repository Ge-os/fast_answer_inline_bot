import asyncio
import aiosqlite
from aiogram import Bot, Dispatcher, Router, types, F
from aiogram.types import InlineQueryResultArticle, InputTextMessageContent
from aiogram.filters import Command
from uuid import uuid4
from typing import Dict, List
from dotenv import load_dotenv
import os

load_dotenv()
API_TOKEN = os.getenv('API_TOKEN')

bot = Bot(token=API_TOKEN)
dp = Dispatcher()
router = Router()

# База данных для хранения фраз
DB_NAME = 'phrases.db'

# Стандартные фразы (расширенные)
DEFAULT_PHRASES = {
    "сука": "Добрый день, к сожалению, в данный момент я не могу ответить на ваш вопрос, так как имеются более приоритетные задачи. Обязательно вернусь позже с полной обратной связью!",
    "блять": "В данный момент у меня есть более приоритетные задачи, поэтому предлагаю снизить приоритет предлагаемых изменений и задач",
    "заебал": "Коллега, я вижу очевидное пространство для обсуждения, давайте вернемся к этом вопросу позже для детального анализа и разбора преимуществ и недостатков предлагаемых изменений",
    "хуй": "Дедлайн по данной задаче подразумевает, что у меня еще есть время для решения поставленной задачи, в связи с чем предлагаю дождаться её готовности",
    "пизда": "Коллеги, благодарю за обратную связь, но мной принято решение покинуть обсуждение в связи с текущими задачами, требующими моего непосредственного контроля и внимания.",
    "дарова": "Доброго времени суток! Прошу прощения, что потревожил, хотел бы обсудить важный для меня вопрос",
    "спс": "Благодарю Вас за помощь!",
    "отъебись": "Прошу прощения, но сейчас занят. Скоро освобожусь и обязательно отвечу в полной мере по всем вопросам",
    "занят": "Извините, я на встрече. Перезвоню позже",
    "впадлу": "Спасибо за приглашение! К сожалению, не смогу участвовать",
    "похуй": "Я в отпуске. По срочным вопросам обращайтесь по контактам в моем профиле",
    "дедлайн": "Дедлайн перенесен на следующую неделю",
    "потом": "Предлагаю перенести обсуждение данного вопроса на завтра",
    "было": "По этой задаче уже есть решение, проверьте, пожалуйста, документацию",
    "отвали": "Это хороший вопрос, давайте обсудим его на планерке",
    "впизду": "К сожалению, у меня нет возможности этим заняться в ближайшее время",
    "сосал": "Данная задача лежит вне поле моей отвественность. По этому вопросу обратитесь к моему непосредственному начальнику - он сможет сориентировать кто отвественен за поставленные задачи.",
    "да": "Полностью согласен с вашим предложением",
    "нет": "У меня есть некоторые возражения по этому поводу",
    "пиздишь": "Данные проверены, всё корректно",
    "проебался": "Зафиксировал ошибку, исправлю в ближайшее время"
}

async def init_db():
    """Инициализация базы данных"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS global_phrases (
                key TEXT PRIMARY KEY,
                text TEXT
            )
        ''')
        await db.execute('''
            CREATE TABLE IF NOT EXISTS user_phrases (
                user_id INTEGER,
                key TEXT,
                text TEXT,
                PRIMARY KEY (user_id, key)
            )
        ''')
        
        # Добавляем стандартные фразы
        for key, text in DEFAULT_PHRASES.items():
            await db.execute(
                'INSERT OR IGNORE INTO global_phrases (key, text) VALUES (?, ?)',
                (key, text)
            )
        
        await db.commit()

async def get_phrases(user_id: int, query: str = "") -> List[Dict]:
    """Получение фраз для пользователя с фильтрацией по запросу"""
    async with aiosqlite.connect(DB_NAME) as db:
        # Получаем глобальные фразы
        if query:
            cursor = await db.execute(
                'SELECT key, text FROM global_phrases WHERE key LIKE ?',
                (f'%{query}%',)
            )
        else:
            cursor = await db.execute('SELECT key, text FROM global_phrases')
        global_phrases = await cursor.fetchall()
        
        # Получаем пользовательские фразы
        if query:
            cursor = await db.execute(
                'SELECT key, text FROM user_phrases WHERE user_id = ? AND key LIKE ?',
                (user_id, f'%{query}%')
            )
        else:
            cursor = await db.execute(
                'SELECT key, text FROM user_phrases WHERE user_id = ?',
                (user_id,)
            )
        user_phrases = await cursor.fetchall()
    
    # Форматируем результаты
    results = []
    for key, text in global_phrases:
        results.append({'key': key, 'text': text, 'type': 'global'})
    
    for key, text in user_phrases:
        results.append({'key': key, 'text': text, 'type': 'private'})
    
    return results

async def add_global_phrase(key: str, text: str):
    """Добавление глобальной фразы"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            'INSERT OR REPLACE INTO global_phrases (key, text) VALUES (?, ?)',
            (key, text)
        )
        await db.commit()

async def add_user_phrase(user_id: int, key: str, text: str):
    """Добавление пользовательской фразы"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            'INSERT OR REPLACE INTO user_phrases (user_id, key, text) VALUES (?, ?, ?)',
            (user_id, key, text)
        )
        await db.commit()

@router.inline_query()
async def inline_query_handler(inline_query: types.InlineQuery):
    query = inline_query.query.lower().strip()
    user_id = inline_query.from_user.id
    
    # Получаем подходящие фразы
    phrases = await get_phrases(user_id, query)
    
    # Формируем результаты
    results = []
    for phrase in phrases:
        results.append(
            InlineQueryResultArticle(
                id=str(uuid4()),
                title=f"{'🔒 ' if phrase['type'] == 'private' else '🌍 '}{phrase['key']}",
                description=phrase['text'][:50] + '...' if len(phrase['text']) > 50 else phrase['text'],
                input_message_content=InputTextMessageContent(
                    message_text=phrase['text']
                )
            )
        )
    
    await inline_query.answer(results, cache_time=1, is_personal=True)

@router.message(Command("add_global"))
async def add_global_handler(message: types.Message):
    """Добавление глобальной фразы"""
    args = message.text.split(maxsplit=2)
    if len(args) < 3:
        await message.answer("Формат команды: /add_global <ключ> <текст>")
        return
    
    key = args[1].lower()
    text = args[2]
    
    await add_global_phrase(key, text)
    await message.answer(f"Глобальная фраза '{key}' добавлена!")

@router.message(Command("add_private"))
async def add_private_handler(message: types.Message):
    """Добавление приватной фразы"""
    args = message.text.split(maxsplit=2)
    if len(args) < 3:
        await message.answer("Формат команды: /add_private <ключ> <текст>")
        return
    
    user_id = message.from_user.id
    key = args[1].lower()
    text = args[2]
    
    await add_user_phrase(user_id, key, text)
    await message.answer(f"Приватная фраза '{key}' добавлена!")

@router.message(Command("start"))
async def start_handler(message: types.Message):
    """Обработчик команды start"""
    await message.answer(
        "🤖 Бот для быстрых ответов коллегам\n\n"
        "Доступные команды:\n"
        "/add_global <ключ> <текст> - добавить фразу для всех\n"
        "/add_private <ключ> <текст> - добавить приватную фразу\n\n"
        "Использование:\n"
        "В любом чате напишите @fast_answer_inline_bot [запрос] для поиска фраз"
    )

async def main():
    await init_db()
    dp.include_router(router)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())